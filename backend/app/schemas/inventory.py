from datetime import datetime
from decimal import Decimal
from typing import Literal, Optional
import uuid

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.inventory import StockMovementType


class CategoryCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    description: Optional[str] = Field(default=None, max_length=300)


class CategoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    description: Optional[str]


class InventoryCreate(BaseModel):
    sku: str = Field(min_length=2, max_length=64)
    name: str = Field(min_length=2, max_length=200)
    category_id: uuid.UUID
    quantity: int = Field(ge=0)
    reorder_level: int = Field(ge=0, default=10)
    critical_level: int = Field(ge=0, default=5)
    unit: str = Field(min_length=1, max_length=32, default="pcs")
    unit_cost: Decimal = Field(ge=Decimal("0.00"))
    location: str = Field(min_length=1, max_length=64, default="MAIN-BAY")

    @field_validator("sku")
    @classmethod
    def normalize_sku(cls, v: str) -> str:
        return v.strip().upper()

    @field_validator("critical_level")
    @classmethod
    def validate_thresholds(cls, v: int, info) -> int:
        reorder = info.data.get("reorder_level")
        if reorder is not None and v > reorder:
            raise ValueError("critical_level cannot exceed reorder_level")
        return v


class InventoryUpdate(BaseModel):
    sku: Optional[str] = Field(default=None, min_length=2, max_length=64)
    name: Optional[str] = Field(default=None, min_length=2, max_length=200)
    category_id: Optional[uuid.UUID] = None
    quantity: Optional[int] = Field(default=None, ge=0)
    reorder_level: Optional[int] = Field(default=None, ge=0)
    critical_level: Optional[int] = Field(default=None, ge=0)
    unit: Optional[str] = Field(default=None, min_length=1, max_length=32)
    unit_cost: Optional[Decimal] = Field(default=None, ge=Decimal("0.00"))
    location: Optional[str] = Field(default=None, min_length=1, max_length=64)
    adjustment_reason: Optional[str] = Field(default="MANUAL-EDIT", max_length=100)


class StockMovementCreate(BaseModel):
    movement_type: Literal["RESTOCK", "CONSUMPTION", "ADJUSTMENT"]
    quantity: int = Field(description="Positive quantity for RESTOCK/CONSUMPTION; signed non-zero delta for ADJUSTMENT")
    reference_code: str = Field(min_length=2, max_length=100, default="MANUAL-BAY-ADJ")
    notes: Optional[str] = Field(default=None, max_length=300)

    @field_validator("quantity")
    @classmethod
    def check_nonzero(cls, v: int) -> int:
        if v == 0:
            raise ValueError("Movement quantity delta must be non-zero")
        return v


class StockMovementResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    inventory_id: uuid.UUID
    sku: str
    part_name: str
    order_id: Optional[uuid.UUID]
    performed_by_user_id: Optional[uuid.UUID]
    movement_type: StockMovementType
    quantity_delta: int
    balance_after: int
    reference_code: str
    notes: Optional[str]
    created_at: datetime


class InventoryResponse(BaseModel):
    id: uuid.UUID
    sku: str
    name: str
    category_id: uuid.UUID
    category_name: str
    quantity: int
    reorder_level: int
    critical_level: int
    unit: str
    unit_cost: Decimal
    location: str
    stock_status: str
    created_at: datetime
    updated_at: datetime
