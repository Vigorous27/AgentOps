"""Single-origin, demo-only entry point for the hosted image."""

import os

import uvicorn
from alembic import command
from alembic.config import Config
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles


def serve():
    url = os.environ["DATABASE_URL"]
    if not url.startswith(("postgresql://", "postgresql+psycopg://")) or not os.environ[
        "APP_ORIGIN"
    ].startswith("https://"):
        raise RuntimeError("PostgreSQL and HTTPS are required")
    os.environ.update(
        DATABASE_URL=url.replace("postgresql://", "postgresql+psycopg://", 1),
        DEMO_ONLY="1",
        HTTPS_ONLY="1",
        ALLOW_AI="0",
    )
    from app.main import app

    command.upgrade(Config("alembic.ini"), "head")
    app.mount("/assets", StaticFiles(directory="public/assets"))

    @app.get("/", include_in_schema=False)
    @app.get("/new", include_in_schema=False)
    @app.get("/history", include_in_schema=False)
    @app.get("/evaluation", include_in_schema=False)
    @app.get("/review/{rid}", include_in_schema=False)
    def index():
        return FileResponse(
            "public/index.html",
            headers={
                "Content-Security-Policy": "default-src 'self'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'"
            },
        )

    uvicorn.run(
        app,
        host="0.0.0.0",
        port=int(os.getenv("PORT", "8000")),
        proxy_headers=False,
        access_log=False,
    )


if __name__ == "__main__":
    serve()
