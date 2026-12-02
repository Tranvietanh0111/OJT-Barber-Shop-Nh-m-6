import os
import sys
import tempfile
from pathlib import Path

_TEST_DB_PATH = Path(tempfile.gettempdir()) / f"barberhub_tests_{os.getpid()}.db"
os.environ["DATABASE_URL"] = f"sqlite:///{_TEST_DB_PATH.as_posix()}"


def pytest_sessionfinish(session, exitstatus):
    database = sys.modules.get("app.core.database")
    if database is not None:
        database.engine.dispose()
    if _TEST_DB_PATH.exists():
        _TEST_DB_PATH.unlink()
