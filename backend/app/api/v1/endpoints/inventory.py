from typing import Literal, Optional
import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user, require_roles
from app.db.session import get_db
from app.models.user import User, UserRole
from app.repositories.inventory_repository import InventoryRepository
from app.schemas.auth import MessageResponse
from app.schemas.inventory import (
    CategoryCreate,
    CategoryResponse,
    InventoryCreate,
    InventoryResponse,
    InventoryUpdate,
    StockMovementCreate,
    StockMovementResponse,
)
from app.services.inventory_service import (
    InventoryService,
    to_inventory_response,
    to_movement_response,
)

router = APIRouter(prefix="/inventory", tags=["Inventory & Stock Control"])


@router.get("/categories", response_model=list[CategoryResponse], summary="List inventory categories")
def list_categories(
    _: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[CategoryResponse]:
    cats = InventoryRepository(db).list_categories()
    return [CategoryResponse.model_validate(c) for c in cats]


@router.post(
    "/categories",
    response_model=CategoryResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create inventory category (Manager+)",
)
def create_category(
    payload: CategoryCreate,
    _: User = Depends(require_roles(UserRole.OWNER, UserRole.ADMINISTRATOR, UserRole.MANAGER)),
    db: Session = Depends(get_db),
) -> CategoryResponse:
    cat = InventoryService(db).create_category(payload)
    return CategoryResponse.model_validate(cat)


@router.get("", response_model=list[InventoryResponse], summary="Search, filter, and sort inventory")
def list_inventory(
    search: Optional[str] = Query(default=None, description="Search SKU, name, or warehouse bay"),
    status_filter: Optional[Literal["all", "healthy", "low", "critical", "low_or_critical"]] = Query(
        default="all", alias="status"
    ),
    category_id: Optional[uuid.UUID] = Query(default=None),
    sort: Literal["qty_asc", "qty_desc", "name_asc", "updated_desc"] = Query(default="qty_asc"),
    _: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[InventoryResponse]:
    effective_filter = None if status_filter == "all" else status_filter
    return InventoryService(db).list_items(
        search=search,
        status_filter=effective_filter,
        category_id=category_id,
        sort_by=sort,
    )


@router.get("/low-stock", response_model=list[InventoryResponse], summary="List low and critical stock SKUs")
def list_low_stock(
    _: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[InventoryResponse]:
    items = InventoryRepository(db).list_items(status_filter="low_or_critical", sort_by="qty_asc")
    return [to_inventory_response(item) for item in items]


@router.get("/movements", response_model=list[StockMovementResponse], summary="List stock movement history")
def list_stock_movements(
    inventory_id: Optional[uuid.UUID] = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    _: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[StockMovementResponse]:
    movements = InventoryRepository(db).list_movements(inventory_id=inventory_id, limit=limit)
    return [to_movement_response(m) for m in movements]


@router.get("/{item_id}", response_model=InventoryResponse, summary="Get single inventory item")
def get_inventory_item(
    item_id: uuid.UUID,
    _: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> InventoryResponse:
    return InventoryService(db).get_item(item_id)


@router.post(
    "",
    response_model=InventoryResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register new inventory SKU with initial stock movement (Manager+)",
)
def create_inventory_item(
    payload: InventoryCreate,
    actor: User = Depends(require_roles(UserRole.OWNER, UserRole.ADMINISTRATOR, UserRole.MANAGER)),
    db: Session = Depends(get_db),
) -> InventoryResponse:
    return InventoryService(db).create_item(payload, actor=actor)


@router.patch(
    "/{item_id}",
    response_model=InventoryResponse,
    summary="Update SKU details or stock count with movement audit (Manager+)",
)
def update_inventory_item(
    item_id: uuid.UUID,
    payload: InventoryUpdate,
    actor: User = Depends(require_roles(UserRole.OWNER, UserRole.ADMINISTRATOR, UserRole.MANAGER)),
    db: Session = Depends(get_db),
) -> InventoryResponse:
    return InventoryService(db).update_item(item_id, payload, actor=actor)


@router.post(
    "/{item_id}/movements",
    response_model=StockMovementResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Record atomic restock, consumption, or stock adjustment (Manager+)",
)
def record_stock_movement(
    item_id: uuid.UUID,
    payload: StockMovementCreate,
    actor: User = Depends(require_roles(UserRole.OWNER, UserRole.ADMINISTRATOR, UserRole.MANAGER)),
    db: Session = Depends(get_db),
) -> StockMovementResponse:
    return InventoryService(db).record_movement(item_id, payload, actor=actor)


@router.delete(
    "/{item_id}",
    response_model=MessageResponse,
    summary="Delete an unused inventory SKU (Owner / Administrator)",
)
def delete_inventory_item(
    item_id: uuid.UUID,
    _: User = Depends(require_roles(UserRole.OWNER, UserRole.ADMINISTRATOR)),
    db: Session = Depends(get_db),
) -> MessageResponse:
    InventoryService(db).delete_item(item_id)
    return MessageResponse(message="Inventory item deleted.")
