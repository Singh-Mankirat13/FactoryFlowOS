from typing import Optional, Protocol
import uuid

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.inventory import InventoryItem
from app.models.supplier import Supplier, SupplierPriceHistory, SupplierProduct
from app.repositories.supplier_repository import SupplierRepository
from app.schemas.supplier import (
    PriceHistoryResponse,
    SupplierComparisonRow,
    SupplierCreate,
    SupplierProductCreate,
    SupplierProductResponse,
    SupplierProductUpdate,
    SupplierResponse,
    SupplierUpdate,
)


class ExternalSupplierAdapter(Protocol):
    """Clean boundary for future external supplier API integrations (ERP/EDI/REST)."""

    def sync_quote(self, supplier: Supplier) -> dict: ...


class InternalCatalogAdapter:
    """Default Phase 6 internal-records adapter (no external network calls)."""

    def sync_quote(self, supplier: Supplier) -> dict:
        return {
            "source": "internal_postgres",
            "external_vendor_id": supplier.external_vendor_id,
            "synced": False,
            "message": "Using internal FactoryFlow supplier catalog; external vendor API adapter not configured.",
        }


def _to_product_response(sp: SupplierProduct) -> SupplierProductResponse:
    sorted_hist = sorted(sp.price_history, key=lambda h: h.recorded_at)
    return SupplierProductResponse(
        id=sp.id,
        supplier_id=sp.supplier_id,
        inventory_id=sp.inventory_id,
        inventory_sku=sp.inventory_item.sku if sp.inventory_item else "",
        part_name=sp.inventory_item.name if sp.inventory_item else "",
        supplier_sku=sp.supplier_sku,
        unit_price=sp.unit_price,
        min_order_qty=sp.min_order_qty,
        lead_time_days=sp.lead_time_days,
        price_history=[PriceHistoryResponse.model_validate(h) for h in sorted_hist],
    )


def to_supplier_response(sup: Supplier) -> SupplierResponse:
    return SupplierResponse(
        id=sup.id,
        code=sup.code,
        name=sup.name,
        region=sup.region,
        contact_name=sup.contact_name,
        contact_email=sup.contact_email,
        contact_phone=sup.contact_phone,
        lead_time_days=sup.lead_time_days,
        on_time_rate=sup.on_time_rate,
        defect_rate=sup.defect_rate,
        payment_terms=sup.payment_terms,
        status=sup.status,
        external_vendor_id=sup.external_vendor_id,
        products=[_to_product_response(sp) for sp in sup.supplier_products],
        created_at=sup.created_at,
        updated_at=sup.updated_at,
    )


