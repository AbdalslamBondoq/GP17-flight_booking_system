"""Component test: the background task that expires seat holds (FR-08)."""

import asyncio
import contextlib
import sqlite3

from src.booking import expiry


def test_a_failed_check_does_not_stop_the_task(monkeypatch, caplog):
    checks = []

    def check(db_path):
        checks.append(db_path)
        if len(checks) == 1:
            raise sqlite3.OperationalError("database is locked")

    monkeypatch.setattr(expiry, "_expire_once", check)
    monkeypatch.setattr(expiry, "SECONDS_BETWEEN_CHECKS", 0)

    async def run_until_the_second_check():
        task = asyncio.create_task(expiry.expire_regularly("test.db"))
        for _ in range(500):
            if len(checks) >= 2:
                break
            await asyncio.sleep(0.01)
        task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await task

    asyncio.run(run_until_the_second_check())
    assert len(checks) >= 2
    assert "The seat holds could not be checked." in caplog.text
