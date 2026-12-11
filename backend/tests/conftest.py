"""Never use the development database for tests."""

import os
import tempfile
from pathlib import Path

from alembic import command
from alembic.config import Config

directory = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
os.environ["DATABASE_URL"] = os.getenv(
    "TEST_DATABASE_URL", "sqlite:///" + (Path(directory.name) / "test.db").as_posix()
)
command.upgrade(Config("alembic.ini"), "head")
