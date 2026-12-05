from argparse import ArgumentParser
from getpass import getpass

from pydantic import ValidationError
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.auth import Credentials, hasher
from app.db import get_engine
from app.models import User


def main() -> None:
    parser = ArgumentParser(description="Create an employee account in the local database.")
    parser.add_argument("login")
    args = parser.parse_args()
    password = getpass("Password: ")
    if password != getpass("Confirm password: "):
        parser.exit(2, "Passwords do not match.\n")
    try:
        data = Credentials(login=args.login, password=password)
    except ValidationError:
        parser.exit(2, "Use a valid login and a password of 12 to 128 characters.\n")

    with Session(get_engine()) as db, db.begin():
        db.add(User(login=data.login, password_hash=hasher.hash(password), role="Employee"))
        try:
            db.flush()
        except IntegrityError:
            parser.exit(2, "Account could not be created. Check whether the login is in use.\n")


if __name__ == "__main__":
    main()
