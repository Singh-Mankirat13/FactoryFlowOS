from decimal import Decimal
import uuid

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import delete, select

from app.core.security import hash_password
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
        item_b = InventoryItem(
            sku=f"ORD-B-{sfx}",
            name="Test Valve Kit",
            category_id=cat.id,
            quantity=3,
            unit_cost=Decimal("50.00"),
        )
        db.add_all([item_a, item_b])
        db.commit()
        item_a_id, item_b_id = item_a.id, item_b.id

    def _hdr(email: str) -> dict[str, str]:
        res = client.post("/api/v1/auth/login", json={"email": email, "password": "Pass1234"})
        return {"Authorization": f"Bearer {res.json()['access_token']}"}

    order_ids: list[uuid.UUID] = []
    yield {
        "mgr": _hdr(mgr_email),
        "emp": _hdr(emp_email),
        "item_a_id": item_a_id,
        "item_b_id": item_b_id,
        "sfx": sfx,
        "order_ids": order_ids,
    }

    with SessionLocal() as db:
        if order_ids:
            db.execute(delete(FinancialTransaction).where(FinancialTransaction.order_id.in_(order_ids)))
            db.execute(delete(StockMovement).where(StockMovement.order_id.in_(order_ids)))
            db.execute(delete(MaterialConsumption).where(MaterialConsumption.order_id.in_(order_ids)))
            db.execute(delete(Order).where(Order.id.in_(order_ids)))
        db.execute(delete(StockMovement).where(StockMovement.inventory_id.in_([item_a_id, item_b_id])))
        db.execute(delete(InventoryItem).where(InventoryItem.id.in_([item_a_id, item_b_id])))
        db.execute(delete(InventoryCategory).where(InventoryCategory.name == cat_name))
        db.execute(delete(User).where(User.email.in_([mgr_email, emp_email])))
        db.commit()


def test_atomic_consumption_rollback_duplicate_guard_and_financial_settlement(order_test_ctx) -> None:
    mgr = order_test_ctx["mgr"]
    emp = order_test_ctx["emp"]
    item_a_id = order_test_ctx["item_a_id"]
    item_b_id = order_test_ctx["item_b_id"]
    sfx = order_test_ctx["sfx"]

    summary_before = client.get("/api/v1/orders/financials/summary", headers=emp).json()

    # Employee cannot create orders
    assert (
        client.post(
            "/api/v1/orders",
            headers=emp,
            json={
                "customer_name": "Unauthorized Client",
                "items": [{"product_name": "Widget", "quantity": 1, "unit_price": "100.00"}],
            },
        ).status_code
        == 403
    )

    # Manager creates a Pending order ($5000 revenue, $400 labor overhead)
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
    order = ord_res.json()
    order_id = uuid.UUID(order["id"])
    order_test_ctx["order_ids"].append(order_id)
    assert order["status"] == "Pending"
    assert Decimal(order["total_revenue"]) == Decimal("5000.00")

    # Cannot jump directly Pending -> Completed without consuming materials
    bad_jump = client.patch(
        f"/api/v1/orders/{order['id']}/status",
        headers=mgr,
        json={"status": "Completed"},
    )
    assert bad_jump.status_code == 409

    # Atomic rollback check: item_a has 20 (request 5 ok), item_b has 3 (request 10 FAILS!)
    # Neither item_a nor item_b may be deducted!
    fail_consume = client.post(
        f"/api/v1/orders/{order['id']}/consume",
        headers=mgr,
        json={
            "materials": [
                {"inventory_id": str(item_a_id), "quantity_used": 5},
                {"inventory_id": str(item_b_id), "quantity_used": 10},
            ]
        },
    )
    assert fail_consume.status_code == 409
    with SessionLocal() as db:
        qty_a = db.execute(select(InventoryItem.quantity).where(InventoryItem.id == item_a_id)).scalar_one()
        qty_b = db.execute(select(InventoryItem.quantity).where(InventoryItem.id == item_b_id)).scalar_one()
        assert qty_a == 20
        assert qty_b == 3

    # Valid atomic consumption: 5 * $100 + 2 * $50 = $600 material cost
    ok_consume = client.post(
        f"/api/v1/orders/{order['id']}/consume",
        headers=mgr,
        json={
            "materials": [
                {"inventory_id": str(item_a_id), "quantity_used": 5},
                {"inventory_id": str(item_b_id), "quantity_used": 2},
            ]
        },
    )
    assert ok_consume.status_code == 200
    consumed_order = ok_consume.json()
    assert consumed_order["status"] == "In Production"
    assert Decimal(consumed_order["material_cost"]) == Decimal("600.00")
    assert len(consumed_order["consumptions"]) == 2

    # Duplicate deduction attempt MUST be rejected (409)
    dup_consume = client.post(
        f"/api/v1/orders/{order['id']}/consume",
        headers=mgr,
        json={"materials": [{"inventory_id": str(item_a_id), "quantity_used": 1}]},
    )
    assert dup_consume.status_code == 409

    # Verify inventory deducted cleanly (20 -> 15, 3 -> 1)
    with SessionLocal() as db:
        assert db.execute(select(InventoryItem.quantity).where(InventoryItem.id == item_a_id)).scalar_one() == 15
        assert db.execute(select(InventoryItem.quantity).where(InventoryItem.id == item_b_id)).scalar_one() == 1

    # Financial summary reflects +$600 expense, +$5000 receivable, -$600 cash while In Production
    summary_mid = client.get("/api/v1/orders/financials/summary", headers=emp).json()
    assert Decimal(summary_mid["expenses"]) - Decimal(summary_before["expenses"]) == Decimal("600.00")
    assert Decimal(summary_mid["receivables"]) - Decimal(summary_before["receivables"]) == Decimal("5000.00")
    assert Decimal(summary_mid["cash_balance"]) - Decimal(summary_before["cash_balance"]) == Decimal("-600.00")

    # Complete order -> settles $5000 receivable into revenue and logs $400 labor overhead expense
    complete_res = client.patch(
        f"/api/v1/orders/{order['id']}/status",
        headers=mgr,
        json={"status": "Completed"},
    )
    assert complete_res.status_code == 200
    assert complete_res.json()["status"] == "Completed"

    summary_after = client.get("/api/v1/orders/financials/summary", headers=emp).json()
    assert Decimal(summary_after["revenue"]) - Decimal(summary_before["revenue"]) == Decimal("5000.00")
    assert Decimal(summary_after["expenses"]) - Decimal(summary_before["expenses"]) == Decimal("1000.00")
    assert Decimal(summary_after["profit"]) - Decimal(summary_before["profit"]) == Decimal("4000.00")
    assert Decimal(summary_after["receivables"]) == Decimal(summary_before["receivables"])
    assert Decimal(summary_after["cash_balance"]) - Decimal(summary_before["cash_balance"]) == Decimal("4000.00")
