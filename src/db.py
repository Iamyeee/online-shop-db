import os
from contextlib import contextmanager

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker


class Base(DeclarativeBase):
    pass


def get_engine(url: str | None = None):
    return create_engine(url or os.environ["DATABASE_URL"])


SessionLocal = sessionmaker(expire_on_commit=False)


@contextmanager
def session_scope(engine=None):
    session = SessionLocal(bind=engine or get_engine())
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()