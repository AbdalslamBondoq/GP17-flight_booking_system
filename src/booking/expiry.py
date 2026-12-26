"""Background task that expires seat holds while the application runs (FR-08)."""

import asyncio
import logging
import sqlite3

from .. import database
from . import service

SECONDS_BETWEEN_CHECKS = 30


def _expire_once(db_path: str) -> None:
    db = database.connect(db_path)
    try:
        service.expire_holds(db)
    finally:
        db.close()


async def expire_regularly(db_path: str) -> None:
    while True:
        try:
            # The database work runs in a thread, so it does not block other requests.
            await asyncio.to_thread(_expire_once, db_path)
        except sqlite3.Error:
            # One failed check must not stop the task. The next check tries again.
            logging.getLogger(__name__).exception("The seat holds could not be checked.")
        await asyncio.sleep(SECONDS_BETWEEN_CHECKS)
