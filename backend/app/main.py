import hashlib
import os
import secrets
import threading
import time
from collections import defaultdict
from typing import Literal

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import APIRouter, Depends, FastAPI, HTTPException, Query, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from .analysis import redact
from .db import Evaluation, Event, Finding, Review, User, engine, session
from .evaluation import evaluate, prompts
from .service import Submission, run, samples, serialize

app = FastAPI(title="AgentOps")
api = APIRouter(prefix="/api/v1")
demo_only = os.getenv("DEMO_ONLY", "1") != "0"
secure = os.getenv("HTTPS_ONLY", "1") != "0"
hasher = PasswordHasher()
jobs = threading.BoundedSemaphore(1)
counts = defaultdict(int)
window = 0


def fail(status, message):
    return JSONResponse({"detail": message}, status_code=status)


@app.exception_handler(RequestValidationError)
async def invalid(request, exc):
    return fail(422, "Invalid input. Check the required fields.")


@app.exception_handler(SQLAlchemyError)
async def database_error(request, exc):
    return fail(503, "Storage unavailable")


@app.middleware("http")
async def protect(request: Request, call_next):
    global window
    if request.url.path.startswith("/api/"):
        if request.method != "GET" and request.headers.get("x-agentops") != "1":
            return fail(403, "Missing request header")
        origin = request.headers.get("origin")
        if origin and origin != os.getenv("APP_ORIGIN", "http://localhost:5173"):
            return fail(403, "Origin denied")
        tick = int(time.time()) // 60
        if tick != window:
            counts.clear()
            window = tick
        tier = (
            "auth"
            if "/auth/" in request.url.path
            else "review"
            if request.method == "POST"
            else "read"
        )
        key = (request.client.host if request.client else "", tier)
        counts[key] += 1
        if counts[key] > {"auth": 12, "review": 15, "read": 180}[tier]:
            return fail(429, "Wait a minute and retry")
        if request.method in ("POST", "PATCH"):
            size = 0
            chunks = []
            async for chunk in request.stream():
                size += len(chunk)
                if size > 100000:
                    return fail(413, "Request too large")
                chunks.append(chunk)
            request._body = b"".join(chunks)
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/ready")
def ready():
    with engine.connect() as c:
        c.execute(text("select id from reviews limit 1"))
    return health()


def digest(token):
    return hashlib.sha256(token.encode()).hexdigest()


def current(request: Request, s=Depends(session)):
    u = (
        s.query(User)
        .filter(
            User.token == digest(request.cookies.get("session", "")),
            User.expires > time.time(),
        )
        .first()
    )
    if not u or (demo_only and u.password):
        raise HTTPException(401, "Sign in again")
    return u


def profile(u):
    return dict(
        name="Demo workspace" if not u.password else u.name, demo=not u.password
    )


class Login(BaseModel):
    name: str = Field(pattern=r"^[a-zA-Z0-9_-]{3,40}$")
    password: str = Field(min_length=12, max_length=128)


def issue(s, u, response):
    token = secrets.token_urlsafe(32)
    u.token = digest(token)
    u.expires = int(time.time()) + 7200
    s.add(u)
    try:
        s.commit()
    except IntegrityError:
        raise HTTPException(409, "Account unavailable")
    response.set_cookie(
        "session", token, max_age=7200, secure=secure, httponly=True, samesite="strict"
    )
    return profile(u)


@api.get("/config")
def config():
    return dict(
        demoOnly=demo_only,
        samples=samples,
        ai=not demo_only and os.getenv("ALLOW_AI") == "1",
    )


