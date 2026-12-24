from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_endpoint_connects_to_postgres_and_pgvector() -> None:
    """Verify /api/v1/health succeeds and confirms PostgreSQL + pgvector readiness."""
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["service"] == "FactoryFlow OS"
    assert data["database"] == "connected"
    assert data["pgvector"] is True
