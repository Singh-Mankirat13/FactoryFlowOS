import uuid
from datetime import datetime, timezone
from decimal import Decimal
from typing import Optional

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin


class Supplier(Base, TimestampMixin):
    """Approved raw-material and automotive component supplier."""

    __tablename__ = "suppliers"
    __table_args__ = (
        CheckConstraint("lead_time_days >= 0", name="ck_supplier_lead_time_nonneg"),
        CheckConstraint("on_time_rate >= 0 AND on_time_rate <= 100", name="ck_supplier_ontime_pct"),
        CheckConstraint("defect_rate >= 0 AND defect_rate <= 100", name="ck_supplier_defect_pct"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    code: Mapped[str] = mapped_column(String(48), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    region: Mapped[str] = mapped_column(String(120), nullable=False)
    contact_name: Mapped[str] = mapped_column(String(120), nullable=False)
    contact_email: Mapped[str] = mapped_column(String(255), nullable=False)
    contact_phone: Mapped[str] = mapped_column(String(64), nullable=False, default="")
    lead_time_days: Mapped[int] = mapped_column(Integer, nullable=False, default=7)
    on_time_rate: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False, default=Decimal("95.00"))
    defect_rate: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False, default=Decimal("0.50"))
    payment_terms: Mapped[str] = mapped_column(String(64), nullable=False, default="Net 30")
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="Active")
    # Clean external API integration hook for Phase 6 / future procurement adapters
    external_vendor_id: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)

    supplier_products: Mapped[list["SupplierProduct"]] = relationship(
        "SupplierProduct", back_populates="supplier", cascade="all, delete-orphan"
    )


class SupplierProduct(Base, TimestampMixin):
    """Supplier-to-inventory offering with unit pricing and MOQ."""

    __tablename__ = "supplier_products"
    __table_args__ = (
        UniqueConstraint("supplier_id", "inventory_id", name="uq_supplier_inventory"),
        CheckConstraint("unit_price >= 0", name="ck_supplier_product_price_nonneg"),
        CheckConstraint("min_order_qty >= 1", name="ck_supplier_product_moq_pos"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    supplier_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("suppliers.id", ondelete="CASCADE"), nullable=False, index=True
    )
    inventory_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("inventory.id", ondelete="CASCADE"), nullable=False, index=True
    )
    supplier_sku: Mapped[str] = mapped_column(String(80), nullable=False)
    unit_price: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    min_order_qty: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    lead_time_days: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    supplier: Mapped["Supplier"] = relationship("Supplier", back_populates="supplier_products")
    inventory_item: Mapped["InventoryItem"] = relationship("InventoryItem")
    price_history: Mapped[list["SupplierPriceHistory"]] = relationship(
        "SupplierPriceHistory", back_populates="supplier_product", cascade="all, delete-orphan"
    )


class SupplierPriceHistory(Base):
    """Historical price quotes for supplier-product relationships."""

    __tablename__ = "supplier_price_history"
    __table_args__ = (CheckConstraint("unit_price >= 0", name="ck_price_history_nonneg"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    supplier_product_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("supplier_products.id", ondelete="CASCADE"), nullable=False, index=True
    )
    unit_price: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc), index=True
    )
    notes: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    supplier_product: Mapped["SupplierProduct"] = relationship(
        "SupplierProduct", back_populates="price_history"
    )
