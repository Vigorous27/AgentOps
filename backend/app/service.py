import os
import time
from datetime import timezone
from typing import Literal

from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field

from . import ai, github
from .analysis import aggregate, builtin, static
from .db import Event, Finding, Repo, Review, now

samples = {
    "Checkout API": "password = 'sample-only'\nlimit = int(input())\nDEBUG = True\ntry:\n    process(limit)\nexcept Exception:\n    pass",
    "Report worker": "import hashlib\ndigest = hashlib.md5(data)\nlimit = int(input())",
    "Study room booking": "capacity = 6\nseats = int(input())\nif seats <= capacity:\n    reserve(seats)",
    "Clean module": "def total(values):\n    return sum(values)",
}


class Submission(BaseModel):
    model_config = ConfigDict(extra="forbid")
    fixture: str = ""
    url: str = Field(default="", max_length=400)
    code: str = ""
    mode: Literal["Rules", "Mock", "External"] = "Mock"
    bandit: bool = False
    semgrep: bool = False
    consent: bool = False


def run(s, user, body):
    started = now()
    start = time.perf_counter()
    demo = user.password is None
    if demo and (
        body.code or body.url or body.mode == "External" or body.bandit or body.semgrep
    ):
        raise HTTPException(403, "Demo supports local fixtures only")
    if sum(bool(x) for x in [body.code, body.fixture, body.url]) != 1:
        raise HTTPException(422, "Choose one input")
    if body.mode == "External" and (not body.consent or os.getenv("ALLOW_AI") != "1"):
        raise HTTPException(403, "External AI requires opt-in")
    info = {"notes": []}
    repo = None
    if body.url:
        files, info = github.pull(body.url)
        name = info["slug"] + " #" + info["number"]
        info["notes"].append(
            "Only added Python lines reviewed. Static tools see isolated fragments and may miss context."
        )
        repo = s.query(Repo).filter_by(slug=info["slug"]).first() or Repo(
            slug=info["slug"]
        )
        s.add(repo)
        s.flush()
    else:
        code = samples.get(body.fixture, body.code)
        if not code.strip() or "\0" in code:
            raise HTTPException(422, "Select a sample or enter Python")
        if len(code.encode()) > github.LIMIT or len(code.splitlines()) > github.LINES:
            raise HTTPException(413, "Sample too large")
        name = body.fixture or "Python sample"
        files = {
            name.lower().replace(" ", "_") + ".py": dict(
                enumerate(code.splitlines(), 1)
            )
        }
    groups = {"Rules": list(builtin(files))}
    for tool, enabled in [("Bandit", body.bandit), ("Semgrep", body.semgrep)]:
        if enabled:
            groups[tool] = static(files, tool, info["notes"])
    if body.mode != "Rules":
        groups[body.mode], info["ai"] = ai.review(
            ai.Mock() if body.mode == "Mock" else ai.Compatible(), files
        )
        if info["ai"]["invalid"]:
            info["notes"].append("AI unavailable or invalid. Kept local findings.")
    rows = aggregate(groups, files)
    if len(rows) > 150:
        info["notes"].append("Showing the first 150 matches")
    info.update(
        mode=body.mode,
        ms=round((time.perf_counter() - start) * 1000, 2),
        engines=list(groups),
    )
    r = Review(
        owner=user.id,
        name=name,
        repo=repo.id if repo else None,
        info=info,
        created=started,
        completed=now(),
        findings=[Finding(fingerprint=k, data=v) for k, v in rows[:150]],
        events=[Event(actor=user.id, action="created")],
    )
    s.add(r)
    s.flush()
    return r


def serialize(r):
    return dict(
        id=r.id,
        name=r.name,
        created=r.created
        if r.created.tzinfo
        else r.created.replace(tzinfo=timezone.utc),
        info=r.info,
        status="Needs review"
        if any(f.status == "Pending" for f in r.findings)
        else "Reviewed",
        findings=[dict(id=f.id, status=f.status, **f.data) for f in r.findings],
    )
