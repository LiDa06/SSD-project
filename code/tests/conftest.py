import os
from hashlib import sha256
from secrets import token_urlsafe
from time import time
from uuid import uuid4

import pytest
from app.db import get_db
from app.main import app
from app.models import AccessSession, Base, User
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session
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


@pytest.fixture
def client(engine):
    def get_test_db():
        with Session(engine, expire_on_commit=False) as db:
            yield db

    app.dependency_overrides[get_db] = get_test_db
    try:
        with TestClient(app) as http:
            yield http
    finally:
        app.dependency_overrides.clear()


@pytest.fixture
def identity(engine):
    def create(login, role):
        token = token_urlsafe(32)
        with Session(engine) as db, db.begin():
            user = User(login=login, role=role, password_hash="unused")
            db.add(user)
            db.flush()
            db.add(
                AccessSession(
                    digest=sha256(token.encode("ascii")).hexdigest(),
                    user_id=user.id,
                    expires_at=int(time()) + 600,
                )
            )
        return {"Authorization": f"Bearer {token}"}

    return create
