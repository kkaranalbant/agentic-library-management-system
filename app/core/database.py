from contextlib import contextmanager
from functools import lru_cache

from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.config.config import database_url
from app.exception.exceptions import DatabaseUnavailable


@lru_cache
def get_engine():
    return create_engine(database_url(), pool_pre_ping=True)


@contextmanager
def get_db():
    with Session(get_engine()) as db:
        yield db


def check_database() -> None:
    try:
        with get_db() as db:
            db.execute(text("SELECT 1"))
    except SQLAlchemyError as ex:
        raise DatabaseUnavailable() from ex
