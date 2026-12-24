from decimal import Decimal
import uuid

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import delete

from app.core.security import create_access_token, hash_password
from app.db.session import SessionLocal
from app.main import app
from app.models import (
    InventoryCategory,
    InventoryItem,
    Supplier,
    User,
    UserRole,
)

client = TestClient(app)


@pytest.fixture()
def sup_test_ctx():
    sfx = uuid.uuid4().hex[:6]
    mgr_email = f"sup.mgr.{sfx}@factoryflow-os.com"
    emp_email = f"sup.emp.{sfx}@factoryflow-os.com"
    cat_name = f"SupTestCat-{sfx}"

    with SessionLocal() as db:
        mgr = User(email=mgr_email, full_name="Sup Mgr", hashed_password=hash_password("Pass1234"), role=UserRole.MANAGER)
        emp = User(email=emp_email, full_name="Sup Emp", hashed_password=hash_password("Pass1234"), role=UserRole.EMPLOYEE)
        cat = InventoryCategory(name=cat_name)
        db.add_all([mgr, emp, cat])
        db.flush()
        item = InventoryItem(
            sku=f"SUP-SKU-{sfx}",
            name=f"Forged Hub {sfx}",
            category_id=cat.id,
            quantity=20,
            unit_cost=Decimal("150.00"),
        )
        db.add(item)
        db.commit()
        item_id = str(item.id)
        emp_id = str(emp.id)

    res = client.post("/api/v1/auth/login", json={"email": mgr_email, "password": "Pass1234"})
    mgr_hdr = {"Authorization": f"Bearer {res.json()['access_token']}"}
    emp_tok, _, _ = create_access_token(subject=emp_id, role="Employee", email=emp_email)

    created_supplier_ids: list[uuid.UUID] = []
    yield {
        "mgr": mgr_hdr,
        "emp": {"Authorization": f"Bearer {emp_tok}"},
        "item_id": item_id,
        "sku": f"SUP-SKU-{sfx}",
        "sfx": sfx,
        "created_sup_ids": created_supplier_ids,
    }

    with SessionLocal() as db:
        if created_supplier_ids:
            db.execute(delete(Supplier).where(Supplier.id.in_(created_supplier_ids)))
        db.execute(delete(InventoryItem).where(InventoryItem.id == uuid.UUID(item_id)))
        db.execute(delete(InventoryCategory).where(InventoryCategory.name == cat_name))
        db.execute(delete(User).where(User.email.in_([mgr_email, emp_email])))
        db.commit()


def test_supplier_crud_price_history_and_comparison(sup_test_ctx) -> None:
    mgr = sup_test_ctx["mgr"]
    emp = sup_test_ctx["emp"]
    item_id = sup_test_ctx["item_id"]
    sfx = sup_test_ctx["sfx"]

    # Employee token blocked from suppliers (403)
    assert client.get("/api/v1/suppliers", headers=emp).status_code == 403

    s1_res = client.post(
        "/api/v1/suppliers",
        headers=mgr,
        json={
            "code": f"SUP-A-{sfx}",
            "name": f"Bavaria Forgings {sfx}",
            "region": "Munich, DE",
            "contact_name": "Hans",
            "contact_email": "hans@bavaria-example.com",
            "lead_time_days": 5,
        },
    )
    assert s1_res.status_code == 201
    s1 = s1_res.json()
    sup_test_ctx["created_sup_ids"].append(uuid.UUID(s1["id"]))

    p1_res = client.post(
        f"/api/v1/suppliers/{s1['id']}/products",
        headers=mgr,
        json={
            "inventory_id": item_id,
            "supplier_sku": f"BAV-{sfx}",
            "unit_price": "148.00",
            "min_order_qty": 10,
        },
    )
    assert p1_res.status_code == 201

    search_res = client.get(f"/api/v1/suppliers?search={sup_test_ctx['sku']}", headers=mgr)
    assert search_res.status_code == 200
    assert [r["id"] for r in search_res.json()] == [s1["id"]]
