from collections.abc import Iterator
from functools import lru_cache

from sqlalchemy import Engine, create_engine, text

from sqlalchemy.orm import Session

from app.config import get_settings


@lru_cache
def get_engine() -> Engine:
    """reuse a database engine across requests"""

    settings = get_settings()
    return create_engine(settings.database_url, pool_pre_ping=True)


def check_database() -> None:
    """check that the database accepts a query"""

    with get_engine().connect() as connection:
        connection.execute(text("SELECT 1"))


def get_db() -> Iterator[Session]:
    with Session(get_engine(), expire_on_commit=False) as session:
        yield session
