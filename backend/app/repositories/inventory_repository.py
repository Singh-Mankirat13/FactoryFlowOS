from typing import Optional
import uuid

from sqlalchemy import asc, desc, or_, select
from sqlalchemy.orm import Session, joinedload

from app.models.inventory import InventoryCategory, InventoryItem, StockMovement


class InventoryRepository:
    """Data-access layer for inventory SKUs, categories, and movement logs."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def list_categories(self) -> list[InventoryCategory]:
        return list(
            self.db.execute(select(InventoryCategory).order_by(InventoryCategory.name.asc())).scalars().all()
        )

    def get_category(self, category_id: uuid.UUID) -> Optional[InventoryCategory]:
        return self.db.get(InventoryCategory, category_id)

    def get_category_by_name(self, name: str) -> Optional[InventoryCategory]:
        return self.db.execute(
            select(InventoryCategory).where(InventoryCategory.name == name.strip())
        ).scalar_one_or_none()

    def get_by_id(self, item_id: uuid.UUID, for_update: bool = False) -> Optional[InventoryItem]:
        stmt = select(InventoryItem).where(InventoryItem.id == item_id)
        if for_update:
            stmt = stmt.with_for_update(of=InventoryItem)
        else:
            stmt = stmt.options(joinedload(InventoryItem.category))
        return self.db.execute(stmt).scalar_one_or_none()

    def get_by_sku(self, sku: str) -> Optional[InventoryItem]:
        stmt = select(InventoryItem).where(InventoryItem.sku == sku.strip().upper())
        return self.db.execute(stmt).scalar_one_or_none()

    def list_items(
        self,
        search: Optional[str] = None,
        status_filter: Optional[str] = None,
        category_id: Optional[uuid.UUID] = None,
        sort_by: str = "qty_asc",
    ) -> list[InventoryItem]:
        stmt = select(InventoryItem).options(joinedload(InventoryItem.category))

        if category_id is not None:
            stmt = stmt.where(InventoryItem.category_id == category_id)

        if search:
            pattern = f"%{search.strip()}%"
            stmt = stmt.where(
                or_(
                    InventoryItem.sku.ilike(pattern),
                    InventoryItem.name.ilike(pattern),
                    InventoryItem.location.ilike(pattern),
                )
            )

        if status_filter == "critical":
            stmt = stmt.where(InventoryItem.quantity <= InventoryItem.critical_level)
        elif status_filter == "low":
            stmt = stmt.where(
                InventoryItem.quantity > InventoryItem.critical_level,
                InventoryItem.quantity <= InventoryItem.reorder_level,
            )
        elif status_filter == "healthy":
            stmt = stmt.where(InventoryItem.quantity > InventoryItem.reorder_level)
        elif status_filter == "low_or_critical":
            stmt = stmt.where(InventoryItem.quantity <= InventoryItem.reorder_level)

        sort_map = {
            "qty_asc": asc(InventoryItem.quantity),
            "qty_desc": desc(InventoryItem.quantity),
            "name_asc": asc(InventoryItem.name),
            "updated_desc": desc(InventoryItem.updated_at),
        }
        stmt = stmt.order_by(sort_map.get(sort_by, asc(InventoryItem.quantity)), asc(InventoryItem.sku))
        return list(self.db.execute(stmt).scalars().all())

    def list_movements(
        self,
        inventory_id: Optional[uuid.UUID] = None,
        limit: int = 50,
    ) -> list[StockMovement]:
        stmt = (
            select(StockMovement)
            .options(joinedload(StockMovement.inventory_item))
            .order_by(StockMovement.created_at.desc())
            .limit(limit)
        )
        if inventory_id is not None:
            stmt = stmt.where(StockMovement.inventory_id == inventory_id)
        return list(self.db.execute(stmt).scalars().all())
