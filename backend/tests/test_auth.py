from datetime import timedelta
import uuid

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import delete

from app.core.security import create_access_token, decode_access_token, hash_password
from app.db.session import SessionLocal
from app.main import app
from app.models.user import RevokedToken, User, UserRole

client = TestClient(app)


@pytest.fixture()
def auth_cleanup():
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


def test_public_registration_and_removed_endpoints_disabled(auth_cleanup) -> None:
    """Confirm /auth/register, /auth/users, /knowledge, and /employees are removed."""
    assert (
        client.post(
            "/api/v1/auth/register",
            json={"email": "new@factoryflow-os.com", "full_name": "New User", "password": "Password99"},
        ).status_code
        == 404
    )
    assert client.get("/api/v1/auth/users").status_code == 404
    assert client.get("/api/v1/knowledge/documents").status_code == 404
    assert client.get("/api/v1/employees").status_code == 404


def test_only_manager_and_owner_can_sign_in_and_access_api(auth_cleanup) -> None:
    emails, jtis = auth_cleanup
    owner_email = _unique_email("owner")
    mgr_email = _unique_email("manager")
    emp_email = _unique_email("employee")
    admin_email = _unique_email("admin")
    emails.extend([owner_email, mgr_email, emp_email, admin_email])

    with SessionLocal() as db:
        users = [
            User(email=owner_email, full_name="Owner User", hashed_password=hash_password("Pass1234"), role=UserRole.OWNER),
            User(email=mgr_email, full_name="Manager User", hashed_password=hash_password("Pass1234"), role=UserRole.MANAGER),
            User(email=emp_email, full_name="Employee User", hashed_password=hash_password("Pass1234"), role=UserRole.EMPLOYEE),
            User(email=admin_email, full_name="Admin User", hashed_password=hash_password("Pass1234"), role=UserRole.ADMINISTRATOR),
        ]
        db.add_all(users)
        db.commit()
        for u in users:
            db.refresh(u)
        owner_id, emp_id, admin_id = str(users[0].id), str(users[2].id), str(users[3].id)

    # Employee & Administrator cannot sign in (403)
    assert client.post("/api/v1/auth/login", json={"email": emp_email, "password": "Pass1234"}).status_code == 403
    assert client.post("/api/v1/auth/login", json={"email": admin_email, "password": "Pass1234"}).status_code == 403

    # Pre-minted Employee / Administrator JWTs are also rejected (403)
    emp_tok, _, _ = create_access_token(subject=emp_id, role="Employee", email=emp_email)
    admin_tok, _, _ = create_access_token(subject=admin_id, role="Administrator", email=admin_email)
    assert client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {emp_tok}"}).status_code == 403
    assert client.get("/api/v1/inventory", headers={"Authorization": f"Bearer {emp_tok}"}).status_code == 403
    assert client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {admin_tok}"}).status_code == 403

    # Manager and Owner sign in cleanly (200)
    mgr_login = client.post("/api/v1/auth/login", json={"email": mgr_email, "password": "Pass1234"})
    assert mgr_login.status_code == 200
    assert mgr_login.json()["user"]["role"] == "Manager"

    owner_login = client.post("/api/v1/auth/login", json={"email": owner_email, "password": "Pass1234"})
    assert owner_login.status_code == 200
    owner_tok = owner_login.json()["access_token"]
    assert owner_login.json()["user"]["role"] == "Owner"

    # Invalid password & missing token & expired token -> 401
    assert client.post("/api/v1/auth/login", json={"email": owner_email, "password": "Wrong"}).status_code == 401
    assert client.get("/api/v1/auth/me").status_code == 401
    expired_tok, _, _ = create_access_token(
        subject=owner_id,
        role="Owner",
        email=owner_email,
        expires_delta=timedelta(seconds=-30),
    )
    assert client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {expired_tok}"}).status_code == 401

    # Logout revokes token cleanly
    headers = {"Authorization": f"Bearer {owner_tok}"}
    assert client.get("/api/v1/auth/me", headers=headers).status_code == 200
    assert client.post("/api/v1/auth/logout", headers=headers).status_code == 200
    jtis.append(decode_access_token(owner_tok)["jti"])
    assert client.get("/api/v1/auth/me", headers=headers).status_code == 401
