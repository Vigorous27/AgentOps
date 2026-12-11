import httpx
import pytest

from app.ai import Compatible, Mock, review
from app.evaluation import evaluate, ratio

files = {
    "test.py": {2: "eval(x)", 3: "password = 'synthetic'"}  # pragma: allowlist secret
}


@pytest.mark.parametrize(
    "change",
    ["file", "line", "severity", "json", "empty", "missing", "ok", "timeout", "rate"],
)
def test_validation(monkeypatch, change):
    for k, v in dict(
        AI_ENDPOINT="https://example.invalid",
        AI_MODEL="test",
        AI_KEY="test",
        AI_RETRIES="0",
    ).items():
        monkeypatch.setenv(k, v)

    def post(url, json, **kw):
        assert "synthetic" not in str(json)
        if change == "timeout":
            raise httpx.ReadTimeout("timeout")
        raw = Mock().generate(files, "v2")[0]
        raw = {
            "file": raw.replace("test.py", "absent.py"),
            "line": raw.replace('"line":2', '"line":1'),
            "severity": raw.replace("High", "Unknown"),
            "json": "{",
            "empty": "",
            "missing": "{}",
        }.get(change, raw)
        return httpx.Response(
            429 if change == "rate" else 200,
            request=httpx.Request("POST", url),
            json={
                "choices": [{"message": {"content": raw}}],
                "usage": {"total_tokens": 30},
            },
        )

    monkeypatch.setattr(httpx, "post", post)
    items, info = review(Compatible(), files)
    assert info["invalid"] == (change != "ok")
    if items:
        assert info["usage"]["total_tokens"] == 30


def test_metrics():
    assert (
        ratio(0, 0) is None and evaluate("v2")["tp"] == 3 and evaluate("v1")["fn"] == 7
    )
