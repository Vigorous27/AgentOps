import httpx
import pytest
from fastapi import HTTPException

from app.github import patch, pull

url = "https://github.com/sample/project/pull/2"


def test_hunks():
    assert patch("@@ -3,2 +8,2 @@\n x\n-y\n+z\n@@ -20 +40 @@\n+p") == (
        {9: "z", 40: "p"},
        {4: "y"},
    )


@pytest.mark.parametrize(
    "url",
    [
        "http://localhost",
        "https://github.com/../a/pull/1",
        url + "?next=test",
        url + "#x",
    ],
)
def test_destinations(url):
    with pytest.raises(HTTPException):
        pull(url)


@pytest.mark.parametrize("status", [200, 401, 403, 404, 429, 302, 500, 0])
def test_transport(monkeypatch, status):
    def send(self, request, **kw):
        assert request.url.host == "api.github.com"
        if not status:
            raise httpx.ReadTimeout("timeout")
        data = dict(head=dict(sha="abc"), state="closed", changed_files=11)
        if request.url.path.endswith("files"):
            data = (
                [
                    dict(
                        filename="a.py",
                        status="renamed",
                        patch="@@ -1 +4 @@\n+x",
                        additions=1,
                        deletions=0,
                    )
                ]
                if request.url.params["page"] == "2"
                else [dict(filename="x.png")] * 10
            )
        return httpx.Response(status, json=data, request=request)

    monkeypatch.setattr(httpx.Client, "send", send)
    if status == 200:
        files, m = pull(url)
        assert files == {"a.py": {4: "x"}} and len(m["notes"]) == 10
    else:
        with pytest.raises(HTTPException):
            pull(url)