@api.post("/auth/demo")
def demo(response: Response, s=Depends(session)):
    u = User(name="demo." + secrets.token_hex(16))
    s.add(u)
    s.flush()
    # Bound cleanup work per visit. Never sweep registered accounts.
    expired = [
        uid
        for (uid,) in s.query(User.id)
        .filter(User.password.is_(None), User.expires <= time.time())
        .limit(5)
    ]
    if expired:
        reviews = s.query(Review.id).filter(Review.owner.in_(expired))
        for model in (Finding, Event):
            s.query(model).filter(model.review.in_(reviews)).delete(
                synchronize_session=False
            )
        s.query(Review).filter(Review.owner.in_(expired)).delete(
            synchronize_session=False
        )
        s.query(User).filter(User.id.in_(expired)).delete(synchronize_session=False)
    for name in list(samples)[:3]:
        run(s, u, Submission(fixture=name))
    return issue(s, u, response)


@api.post("/auth/{action}")
def login(
    action: Literal["register", "login"],
    body: Login,
    response: Response,
    s=Depends(session),
):
    if demo_only:
        raise HTTPException(403, "Demo only")
    if not jobs.acquire(False):
        raise HTTPException(503, "Busy. Retry shortly.")
    try:
        if action == "register":
            u = User(name=body.name, password=hasher.hash(body.password))
        else:
            u = s.query(User).filter_by(name=body.name).first()
            try:
                if not u or not hasher.verify(u.password, body.password):
                    raise HTTPException(401, "Invalid credentials")
            except VerifyMismatchError:
                raise HTTPException(401, "Invalid credentials")
        return issue(s, u, response)
    finally:
        jobs.release()


@api.get("/me")
def me(u=Depends(current)):
    return profile(u)


@api.post("/logout")
def logout(response: Response, u=Depends(current), s=Depends(session)):
    u.token = None
    u.expires = 0
    s.commit()
    response.delete_cookie("session")
    return {"ok": True}


def owned(s, u, rid):
    r = s.query(Review).filter_by(owner=u.id, id=rid).first()
    if not r:
        raise HTTPException(404, "Review unavailable")
    return r


@api.post("/reviews", status_code=201)
def create(body: Submission, u=Depends(current), s=Depends(session)):
    if not jobs.acquire(False):
        raise HTTPException(503, "Analysis busy. Retry shortly.")
    try:
        if s.query(Review).filter_by(owner=u.id).count() >= 50:
            raise HTTPException(409, "Delete a review first (50 maximum)")
        r = run(s, u, body)
        s.commit()
        return serialize(r)
    finally:
        jobs.release()


@api.get("/reviews")
def history(
    offset: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=50),
    search: str = "",
    u=Depends(current),
    s=Depends(session),
):
    return [
        serialize(r)
        for r in s.query(Review)
        .filter(Review.owner == u.id, Review.name.icontains(search, autoescape=True))
        .order_by(Review.id.desc())
        .offset(offset)
        .limit(limit)
    ]


@api.get("/reviews/{rid}")
def detail(rid: int, u=Depends(current), s=Depends(session)):
    return serialize(owned(s, u, rid))


@api.delete("/reviews/{rid}")
def delete(rid: int, u=Depends(current), s=Depends(session)):
    s.delete(owned(s, u, rid))
    s.commit()
    return {"ok": True}


class Decision(BaseModel):
    note: str | None = Field(None, max_length=400)
    status: Literal["Approved", "Rejected", "Dismissed", "Pending"]


@api.patch("/reviews/{rid}/findings/{fid}")
def decide(rid: int, fid: int, body: Decision, u=Depends(current), s=Depends(session)):
    r = owned(s, u, rid)
    for f in r.findings:
        if f.id == fid:
            f.status = body.status
            if body.note is not None:
                f.data = {**f.data, "note": redact(body.note.strip())}
            s.add(Event(review=rid, actor=u.id, action=f"{fid} {f.status}"))
            s.commit()
            return serialize(r)
    raise HTTPException(404, "Finding unavailable")


@api.get("/evaluation")
def metrics(u=Depends(current), s=Depends(session)):
    result = {}
    for version in prompts:
        row = (
            s.query(Evaluation)
            .filter_by(version=version, model="mock")
            .order_by(Evaluation.id.desc())
            .first()
        )
        result[version] = row.metrics if row else evaluate(version)
    return result


app.include_router(api)
