"""SQLite connection management with PostgreSQL-style SQL compatibility."""

import sqlite3
from contextlib import contextmanager
from typing import Any, Generator, Iterable, Optional

from config.settings import Settings
from utils.sql_adapter import adapt_sql

_connection: Optional[sqlite3.Connection] = None


class DbCursor:
    """Cursor that adapts %s placeholders and common PG syntax for SQLite."""

    def __init__(self, cursor: sqlite3.Cursor) -> None:
        self._cursor = cursor
        self.lastrowid = cursor.lastrowid

    def execute(self, sql: str, params: Optional[Iterable[Any]] = None):
        self._cursor.execute(adapt_sql(sql), params or [])
        self.lastrowid = self._cursor.lastrowid
        return self

    def executemany(self, sql: str, params_list: Iterable[Iterable[Any]]):
        self._cursor.executemany(adapt_sql(sql), params_list)
        return self

    def fetchone(self):
        return self._cursor.fetchone()

    def fetchall(self):
        return self._cursor.fetchall()

    def close(self) -> None:
        self._cursor.close()


class DbConnection:
    """Thin wrapper around sqlite3.Connection.

    ``close()`` is intentionally a no-op for the shared app connection.
    Legacy view code calls ``conn.close()`` after every query; closing the
    singleton would break all later menu navigation.
    """

    def __init__(self, conn: sqlite3.Connection, *, managed: bool = True) -> None:
        self._conn = conn
        self._managed = managed

    def cursor(self) -> DbCursor:
        return DbCursor(self._conn.cursor())

    def commit(self) -> None:
        self._conn.commit()

    def rollback(self) -> None:
        self._conn.rollback()

    def close(self) -> None:
        if not self._managed:
            self._conn.close()


class DatabaseConnection:
    """Provides SQLite connections for the offline HMS datastore."""

    def __init__(self, db_path=None) -> None:
        Settings.ensure_data_dir()
        self.db_path = db_path or Settings.database_path

    def connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    @contextmanager
    def session(self) -> Generator[sqlite3.Connection, None, None]:
        conn = self.connect()
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()


def _open_connection() -> sqlite3.Connection:
    db = DatabaseConnection()
    Settings.ensure_data_dir()
    return db.connect()


def _connection_is_usable(conn: sqlite3.Connection) -> bool:
    try:
        conn.execute("SELECT 1")
        return True
    except sqlite3.ProgrammingError:
        return False


def get_conn() -> Optional[DbConnection]:
    """Return the shared database connection (compatible with legacy module API)."""
    global _connection
    try:
        if _connection is None or not _connection_is_usable(_connection):
            _connection = _open_connection()
        return DbConnection(_connection)
    except Exception:
        return None


def close_conn() -> None:
    global _connection
    if _connection is not None:
        try:
            _connection.close()
        except Exception:
            pass
        _connection = None


def reset_conn() -> None:
    """Close and clear cached connection (e.g. after logout)."""
    close_conn()
