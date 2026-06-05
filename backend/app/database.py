import re
import logging
from contextlib import contextmanager

try:
    import pyodbc
except ImportError:
    pyodbc = None

import psycopg2
import pymongo
import pymongo.database

from app.config import settings

logger = logging.getLogger(__name__)

_CONN_TIMEOUT = 5


def _adapt_query(query: str, dialect: str) -> str:
    if dialect == "sqlserver":
        return query
    query = re.sub(r'\bISNULL\s*\(', 'COALESCE(', query, flags=re.IGNORECASE)
    query = re.sub(r'\bGETDATE\s*\(\s*\)', 'CURRENT_TIMESTAMP', query, flags=re.IGNORECASE)
    query = re.sub(r'\bis_active\s*=\s*1\b', 'is_active=TRUE', query, flags=re.IGNORECASE)
    query = re.sub(r'\bis_active\s*=\s*0\b', 'is_active=FALSE', query, flags=re.IGNORECASE)
    m = re.search(r'\bSELECT\s+TOP\s+(\d+)\b', query, flags=re.IGNORECASE)
    if m:
        n = m.group(1)
        query = query[:m.start()] + 'SELECT' + query[m.end():]
        query = query.rstrip().rstrip(';') + f' LIMIT {n}'
    return query


class _Row:
    __slots__ = ("_values", "_cols")

    def __init__(self, values, description):
        self._values = list(values)
        self._cols = {d[0]: i for i, d in enumerate(description)}

    def __getattr__(self, name):
        try:
            return self._values[self._cols[name]]
        except KeyError:
            raise AttributeError(name)

    def __getitem__(self, key):
        if isinstance(key, int):
            return self._values[key]
        return self._values[self._cols[key]]

    def __iter__(self):
        return iter(self._values)

    def __bool__(self):
        return True


class _UnifiedCursor:
    def __init__(self, cursor, dialect: str):
        self._c = cursor
        self._dialect = dialect
        self._desc = None

    def execute(self, query: str, params=None):
        query = _adapt_query(query, self._dialect)
        if self._dialect != "sqlserver":
            query = query.replace("?", "%s")
        if params:
            self._c.execute(query, params)
        else:
            self._c.execute(query)
        self._desc = self._c.description

    def fetchone(self):
        row = self._c.fetchone()
        if row is None:
            return None
        if self._dialect == "sqlserver":
            return row
        return _Row(row, self._desc)

    def fetchall(self):
        rows = self._c.fetchall()
        if self._dialect == "sqlserver":
            return rows
        return [_Row(r, self._desc) for r in rows]

    @property
    def description(self):
        return self._c.description

    @property
    def rowcount(self):
        return self._c.rowcount


class _UnifiedConn:
    def __init__(self, conn, dialect: str):
        self._conn = conn
        self.dialect = dialect

    def cursor(self):
        return _UnifiedCursor(self._conn.cursor(), self.dialect)

    def commit(self):
        self._conn.commit()

    def rollback(self):
        self._conn.rollback()

    def close(self):
        self._conn.close()


@contextmanager
def get_conn(db_choice: str = "sqlserver"):
    """SQL context manager for 'sqlserver' (Azure) or 'postgres' (Neon cloud)."""
    if db_choice == "sqlserver":
        if pyodbc is None:
            raise RuntimeError("pyodbc no está instalado — no se puede conectar a SQL Server")
        raw = pyodbc.connect(settings.SQLSERVER_DSN, timeout=_CONN_TIMEOUT)
        dialect = "sqlserver"
    elif db_choice == "postgres":
        raw = psycopg2.connect(settings.NEON_URL, connect_timeout=_CONN_TIMEOUT)
        dialect = "postgres"
    else:
        raise ValueError(
            f"db_choice='{db_choice}' is not a SQL backend. "
            "Use get_mongo_db() for MongoDB Atlas."
        )
    conn = _UnifiedConn(raw, dialect)
    try:
        yield conn
    finally:
        conn.close()


_mongo_client: pymongo.MongoClient | None = None


def get_mongo_db() -> pymongo.database.Database:
    """Singleton connection to MongoDB Atlas."""
    global _mongo_client
    if _mongo_client is None:
        _mongo_client = pymongo.MongoClient(
            settings.MONGO_URL,
            serverSelectionTimeoutMS=5000,
        )
    return _mongo_client[settings.MONGO_DB]
