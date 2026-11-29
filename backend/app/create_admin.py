"""Create (or reset the password of) an admin account.

Usage:
    python -m app.create_admin --email admin@example.com [--name "Jane Doe"]

The password is read from the ADMIN_PASSWORD environment variable, or
prompted for interactively, so it never appears in shell history.
"""

import argparse
import getpass
import os
import sys
from decimal import Decimal

from pydantic import EmailStr, TypeAdapter, ValidationError
from sqlalchemy import select

from .database import SessionLocal, engine
from .migrations import upgrade_schema
from .models import User, UserRole
from .security import hash_password


def _read_password() -> str:
    password = os.environ.get("ADMIN_PASSWORD")
    if not password:
        password = getpass.getpass("Admin password: ")
        if password != getpass.getpass("Confirm password: "):
            sys.exit("Passwords do not match.")
    if not 8 <= len(password.encode("utf-8")) <= 72:
        sys.exit("Password must be between 8 and 72 bytes.")
    return password


def main() -> None:
    parser = argparse.ArgumentParser(description="Create or update a ShopKart admin account")
    parser.add_argument("--email", required=True)
    parser.add_argument("--name", default="ShopKart Admin")
    args = parser.parse_args()

    try:
        email = TypeAdapter(EmailStr).validate_python(args.email.strip()).lower()
    except ValidationError:
        sys.exit("Invalid email address.")
    name = args.name.strip()
    if not 2 <= len(name) <= 120:
        sys.exit("Name must be between 2 and 120 characters.")
    password = _read_password()

    upgrade_schema(engine)
    db = SessionLocal()
    try:
        user = db.scalar(select(User).where(User.email == email))
        if user is None:
            db.add(
                User(
                    email=email,
                    password_hash=hash_password(password),
                    full_name=name,
                    role=UserRole.ADMIN,
                    wallet_balance=Decimal("0.00"),
                )
            )
            action = "created"
        elif user.role != UserRole.ADMIN:
            sys.exit(f"{email} already exists as a {user.role.value} account; use a different email.")
        else:
            user.password_hash = hash_password(password)
            user.is_active = True
            action = "updated"
        db.commit()
    finally:
        db.close()
    print(f"Admin account {email} {action}.")


if __name__ == "__main__":
    main()
