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
    MaterialConsumption,
    Order,
    OrderItem,
    Supplier,
    User,
    UserRole,
)
from app.services.analytics_service import AnalyticsService

client = TestClient(app)


@pytest.fixture()
def analytics_ctx():
    sfx = uuid.uuid4().hex[:6]
    mgr_email = f"ana.mgr.{sfx}@factoryflow-os.com"
    emp_email = f"ana.emp.{sfx}@factoryflow-os.com"

    with SessionLocal() as db:
        mgr = User(email=mgr_email, full_name="Analytics Mgr", hashed_password=hash_password("Pass1234"), role=UserRole.MANAGER)
        emp = User(email=emp_email, full_name="Analytics Emp", hashed_password=hash_password("Pass1234"), role=UserRole.EMPLOYEE)
        db.add_all([mgr, emp])
        db.commit()
        emp_id = str(emp.id)

    res = client.post("/api/v1/auth/login", json={"email": mgr_email, "password": "Pass1234"})
    mgr_hdr = {"Authorization": f"Bearer {res.json()['access_token']}"}
    emp_tok, _, _ = create_access_token(subject=emp_id, role="Employee", email=emp_email)

    yield {"mgr": mgr_hdr, "emp": {"Authorization": f"Bearer {emp_tok}"}}

    with SessionLocal() as db:
        db.execute(delete(User).where(User.email.in_([mgr_email, emp_email])))
        db.commit()


def test_analytics_overview_rbac_and_empty_dataset(analytics_ctx) -> None:
    assert client.get("/api/v1/analytics/overview", headers=analytics_ctx["emp"]).status_code == 403

    res = client.get("/api/v1/analytics/overview", headers=analytics_ctx["mgr"])
    assert res.status_code == 200
    data = res.json()
    assert "employee_performance" not in data
    assert isinstance(data["financial_trends"], list)
    assert isinstance(data["production_and_orders"], list)
    assert isinstance(data["inventory_consumption"], list)
    assert isinstance(data["supplier_expenditure"], list)

    with SessionLocal() as db:
        db.execute(delete(MaterialConsumption))
        db.execute(delete(FinancialTransaction))
        db.execute(delete(OrderItem))
        db.execute(delete(Order))
        db.execute(delete(Supplier))

        overview = AnalyticsService(db).get_overview()
        assert overview.financial_trends == []
        assert overview.production_and_orders == []
        assert overview.inventory_consumption == []
        assert overview.supplier_expenditure == []
        assert overview.order_status_breakdown == []
        db.rollback()
