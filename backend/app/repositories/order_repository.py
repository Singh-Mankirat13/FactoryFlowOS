from typing import Optional
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.order import (
    FinancialTransaction,
    MaterialConsumption,
    Order,
    OrderStatus,
    TransactionType,
)


class OrderRepository:
    """Data-access layer for orders, material consumption, and financial transactions."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, order_id: uuid.UUID, for_update: bool = False) -> Optional[Order]:
        stmt = select(Order).where(Order.id == order_id)
        if for_update:
            stmt = stmt.with_for_update(of=Order)
        else:
            stmt = stmt.options(
                selectinload(Order.items),
                selectinload(Order.consumptions).selectinload(MaterialConsumption.inventory_item),
            )
        return self.db.execute(stmt).scalar_one_or_none()

    def get_by_order_number(self, order_number: str) -> Optional[Order]:
        return self.db.execute(
            select(Order).where(Order.order_number == order_number.strip().upper())
        ).scalar_one_or_none()

    def list_orders(self, status_filter: Optional[OrderStatus] = None) -> list[Order]:
        stmt = select(Order).options(
            selectinload(Order.items),
            selectinload(Order.consumptions).selectinload(MaterialConsumption.inventory_item),
        )
        if status_filter is not None:
            stmt = stmt.where(Order.status == status_filter)
        stmt = stmt.order_by(Order.created_at.desc())
        return list(self.db.execute(stmt).scalars().all())

    def list_transactions(
        self,
        tx_type: Optional[TransactionType] = None,
        limit: int = 100,
    ) -> list[FinancialTransaction]:
        stmt = (
            select(FinancialTransaction)
            .order_by(FinancialTransaction.occurred_at.desc())
            .limit(limit)
        )
        if tx_type is not None:
            stmt = stmt.where(FinancialTransaction.transaction_type == tx_type)
        return list(self.db.execute(stmt).scalars().all())

    def find_order_receivable(self, order_id: uuid.UUID) -> Optional[FinancialTransaction]:
        stmt = select(FinancialTransaction).where(
            FinancialTransaction.order_id == order_id,
            FinancialTransaction.transaction_type == TransactionType.RECEIVABLE,
            FinancialTransaction.is_settled.is_(False),
        )
        return self.db.execute(stmt).scalar_one_or_none()
