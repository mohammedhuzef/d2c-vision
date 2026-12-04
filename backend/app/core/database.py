import logging
import os
import re
from typing import Generator

os.environ.setdefault("DISABLE_SQLALCHEMY_CEXT", "1")

from sqlalchemy import create_engine, text
from sqlalchemy.orm import declarative_base, sessionmaker, Session
from backend.app.core.config import settings

logger = logging.getLogger(__name__)


def _mask_url(url: str) -> str:
    """Mask credentials in database URL to prevent logging secrets."""
    return re.sub(r"://([^:]+):([^@]+)@", r"://\1:***@", url)


db_url = settings.DATABASE_URL
if not db_url:
    db_url = "sqlite:///./launchtwin.db"

connect_args = {}
if "postgresql" in db_url:
    connect_args["connect_timeout"] = 10
else:
    connect_args["check_same_thread"] = False

try:
    engine = create_engine(
        db_url,
        echo=False,
        pool_pre_ping=True if "postgresql" in db_url else False,
        connect_args=connect_args,
    )
    # Test connection on startup; if PostgreSQL is down/unreachable, gracefully fall back to SQLite
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
except Exception as exc:
    if "postgresql" in db_url:
        logger.warning(
            "PostgreSQL at %s is unreachable or driver missing (%s). Falling back to sqlite:///./launchtwin.db for local execution.",
            _mask_url(db_url),
            exc,
        )
        db_url = "sqlite:///./launchtwin.db"
        engine = create_engine(db_url, connect_args={"check_same_thread": False, "timeout": 30})

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)

Base = declarative_base()


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

