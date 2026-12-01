from pathlib import Path
from urllib.parse import urlparse

import pymysql
from sqlalchemy import create_engine, text
from sqlalchemy.orm import declarative_base, sessionmaker

from app.core.config import settings

Base = declarative_base()

_LOCAL_SQLITE_PATH = Path(__file__).resolve().parents[2] / "barberhub_local.db"
_LOCAL_SQLITE_URL = f"sqlite:///{_LOCAL_SQLITE_PATH.as_posix()}"

DB_BACKEND = "sqlite"


def _ensure_mysql_database(url: str) -> None:
    """Tự động tạo database (VD: barberhub) trên MySQL nếu chưa tồn tại."""
    parsed = urlparse(url.replace("mysql+pymysql://", "http://", 1))
    db_name = (parsed.path or "").lstrip("/")
    if not db_name:
        return
    conn = pymysql.connect(
        host=parsed.hostname or "127.0.0.1",
        port=parsed.port or 3306,
        user=parsed.username or "root",
        password=parsed.password or "",
        connect_timeout=2,
        charset="utf8mb4",
    )
    try:
        with conn.cursor() as cur:
            cur.execute(
                f"CREATE DATABASE IF NOT EXISTS `{db_name}` "
                "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
            )
        conn.commit()
    finally:
        conn.close()


def _build_engine():
    """Ưu tiên kết nối MySQL theo DATABASE_URL; nếu MySQL chưa cấu hình đúng mật khẩu/chưa bật sẽ fallback SQLite."""
    global DB_BACKEND
    url = settings.DATABASE_URL
    if url.startswith("sqlite"):
        DB_BACKEND = "sqlite"
        return create_engine(url, connect_args={"check_same_thread": False})

    if url.startswith("mysql"):
        try:
            _ensure_mysql_database(url)
            primary = create_engine(url, pool_pre_ping=True, connect_args={"connect_timeout": 2})
            with primary.connect() as conn:
                conn.execute(text("SELECT 1"))
            DB_BACKEND = "mysql"
            return primary
        except Exception as exc:
            print(f"[DB] Chưa kết nối được MySQL ({exc}). Tạm dùng SQLite cục bộ: {_LOCAL_SQLITE_PATH.name}")
            DB_BACKEND = "sqlite"
            return create_engine(_LOCAL_SQLITE_URL, connect_args={"check_same_thread": False})

    primary = create_engine(url, pool_pre_ping=True)
    DB_BACKEND = "other"
    return primary


engine = _build_engine()
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
