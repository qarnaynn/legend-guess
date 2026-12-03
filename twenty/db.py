import sqlite3
import threading
from datetime import datetime, timedelta, timezone
from pathlib import Path

from . import settings

_lock = threading.Lock()
_backend = None


def now(**shift) -> str:
    return (datetime.now(timezone.utc) + timedelta(**shift)).isoformat(timespec="microseconds")


def is_postgres(url: str) -> bool:
    return url.startswith(("postgresql://", "postgres://"))


def sqlite_path(url: str) -> str:
    return url.removeprefix("sqlite:///") if url.startswith("sqlite:///") else url


class SQLite:
    duplicate = (sqlite3.IntegrityError,)

    def __init__(self, url: str):
        where = sqlite_path(url)
        if where != ":memory:":
            Path(where).parent.mkdir(parents=True, exist_ok=True)
        self.path = where
        self.lock = threading.Lock()
        self.connection = sqlite3.connect(where, check_same_thread=False, isolation_level=None)
        self.connection.row_factory = sqlite3.Row
        if where != ":memory:":
            self.connection.execute("PRAGMA journal_mode = WAL")
        self.connection.executescript((settings.RESOURCES / "schema.sql").read_text(encoding="utf-8"))
        self.connection.execute("PRAGMA foreign_keys = ON")

    def execute(self, sql: str, args: tuple, fetch: bool):
        with self.lock:
            cursor = self.connection.execute(sql, args)
            return [dict(row) for row in cursor.fetchall()] if fetch else cursor.rowcount

    def close(self):
        self.connection.close()


class Postgres:
    def __init__(self, url: str):
        import psycopg
        from psycopg.rows import dict_row
        from psycopg_pool import ConnectionPool

        self.duplicate = (psycopg.errors.UniqueViolation,)
        self.url = url
        self.pool = ConnectionPool(url, min_size=1, max_size=10, open=True,
                                   kwargs={"autocommit": True, "row_factory": dict_row})
        with self.pool.connection() as connection:
            connection.execute((settings.RESOURCES / "schema_postgres.sql").read_text(encoding="utf-8"))

    def execute(self, sql: str, args: tuple, fetch: bool):
        with self.pool.connection() as connection:
            cursor = connection.execute(sql.replace("?", "%s"), args)
            return cursor.fetchall() if fetch else cursor.rowcount

    def close(self):
        self.pool.close(timeout=1)


def connect(url: str | None = None):
    global _backend
    with _lock:
        if url is not None or _backend is None:
            if _backend is not None:
                _backend.close()
            found = url or settings.database_url()
            _backend = Postgres(found) if is_postgres(found) else SQLite(found)
        return _backend


def close():
    global _backend
    with _lock:
        if _backend is not None:
            _backend.close()
            _backend = None


def backend():
    if _backend is None:
        raise RuntimeError("Call db.connect() first.")
    return _backend


def duplicate_errors() -> tuple:
    return backend().duplicate


def query(sql: str, args: tuple = ()) -> list[dict]:
    return backend().execute(sql, args, True)


def one(sql: str, args: tuple = ()) -> dict | None:
    rows = query(sql, args)
    return rows[0] if rows else None


def run(sql: str, args: tuple = ()) -> int:
    return backend().execute(sql, args, False)
