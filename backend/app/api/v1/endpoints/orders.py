from typing import Optional
import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.dependencies import require_roles
from app.db.session import get_db
from app.models.order import OrderStatus
from app.models.user import User, UserRole
from app.schemas.order import (
    OrderConsumeRequest,
    OrderCreate,
    OrderResponse,
    OrderStatusUpdateRequest,
)
from app.services.order_service import OrderService

router = APIRouter(prefix="/orders", tags=["Orders"])


@router.get("", response_model=list[OrderResponse], summary="List orders")
def list_orders(
    status_filter: Optional[OrderStatus] = Query(default=None, alias="status"),
    _: User = Depends(require_roles(UserRole.OWNER, UserRole.MANAGER)),
    db: Session = Depends(get_db),
) -> list[OrderResponse]:
    return OrderService(db).list_orders(status_filter=status_filter)


@router.get("/{order_id}", response_model=OrderResponse, summary="Get order details")
def get_order(
    order_id: uuid.UUID,
    _: User = Depends(require_roles(UserRole.OWNER, UserRole.MANAGER)),
    db: Session = Depends(get_db),
) -> OrderResponse:
    return OrderService(db).get_order(order_id)


@router.post(
    "",
    response_model=OrderResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a Pending order (Manager or Owner)",
)
def create_order(
    payload: OrderCreate,
    actor: User = Depends(require_roles(UserRole.OWNER, UserRole.MANAGER)),
    db: Session = Depends(get_db),
) -> OrderResponse:
    return OrderService(db).create_order(payload, actor=actor)


@router.post(
    "/{order_id}/consume",
    response_model=OrderResponse,
    summary="Legacy order material action (replaced in Step 2)",
)
def consume_order_materials(
    order_id: uuid.UUID,
    payload: OrderConsumeRequest,
    actor: User = Depends(require_roles(UserRole.OWNER, UserRole.MANAGER)),
    db: Session = Depends(get_db),
) -> OrderResponse:
    return OrderService(db).consume_materials(order_id, payload, actor=actor)


@router.patch(
    "/{order_id}/status",
    response_model=OrderResponse,
    summary="Update order status (Manager or Owner)",
)
def update_order_status(
    order_id: uuid.UUID,
    payload: OrderStatusUpdateRequest,
    actor: User = Depends(require_roles(UserRole.OWNER, UserRole.MANAGER)),
    db: Session = Depends(get_db),
) -> OrderResponse:
    return OrderService(db).update_status(order_id, payload.status, actor=actor)
