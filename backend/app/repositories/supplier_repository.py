from typing import Optional
import uuid

from sqlalchemy import or_, select
from sqlalchemy.orm import Session, selectinload

from app.models.inventory import InventoryItem
from app.models.supplier import Supplier, SupplierPriceHistory, SupplierProduct


class SupplierRepository:
    """Data-access layer for suppliers, catalog offerings, and quote history."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, supplier_id: uuid.UUID) -> Optional[Supplier]:
        stmt = (
            select(Supplier)
            .options(
                selectinload(Supplier.supplier_products).selectinload(SupplierProduct.inventory_item),
                selectinload(Supplier.supplier_products).selectinload(SupplierProduct.price_history),
            )
            .where(Supplier.id == supplier_id)
        )
        return self.db.execute(stmt).scalar_one_or_none()

    def get_by_code(self, code: str) -> Optional[Supplier]:
        return self.db.execute(
            select(Supplier).where(Supplier.code == code.strip().upper())
        ).scalar_one_or_none()

    def list_suppliers(
        self,
        search: Optional[str] = None,
        status_filter: Optional[str] = None,
    ) -> list[Supplier]:
        stmt = select(Supplier).options(
            selectinload(Supplier.supplier_products).selectinload(SupplierProduct.inventory_item),
            selectinload(Supplier.supplier_products).selectinload(SupplierProduct.price_history),
        )

        if status_filter:
            stmt = stmt.where(Supplier.status == status_filter)

        if search:
            pattern = f"%{search.strip()}%"
            matching_supplier_ids = (
                select(SupplierProduct.supplier_id)
                .join(InventoryItem, SupplierProduct.inventory_id == InventoryItem.id)
                .where(
                    or_(
                        InventoryItem.sku.ilike(pattern),
                        InventoryItem.name.ilike(pattern),
                        SupplierProduct.supplier_sku.ilike(pattern),
                    )
                )
            )
            stmt = stmt.where(
                or_(
                    Supplier.code.ilike(pattern),
                    Supplier.name.ilike(pattern),
                    Supplier.region.ilike(pattern),
                    Supplier.id.in_(matching_supplier_ids),
                )
            )

        stmt = stmt.order_by(Supplier.name.asc())
        return list(self.db.execute(stmt).scalars().all())

    def get_supplier_product(
        self, supplier_id: uuid.UUID, product_id: uuid.UUID
    ) -> Optional[SupplierProduct]:
        stmt = (
            select(SupplierProduct)
            .options(
                selectinload(SupplierProduct.inventory_item),
                selectinload(SupplierProduct.price_history),
            )
            .where(
                SupplierProduct.id == product_id,
                SupplierProduct.supplier_id == supplier_id,
            )
        )
        return self.db.execute(stmt).scalar_one_or_none()

    def find_offering_for_inventory(
        self, supplier_id: uuid.UUID, inventory_id: uuid.UUID
    ) -> Optional[SupplierProduct]:
        return self.db.execute(
            select(SupplierProduct).where(
                SupplierProduct.supplier_id == supplier_id,
                SupplierProduct.inventory_id == inventory_id,
            )
        ).scalar_one_or_none()

    def list_by_ids_or_inventory(
        self,
        supplier_ids: Optional[list[uuid.UUID]] = None,
        inventory_id: Optional[uuid.UUID] = None,
    ) -> list[Supplier]:
        stmt = select(Supplier).options(
            selectinload(Supplier.supplier_products).selectinload(SupplierProduct.inventory_item),
            selectinload(Supplier.supplier_products).selectinload(SupplierProduct.price_history),
        )
        if supplier_ids:
            stmt = stmt.where(Supplier.id.in_(supplier_ids))
        if inventory_id is not None:
            sub = select(SupplierProduct.supplier_id).where(
                SupplierProduct.inventory_id == inventory_id
            )
            stmt = stmt.where(Supplier.id.in_(sub))
        stmt = stmt.order_by(Supplier.on_time_rate.desc(), Supplier.lead_time_days.asc())
        return list(self.db.execute(stmt).scalars().all())
