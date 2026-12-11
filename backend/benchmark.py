"""Small synthetic benchmark. Run from backend with dev dependencies."""

import os
import statistics
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path


def measure():
    from alembic import command
    from alembic.config import Config

    command.upgrade(Config("alembic.ini"), "head")
    import secrets

    from fastapi.testclient import TestClient

    from app.analysis import static
    from app.db import engine
    from app.main import app

    c = TestClient(app, base_url="https://local/api/v1/", headers={"x-agentops": "1"})
    assert c.post(
        "auth/register", json={"name": "bench", "password": secrets.token_hex(12)}
    ).is_success

    def submit(code):
        t = time.perf_counter()
        r = c.post("reviews", json={"mode": "Rules", "code": code})
        return (
            r.status_code,
            round(1000 * (time.perf_counter() - t), 2),
            r.json().get("info", {}).get("ms"),
        )

    for label, code in [
        ("small", "n=int(input())"),
        ("large", ("x=1" + " " * 36 + "\n") * 1200),
    ]:
        samples = [submit(code) for _ in range(3)]
        print(label, samples, "median ms", statistics.median(v[1] for v in samples))
    with ThreadPoolExecutor(max_workers=2) as pool:
        print("two concurrent requests", list(pool.map(submit, ["x=1\n" * 1200] * 2)))
    t = time.perf_counter()
    notes = []
    results = static({"sample.py": {1: "eval(x)"}}, "Bandit", notes)
    print(
        "Bandit ms",
        round((time.perf_counter() - t) * 1000, 2),
        "findings",
        len(results),
        notes,
    )
    engine.dispose()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        os.environ.update(
            DEMO_ONLY="0",
            DATABASE_URL="sqlite:///" + (Path(tmp) / "bench.db").as_posix(),
        )
        measure()
