from datetime import datetime
from decimal import Decimal
from typing import Optional
import uuid

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


class SupplierCreate(BaseModel):
    code: str = Field(min_length=2, max_length=48)
    name: str = Field(min_length=2, max_length=200)
    region: str = Field(min_length=2, max_length=120)
    contact_name: str = Field(min_length=2, max_length=120)
    contact_email: EmailStr
    contact_phone: str = Field(default="", max_length=64)
    lead_time_days: int = Field(ge=0, default=7)
    on_time_rate: Decimal = Field(ge=Decimal("0"), le=Decimal("100"), default=Decimal("95.00"))
    defect_rate: Decimal = Field(ge=Decimal("0"), le=Decimal("100"), default=Decimal("0.50"))
    payment_terms: str = Field(default="Net 30", max_length=64)
    status: str = Field(default="Active", max_length=32)
    external_vendor_id: Optional[str] = Field(default=None, max_length=120)

    @field_validator("code")
    @classmethod
    def normalize_code(cls, v: str) -> str:
        return v.strip().upper()


class SupplierUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=200)
    region: Optional[str] = Field(default=None, min_length=2, max_length=120)
    contact_name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    contact_email: Optional[EmailStr] = None
    contact_phone: Optional[str] = Field(default=None, max_length=64)
    lead_time_days: Optional[int] = Field(default=None, ge=0)
    on_time_rate: Optional[Decimal] = Field(default=None, ge=Decimal("0"), le=Decimal("100"))
    defect_rate: Optional[Decimal] = Field(default=None, ge=Decimal("0"), le=Decimal("100"))
    payment_terms: Optional[str] = Field(default=None, max_length=64)
    status: Optional[str] = Field(default=None, max_length=32)
    external_vendor_id: Optional[str] = Field(default=None, max_length=120)


class SupplierProductCreate(BaseModel):
    inventory_id: uuid.UUID
    supplier_sku: str = Field(min_length=2, max_length=80)
    unit_price: Decimal = Field(ge=Decimal("0.00"))
    min_order_qty: int = Field(ge=1, default=1)
    lead_time_days: Optional[int] = Field(default=None, ge=0)
    notes: Optional[str] = Field(default="Initial supplier quote", max_length=255)


class SupplierProductUpdate(BaseModel):
    supplier_sku: Optional[str] = Field(default=None, min_length=2, max_length=80)
    unit_price: Optional[Decimal] = Field(default=None, ge=Decimal("0.00"))
    min_order_qty: Optional[int] = Field(default=None, ge=1)
    lead_time_days: Optional[int] = Field(default=None, ge=0)
    notes: Optional[str] = Field(default="Price update", max_length=255)


class PriceHistoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    unit_price: Decimal
    recorded_at: datetime
    notes: Optional[str]


class SupplierProductResponse(BaseModel):
    id: uuid.UUID
    supplier_id: uuid.UUID
    inventory_id: uuid.UUID
    inventory_sku: str
    part_name: str
    supplier_sku: str
    unit_price: Decimal
    min_order_qty: int
    lead_time_days: Optional[int]
    price_history: list[PriceHistoryResponse]


class SupplierResponse(BaseModel):
    id: uuid.UUID
    code: str
    name: str
    region: str
    contact_name: str
    contact_email: str
    contact_phone: str
    lead_time_days: int
    on_time_rate: Decimal
    defect_rate: Decimal
    payment_terms: str
    status: str
    external_vendor_id: Optional[str]
    products: list[SupplierProductResponse]
    created_at: datetime
    updated_at: datetime


class SupplierComparisonRow(BaseModel):
    supplier_id: uuid.UUID
    code: str
    name: str
    region: str
    lead_time_days: int
    on_time_rate: Decimal
    defect_rate: Decimal
    payment_terms: str
    status: str
    matched_unit_price: Optional[Decimal] = None
    matched_moq: Optional[int] = None
    product_count: int
