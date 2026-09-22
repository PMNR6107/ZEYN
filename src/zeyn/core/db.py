"""
Database connection and session factory for ZEYN_AI.
Supports PostgreSQL (primary) with automatic configuration from environment.
"""

import os
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from src.zeyn.core.models import Base

load_dotenv()

DEFAULT_PG_URL = os.getenv("DATABASE_URL", "postgresql+psycopg://postgres:postgres@localhost:5432/zeyn_ai")
FALLBACK_SQLITE_URL = os.getenv("FALLBACK_SQLITE_URL", "sqlite:///./zeyn_state.db")


def get_engine(db_url: str = None):
    url = db_url or DEFAULT_PG_URL
    try:
        # Attempt primary connection
        engine = create_engine(url, echo=False)
        with engine.connect() as conn:
            pass
        return engine
    except Exception as e:
        # If PostgreSQL is not reachable or credentials unconfigured, fallback
        if "postgresql" in url:
            print(f"[ZEYN_AI DB] Warning: PostgreSQL not reachable ({e}). Falling back to SQLite: {FALLBACK_SQLITE_URL}")
            return create_engine(FALLBACK_SQLITE_URL, echo=False)
        raise e


_engine = None
_SessionFactory = None


def init_db(db_url: str = None) -> sessionmaker[Session]:
    global _engine, _SessionFactory
    _engine = get_engine(db_url)
    Base.metadata.create_all(_engine)
    _SessionFactory = sessionmaker(bind=_engine, expire_on_commit=False)
    return _SessionFactory


def get_session(db_url: str = None) -> Session:
    global _SessionFactory
    if _SessionFactory is None:
        init_db(db_url)
    return _SessionFactory()
