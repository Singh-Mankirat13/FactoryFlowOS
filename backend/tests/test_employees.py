from decimal import Decimal
import uuid

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import delete

from app.core.security import hash_password
from app.db.session import SessionLocal
from app.main import app
from app.models import Department, Employee, User, UserRole

client = TestClient(app)


@pytest.fixture()
def emp_test_ctx():
    sfx = uuid.uuid4().hex[:6]
    admin_email = f"emp.admin.{sfx}@factoryflow-os.com"
    mgr_email = f"emp.mgr.{sfx}@factoryflow-os.com"
    u1_email = f"emp.u1.{sfx}@factoryflow-os.com"
    u2_email = f"emp.u2.{sfx}@factoryflow-os.com"

    with SessionLocal() as db:
        admin = User(email=admin_email, full_name="Emp Admin", hashed_password=hash_password("Pass1234"), role=UserRole.ADMINISTRATOR)
        mgr = User(email=mgr_email, full_name="Emp Mgr", hashed_password=hash_password("Pass1234"), role=UserRole.MANAGER)
        u1 = User(email=u1_email, full_name="Emp One", hashed_password=hash_password("Pass1234"), role=UserRole.EMPLOYEE)
        u2 = User(email=u2_email, full_name="Emp Two", hashed_password=hash_password("Pass1234"), role=UserRole.EMPLOYEE)
        db.add_all([admin, mgr, u1, u2])
        db.commit()
        u1_id, u2_id = str(u1.id), str(u2.id)

    def _hdr(email: str) -> dict[str, str]:
        res = client.post("/api/v1/auth/login", json={"email": email, "password": "Pass1234"})
        return {"Authorization": f"Bearer {res.json()['access_token']}"}

    dept_ids: list[uuid.UUID] = []
    emp_ids: list[uuid.UUID] = []
    yield {
        "admin": _hdr(admin_email),
        "mgr": _hdr(mgr_email),
        "u1": _hdr(u1_email),
        "u2": _hdr(u2_email),
        "u1_id": u1_id,
        "u2_id": u2_id,
        "sfx": sfx,
        "dept_ids": dept_ids,
        "emp_ids": emp_ids,
    }

    with SessionLocal() as db:
        if emp_ids:
            db.execute(delete(Employee).where(Employee.id.in_(emp_ids)))
        if dept_ids:
            db.execute(delete(Department).where(Department.id.in_(dept_ids)))
        db.execute(delete(User).where(User.email.in_([admin_email, mgr_email, u1_email, u2_email])))
        db.commit()


def test_employee_crud_attendance_self_link_and_balanced_performance(emp_test_ctx) -> None:
    admin = emp_test_ctx["admin"]
    mgr = emp_test_ctx["mgr"]
    u1 = emp_test_ctx["u1"]
    u2 = emp_test_ctx["u2"]
    sfx = emp_test_ctx["sfx"]

    # Create department (Admin only; Manager gets 403)
    assert (
        client.post(
            "/api/v1/employees/departments",
            headers=mgr,
            json={"code": f"DEP-{sfx}", "name": f"Test Dept {sfx}"},
        ).status_code
        == 403
    )
    dep_res = client.post(
        "/api/v1/employees/departments",
        headers=admin,
        json={"code": f"DEP-{sfx}", "name": f"Test Robotics {sfx}"},
    )
    assert dep_res.status_code == 201
    dept_id = dep_res.json()["id"]
    emp_test_ctx["dept_ids"].append(uuid.UUID(dept_id))

    # Manager creates two employees linked to user accounts u1 and u2
    e1_res = client.post(
        "/api/v1/employees",
        headers=mgr,
        json={
            "employee_code": f"T-{sfx}-1",
            "department_id": dept_id,
            "user_id": emp_test_ctx["u1_id"],
            "full_name": "Efficient Worker",
            "role_title": "Weld Specialist",
            "hourly_rate": "40.00",
            "hire_date": "2025-01-10",
        },
    )
    assert e1_res.status_code == 201
    e1_id = e1_res.json()["id"]
    emp_test_ctx["emp_ids"].append(uuid.UUID(e1_id))

    e2_res = client.post(
        "/api/v1/employees",
        headers=mgr,
        json={
            "employee_code": f"T-{sfx}-2",
            "department_id": dept_id,
            "user_id": emp_test_ctx["u2_id"],
            "full_name": "Overtime Low-Yield Worker",
            "role_title": "Line Assembler",
            "hourly_rate": "30.00",
            "hire_date": "2025-02-15",
        },
    )
    assert e2_res.status_code == 201
    e2_id = e2_res.json()["id"]
    emp_test_ctx["emp_ids"].append(uuid.UUID(e2_id))

    # Linked user can fetch /employees/me
    me_res = client.get("/api/v1/employees/me", headers=u1)
    assert me_res.status_code == 200
    assert me_res.json()["id"] == e1_id

    # Employee u1 can clock own attendance (201) but is blocked (403) from clocking u2's attendance
    assert (
        client.post(
            f"/api/v1/employees/{e1_id}/attendance",
            headers=u1,
            json={"work_date": "2026-12-24", "status": "Present", "hours_worked": "8.00"},
        ).status_code
        == 201
    )
    assert (
        client.post(
            f"/api/v1/employees/{e2_id}/attendance",
            headers=u1,
            json={"work_date": "2026-12-24", "status": "Present", "hours_worked": "8.00"},
        ).status_code
        == 403
    )

    # Balanced performance: e1 logs fewer hours (150h) with 98% output vs e2 logging 210h with low completion/yield
    p1 = client.post(
        f"/api/v1/employees/{e1_id}/performance",
        headers=mgr,
        json={
            "period_month": "2026-12",
            "tasks_assigned": 40,
            "tasks_completed": 39,
            "defect_free_yield": "99.00",
            "on_time_rate": "98.00",
            "hours_logged": "150.00",
        },
    )
    assert p1.status_code == 201

    p2 = client.post(
        f"/api/v1/employees/{e2_id}/performance",
        headers=mgr,
        json={
            "period_month": "2026-12",
            "tasks_assigned": 40,
            "tasks_completed": 24,
            "defect_free_yield": "82.00",
            "on_time_rate": "75.00",
            "hours_logged": "210.00",
        },
    )
    assert p2.status_code == 201

    # Verify hours alone never give higher output_score
    assert Decimal(p1.json()["output_score"]) > Decimal(p2.json()["output_score"])

    # Workforce report works for Manager+, returns 403 for Employee
    assert client.get("/api/v1/employees/reports/summary", headers=u1).status_code == 403
    rep_res = client.get("/api/v1/employees/reports/summary", headers=mgr)
    assert rep_res.status_code == 200
    assert any(r["employee_id"] == e1_id for r in rep_res.json())
