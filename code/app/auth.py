from dataclasses import dataclass
from hashlib import sha256
from secrets import token_urlsafe
from time import time
from typing import Annotated

from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from fastapi import APIRouter, Depends, HTTPException, Response
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, ConfigDict, Field, SecretStr
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import AccessSession, User

router = APIRouter(tags=["accounts"])
bearer = HTTPBearer(auto_error=False)
hasher = PasswordHasher()
missing_user_hash = hasher.hash(token_urlsafe(32))
SESSION_SECONDS = 30 * 60
Database = Annotated[Session, Depends(get_db)]


class Credentials(BaseModel):
    model_config = ConfigDict(extra="forbid")
    login: Annotated[str, Field(min_length=3, max_length=64, pattern=r"^[a-zA-Z0-9_.-]+$")]
    password: Annotated[SecretStr, Field(min_length=12, max_length=128)]


class Account(BaseModel):
    id: int
    login: str
    role: str


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


@dataclass(frozen=True)
class Principal:
    id: int
    role: str


def token_digest(token: str) -> str:
    return sha256(token.encode("ascii")).hexdigest()


def unauthorized() -> HTTPException:
    return HTTPException(401, "Authentication required", headers={"WWW-Authenticate": "Bearer"})


def current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
    db: Database,
) -> Principal:
    if credentials is None:
        raise unauthorized()
    token = credentials.credentials
    if len(token) != 43 or not token.isascii():
        raise unauthorized()

    user = db.scalar(
        select(User)
        .join(AccessSession, AccessSession.user_id == User.id)
        .where(
            AccessSession.digest == token_digest(token),
            AccessSession.expires_at > int(time()),
        )
    )
    if user is None:
        raise unauthorized()
    return Principal(user.id, user.role)


CurrentUser = Annotated[Principal, Depends(current_user)]


def customer(user: CurrentUser) -> Principal:
    if user.role != "Customer":
        raise HTTPException(403, "Customer role required")
    return user


def employee(user: CurrentUser) -> Principal:
    if user.role != "Employee":
        raise HTTPException(403, "Employee role required")
    return user


Customer = Annotated[Principal, Depends(customer)]
Employee = Annotated[Principal, Depends(employee)]


@router.post("/accounts", status_code=201)
def register(data: Credentials, db: Database) -> Account:
    user = User(
        login=data.login,
        password_hash=hasher.hash(data.password.get_secret_value()),
        role="Customer",
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        if db.scalar(select(User.id).where(User.login == data.login)) is None:
            raise
        raise HTTPException(409, "Account already exists") from exc
    return Account(id=user.id, login=user.login, role=user.role)


@router.post("/sessions")
def login(data: Credentials, response: Response, db: Database) -> Token:
    user = db.scalar(select(User).where(User.login == data.login))
    try:
        hasher.verify(
            user.password_hash if user is not None else missing_user_hash,
            data.password.get_secret_value(),
        )
    except VerificationError as exc:
        raise unauthorized() from exc
    if user is None:
        raise unauthorized()

    token = token_urlsafe(32)
    db.add(AccessSession(digest=token_digest(token), user_id=user.id, expires_at=int(time()) + SESSION_SECONDS))
    db.commit()
    response.headers["Cache-Control"] = "no-store"
    return Token(access_token=token)
