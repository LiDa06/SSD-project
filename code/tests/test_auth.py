from hashlib import sha256
from time import time

from app.models import AccessSession, User
from sqlalchemy import select
from sqlalchemy.orm import Session

PASSWORD = "local-test-password"


def test_session_expiration_checks_the_stored_deadline(client, engine):
    account = client.post("/accounts", json={"login": "customer", "password": PASSWORD})
    assert account.status_code == 201
    assert account.json()["role"] == "Customer"
    issued = client.post("/sessions", json={"login": "customer", "password": PASSWORD})
    assert issued.status_code == 200
    assert issued.headers["Cache-Control"] == "no-store"
    token = issued.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    assert client.get("/orders", headers=headers).status_code == 200
    assert client.get("/orders").status_code == 401
    with Session(engine) as db, db.begin():
        stored = db.scalar(select(AccessSession))
        assert stored.digest == sha256(token.encode("ascii")).hexdigest()
        assert stored.expires_at > int(time())
        assert db.scalar(select(User)).password_hash.startswith("$argon2id$")
        stored.expires_at = int(time()) - 1
    assert client.get("/orders", headers=headers).status_code == 401


def test_registration_does_not_accept_privilege_fields_or_echo_password(client, engine):
    payload = {"login": "customer", "password": PASSWORD, "role": "Employee"}
    response = client.post("/accounts", json=payload)
    assert response.status_code == 422
    assert PASSWORD not in response.text
    with Session(engine) as db:
        assert db.scalar(select(User)) is None
    payload.pop("role")
    assert client.post("/accounts", json=payload).json()["role"] == "Customer"