class SupplierService:
    """Business logic for supplier profiles, product offerings, pricing history, and comparison."""

    def __init__(self, db: Session, adapter: Optional[ExternalSupplierAdapter] = None) -> None:
        self.db = db
        self.repo = SupplierRepository(db)
        self.adapter = adapter or InternalCatalogAdapter()

    def list_suppliers(
        self, search: Optional[str] = None, status_filter: Optional[str] = None
    ) -> list[SupplierResponse]:
        suppliers = self.repo.list_suppliers(search=search, status_filter=status_filter)
        return [to_supplier_response(s) for s in suppliers]

    def get_supplier(self, supplier_id: uuid.UUID) -> SupplierResponse:
        sup = self.repo.get_by_id(supplier_id)
        if sup is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Supplier not found.")
        return to_supplier_response(sup)

    def create_supplier(self, payload: SupplierCreate) -> SupplierResponse:
        if self.repo.get_by_code(payload.code) is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Supplier code '{payload.code}' already exists.",
            )
        sup = Supplier(
            code=payload.code,
            name=payload.name.strip(),
            region=payload.region.strip(),
            contact_name=payload.contact_name.strip(),
            contact_email=payload.contact_email.lower().strip(),
            contact_phone=payload.contact_phone.strip(),
            lead_time_days=payload.lead_time_days,
            on_time_rate=payload.on_time_rate,
            defect_rate=payload.defect_rate,
            payment_terms=payload.payment_terms.strip(),
            status=payload.status.strip(),
            external_vendor_id=payload.external_vendor_id,
        )
        self.db.add(sup)
        self.db.commit()
        refreshed = self.repo.get_by_id(sup.id)
        assert refreshed is not None
        return to_supplier_response(refreshed)

    def update_supplier(self, supplier_id: uuid.UUID, payload: SupplierUpdate) -> SupplierResponse:
        sup = self.repo.get_by_id(supplier_id)
        if sup is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Supplier not found.")

        for field in (
            "name",
            "region",
            "contact_name",
            "contact_phone",
            "lead_time_days",
            "on_time_rate",
            "defect_rate",
            "payment_terms",
            "status",
            "external_vendor_id",
        ):
            val = getattr(payload, field)
            if val is not None:
                setattr(sup, field, val.strip() if isinstance(val, str) else val)

        if payload.contact_email is not None:
            sup.contact_email = payload.contact_email.lower().strip()

        self.db.commit()
        refreshed = self.repo.get_by_id(sup.id)
        assert refreshed is not None
        return to_supplier_response(refreshed)

    def add_supplier_product(
        self, supplier_id: uuid.UUID, payload: SupplierProductCreate
    ) -> SupplierProductResponse:
        sup = self.repo.get_by_id(supplier_id)
        if sup is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Supplier not found.")

        inv_item = self.db.get(InventoryItem, payload.inventory_id)
        if inv_item is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Inventory SKU not found.")

        if self.repo.find_offering_for_inventory(supplier_id, payload.inventory_id) is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="This supplier already supplies the specified inventory SKU.",
            )

        sp = SupplierProduct(
            supplier_id=supplier_id,
            inventory_id=payload.inventory_id,
            supplier_sku=payload.supplier_sku.strip().upper(),
            unit_price=payload.unit_price,
            min_order_qty=payload.min_order_qty,
            lead_time_days=payload.lead_time_days,
        )
        self.db.add(sp)
        self.db.flush()

        self.db.add(
            SupplierPriceHistory(
                supplier_product_id=sp.id,
                unit_price=payload.unit_price,
                notes=payload.notes,
            )
        )
        self.db.commit()
        refreshed = self.repo.get_supplier_product(supplier_id, sp.id)
        assert refreshed is not None
        return _to_product_response(refreshed)

    def update_supplier_product(
        self,
        supplier_id: uuid.UUID,
        product_id: uuid.UUID,
        payload: SupplierProductUpdate,
    ) -> SupplierProductResponse:
        sp = self.repo.get_supplier_product(supplier_id, product_id)
        if sp is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Supplier product not found.")

        if payload.supplier_sku is not None:
            sp.supplier_sku = payload.supplier_sku.strip().upper()
        if payload.min_order_qty is not None:
            sp.min_order_qty = payload.min_order_qty
        if payload.lead_time_days is not None:
            sp.lead_time_days = payload.lead_time_days

        if payload.unit_price is not None and payload.unit_price != sp.unit_price:
            sp.unit_price = payload.unit_price
            self.db.add(
                SupplierPriceHistory(
                    supplier_product_id=sp.id,
                    unit_price=payload.unit_price,
                    notes=payload.notes,
                )
            )

        self.db.commit()
        refreshed = self.repo.get_supplier_product(supplier_id, product_id)
        assert refreshed is not None
        return _to_product_response(refreshed)

    def compare_suppliers(
        self,
        supplier_ids: Optional[list[uuid.UUID]] = None,
        inventory_id: Optional[uuid.UUID] = None,
    ) -> list[SupplierComparisonRow]:
        suppliers = self.repo.list_by_ids_or_inventory(
            supplier_ids=supplier_ids,
            inventory_id=inventory_id,
        )
        rows: list[SupplierComparisonRow] = []
        for sup in suppliers:
            matched_price = None
            matched_moq = None
            if inventory_id is not None:
                for prod in sup.supplier_products:
                    if prod.inventory_id == inventory_id:
                        matched_price = prod.unit_price
                        matched_moq = prod.min_order_qty
                        break
            rows.append(
                SupplierComparisonRow(
                    supplier_id=sup.id,
                    code=sup.code,
                    name=sup.name,
                    region=sup.region,
                    lead_time_days=sup.lead_time_days,
                    on_time_rate=sup.on_time_rate,
                    defect_rate=sup.defect_rate,
                    payment_terms=sup.payment_terms,
                    status=sup.status,
                    matched_unit_price=matched_price,
                    matched_moq=matched_moq,
                    product_count=len(sup.supplier_products),
                )
            )
        return rows
