from decimal import Decimal
import uuid

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import delete

from app.core.security import hash_password
from app.db.session import SessionLocal
from app.main import app
from app.models import (
    EmployeePerformance,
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

    def _hdr(email: str) -> dict[str, str]:
        res = client.post("/api/v1/auth/login", json={"email": email, "password": "Pass1234"})
        return {"Authorization": f"Bearer {res.json()['access_token']}"}

    yield {"mgr": _hdr(mgr_email), "emp": _hdr(emp_email)}

    with SessionLocal() as db:
        db.execute(delete(User).where(User.email.in_([mgr_email, emp_email])))
        db.commit()


def test_analytics_overview_rbac_and_postgres_aggregations(analytics_ctx) -> None:
    # Employee blocked from company P&L analytics (403)
    assert client.get("/api/v1/analytics/overview", headers=analytics_ctx["emp"]).status_code == 403

    # Manager retrieves live PostgreSQL aggregations
    res = client.get("/api/v1/analytics/overview", headers=analytics_ctx["mgr"])
    assert res.status_code == 200
    data = res.json()

    assert isinstance(data["financial_trends"], list)
    assert isinstance(data["production_and_orders"], list)
    assert isinstance(data["inventory_consumption"], list)
    assert isinstance(data["supplier_expenditure"], list)
    assert isinstance(data["employee_performance"], list)
    assert isinstance(data["order_status_breakdown"], list)

    if data["financial_trends"]:
        first_fin = data["financial_trends"][0]
        assert Decimal(first_fin["profit"]) == Decimal(first_fin["revenue"]) - Decimal(first_fin["expenditure"])


def test_analytics_handles_empty_datasets_gracefully() -> None:
    """Simulate zero records inside an uncommitted transaction to verify empty-dataset handling."""
    with SessionLocal() as db:
        db.execute(delete(MaterialConsumption))
        db.execute(delete(FinancialTransaction))
        db.execute(delete(OrderItem))
        db.execute(delete(Order))
        db.execute(delete(EmployeePerformance))
        db.execute(delete(Supplier))

        overview = AnalyticsService(db).get_overview()
        assert overview.financial_trends == []
        assert overview.production_and_orders == []
        assert overview.inventory_consumption == []
        assert overview.supplier_expenditure == []
        assert overview.employee_performance == []
        assert overview.order_status_breakdown == []
        db.rollback()
