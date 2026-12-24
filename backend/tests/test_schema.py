from datetime import date
from decimal import Decimal
import uuid

import pytest
from sqlalchemy import inspect, select, text
from sqlalchemy.exc import IntegrityError

from app.db.session import SessionLocal, engine
from app.models import (
    Document,
    DocumentAccessScope,
    DocumentChunk,
    DocumentStatus,
    InventoryCategory,
    InventoryItem,
)

REQUIRED_TABLES = {
    "users",
    "employees",
    "departments",
    "inventory",
    "inventory_categories",
    "suppliers",
    "supplier_products",
    "orders",
    "order_items",
    "material_consumption",
    "stock_movements",
    "financial_transactions",
    "attendance",
    "employee_performance",
    "documents",
    "document_chunks",
}


def test_all_required_tables_and_indexes_exist_in_postgres() -> None:
    """Confirm every Phase 4 table and critical indexes exist in PostgreSQL."""
    inspector = inspect(engine)
    tables = set(inspector.get_table_names())
    missing = REQUIRED_TABLES - tables
    assert not missing, f"Missing required tables: {missing}"

    inv_indexes = {idx["name"] for idx in inspector.get_indexes("inventory")}
    assert "ix_inventory_quantity" in inv_indexes
    assert "ix_inventory_category_quantity" in inv_indexes


def test_negative_stock_and_fk_constraints_enforced_by_postgres() -> None:
    """Ensure DB CHECK constraints reject negative stock and FK constraints reject orphans."""
    with SessionLocal() as db:
        cat = InventoryCategory(name=f"SchemaTestCat-{uuid.uuid4().hex[:6]}")
        db.add(cat)
        db.flush()

        # Negative stock must fail CHECK (quantity >= 0)
        bad_item = InventoryItem(
            sku=f"BAD-{uuid.uuid4().hex[:6]}",
            name="Invalid Negative Part",
            category_id=cat.id,
            quantity=-5,
            unit_cost=Decimal("19.99"),
        )
        db.add(bad_item)
        with pytest.raises(IntegrityError):
            db.flush()
        db.rollback()

    # Non-existent category_id must fail FK constraint
    with SessionLocal() as db:
        orphan_item = InventoryItem(
            sku=f"ORPHAN-{uuid.uuid4().hex[:6]}",
            name="Orphan Part",
            category_id=uuid.uuid4(),
            quantity=10,
            unit_cost=Decimal("42.50"),
        )
        db.add(orphan_item)
        with pytest.raises(IntegrityError):
            db.flush()
        db.rollback()


def test_numeric_precision_and_pgvector_similarity_query() -> None:
    """Verify exact Decimal money precision and pgvector cosine distance query."""
    with SessionLocal() as db:
        cat = InventoryCategory(name=f"PrecisionCat-{uuid.uuid4().hex[:6]}")
        db.add(cat)
        db.flush()

        item = InventoryItem(
            sku=f"PREC-{uuid.uuid4().hex[:6]}",
            name="Precision Rotor",
            category_id=cat.id,
            quantity=12,
            unit_cost=Decimal("123456.78"),
        )
        db.add(item)
        db.flush()

        stored_cost = db.execute(
            select(InventoryItem.unit_cost).where(InventoryItem.id == item.id)
        ).scalar_one()
        assert stored_cost == Decimal("123456.78")

        doc = Document(
            filename="schema_vec_probe.txt",
            file_format="TXT",
            file_size_bytes=64,
            storage_path="/tmp/schema_vec_probe.txt",
            access_scope=DocumentAccessScope.ALL_STAFF,
            status=DocumentStatus.INDEXED,
            chunk_count=1,
        )
        db.add(doc)
        db.flush()

        vec = [0.0] * 384
        vec[0] = 1.0
        chunk = DocumentChunk(
            document_id=doc.id,
            chunk_index=0,
            section_label="Sec 1",
            content="Torque 68 Nm",
            embedding=vec,
        )
        db.add(chunk)
        db.flush()

        distance = db.execute(
            select(DocumentChunk.embedding.cosine_distance(vec)).where(DocumentChunk.id == chunk.id)
        ).scalar_one()
        assert distance < 0.0001
        db.rollback()
