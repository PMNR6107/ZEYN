"""
Mock Application Database Layer
Stores persisted business data (e.g. VendorApplication) for the mock environment.
"""

from datetime import datetime, timezone
import os
import uuid
from dotenv import load_dotenv
from sqlalchemy import Column, DateTime, Integer, String, create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

load_dotenv()

DEFAULT_MOCK_DB_URL = os.getenv("MOCK_DATABASE_URL", "postgresql+psycopg://postgres:postgres@localhost:5432/zeyn_mock")
FALLBACK_MOCK_SQLITE_URL = os.getenv("FALLBACK_MOCK_SQLITE_URL", "sqlite:///./zeyn_mock.db")


class MockBase(DeclarativeBase):
    pass


class VendorApplication(MockBase):
    __tablename__ = "vendor_applications"

    id = Column(Integer, primary_key=True, autoincrement=True)
    reference_id = Column(String(32), unique=True, index=True, nullable=False)
    company_name = Column(String(255), nullable=False)
    tax_id = Column(String(64), nullable=False)
    email = Column(String(255), nullable=False)
    service_tier = Column(String(64), nullable=False)
    status = Column(String(64), default="PENDING_REVIEW", nullable=False)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)


def get_mock_engine(db_url: str = None):
    url = db_url or DEFAULT_MOCK_DB_URL
    try:
        engine = create_engine(url, echo=False)
        with engine.connect() as conn:
            pass
        return engine
    except Exception as e:
        if "postgresql" in url:
            return create_engine(FALLBACK_MOCK_SQLITE_URL, echo=False)
        raise e


_mock_engine = None
_MockSessionFactory = None


def init_mock_db(db_url: str = None) -> sessionmaker[Session]:
    global _mock_engine, _MockSessionFactory
    _mock_engine = get_mock_engine(db_url)
    MockBase.metadata.create_all(_mock_engine)
    _MockSessionFactory = sessionmaker(bind=_mock_engine, expire_on_commit=False)
    return _MockSessionFactory


def get_mock_session(db_url: str = None) -> Session:
    global _MockSessionFactory
    if _MockSessionFactory is None:
        init_mock_db(db_url)
    return _MockSessionFactory()


def reset_mock_db(db_url: str = None) -> int:
    """
    Purges all rows from vendor_applications to ensure total database isolation
    between benchmark trial batches. Returns number of rows deleted.
    """
    session = get_mock_session(db_url)
    try:
        deleted = session.query(VendorApplication).delete()
        session.commit()
        return deleted
    except Exception as e:
        session.rollback()
        raise e
    finally:
        session.close()
