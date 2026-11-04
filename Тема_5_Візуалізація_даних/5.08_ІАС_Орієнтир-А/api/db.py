"""Мінімальний доступ до PostgreSQL: без пулів, без async, без ORM."""
import os
from contextlib import contextmanager

import psycopg2
import psycopg2.extras
from dotenv import load_dotenv

load_dotenv()


def database_url() -> str:
    url = os.getenv("DATABASE_URL")
    if not url:
        raise RuntimeError("DATABASE_URL не задано (див. .env.example)")
    return url


@contextmanager
def get_conn():
    """Повертає з'єднання psycopg2 з autocommit=True і закриває його після використання."""
    conn = psycopg2.connect(database_url())
    conn.autocommit = True
    try:
        yield conn
    finally:
        conn.close()


def fetch_all(sql: str, params=None):
    with get_conn() as conn, conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
        cur.execute(sql, params or [])
        return cur.fetchall()


def fetch_one(sql: str, params=None):
    with get_conn() as conn, conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
        cur.execute(sql, params or [])
        return cur.fetchone()
