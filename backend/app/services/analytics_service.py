from decimal import Decimal

from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.models.department import Department, Employee, EmployeePerformance
from app.models.inventory import InventoryCategory, InventoryItem
from app.models.order import (
    FinancialTransaction,
    MaterialConsumption,
    Order,
    OrderItem,
    OrderStatus,
    TransactionType,
)
from app.models.supplier import Supplier, SupplierProduct
from app.schemas.analytics import (
    AnalyticsOverviewResponse,
    CategoryConsumptionPoint,
    EmployeePerformancePoint,
    FinancialTrendPoint,
    OrderStatusCount,
    ProductionTrendPoint,
    SupplierSpendPoint,
)


class AnalyticsService:
    """PostgreSQL-backed aggregations for revenue, expenses, production, consumption, suppliers, and staff."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def get_overview(self) -> AnalyticsOverviewResponse:
        return AnalyticsOverviewResponse(
            financial_trends=self._financial_trends(),
            production_and_orders=self._production_and_orders(),
            inventory_consumption=self._inventory_consumption(),
            supplier_expenditure=self._supplier_expenditure(),
            employee_performance=self._employee_performance(),
            order_status_breakdown=self._order_status_breakdown(),
        )

    def _financial_trends(self) -> list[FinancialTrendPoint]:
        month_expr = func.to_char(FinancialTransaction.occurred_at, "YYYY-MM")
        rows = self.db.execute(
            select(
                month_expr.label("month"),
                func.coalesce(
                    func.sum(
                        case(
                            (
                                (FinancialTransaction.transaction_type == TransactionType.REVENUE)
                                & (FinancialTransaction.is_settled.is_(True)),
                                FinancialTransaction.amount,
                            ),
                            else_=Decimal("0.00"),
                        )
                    ),
                    Decimal("0.00"),
                ).label("revenue"),
                func.coalesce(
                    func.sum(
                        case(
                            (
                                FinancialTransaction.transaction_type == TransactionType.EXPENSE,
                                FinancialTransaction.amount,
                            ),
                            else_=Decimal("0.00"),
                        )
                    ),
                    Decimal("0.00"),
                ).label("expenditure"),
            )
            .where(
                FinancialTransaction.transaction_type.in_(
                    [TransactionType.REVENUE, TransactionType.EXPENSE]
                )
            )
            .group_by(month_expr)
            .order_by(month_expr.asc())
        ).all()

        return [
            FinancialTrendPoint(
                month=r.month,
                revenue=Decimal(r.revenue).quantize(Decimal("0.01")),
                expenditure=Decimal(r.expenditure).quantize(Decimal("0.01")),
                profit=(Decimal(r.revenue) - Decimal(r.expenditure)).quantize(Decimal("0.01")),
            )
            for r in rows
        ]

    def _production_and_orders(self) -> list[ProductionTrendPoint]:
        month_expr = func.to_char(Order.created_at, "YYYY-MM")
        order_rows = self.db.execute(
            select(
                month_expr.label("month"),
                func.count(Order.id).label("orders_total"),
                func.coalesce(
                    func.sum(case((Order.status == OrderStatus.COMPLETED, 1), else_=0)),
                    0,
                ).label("orders_completed"),
            )
            .group_by(month_expr)
            .order_by(month_expr.asc())
        ).all()

        unit_rows = self.db.execute(
            select(
                month_expr.label("month"),
                func.coalesce(func.sum(OrderItem.quantity), 0).label("units_produced"),
            )
            .join(OrderItem, OrderItem.order_id == Order.id)
            .where(Order.status != OrderStatus.CANCELLED)
            .group_by(month_expr)
        ).all()
        units_by_month = {r.month: int(r.units_produced) for r in unit_rows}

        return [
            ProductionTrendPoint(
                month=r.month,
                units_produced=units_by_month.get(r.month, 0),
                orders_total=int(r.orders_total),
                orders_completed=int(r.orders_completed),
            )
            for r in order_rows
        ]

    def _inventory_consumption(self) -> list[CategoryConsumptionPoint]:
        rows = self.db.execute(
            select(
                InventoryCategory.name.label("category"),
                func.coalesce(func.sum(MaterialConsumption.total_cost), Decimal("0.00")).label("consumed_value"),
                func.coalesce(func.sum(MaterialConsumption.quantity_used), 0).label("units_consumed"),
            )
            .join(InventoryItem, InventoryItem.category_id == InventoryCategory.id)
            .join(MaterialConsumption, MaterialConsumption.inventory_id == InventoryItem.id)
            .group_by(InventoryCategory.name)
            .order_by(func.sum(MaterialConsumption.total_cost).desc())
        ).all()

        return [
            CategoryConsumptionPoint(
                category=r.category,
                consumed_value=Decimal(r.consumed_value).quantize(Decimal("0.01")),
                units_consumed=int(r.units_consumed),
            )
            for r in rows
        ]

    def _supplier_expenditure(self) -> list[SupplierSpendPoint]:
        spend_rows = self.db.execute(
            select(
                FinancialTransaction.supplier_id,
                func.coalesce(func.sum(FinancialTransaction.amount), Decimal("0.00")).label("spend"),
            )
            .where(
                FinancialTransaction.supplier_id.is_not(None),
                FinancialTransaction.transaction_type.in_(
                    [TransactionType.EXPENSE, TransactionType.PAYABLE]
                ),
            )
            .group_by(FinancialTransaction.supplier_id)
        ).all()
        spend_map = {r.supplier_id: Decimal(r.spend).quantize(Decimal("0.01")) for r in spend_rows}

        sku_counts = dict(
            self.db.execute(
                select(SupplierProduct.supplier_id, func.count(SupplierProduct.id))
                .group_by(SupplierProduct.supplier_id)
            ).all()
        )

        suppliers = list(self.db.execute(select(Supplier).order_by(Supplier.name.asc())).scalars().all())
        return [
            SupplierSpendPoint(
                supplier_code=s.code,
                supplier_name=s.name,
                recorded_spend=spend_map.get(s.id, Decimal("0.00")),
                on_time_rate=s.on_time_rate,
                catalog_skus=int(sku_counts.get(s.id, 0)),
            )
            for s in suppliers
        ]

    def _employee_performance(self) -> list[EmployeePerformancePoint]:
        latest_sub = (
            select(
                EmployeePerformance.employee_id,
                func.max(EmployeePerformance.period_month).label("latest_month"),
            )
            .group_by(EmployeePerformance.employee_id)
            .subquery()
        )

        rows = self.db.execute(
            select(Employee, Department.name, EmployeePerformance)
            .join(Department, Employee.department_id == Department.id)
            .join(latest_sub, latest_sub.c.employee_id == Employee.id)
            .join(
                EmployeePerformance,
                (EmployeePerformance.employee_id == Employee.id)
                & (EmployeePerformance.period_month == latest_sub.c.latest_month),
            )
            .order_by(EmployeePerformance.output_score.desc())
        ).all()

        results: list[EmployeePerformancePoint] = []
        for emp, dept_name, perf in rows:
            comp_rate = (
                (Decimal(perf.tasks_completed) / Decimal(perf.tasks_assigned) * Decimal("100"))
                if perf.tasks_assigned > 0
                else Decimal("100.00")
            ).quantize(Decimal("0.01"))
            results.append(
                EmployeePerformancePoint(
                    employee_code=emp.employee_code,
                    name=emp.full_name,
                    department=dept_name,
                    output_score=perf.output_score,
                    task_completion_rate=comp_rate,
                    defect_free_yield=perf.defect_free_yield,
                    hours_logged=perf.hours_logged,
                )
            )
        return results

    def _order_status_breakdown(self) -> list[OrderStatusCount]:
        rows = self.db.execute(
            select(Order.status, func.count(Order.id))
            .group_by(Order.status)
        ).all()
        return [OrderStatusCount(status=r[0].value, count=int(r[1])) for r in rows]
