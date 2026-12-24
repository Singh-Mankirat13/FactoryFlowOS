from typing import Optional
import uuid

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.inventory import InventoryCategory, InventoryItem, StockMovement, StockMovementType
from app.models.order import MaterialConsumption
from app.models.user import User
from app.repositories.inventory_repository import InventoryRepository
from app.schemas.inventory import (
    CategoryCreate,
    InventoryCreate,
    InventoryResponse,
    InventoryUpdate,
    StockMovementCreate,
    StockMovementResponse,
)


def compute_stock_status(item: InventoryItem) -> str:
    if item.quantity <= item.critical_level:
        return "Critical"
    if item.quantity <= item.reorder_level:
        return "Low"
    return "Healthy"


def to_inventory_response(item: InventoryItem) -> InventoryResponse:
    return InventoryResponse(
        id=item.id,
        sku=item.sku,
        name=item.name,
        category_id=item.category_id,
        category_name=item.category.name if item.category else "Uncategorized",
        quantity=item.quantity,
        reorder_level=item.reorder_level,
        critical_level=item.critical_level,
        unit=item.unit,
        unit_cost=item.unit_cost,
        location=item.location,
        stock_status=compute_stock_status(item),
        created_at=item.created_at,
        updated_at=item.updated_at,
    )


def to_movement_response(mov: StockMovement) -> StockMovementResponse:
    return StockMovementResponse(
        id=mov.id,
        inventory_id=mov.inventory_id,
        sku=mov.inventory_item.sku if mov.inventory_item else "",
        part_name=mov.inventory_item.name if mov.inventory_item else "",
        order_id=mov.order_id,
        performed_by_user_id=mov.performed_by_user_id,
        movement_type=mov.movement_type,
        quantity_delta=mov.quantity_delta,
        balance_after=mov.balance_after,
        reference_code=mov.reference_code,
        notes=mov.notes,
        created_at=mov.created_at,
    )


class InventoryService:
    """Transactional inventory management and stock movement auditing."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = InventoryRepository(db)

    def create_category(self, payload: CategoryCreate) -> InventoryCategory:
        if self.repo.get_category_by_name(payload.name) is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Inventory category with this name already exists.",
            )
        cat = InventoryCategory(name=payload.name.strip(), description=payload.description)
        self.db.add(cat)
        self.db.commit()
        self.db.refresh(cat)
        return cat

    def list_items(
        self,
        search: Optional[str] = None,
        status_filter: Optional[str] = None,
        category_id: Optional[uuid.UUID] = None,
        sort_by: str = "qty_asc",
    ) -> list[InventoryResponse]:
        items = self.repo.list_items(
            search=search,
            status_filter=status_filter,
            category_id=category_id,
            sort_by=sort_by,
        )
        return [to_inventory_response(item) for item in items]

    def get_item(self, item_id: uuid.UUID) -> InventoryResponse:
        item = self.repo.get_by_id(item_id)
        if item is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Inventory SKU not found.")
        return to_inventory_response(item)

    def create_item(self, payload: InventoryCreate, actor: User) -> InventoryResponse:
        if self.repo.get_by_sku(payload.sku) is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"SKU '{payload.sku}' already exists.",
            )
        if self.repo.get_category(payload.category_id) is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Referenced inventory category does not exist.",
            )

        item = InventoryItem(
            sku=payload.sku,
            name=payload.name.strip(),
            category_id=payload.category_id,
            quantity=payload.quantity,
            reorder_level=payload.reorder_level,
            critical_level=payload.critical_level,
            unit=payload.unit.strip(),
            unit_cost=payload.unit_cost,
            location=payload.location.strip(),
        )
        self.db.add(item)
        self.db.flush()

        # Every stock initialization writes an immutable StockMovement in the same transaction.
        self.db.add(
            StockMovement(
                inventory_id=item.id,
                performed_by_user_id=actor.id,
                movement_type=StockMovementType.INITIAL,
                quantity_delta=payload.quantity,
                balance_after=payload.quantity,
                reference_code=f"INIT-{item.sku}",
                notes="Initial SKU stock registration",
            )
        )
        self.db.commit()
        refreshed = self.repo.get_by_id(item.id)
        assert refreshed is not None
        return to_inventory_response(refreshed)

    def update_item(self, item_id: uuid.UUID, payload: InventoryUpdate, actor: User) -> InventoryResponse:
        item = self.repo.get_by_id(item_id, for_update=True)
        if item is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Inventory SKU not found.")

        if payload.sku is not None:
            new_sku = payload.sku.strip().upper()
            existing = self.repo.get_by_sku(new_sku)
            if existing is not None and existing.id != item.id:
                raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="SKU already in use.")
            item.sku = new_sku

        if payload.category_id is not None and self.repo.get_category(payload.category_id) is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Category not found.")

        next_reorder = payload.reorder_level if payload.reorder_level is not None else item.reorder_level
        next_critical = payload.critical_level if payload.critical_level is not None else item.critical_level
        if next_critical > next_reorder:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="critical_level cannot exceed reorder_level.",
            )

        for field in ("name", "category_id", "reorder_level", "critical_level", "unit", "unit_cost", "location"):
            val = getattr(payload, field)
            if val is not None:
                setattr(item, field, val.strip() if isinstance(val, str) else val)

        if payload.quantity is not None and payload.quantity != item.quantity:
            delta = payload.quantity - item.quantity
            item.quantity = payload.quantity
            self.db.add(
                StockMovement(
                    inventory_id=item.id,
                    performed_by_user_id=actor.id,
                    movement_type=StockMovementType.ADJUSTMENT,
                    quantity_delta=delta,
                    balance_after=payload.quantity,
                    reference_code=payload.adjustment_reason or "MANUAL-EDIT",
                    notes="Direct stock count update",
                )
            )

        self.db.commit()
        refreshed = self.repo.get_by_id(item.id)
        assert refreshed is not None
        return to_inventory_response(refreshed)

    def record_movement(
        self,
        item_id: uuid.UUID,
        payload: StockMovementCreate,
        actor: User,
    ) -> StockMovementResponse:
        item = self.repo.get_by_id(item_id, for_update=True)
        if item is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Inventory SKU not found.")

        mtype = StockMovementType(payload.movement_type)
        if mtype == StockMovementType.RESTOCK:
            if payload.quantity < 0:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail="RESTOCK quantity must be positive.",
                )
            delta = payload.quantity
        elif mtype == StockMovementType.CONSUMPTION:
            delta = -abs(payload.quantity)
        else:
            delta = payload.quantity

        next_balance = item.quantity + delta
        if next_balance < 0:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Insufficient stock for {item.sku}: available {item.quantity}, requested change {delta}.",
            )

        item.quantity = next_balance
        mov = StockMovement(
            inventory_id=item.id,
            performed_by_user_id=actor.id,
            movement_type=mtype,
            quantity_delta=delta,
            balance_after=next_balance,
            reference_code=payload.reference_code.strip(),
            notes=payload.notes,
        )
        self.db.add(mov)
        self.db.commit()
        self.db.refresh(mov)
        mov.inventory_item = item
        return to_movement_response(mov)

    def delete_item(self, item_id: uuid.UUID) -> None:
        item = self.repo.get_by_id(item_id, for_update=True)
        if item is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Inventory SKU not found.")

        used_in_order = self.db.execute(
            select(MaterialConsumption.id).where(MaterialConsumption.inventory_id == item_id).limit(1)
        ).first()
        if used_in_order is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Cannot delete SKU referenced by historical order material consumption.",
            )

        self.db.delete(item)
        self.db.commit()
