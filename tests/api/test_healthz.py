from fastapi.testclient import TestClient


def test_healthz_returns_ok(client: TestClient) -> None:
    """GET /healthz returns 200 and {"status": "ok"}."""
    response = client.get("/healthz")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
