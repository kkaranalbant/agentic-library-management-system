import os
from functools import lru_cache

from dotenv import load_dotenv
from sqlalchemy.engine import make_url

load_dotenv()


@lru_cache
def database_url():
    value = os.getenv("DATABASE_URL")
    if not value:
        raise RuntimeError("Set DATABASE_URL before starting the application.")
    url = make_url(value)
    if url.get_backend_name() != "postgresql":
        raise RuntimeError("DATABASE_URL must point to PostgreSQL.")
    return url.set(drivername="postgresql+psycopg")


def checkpoint_db_uri() -> str:
    return os.getenv("CHECKPOINT_DB_URI") or database_url().set(
        drivername="postgresql"
    ).render_as_string(hide_password=False)
