import secrets

import httpx
import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError

from app import github, main
from app.db import Session, User, engine
from app.service import Submission, run, serialize

url = "https://github.com/study/demo/pull/7"


@pytest.mark.parametrize(
    "case",
    [
        "empty",
        "deleted",
        "truncated",
        "normal",
        "changed",
        "../bad.py",
        "x;echo.py",
        "many",
    ],
)
def test_review_pipeline(case, monkeypatch):
    calls = []

    def send(self, request, **kwargs):
        calls.append(request.url)
        meta = dict(
            head=dict(sha="b" if case == "changed" and len(calls) > 1 else "a"),
            state="closed",
            merged=True,
            changed_files={"empty": 0, "many": 99}.get(case, 1),
        )
        data = [
            dict(
                filename=case if case.endswith(".py") else "room.py",
                status="removed" if case == "deleted" else "modified",
                patch="@@ -7,1 +7,2 @@\n capacity=5\n+seats=int(input())",
                additions=2 if case == "truncated" else 1,
                deletions=0,
            )
        ]
        return httpx.Response(
            200,
            json=data if request.url.path.endswith("files") else meta,
            request=request,
        )

    monkeypatch.setattr(httpx.Client, "send", send)
    if case in ["empty", "deleted", "truncated"]:
        files, info = github.pull(url)
        assert not files and info["state"] == "merged"
        if case != "empty":
            assert info["notes"]
    elif case == "normal":
        with Session(engine) as s:
            u = User(name=secrets.token_hex(12), password="disabled")
            s.add(u)
            s.flush()
            result = serialize(run(s, u, Submission(url=url)))
            assert result["info"]["changes"][0]["added"] == [8]
            assert result["findings"][0]["line"] == 8
            assert result["findings"][0]["sources"] == ["Rules", "Mock"]
    else:
        with pytest.raises(HTTPException) as error:
            github.pull(url)
        assert error.value.status_code == {"many": 413, "changed": 409}.get(case, 422)


def test_db_failure(monkeypatch):
    def unavailable():
        raise OperationalError("internal", {}, Exception("hidden"))

    monkeypatch.setattr(main.engine, "connect", unavailable)
    response = TestClient(main.app).get("/ready")
    assert response.status_code == 503 and "hidden" not in response.text
