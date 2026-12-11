from fastapi import FastAPI, HTTPException
from sqlalchemy import text

from .db import engine

app = FastAPI(title="AgentOps")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/ready")
def ready():
    try:
        with engine.connect() as c:
            c.execute(text("select id from reviews limit 1"))
    except Exception:
        raise HTTPException(503, "Storage unavailable")
    return health()
