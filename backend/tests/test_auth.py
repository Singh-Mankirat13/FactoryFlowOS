from datetime import timedelta
import uuid

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import delete

from app.core.security import create_access_token, hash_password
from app.db.session import SessionLocal
from app.main import app
from app.models.user import RevokedToken, User, UserRole

client = TestClient(app)


@pytest.fixture()
def auth_cleanup():
    """Track created test emails and jtis and clean them up after each test."""
    emails: list[str] = []
    jtis: list[str] = []
    yield emails, jtis
    with SessionLocal() as db:
        if emails:
            db.execute(delete(User).where(User.email.in_(emails)))
        if jtis:
            db.execute(delete(RevokedToken).where(RevokedToken.jti.in_(jtis)))
        db.commit()


def _unique_email(prefix: str) -> str:
    return f"{prefix}.{uuid.uuid4().hex[:8]}@factoryflow-os.com"


def test_registration_validation_and_argon2_hashing(auth_cleanup) -> None:
    emails, _ = auth_cleanup

    # Invalid email and weak password rejected with 422
    bad_resp = client.post(
        "/api/v1/auth/register",
        json={"email": "not-an-email", "full_name": "A", "password": "short"},
    )
    assert bad_resp.status_code == 422

    email = _unique_email("worker")
    emails.append(email)
    # Even if client tries passing role=Owner, registration must force Employee
    ok_resp = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "full_name": "Arjun Mehta",
            "password": "Workshop99Password",
            "role": "Owner",
        },
    )
    assert ok_resp.status_code == 201
    data = ok_resp.json()
    assert data["email"] == email
    assert data["role"] == "Employee"

    # Duplicate email returns 409 Conflict
    dup_resp = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "full_name": "Arjun Mehta",
            "password": "Workshop99Password",
        },
    )
    assert dup_resp.status_code == 409

    # Confirm Argon2id hash stored in DB, never plaintext
    with SessionLocal() as db:
        user = db.query(User).filter(User.email == email).one()
        assert user.hashed_password.startswith("$argon2")
        assert user.hashed_password != "Workshop99Password"


def test_login_valid_and_invalid_and_unauthorized_and_expired(auth_cleanup) -> None:
    emails, _ = auth_cleanup
    email = _unique_email("login")
    emails.append(email)

    reg = client.post(
        "/api/v1/auth/register",
        json={"email": email, "full_name": "Mina Sato", "password": "TorqueSpec2026"},
    )
    assert reg.status_code == 201
    user_id = reg.json()["id"]

    # Valid login
    login_ok = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "TorqueSpec2026"},
    )
    assert login_ok.status_code == 200
    token = login_ok.json()["access_token"]
    assert login_ok.json()["token_type"] == "bearer"

    # Invalid password -> 401
    login_bad_pw = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "WrongPassword1"},
    )
    assert login_bad_pw.status_code == 401

    # Nonexistent user -> 401
    login_missing = client.post(
        "/api/v1/auth/login",
        json={"email": "missing@factoryflow-os.com", "password": "TorqueSpec2026"},
    )
    assert login_missing.status_code == 401

    # Missing token -> 401
    assert client.get("/api/v1/auth/me").status_code == 401

    # Malformed token -> 401
    assert (
        client.get(
            "/api/v1/auth/me",
            headers={"Authorization": "Bearer not-a-valid-jwt"},
        ).status_code
        == 401
    )

    # Expired token -> 401
    expired_token, _, _ = create_access_token(
        subject=user_id,
        role="Employee",
        email=email,
        expires_delta=timedelta(seconds=-30),
    )
    expired_resp = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {expired_token}"},
    )
    assert expired_resp.status_code == 401
    assert "expired" in expired_resp.json()["detail"].lower()

    # Valid token accesses /auth/me
    me_resp = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me_resp.status_code == 200
    assert me_resp.json()["email"] == email


