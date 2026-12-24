from datetime import datetime, timezone
from decimal import Decimal
from typing import Optional
import uuid

from fastapi import HTTPException, status
from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.models.inventory import InventoryItem, StockMovement, StockMovementType
from app.models.order import (
    FinancialTransaction,
    MaterialConsumption,
    Order,
    OrderItem,
    OrderStatus,
    TransactionDirection,
    TransactionType,
)
from app.models.user import User
from app.repositories.order_repository import OrderRepository
from app.schemas.order import (
    FinancialSummaryResponse,
    FinancialTransactionCreate,
    FinancialTransactionResponse,
    MaterialConsumptionResponse,
    OrderConsumeRequest,
    OrderCreate,
    OrderItemResponse,
    OrderResponse,
)

ALLOWED_STATUS_TRANSITIONS: dict[OrderStatus, set[OrderStatus]] = {
    OrderStatus.PENDING: {OrderStatus.CANCELLED},
    OrderStatus.IN_PRODUCTION: {OrderStatus.COMPLETED, OrderStatus.CANCELLED},
    OrderStatus.COMPLETED: set(),
    OrderStatus.CANCELLED: set(),
}


def to_order_response(order: Order) -> OrderResponse:
    total_prod_cost = order.material_cost + order.labor_overhead
    net_margin = order.total_revenue - total_prod_cost
    return OrderResponse(
        id=order.id,
        order_number=order.order_number,
        customer_name=order.customer_name,
        status=order.status,
        total_revenue=order.total_revenue,
        material_cost=order.material_cost,
        labor_overhead=order.labor_overhead,
        total_production_cost=total_prod_cost,
        net_margin=net_margin,
        materials_consumed_at=order.materials_consumed_at,
        items=[OrderItemResponse.model_validate(i) for i in order.items],
        consumptions=[
            MaterialConsumptionResponse(
                id=c.id,
                inventory_id=c.inventory_id,
                sku=c.inventory_item.sku if c.inventory_item else "",
                part_name=c.inventory_item.name if c.inventory_item else "",
                quantity_used=c.quantity_used,
                unit_cost_snapshot=c.unit_cost_snapshot,
                total_cost=c.total_cost,
                consumed_at=c.consumed_at,
            )
            for c in order.consumptions
        ],
        created_at=order.created_at,
        updated_at=order.updated_at,
    )


