import secrets
import time

import pytest
from fastapi.testclient import TestClient

from app import main
from app.db import Session, User, engine


def client():
    return TestClient(
        main.app, base_url="https://local/api/v1/", headers={"x-agentops": "1"}
    )


@pytest.fixture(autouse=True)
def reset(monkeypatch):
    main.counts.clear()
    monkeypatch.setattr(main, "demo_only", True)


def credentials():
    return dict(name=secrets.token_hex(8), password=secrets.token_hex(12))


def test_demo_workflow():
    c = client()
    assert c.get("reviews").status_code == 401
    assert c.post("auth/demo").json()["demo"]
    assert len(c.get("reviews").json()) == 3
    assert c.get("reviews").json()[0]["created"].endswith(("Z", "+00:00"))
    assert c.get("evaluation").json()["v2"]["tp"] == 3
    r = c.post("reviews", json={"fixture": "Checkout API"}).json()
    path = f"reviews/{r['id']}"
    for status in ["Approved", "Rejected", "Dismissed", "Pending"]:
        assert (
            c.patch(
                path + "/findings/" + str(r["findings"][0]["id"]),
                json=dict(status=status, note="Check both bounds"),
            ).json()["findings"][0]["status"]
            == status
        )
    assert c.get(path).json()["findings"][0]["note"] == "Check both bounds"
    assert c.get(path).json()["id"] == r["id"]
    assert c.delete(path).is_success and c.get(path).status_code == 404
    assert c.post("logout").is_success and c.get("me").status_code == 401


def test_security_ownership():
    a, b = client(), client()
    for c in [a, b]:
        assert c.post("auth/demo").is_success
    r = a.get("reviews").json()[0]
    path = f"reviews/{r['id']}"
    assert b.get(path).status_code == b.delete(path).status_code == 404
    assert (
        b.patch(
            path + "/findings/" + str(r["findings"][0]["id"]),
            json={"status": "Approved"},
        ).status_code
        == 404
    )
    assert b.post(path + "/publish").status_code == 404


def test_security_demo():
    c = client()
    assert c.post("auth/register", json=credentials()).status_code == 403
    assert c.post("auth/demo").is_success
    for data in [
        dict(code="test"),
        dict(url="file:///"),
        dict(fixture="Profile service", bandit=True),
        dict(mode="External"),
    ]:
        assert c.post("reviews", json=data).status_code == 403
    assert c.post("reviews", json={"code": "a" * 100001}).status_code == 413
    assert c.post("reviews", json={"bad": "private"}).status_code == 422
    assert "private" not in c.post("reviews", json={"bad": "private"}).text


def test_security_request():
    c = client()
    assert (
        c.get("reviews", headers={"origin": "https://other.invalid"}).status_code == 403
    )
    assert TestClient(main.app).post("/api/v1/auth/demo").status_code == 403
    for _ in range(13):
        last = c.post("auth/login", json={})
    assert last.status_code == 429


def test_security_account(monkeypatch):
    monkeypatch.setattr(main, "demo_only", False)
    c = client()
    data = credentials()
    assert c.post("auth/register", json=data).is_success
    assert c.post("auth/register", json=data).status_code == 409
    assert (
        c.post(
            "auth/login", json=data | dict(password=secrets.token_hex(12))
        ).status_code
        == 401
    )
    assert c.post("auth/login", json=data).is_success
    assert c.get("me").json()["name"] == data["name"]
    assert c.post("reviews", json=dict(code="a" * 50000)).status_code == 413
    assert c.post("reviews", json=dict(code="x", mode="External")).status_code == 403
    r = c.post(
        "reviews",
        json=dict(
            code="password = 'private-marker'\n# <script>\nprint('hello')",  # pragma: allowlist secret
            bandit=True,
        ),
    )
    assert r.status_code == 201 and "private-marker" not in r.text
    with Session(engine) as s:
        s.query(User).filter_by(name=data["name"]).update(
            {"expires": int(time.time()) - 2}
        )
        s.commit()
    assert c.get("me").status_code == 401


def test_demo_retention():
    c = client()
    assert c.post("auth/demo").is_success
    token = main.digest(c.cookies.get("session"))
    with Session(engine) as s:
        u = s.query(User).filter_by(token=token).one()
        uid = u.id
        assert s.query(main.Review).filter_by(owner=uid).count() == 3
    assert c.post("logout").is_success
    assert c.post("auth/demo").is_success
    with Session(engine) as s:
        assert not s.query(main.Review).filter_by(owner=uid).count()
        assert s.get(User, uid) is None


def test_busy():
    c = client()
    c.post("auth/demo")
    with main.jobs:
        assert c.post("reviews", json={}).status_code == 503
