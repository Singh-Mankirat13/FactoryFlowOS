from typing import Optional
import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user, require_roles
from app.db.session import get_db
from app.models.order import OrderStatus, TransactionType
from app.models.user import User, UserRole
from app.repositories.order_repository import OrderRepository
from app.schemas.order import (
    FinancialSummaryResponse,
    FinancialTransactionCreate,
    FinancialTransactionResponse,
    OrderConsumeRequest,
    OrderCreate,
    OrderResponse,
    OrderStatusUpdateRequest,
)
from app.services.order_service import OrderService

router = APIRouter(prefix="/orders", tags=["Orders & Financial Ledger"])


@router.get(
    "/financials/summary",
    response_model=FinancialSummaryResponse,
    summary="Compute PostgreSQL revenue, expenses, profit, cash balance, receivables, and payables",
)
def get_financial_summary(
    _: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> FinancialSummaryResponse:
    return OrderService(db).get_financial_summary()


@router.get(
    "/financials/transactions",
    response_model=list[FinancialTransactionResponse],
    summary="List financial ledger transactions",
)
def list_financial_transactions(
    tx_type: Optional[TransactionType] = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    _: User = Depends(require_roles(UserRole.OWNER, UserRole.ADMINISTRATOR, UserRole.MANAGER)),
    db: Session = Depends(get_db),
) -> list[FinancialTransactionResponse]:
    rows = OrderRepository(db).list_transactions(tx_type=tx_type, limit=limit)
    return [FinancialTransactionResponse.model_validate(r) for r in rows]


@router.post(
    "/financials/transactions",
    response_model=FinancialTransactionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Record manual financial ledger entry (Owner / Administrator)",
)
def create_financial_transaction(
    payload: FinancialTransactionCreate,
    actor: User = Depends(require_roles(UserRole.OWNER, UserRole.ADMINISTRATOR)),
    db: Session = Depends(get_db),
) -> FinancialTransactionResponse:
    return OrderService(db).create_financial_transaction(payload, actor=actor)


@router.get("", response_model=list[OrderResponse], summary="List production orders")
def list_orders(
    status_filter: Optional[OrderStatus] = Query(default=None, alias="status"),
    _: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[OrderResponse]:
    return OrderService(db).list_orders(status_filter=status_filter)


@router.get("/{order_id}", response_model=OrderResponse, summary="Get production order details")
def get_order(
    order_id: uuid.UUID,
    _: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> OrderResponse:
    return OrderService(db).get_order(order_id)


@router.post(
    "",
    response_model=OrderResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a Pending production order (Manager+)",
)
def create_order(
    payload: OrderCreate,
    actor: User = Depends(require_roles(UserRole.OWNER, UserRole.ADMINISTRATOR, UserRole.MANAGER)),
    db: Session = Depends(get_db),
) -> OrderResponse:
    return OrderService(db).create_order(payload, actor=actor)


@router.post(
    "/{order_id}/consume",
    response_model=OrderResponse,
    summary="Atomically validate & deduct materials, update order status, and post financials (Manager+)",
)
def consume_order_materials(
    order_id: uuid.UUID,
    payload: OrderConsumeRequest,
    actor: User = Depends(require_roles(UserRole.OWNER, UserRole.ADMINISTRATOR, UserRole.MANAGER)),
    db: Session = Depends(get_db),
) -> OrderResponse:
    return OrderService(db).consume_materials(order_id, payload, actor=actor)


@router.patch(
    "/{order_id}/status",
    response_model=OrderResponse,
    summary="Transition order status (Completed or Cancelled) with financial settlement (Manager+)",
)
def update_order_status(
    order_id: uuid.UUID,
    payload: OrderStatusUpdateRequest,
    actor: User = Depends(require_roles(UserRole.OWNER, UserRole.ADMINISTRATOR, UserRole.MANAGER)),
    db: Session = Depends(get_db),
) -> OrderResponse:
    return OrderService(db).update_status(order_id, payload.status, actor=actor)
