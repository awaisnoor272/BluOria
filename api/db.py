"""Database access for the API.

Uses psycopg3 with a small connection pool. The same psycopg connection type is
used by the ingestion layer, so adapters and API share one data-access style. (For
a larger codebase you might layer SQLAlchemy + Alembic on top; here raw SQL keeps
the scaffold transparent and dependency-light. Migrations are plain SQL run by the
Postgres container on first boot — see db/migrations.)
"""
from __future__ import annotations

import os
from contextlib import contextmanager

from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://bluoria:bluoria@db:5432/bluoria",
)

# Opened lazily so importing this module never blocks on the DB.
_pool: ConnectionPool | None = None


def get_pool() -> ConnectionPool:
    global _pool
    if _pool is None:
        _pool = ConnectionPool(DATABASE_URL, min_size=1, max_size=10, open=True)
    return _pool


@contextmanager
def get_conn():
    """Yield a pooled connection whose cursors return dict rows."""
    with get_pool().connection() as conn:
        conn.row_factory = dict_row
        yield conn


def query(sql: str, params: tuple = ()) -> list[dict]:
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute(sql, params)
        return cur.fetchall()


def query_one(sql: str, params: tuple = ()) -> dict | None:
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute(sql, params)
        return cur.fetchone()
