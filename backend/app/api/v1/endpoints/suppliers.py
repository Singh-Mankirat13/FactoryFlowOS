from typing import Optional
import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user, require_roles
from app.db.session import get_db
from app.models.user import User, UserRole
from app.schemas.supplier import (
    SupplierComparisonRow,
    SupplierCreate,
    SupplierProductCreate,
    SupplierProductResponse,
    SupplierProductUpdate,
    SupplierResponse,
    SupplierUpdate,
)
from app.services.supplier_service import SupplierService

router = APIRouter(prefix="/suppliers", tags=["Suppliers & Procurement"])


@router.get("", response_model=list[SupplierResponse], summary="List and search suppliers")
def list_suppliers(
    search: Optional[str] = Query(default=None),
    status_filter: Optional[str] = Query(default=None, alias="status"),
    _: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[SupplierResponse]:
    return SupplierService(db).list_suppliers(search=search, status_filter=status_filter)


@router.get(
    "/compare",
    response_model=list[SupplierComparisonRow],
    summary="Compare suppliers by SLA, lead time, and matched SKU pricing",
)
def compare_suppliers(
    supplier_ids: Optional[list[uuid.UUID]] = Query(default=None),
    inventory_id: Optional[uuid.UUID] = Query(default=None),
    _: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[SupplierComparisonRow]:
    return SupplierService(db).compare_suppliers(
        supplier_ids=supplier_ids,
        inventory_id=inventory_id,
    )


@router.get("/{supplier_id}", response_model=SupplierResponse, summary="Get supplier profile and quote history")
def get_supplier(
    supplier_id: uuid.UUID,
    _: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SupplierResponse:
    return SupplierService(db).get_supplier(supplier_id)


@router.post(
    "",
    response_model=SupplierResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create supplier profile (Manager+)",
)
def create_supplier(
    payload: SupplierCreate,
    _: User = Depends(require_roles(UserRole.OWNER, UserRole.ADMINISTRATOR, UserRole.MANAGER)),
    db: Session = Depends(get_db),
) -> SupplierResponse:
    return SupplierService(db).create_supplier(payload)


@router.patch(
    "/{supplier_id}",
    response_model=SupplierResponse,
    summary="Update supplier details (Manager+)",
)
def update_supplier(
    supplier_id: uuid.UUID,
    payload: SupplierUpdate,
    _: User = Depends(require_roles(UserRole.OWNER, UserRole.ADMINISTRATOR, UserRole.MANAGER)),
    db: Session = Depends(get_db),
) -> SupplierResponse:
    return SupplierService(db).update_supplier(supplier_id, payload)


@router.post(
    "/{supplier_id}/products",
    response_model=SupplierProductResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Link inventory SKU to supplier with initial quote (Manager+)",
)
def add_supplier_product(
    supplier_id: uuid.UUID,
    payload: SupplierProductCreate,
    _: User = Depends(require_roles(UserRole.OWNER, UserRole.ADMINISTRATOR, UserRole.MANAGER)),
    db: Session = Depends(get_db),
) -> SupplierProductResponse:
    return SupplierService(db).add_supplier_product(supplier_id, payload)


@router.patch(
    "/{supplier_id}/products/{product_id}",
    response_model=SupplierProductResponse,
    summary="Update supplier product pricing and record price history (Manager+)",
)
def update_supplier_product(
    supplier_id: uuid.UUID,
    product_id: uuid.UUID,
    payload: SupplierProductUpdate,
    _: User = Depends(require_roles(UserRole.OWNER, UserRole.ADMINISTRATOR, UserRole.MANAGER)),
    db: Session = Depends(get_db),
) -> SupplierProductResponse:
    return SupplierService(db).update_supplier_product(supplier_id, product_id, payload)
