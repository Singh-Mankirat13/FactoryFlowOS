import uuid

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import delete

from app.core.security import hash_password
from app.db.session import SessionLocal
from app.main import app
from app.models import InventoryCategory, InventoryItem, StockMovement, User, UserRole

client = TestClient(app)


@pytest.fixture()
def inv_test_ctx():
    """Provision test Manager, Employee, Admin tokens and clean up created test rows."""
    suffix = uuid.uuid4().hex[:6]
    admin_email = f"inv.admin.{suffix}@factoryflow-os.com"
    mgr_email = f"inv.mgr.{suffix}@factoryflow-os.com"
    emp_email = f"inv.emp.{suffix}@factoryflow-os.com"
    cat_name = f"TestCat-{suffix}"

    with SessionLocal() as db:
        admin = User(email=admin_email, full_name="Inv Admin", hashed_password=hash_password("Pass1234"), role=UserRole.ADMINISTRATOR)
        mgr = User(email=mgr_email, full_name="Inv Mgr", hashed_password=hash_password("Pass1234"), role=UserRole.MANAGER)
        emp = User(email=emp_email, full_name="Inv Emp", hashed_password=hash_password("Pass1234"), role=UserRole.EMPLOYEE)
        cat = InventoryCategory(name=cat_name, description="Pytest category")
        db.add_all([admin, mgr, emp, cat])
        db.commit()
        cat_id = str(cat.id)

    def _hdr(email: str) -> dict[str, str]:
        res = client.post("/api/v1/auth/login", json={"email": email, "password": "Pass1234"})
        assert res.status_code == 200
        return {"Authorization": f"Bearer {res.json()['access_token']}"}

    created_item_ids: list[uuid.UUID] = []
    yield {
        "admin": _hdr(admin_email),
        "mgr": _hdr(mgr_email),
        "emp": _hdr(emp_email),
        "cat_id": cat_id,
        "suffix": suffix,
        "created_ids": created_item_ids,
    }

    with SessionLocal() as db:
        if created_item_ids:
            db.execute(delete(StockMovement).where(StockMovement.inventory_id.in_(created_item_ids)))
            db.execute(delete(InventoryItem).where(InventoryItem.id.in_(created_item_ids)))
        db.execute(delete(InventoryCategory).where(InventoryCategory.name == cat_name))
        db.execute(delete(User).where(User.email.in_([admin_email, mgr_email, emp_email])))
        db.commit()


def test_inventory_crud_filtering_sorting_and_stock_movements(inv_test_ctx) -> None:
    mgr = inv_test_ctx["mgr"]
    emp = inv_test_ctx["emp"]
    admin = inv_test_ctx["admin"]
    cat_id = inv_test_ctx["cat_id"]
    sfx = inv_test_ctx["suffix"]

    # Employee cannot create inventory (403)
    forbidden = client.post(
        "/api/v1/inventory",
        headers=emp,
        json={
            "sku": f"EMP-{sfx}",
            "name": "Unauthorized Part",
            "category_id": cat_id,
            "quantity": 10,
            "unit_cost": "10.00",
        },
    )
    assert forbidden.status_code == 403

    # Manager creates Critical SKU (qty 3 <= critical 5) and Healthy SKU (qty 50)
    low_res = client.post(
        "/api/v1/inventory",
        headers=mgr,
        json={
            "sku": f"TEST-CRIT-{sfx}",
            "name": f"Test Ceramic Rotor {sfx}",
            "category_id": cat_id,
            "quantity": 3,
            "reorder_level": 12,
            "critical_level": 5,
            "unit": "pcs",
            "unit_cost": "240.50",
            "location": "BAY-T1",
        },
    )
    assert low_res.status_code == 201
    crit_item = low_res.json()
    inv_test_ctx["created_ids"].append(uuid.UUID(crit_item["id"]))
    assert crit_item["stock_status"] == "Critical"

    high_res = client.post(
        "/api/v1/inventory",
        headers=mgr,
        json={
            "sku": f"TEST-HLTH-{sfx}",
            "name": f"Test Titanium Bolt {sfx}",
            "category_id": cat_id,
            "quantity": 50,
            "reorder_level": 15,
            "critical_level": 5,
            "unit": "pcs",
            "unit_cost": "12.00",
            "location": "BAY-T2",
        },
    )
    assert high_res.status_code == 201
    high_item = high_res.json()
    inv_test_ctx["created_ids"].append(uuid.UUID(high_item["id"]))
    assert high_item["stock_status"] == "Healthy"

    # Search + category + sort qty_desc
    list_res = client.get(
        f"/api/v1/inventory?category_id={cat_id}&sort=qty_desc",
        headers=emp,
    )
    assert list_res.status_code == 200
    rows = list_res.json()
    assert [r["sku"] for r in rows] == [high_item["sku"], crit_item["sku"]]

    # Low-stock endpoint includes the critical item and excludes the healthy item
    low_stock_res = client.get("/api/v1/inventory/low-stock", headers=emp)
    assert low_stock_res.status_code == 200
    low_skus = {r["sku"] for r in low_stock_res.json()}
    assert crit_item["sku"] in low_skus
    assert high_item["sku"] not in low_skus

    # Negative stock prevention: trying to consume 10 when qty is 3 fails with 409
    bad_mov = client.post(
        f"/api/v1/inventory/{crit_item['id']}/movements",
        headers=mgr,
        json={"movement_type": "CONSUMPTION", "quantity": 10, "reference_code": "ORD-FAIL"},
    )
    assert bad_mov.status_code == 409

    # Valid restock (+10 -> qty 13 -> Healthy) records movement
    restock = client.post(
        f"/api/v1/inventory/{crit_item['id']}/movements",
        headers=mgr,
        json={"movement_type": "RESTOCK", "quantity": 10, "reference_code": "PO-101"},
    )
    assert restock.status_code == 201
    assert restock.json()["balance_after"] == 13
    assert restock.json()["quantity_delta"] == 10

    # Direct PATCH quantity change (13 -> 8 -> Low) automatically records ADJUSTMENT movement
    patch_res = client.patch(
        f"/api/v1/inventory/{crit_item['id']}",
        headers=mgr,
        json={"quantity": 8, "adjustment_reason": "CYCLE-COUNT"},
    )
    assert patch_res.status_code == 200
    assert patch_res.json()["stock_status"] == "Low"

    # Confirm 3 StockMovement entries exist for crit_item (INITIAL +3, RESTOCK +10, ADJUSTMENT -5)
    movs = client.get(f"/api/v1/inventory/movements?inventory_id={crit_item['id']}", headers=emp)
    assert movs.status_code == 200
    deltas = [m["quantity_delta"] for m in movs.json()]
    assert sorted(deltas) == [-5, 3, 10]

    # Manager cannot delete (403); Admin can delete (200)
    assert client.delete(f"/api/v1/inventory/{high_item['id']}", headers=mgr).status_code == 403
    assert client.delete(f"/api/v1/inventory/{high_item['id']}", headers=admin).status_code == 200
    inv_test_ctx["created_ids"].remove(uuid.UUID(high_item["id"]))
