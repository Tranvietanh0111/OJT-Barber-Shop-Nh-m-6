from urllib.parse import urlparse

import pymysql
from sqlalchemy import create_engine, text
from sqlalchemy.orm import declarative_base, sessionmaker

from app.core.config import settings

Base = declarative_base()

DB_BACKEND = "uninitialized"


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
    """Connect only to the database configured by DATABASE_URL; never silently change backends."""
    global DB_BACKEND
    url = settings.DATABASE_URL
    if url.startswith("sqlite"):
        DB_BACKEND = "sqlite"
        return create_engine(url, connect_args={"check_same_thread": False})

    if url.startswith("mysql"):
        _ensure_mysql_database(url)
        primary = create_engine(
            url,
            pool_pre_ping=True,
            connect_args={"connect_timeout": 2, "charset": "utf8mb4"},
        )
        with primary.connect() as conn:
            conn.execute(text("SELECT 1"))
        DB_BACKEND = "mysql"
        return primary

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
