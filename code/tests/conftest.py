import os
from uuid import uuid4

import pytest
from app.models import Base
from sqlalchemy import create_engine, event
from sqlalchemy.pool import StaticPool
from sqlalchemy.schema import CreateSchema, DropSchema


@pytest.fixture
def engine(tmp_path):
    url = os.getenv("TEST_DATABASE_URL")
    if url:
        actual = create_engine(url)
        schema = "test_" + uuid4().hex
        with actual.begin() as conn:
            conn.execute(CreateSchema(schema))
        isolated = actual.execution_options(schema_translate_map={None: schema})
        try:
            Base.metadata.create_all(isolated)
            yield isolated
        finally:
            with actual.begin() as conn:
                conn.execute(DropSchema(schema, cascade=True))
            actual.dispose()
        return

    local = create_engine(
        f"sqlite+pysqlite:///{tmp_path / 'test.db'}",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    @event.listens_for(local, "connect")
    def enable_constraints(connection, _):
        connection.execute("PRAGMA foreign_keys = ON")

    try:
        Base.metadata.create_all(local)
        yield local
    finally:
        local.dispose()
