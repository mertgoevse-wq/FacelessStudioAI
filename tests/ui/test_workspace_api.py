from fastapi.testclient import TestClient

from scripts.providers.entry import build_app


def test_studio_api_endpoints():
    app = build_app(db_path=":memory:")
    client = TestClient(app)

    response = client.get("/api/studio/status")
    assert response.headers["cache-control"] == "no-store"
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "online"
    assert "version" in data
