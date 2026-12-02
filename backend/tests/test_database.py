import pytest

from app.core import database


def test_mysql_connection_error_does_not_fall_back_to_sqlite(monkeypatch):
    monkeypatch.setattr(
        database.settings,
        "DATABASE_URL",
        "mysql+pymysql://user:password@localhost:3306/barberhub",
    )

    def fail_mysql_connection(_url):
        raise ConnectionError("MySQL is unavailable")

    monkeypatch.setattr(database, "_ensure_mysql_database", fail_mysql_connection)

    with pytest.raises(ConnectionError, match="MySQL is unavailable"):
        database._build_engine()