def test_logout_revokes_token(auth_cleanup) -> None:
    emails, jtis = auth_cleanup
    email = _unique_email("logout")
    emails.append(email)

    client.post(
        "/api/v1/auth/register",
        json={"email": email, "full_name": "Dev Chen", "password": "HarnessCheck88"},
    )
    login_resp = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "HarnessCheck88"},
    )
    token = login_resp.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Token works before logout
    assert client.get("/api/v1/auth/me", headers=headers).status_code == 200

    # Logout revokes token jti
    logout_resp = client.post("/api/v1/auth/logout", headers=headers)
    assert logout_resp.status_code == 200

    # Capture jti for cleanup
    from app.core.security import decode_access_token

    jtis.append(decode_access_token(token)["jti"])

    # Same token is now rejected with 401
    after_resp = client.get("/api/v1/auth/me", headers=headers)
    assert after_resp.status_code == 401
    assert "revoked" in after_resp.json()["detail"].lower()


def test_rbac_role_restrictions_across_all_four_roles(auth_cleanup) -> None:
    emails, _ = auth_cleanup
    owner_email = _unique_email("owner")
    admin_email = _unique_email("admin")
    mgr_email = _unique_email("manager")
    emp_email = _unique_email("employee")
    emails.extend([owner_email, admin_email, mgr_email, emp_email])

    with SessionLocal() as db:
        users = [
            User(
                email=owner_email,
                full_name="Factory Owner",
                hashed_password=hash_password("OwnerPass123"),
                role=UserRole.OWNER,
            ),
            User(
                email=admin_email,
                full_name="System Admin",
                hashed_password=hash_password("AdminPass123"),
                role=UserRole.ADMINISTRATOR,
            ),
            User(
                email=mgr_email,
                full_name="Shift Manager",
                hashed_password=hash_password("ManagerPass123"),
                role=UserRole.MANAGER,
            ),
            User(
                email=emp_email,
                full_name="Line Operator",
                hashed_password=hash_password("EmployeePass123"),
                role=UserRole.EMPLOYEE,
            ),
        ]
        db.add_all(users)
        db.commit()
        for u in users:
            db.refresh(u)
        emp_id = str(users[3].id)

    def _login(em: str, pw: str) -> dict[str, str]:
        res = client.post("/api/v1/auth/login", json={"email": em, "password": pw})
        assert res.status_code == 200
        return {"Authorization": f"Bearer {res.json()['access_token']}"}

    owner_hdr = _login(owner_email, "OwnerPass123")
    admin_hdr = _login(admin_email, "AdminPass123")
    mgr_hdr = _login(mgr_email, "ManagerPass123")
    emp_hdr = _login(emp_email, "EmployeePass123")

    # Employee blocked from supervisor & admin routes (403)
    assert client.get("/api/v1/auth/supervisor-check", headers=emp_hdr).status_code == 403
    assert client.get("/api/v1/auth/users", headers=emp_hdr).status_code == 403
    assert (
        client.patch(
            f"/api/v1/auth/users/{emp_id}/role",
            headers=emp_hdr,
            json={"role": "Manager"},
        ).status_code
        == 403
    )

    # Manager allowed on supervisor-check (200) but blocked from admin /users (403)
    assert client.get("/api/v1/auth/supervisor-check", headers=mgr_hdr).status_code == 200
    assert client.get("/api/v1/auth/users", headers=mgr_hdr).status_code == 403

    # Administrator allowed on /users (200) and promoting Employee -> Manager (200),
    # but blocked from assigning Owner role (403)
    assert client.get("/api/v1/auth/users", headers=admin_hdr).status_code == 200
    promote_mgr = client.patch(
        f"/api/v1/auth/users/{emp_id}/role",
        headers=admin_hdr,
        json={"role": "Manager"},
    )
    assert promote_mgr.status_code == 200
    assert promote_mgr.json()["role"] == "Manager"

    escalate_owner = client.patch(
        f"/api/v1/auth/users/{emp_id}/role",
        headers=admin_hdr,
        json={"role": "Owner"},
    )
    assert escalate_owner.status_code == 403

    # Owner allowed to promote to Owner (200)
    owner_grant = client.patch(
        f"/api/v1/auth/users/{emp_id}/role",
        headers=owner_hdr,
        json={"role": "Owner"},
    )
    assert owner_grant.status_code == 200
    assert owner_grant.json()["role"] == "Owner"
