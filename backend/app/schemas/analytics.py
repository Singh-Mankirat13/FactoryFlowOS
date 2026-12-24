from decimal import Decimal
from pydantic import BaseModel


class FinancialTrendPoint(BaseModel):
    month: str
    revenue: Decimal
    expenditure: Decimal
    profit: Decimal


class ProductionTrendPoint(BaseModel):
    month: str
    units_produced: int
    orders_total: int
    orders_completed: int


class CategoryConsumptionPoint(BaseModel):
    category: str
    consumed_value: Decimal
    units_consumed: int


class SupplierSpendPoint(BaseModel):
    supplier_code: str
    supplier_name: str
    recorded_spend: Decimal
    on_time_rate: Decimal
    catalog_skus: int


class EmployeePerformancePoint(BaseModel):
    employee_code: str
    name: str
    department: str
    output_score: Decimal
    task_completion_rate: Decimal
    defect_free_yield: Decimal
    hours_logged: Decimal


class OrderStatusCount(BaseModel):
    status: str
    count: int


class AnalyticsOverviewResponse(BaseModel):
    financial_trends: list[FinancialTrendPoint]
    production_and_orders: list[ProductionTrendPoint]
    inventory_consumption: list[CategoryConsumptionPoint]
    supplier_expenditure: list[SupplierSpendPoint]
    employee_performance: list[EmployeePerformancePoint]
    order_status_breakdown: list[OrderStatusCount]
