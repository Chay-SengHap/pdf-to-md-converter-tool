from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_contract():
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_health_is_documented():
    schema = client.get("/openapi.json").json()
    assert "/api/v1/health" in schema["paths"]


def test_cors_allows_local_frontend_and_rejects_other_origins():
    allowed = client.get("/api/v1/health", headers={"Origin": "http://localhost:3000"})
    assert allowed.headers["access-control-allow-origin"] == "http://localhost:3000"
    rejected = client.get(
        "/api/v1/health", headers={"Origin": "https://untrusted.example"}
    )
    assert "access-control-allow-origin" not in rejected.headers
