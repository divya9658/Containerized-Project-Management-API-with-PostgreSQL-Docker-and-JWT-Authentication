"""
Database engine / session management.

Uses the "session per request" pattern: `get_db` yields a fresh Session for
each incoming HTTP request, commits are the caller's responsibility, and the
session is always closed at the end of the request. On an unhandled
exception the session is rolled back before closing so a failed request can
never leave a half-committed transaction behind.
"""
from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import settings

# `pool_pre_ping` avoids handing out dead connections after the DB restarts.
# connect_args is only meaningful for sqlite (used in tests); it's ignored by
# psycopg2 for postgres URLs... except psycopg2 does NOT accept
# check_same_thread, so we only set it conditionally below.
_connect_args = {}
if settings.DATABASE_URL.startswith("sqlite"):
    _connect_args["check_same_thread"] = False

engine = create_engine(settings.DATABASE_URL, pool_pre_ping=True, connect_args=_connect_args)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    pass


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
