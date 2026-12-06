from contextlib import contextmanager
from functools import lru_cache

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.config.config import database_url


@lru_cache
def get_engine():
    return create_engine(database_url(), pool_pre_ping=True)


@contextmanager
def get_db():
    with Session(get_engine()) as db:
        yield db
