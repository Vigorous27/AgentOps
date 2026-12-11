from fastapi.testclient import TestClient

from app.main import app


def test_health():
    for path in ["/health", "/ready", "/docs", "/openapi.json"]:
        assert TestClient(app).get(path).status_code == 200
