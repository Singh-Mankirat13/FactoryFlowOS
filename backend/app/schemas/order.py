from datetime import datetime
from decimal import Decimal
from typing import Literal, Optional
import uuid

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.order import OrderStatus, TransactionDirection, TransactionType


class OrderItemCreate(BaseModel):
    product_name: str = Field(min_length=2, max_length=200)
    quantity: int = Field(ge=1)
    unit_price: Decimal = Field(ge=Decimal("0.00"))


class OrderCreate(BaseModel):
    order_number: Optional[str] = Field(default=None, min_length=3, max_length=48)
    customer_name: str = Field(min_length=2, max_length=200)
    labor_overhead: Decimal = Field(ge=Decimal("0.00"), default=Decimal("0.00"))
    items: list[OrderItemCreate] = Field(min_length=1)

    @field_validator("order_number")
    @classmethod
    def normalize_num(cls, v: Optional[str]) -> Optional[str]:
        return v.strip().upper() if v else None


class OrderItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    product_name: str
    quantity: int
    unit_price: Decimal
    line_total: Decimal


class MaterialConsumptionItemInput(BaseModel):
    inventory_id: uuid.UUID
    quantity_used: int = Field(ge=1)


class OrderConsumeRequest(BaseModel):
    materials: list[MaterialConsumptionItemInput] = Field(min_length=1)


class MaterialConsumptionResponse(BaseModel):
    id: uuid.UUID
    inventory_id: uuid.UUID
    sku: str
    part_name: str
    quantity_used: int
    unit_cost_snapshot: Decimal
    total_cost: Decimal
    consumed_at: datetime


class OrderStatusUpdateRequest(BaseModel):
    status: OrderStatus


class OrderResponse(BaseModel):
    id: uuid.UUID
    order_number: str
    customer_name: str
    status: OrderStatus
    total_revenue: Decimal
    material_cost: Decimal
    labor_overhead: Decimal
    total_production_cost: Decimal
    net_margin: Decimal
    materials_consumed_at: Optional[datetime]
    items: list[OrderItemResponse]
    consumptions: list[MaterialConsumptionResponse]
    created_at: datetime
    updated_at: datetime


class FinancialTransactionCreate(BaseModel):
    transaction_type: TransactionType
    direction: TransactionDirection
    amount: Decimal = Field(gt=Decimal("0.00"))
    is_settled: bool = True
    category: str = Field(min_length=2, max_length=80)
    description: str = Field(min_length=2, max_length=300)
    reference_code: str = Field(min_length=2, max_length=100)
    order_id: Optional[uuid.UUID] = None
    supplier_id: Optional[uuid.UUID] = None


class FinancialTransactionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    transaction_type: TransactionType
    direction: TransactionDirection
    amount: Decimal
    is_settled: bool
    category: str
    description: str
    reference_code: str
    order_id: Optional[uuid.UUID]
    supplier_id: Optional[uuid.UUID]
    occurred_at: datetime


class FinancialSummaryResponse(BaseModel):
    revenue: Decimal
    expenses: Decimal
    profit: Decimal
    cash_balance: Decimal
    receivables: Decimal
    payables: Decimal
    total_orders: int
    active_production_orders: int
    completed_orders: int
