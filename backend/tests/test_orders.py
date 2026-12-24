from decimal import Decimal
import uuid

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import delete

from app.core.security import create_access_token, hash_password
from app.db.session import SessionLocal
from app.main import app
from app.models import (
    FinancialTransaction,
    InventoryCategory,
    InventoryItem,
    MaterialConsumption,
    Order,
    StockMovement,
    User,
    UserRole,
)

client = TestClient(app)


@pytest.fixture()
def order_test_ctx():
    sfx = uuid.uuid4().hex[:6]
    mgr_email = f"ord.mgr.{sfx}@factoryflow-os.com"
    emp_email = f"ord.emp.{sfx}@factoryflow-os.com"
    cat_name = f"OrdTestCat-{sfx}"

    with SessionLocal() as db:
        mgr = User(email=mgr_email, full_name="Order Mgr", hashed_password=hash_password("Pass1234"), role=UserRole.MANAGER)
        emp = User(email=emp_email, full_name="Order Emp", hashed_password=hash_password("Pass1234"), role=UserRole.EMPLOYEE)
        cat = InventoryCategory(name=cat_name)
        db.add_all([mgr, emp, cat])
        db.flush()
        item_a = InventoryItem(
            sku=f"ORD-A-{sfx}",
            name="Test Piston Set",
            category_id=cat.id,
            quantity=20,
            unit_cost=Decimal("100.00"),
        )
        db.add(item_a)
        db.commit()
        item_a_id, emp_id = item_a.id, str(emp.id)

    res = client.post("/api/v1/auth/login", json={"email": mgr_email, "password": "Pass1234"})
    mgr_hdr = {"Authorization": f"Bearer {res.json()['access_token']}"}
    emp_tok, _, _ = create_access_token(subject=emp_id, role="Employee", email=emp_email)

    order_ids: list[uuid.UUID] = []
    yield {
        "mgr": mgr_hdr,
        "emp": {"Authorization": f"Bearer {emp_tok}"},
        "item_a_id": item_a_id,
        "sfx": sfx,
        "order_ids": order_ids,
    }

    with SessionLocal() as db:
        if order_ids:
            db.execute(delete(FinancialTransaction).where(FinancialTransaction.order_id.in_(order_ids)))
            db.execute(delete(StockMovement).where(StockMovement.order_id.in_(order_ids)))
            db.execute(delete(MaterialConsumption).where(MaterialConsumption.order_id.in_(order_ids)))
            db.execute(delete(Order).where(Order.id.in_(order_ids)))
        db.execute(delete(StockMovement).where(StockMovement.inventory_id == item_a_id))
        db.execute(delete(InventoryItem).where(InventoryItem.id == item_a_id))
        db.execute(delete(InventoryCategory).where(InventoryCategory.name == cat_name))
        db.execute(delete(User).where(User.email.in_([mgr_email, emp_email])))
        db.commit()


def test_orders_restricted_to_manager_and_owner_and_finance_endpoints_removed(order_test_ctx) -> None:
    mgr = order_test_ctx["mgr"]
    emp = order_test_ctx["emp"]
    sfx = order_test_ctx["sfx"]

    # Removed financial summary endpoints return 404
    assert client.get("/api/v1/orders/financials/summary", headers=mgr).status_code == 404
    # Employee blocked from orders (403)
    assert client.get("/api/v1/orders", headers=emp).status_code == 403

    ord_res = client.post(
        "/api/v1/orders",
        headers=mgr,
        json={
            "order_number": f"ORD-TEST-{sfx}",
            "customer_name": "Apex Racing Corp",
            "labor_overhead": "400.00",
            "items": [{"product_name": "Race Engine Block", "quantity": 2, "unit_price": "2500.00"}],
        },
    )
    assert ord_res.status_code == 201
    order_id = uuid.UUID(ord_res.json()["id"])
    order_test_ctx["order_ids"].append(order_id)

    assert (
        client.patch(
            f"/api/v1/orders/{ord_res.json()['id']}/status",
            headers=mgr,
            json={"status": "Cancelled"},
        ).status_code
        == 200
    )
