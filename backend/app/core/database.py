from pathlib import Path
from sqlalchemy import create_engine, text
from sqlalchemy.orm import declarative_base, sessionmaker

from app.core.config import settings

Base = declarative_base()

_LOCAL_SQLITE_PATH = Path(__file__).resolve().parents[2] / "barberhub_local.db"
_LOCAL_SQLITE_URL = f"sqlite:///{_LOCAL_SQLITE_PATH.as_posix()}"


def _build_engine():
    """Ưu tiên kết nối DATABASE_URL (MySQL); nếu MySQL chưa bật sẽ tự chuyển sang SQLite cục bộ để dev/test chạy ổn định."""
    url = settings.DATABASE_URL
    if url.startswith("sqlite"):
        return create_engine(url, connect_args={"check_same_thread": False})

    connect_args = {"connect_timeout": 2} if url.startswith("mysql") else {}
    primary = create_engine(url, pool_pre_ping=True, connect_args=connect_args)
    try:
        with primary.connect() as conn:
            conn.execute(text("SELECT 1"))
        return primary
    except Exception:
        primary.dispose()
        return create_engine(_LOCAL_SQLITE_URL, connect_args={"check_same_thread": False})


engine = _build_engine()
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
