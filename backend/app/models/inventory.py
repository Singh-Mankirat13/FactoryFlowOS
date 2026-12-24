import enum
import uuid
from datetime import datetime, timezone
from decimal import Decimal
from typing import Optional

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Enum as SQLEnum,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin


class StockMovementType(str, enum.Enum):
    INITIAL = "INITIAL"
    RESTOCK = "RESTOCK"
    CONSUMPTION = "CONSUMPTION"
    ADJUSTMENT = "ADJUSTMENT"


class InventoryCategory(Base, TimestampMixin):
    """Component category for automobile manufacturing inventory."""

    __tablename__ = "inventory_categories"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    description: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)

    items: Mapped[list["InventoryItem"]] = relationship("InventoryItem", back_populates="category")


class InventoryItem(Base, TimestampMixin):
    """Workshop inventory SKU with non-negative stock constraint and threshold levels."""

    __tablename__ = "inventory"
    __table_args__ = (
        CheckConstraint("quantity >= 0", name="ck_inventory_quantity_nonneg"),
        CheckConstraint("reorder_level >= 0", name="ck_inventory_reorder_nonneg"),
        CheckConstraint("critical_level >= 0", name="ck_inventory_critical_nonneg"),
        CheckConstraint("unit_cost >= 0", name="ck_inventory_unit_cost_nonneg"),
        Index("ix_inventory_category_quantity", "category_id", "quantity"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    sku: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    category_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("inventory_categories.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    quantity: Mapped[int] = mapped_column(Integer, nullable=False, default=0, index=True)
    reorder_level: Mapped[int] = mapped_column(Integer, nullable=False, default=10)
    critical_level: Mapped[int] = mapped_column(Integer, nullable=False, default=5)
    unit: Mapped[str] = mapped_column(String(32), nullable=False, default="pcs")
    unit_cost: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False, default=Decimal("0.00"))
    location: Mapped[str] = mapped_column(String(64), nullable=False, default="MAIN-BAY")

    category: Mapped["InventoryCategory"] = relationship("InventoryCategory", back_populates="items")
    movements: Mapped[list["StockMovement"]] = relationship(
        "StockMovement", back_populates="inventory_item", cascade="all, delete-orphan"
    )


class StockMovement(Base):
    """Immutable audit log of every stock quantity change."""

    __tablename__ = "stock_movements"
    __table_args__ = (
        CheckConstraint("balance_after >= 0", name="ck_stock_movement_balance_nonneg"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    inventory_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("inventory.id", ondelete="CASCADE"), nullable=False, index=True
    )
    order_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("orders.id", ondelete="SET NULL"), nullable=True, index=True
    )
    performed_by_user_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    movement_type: Mapped[StockMovementType] = mapped_column(
        SQLEnum(
            StockMovementType,
            name="stock_movement_type_enum",
            values_callable=lambda obj: [e.value for e in obj],
        ),
        nullable=False,
    )
    quantity_delta: Mapped[int] = mapped_column(Integer, nullable=False)
    balance_after: Mapped[int] = mapped_column(Integer, nullable=False)
    reference_code: Mapped[str] = mapped_column(String(100), nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc), index=True
    )

    inventory_item: Mapped["InventoryItem"] = relationship("InventoryItem", back_populates="movements")
