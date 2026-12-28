"""Prepares the database of an online server before it starts: python -m src.prepare_server

A free hosting service deletes the database file when it restarts, so the accounts and the sample flights
must be created without questions. Records that already exist are kept as they are.
"""

import os
import sqlite3

from pydantic import ValidationError

from . import database, load_sample_data
from .auth import service
from .auth.routes import NewAccount
from .flights.airline_data import import_flights

ACCOUNTS = [
    ("System Manager", "manager@example.com", "MANAGER_PASSWORD", service.SYSTEM_MANAGER),
    ("Airline Administrator", "admin@example.com", "ADMIN_PASSWORD", service.ADMIN),
]


def create_accounts(db: sqlite3.Connection) -> None:
    for name, email, variable, role in ACCOUNTS:
        try:
            account = NewAccount(name=name, email=email, password=os.environ.get(variable, ""))
        except ValidationError:
            # The message names the variable only, so a password is never written to the log of the server.
            raise SystemExit(f"Set {variable} to a password with 8 to 128 characters.")
        try:
            service.create_user(db, account.name, account.email, account.password, role)
        except service.EmailAlreadyUsed:
            pass


def main() -> None:
    load_sample_data.main()
    db = database.connect(database.database_path())
    try:
        create_accounts(db)
        print(f"Imported {import_flights(db)['imported']} flights.")
    finally:
        db.close()


if __name__ == "__main__":
    main()
