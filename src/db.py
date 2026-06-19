"""
Database connection helper.

Primary target is **PostgreSQL** (set DATABASE_URL, e.g.
`postgresql+psycopg2://user:pass@localhost:5432/analytics`). If DATABASE_URL is
not set, falls back to a local SQLite file so the project runs end-to-end with
no server. Both engines support the CTEs and window functions used here.
"""
from __future__ import annotations

import os

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine

HERE = os.path.dirname(__file__)
SQLITE_PATH = os.path.join(HERE, "..", "data", "analytics.db")


def get_engine() -> Engine:
    url = os.environ.get("DATABASE_URL")
    if url:
        return create_engine(url)
    os.makedirs(os.path.dirname(SQLITE_PATH), exist_ok=True)
    return create_engine(f"sqlite:///{os.path.abspath(SQLITE_PATH)}")


def is_postgres(engine: Engine) -> bool:
    return engine.dialect.name == "postgresql"