class OrderService:
    """Transactional business logic for production orders, material consumption, and accounting."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = OrderRepository(db)

    def list_orders(self, status_filter: Optional[OrderStatus] = None) -> list[OrderResponse]:
        return [to_order_response(o) for o in self.repo.list_orders(status_filter=status_filter)]

    def get_order(self, order_id: uuid.UUID) -> OrderResponse:
        order = self.repo.get_by_id(order_id)
        if order is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found.")
        return to_order_response(order)

    def create_order(self, payload: OrderCreate, actor: User) -> OrderResponse:
        order_num = payload.order_number or f"ORD-{datetime.now(timezone.utc).strftime('%Y%m%d')}-{uuid.uuid4().hex[:5].upper()}"
        if self.repo.get_by_order_number(order_num) is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Order number '{order_num}' already exists.",
            )

        total_rev = Decimal("0.00")
        item_models: list[OrderItem] = []
        for item_in in payload.items:
            line_total = (Decimal(item_in.quantity) * item_in.unit_price).quantize(Decimal("0.01"))
            total_rev += line_total
            item_models.append(
                OrderItem(
                    product_name=item_in.product_name.strip(),
                    quantity=item_in.quantity,
                    unit_price=item_in.unit_price.quantize(Decimal("0.01")),
                    line_total=line_total,
                )
            )

        order = Order(
            order_number=order_num,
            customer_name=payload.customer_name.strip(),
            status=OrderStatus.PENDING,
            total_revenue=total_rev,
            material_cost=Decimal("0.00"),
            labor_overhead=payload.labor_overhead.quantize(Decimal("0.01")),
            created_by_user_id=actor.id,
            items=item_models,
        )
        self.db.add(order)
        self.db.commit()
        refreshed = self.repo.get_by_id(order.id)
        assert refreshed is not None
        return to_order_response(refreshed)

    def consume_materials(
        self, order_id: uuid.UUID, payload: OrderConsumeRequest, actor: User
    ) -> OrderResponse:
        """Atomically validate stock, deduct BOM quantities, log consumption/movements, update order, and post financials."""
        try:
            order = self.repo.get_by_id(order_id, for_update=True)
            if order is None:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found.")

            # Guard against invalid states & duplicate deductions
            if order.materials_consumed_at is not None:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Materials have already been consumed for this order.",
                )
            if order.status != OrderStatus.PENDING:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Cannot consume materials while order is in '{order.status.value}' status.",
                )

            # Aggregate duplicate inventory_ids in the same request cleanly
            aggregated: dict[uuid.UUID, int] = {}
            for mat in payload.materials:
                aggregated[mat.inventory_id] = aggregated.get(mat.inventory_id, 0) + mat.quantity_used

            # Lock inventory rows in deterministic UUID order to avoid deadlocks
            sorted_ids = sorted(aggregated.keys(), key=lambda u: str(u))
            locked_items: dict[uuid.UUID, InventoryItem] = {}
            for inv_id in sorted_ids:
                inv = self.db.execute(
                    select(InventoryItem)
                    .where(InventoryItem.id == inv_id)
                    .with_for_update(of=InventoryItem)
                ).scalar_one_or_none()
                if inv is None:
                    raise HTTPException(
                        status_code=status.HTTP_404_NOT_FOUND,
                        detail=f"Inventory SKU '{inv_id}' not found.",
                    )
                locked_items[inv_id] = inv

            # Step 1: Validate ALL available quantities before mutating any row
            for inv_id, req_qty in aggregated.items():
                inv = locked_items[inv_id]
                if inv.quantity < req_qty:
                    raise HTTPException(
                        status_code=status.HTTP_409_CONFLICT,
                        detail=(
                            f"Insufficient inventory for {inv.sku} ({inv.name}): "
                            f"requested {req_qty}, available {inv.quantity}."
                        ),
                    )

            # Steps 2-6 inside the same DB transaction
            now = datetime.now(timezone.utc)
            total_material_cost = Decimal("0.00")

            for inv_id in sorted_ids:
                req_qty = aggregated[inv_id]
                inv = locked_items[inv_id]

                # Step 2: Deduct required quantity
                inv.quantity -= req_qty
                line_cost = (inv.unit_cost * Decimal(req_qty)).quantize(Decimal("0.01"))
                total_material_cost += line_cost

                # Step 3: Record material consumption
                self.db.add(
                    MaterialConsumption(
                        order_id=order.id,
                        inventory_id=inv.id,
                        quantity_used=req_qty,
                        unit_cost_snapshot=inv.unit_cost,
                        total_cost=line_cost,
                        consumed_at=now,
                    )
                )

                # Step 4: Record stock movement
                self.db.add(
                    StockMovement(
                        inventory_id=inv.id,
                        order_id=order.id,
                        performed_by_user_id=actor.id,
                        movement_type=StockMovementType.CONSUMPTION,
                        quantity_delta=-req_qty,
                        balance_after=inv.quantity,
                        reference_code=order.order_number,
                        notes=f"BOM allocation for {order.customer_name}",
                    )
                )

            # Step 5: Update order status and production material cost
            order.material_cost = total_material_cost
            order.status = OrderStatus.IN_PRODUCTION
            order.materials_consumed_at = now

            # Step 6: Record financial transactions (Material Expense + Customer Receivable)
            self.db.add(
                FinancialTransaction(
                    transaction_type=TransactionType.EXPENSE,
                    direction=TransactionDirection.OUTFLOW,
                    amount=total_material_cost,
                    is_settled=True,
                    category="Material Consumption",
                    description=f"BOM materials consumed for {order.order_number}",
                    reference_code=order.order_number,
                    order_id=order.id,
                    recorded_by_user_id=actor.id,
                    occurred_at=now,
                )
            )
            if order.total_revenue > Decimal("0.00"):
                self.db.add(
                    FinancialTransaction(
                        transaction_type=TransactionType.RECEIVABLE,
                        direction=TransactionDirection.INFLOW,
                        amount=order.total_revenue,
                        is_settled=False,
                        category="Accounts Receivable",
                        description=f"Production billing receivable for {order.customer_name}",
                        reference_code=order.order_number,
                        order_id=order.id,
                        recorded_by_user_id=actor.id,
                        occurred_at=now,
                    )
                )

            self.db.commit()
        except Exception:
            self.db.rollback()
            raise

        refreshed = self.repo.get_by_id(order_id)
        assert refreshed is not None
        return to_order_response(refreshed)

    def update_status(self, order_id: uuid.UUID, new_status: OrderStatus, actor: User) -> OrderResponse:
        order = self.repo.get_by_id(order_id, for_update=True)
        if order is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found.")

        allowed = ALLOWED_STATUS_TRANSITIONS.get(order.status, set())
        if new_status not in allowed:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Invalid order transition from '{order.status.value}' to '{new_status.value}'. "
                "Use /consume to transition Pending -> In Production.",
            )

        now = datetime.now(timezone.utc)
        order.status = new_status

        if new_status == OrderStatus.COMPLETED:
            receivable = self.repo.find_order_receivable(order.id)
            if receivable is not None:
                receivable.transaction_type = TransactionType.REVENUE
                receivable.is_settled = True
                receivable.category = "Production Order"
                receivable.description = f"Settled production revenue for {order.order_number}"
            elif order.total_revenue > Decimal("0.00"):
                self.db.add(
                    FinancialTransaction(
                        transaction_type=TransactionType.REVENUE,
                        direction=TransactionDirection.INFLOW,
                        amount=order.total_revenue,
                        is_settled=True,
                        category="Production Order",
                        description=f"Settled production revenue for {order.order_number}",
                        reference_code=order.order_number,
                        order_id=order.id,
                        recorded_by_user_id=actor.id,
                        occurred_at=now,
                    )
                )
            if order.labor_overhead > Decimal("0.00"):
                self.db.add(
                    FinancialTransaction(
                        transaction_type=TransactionType.EXPENSE,
                        direction=TransactionDirection.OUTFLOW,
                        amount=order.labor_overhead,
                        is_settled=True,
                        category="Labor & Overhead",
                        description=f"Direct assembly overhead for {order.order_number}",
                        reference_code=order.order_number,
                        order_id=order.id,
                        recorded_by_user_id=actor.id,
                        occurred_at=now,
                    )
                )
        elif new_status == OrderStatus.CANCELLED:
            receivable = self.repo.find_order_receivable(order.id)
            if receivable is not None:
                self.db.delete(receivable)

        self.db.commit()
        refreshed = self.repo.get_by_id(order.id)
        assert refreshed is not None
        return to_order_response(refreshed)

    def create_financial_transaction(
        self, payload: FinancialTransactionCreate, actor: User
    ) -> FinancialTransactionResponse:
        tx = FinancialTransaction(
            transaction_type=payload.transaction_type,
            direction=payload.direction,
            amount=payload.amount.quantize(Decimal("0.01")),
            is_settled=payload.is_settled,
            category=payload.category.strip(),
            description=payload.description.strip(),
            reference_code=payload.reference_code.strip(),
            order_id=payload.order_id,
            supplier_id=payload.supplier_id,
            recorded_by_user_id=actor.id,
        )
        self.db.add(tx)
        self.db.commit()
        self.db.refresh(tx)
        return FinancialTransactionResponse.model_validate(tx)

    def get_financial_summary(self) -> FinancialSummaryResponse:
        """Compute accurate backend financial totals directly in PostgreSQL."""
        agg = self.db.execute(
            select(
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
                ).label("expenses"),
                func.coalesce(
                    func.sum(
                        case(
                            (
                                (FinancialTransaction.direction == TransactionDirection.INFLOW)
                                & (FinancialTransaction.is_settled.is_(True)),
                                FinancialTransaction.amount,
                            ),
                            else_=Decimal("0.00"),
                        )
                    ),
                    Decimal("0.00"),
                ).label("settled_inflow"),
                func.coalesce(
                    func.sum(
                        case(
                            (
                                (FinancialTransaction.direction == TransactionDirection.OUTFLOW)
                                & (FinancialTransaction.is_settled.is_(True)),
                                FinancialTransaction.amount,
                            ),
                            else_=Decimal("0.00"),
                        )
                    ),
                    Decimal("0.00"),
                ).label("settled_outflow"),
                func.coalesce(
                    func.sum(
                        case(
                            (
                                (FinancialTransaction.transaction_type == TransactionType.RECEIVABLE)
                                & (FinancialTransaction.is_settled.is_(False)),
                                FinancialTransaction.amount,
                            ),
                            else_=Decimal("0.00"),
                        )
                    ),
                    Decimal("0.00"),
                ).label("receivables"),
                func.coalesce(
                    func.sum(
                        case(
                            (
                                (FinancialTransaction.transaction_type == TransactionType.PAYABLE)
                                & (FinancialTransaction.is_settled.is_(False)),
                                FinancialTransaction.amount,
                            ),
                            else_=Decimal("0.00"),
                        )
                    ),
                    Decimal("0.00"),
                ).label("payables"),
            )
        ).one()

        counts = self.db.execute(
            select(
                func.count(Order.id).label("total_orders"),
                func.coalesce(
                    func.sum(case((Order.status == OrderStatus.IN_PRODUCTION, 1), else_=0)),
                    0,
                ).label("active_orders"),
                func.coalesce(
                    func.sum(case((Order.status == OrderStatus.COMPLETED, 1), else_=0)),
                    0,
                ).label("completed_orders"),
            )
        ).one()

        revenue = Decimal(agg.revenue).quantize(Decimal("0.01"))
        expenses = Decimal(agg.expenses).quantize(Decimal("0.01"))
        profit = (revenue - expenses).quantize(Decimal("0.01"))
        cash_balance = (Decimal(agg.settled_inflow) - Decimal(agg.settled_outflow)).quantize(Decimal("0.01"))

        return FinancialSummaryResponse(
            revenue=revenue,
            expenses=expenses,
            profit=profit,
            cash_balance=cash_balance,
            receivables=Decimal(agg.receivables).quantize(Decimal("0.01")),
            payables=Decimal(agg.payables).quantize(Decimal("0.01")),
            total_orders=int(counts.total_orders),
            active_production_orders=int(counts.active_orders),
            completed_orders=int(counts.completed_orders),
        )
