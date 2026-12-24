from decimal import Decimal
import uuid

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import delete

from app.core.security import hash_password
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

    def _hdr(email: str) -> dict[str, str]:
        res = client.post("/api/v1/auth/login", json={"email": email, "password": "Pass1234"})
        return {"Authorization": f"Bearer {res.json()['access_token']}"}

    created_supplier_ids: list[uuid.UUID] = []
    yield {
        "mgr": _hdr(mgr_email),
        "emp": _hdr(emp_email),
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

    # Employee cannot create supplier
    assert (
        client.post(
            "/api/v1/suppliers",
            headers=emp,
            json={
                "code": f"SUP-EMP-{sfx}",
                "name": "Forbidden Vendor",
                "region": "Berlin",
                "contact_name": "Max",
                "contact_email": "max@vendor-test.com",
            },
        ).status_code
        == 403
    )

    # Manager creates two competing suppliers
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
            "on_time_rate": "98.5",
            "defect_rate": "0.2",
        },
    )
    assert s1_res.status_code == 201
    s1 = s1_res.json()
    sup_test_ctx["created_sup_ids"].append(uuid.UUID(s1["id"]))

    s2_res = client.post(
        "/api/v1/suppliers",
        headers=mgr,
        json={
            "code": f"SUP-B-{sfx}",
            "name": f"Osaka Alloys {sfx}",
            "region": "Osaka, JP",
            "contact_name": "Kenji",
            "contact_email": "kenji@osaka-example.com",
            "lead_time_days": 10,
            "on_time_rate": "94.0",
            "defect_rate": "0.6",
        },
    )
    assert s2_res.status_code == 201
    s2 = s2_res.json()
    sup_test_ctx["created_sup_ids"].append(uuid.UUID(s2["id"]))

    # Attach inventory item to both suppliers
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
    p1 = p1_res.json()
    assert len(p1["price_history"]) == 1

    # Update price -> records 2nd entry in price_history
    p1_upd = client.patch(
        f"/api/v1/suppliers/{s1['id']}/products/{p1['id']}",
        headers=mgr,
        json={"unit_price": "142.50", "notes": "Q4 volume discount"},
    )
    assert p1_upd.status_code == 200
    assert len(p1_upd.json()["price_history"]) == 2
    assert p1_upd.json()["price_history"][1]["unit_price"] == "142.50"

    p2_res = client.post(
        f"/api/v1/suppliers/{s2['id']}/products",
        headers=mgr,
        json={
            "inventory_id": item_id,
            "supplier_sku": f"OSK-{sfx}",
            "unit_price": "155.00",
            "min_order_qty": 5,
        },
    )
    assert p2_res.status_code == 201

    # Search by supplied SKU returns both vendors
    search_res = client.get(f"/api/v1/suppliers?search={sup_test_ctx['sku']}", headers=emp)
    assert search_res.status_code == 200
    assert {r["id"] for r in search_res.json()} == {s1["id"], s2["id"]}

    # Compare by inventory_id ranks by OTD and returns matched unit prices
    cmp_res = client.get(f"/api/v1/suppliers/compare?inventory_id={item_id}", headers=emp)
    assert cmp_res.status_code == 200
    cmp_rows = cmp_res.json()
    assert len(cmp_rows) == 2
    assert cmp_rows[0]["code"] == f"SUP-A-{sfx}".upper()
    assert cmp_rows[0]["matched_unit_price"] == "142.50"
    assert cmp_rows[1]["matched_unit_price"] == "155.00"
