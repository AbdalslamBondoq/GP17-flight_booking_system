"""Application entry point: uvicorn --factory src.main:create_app"""

import asyncio
import contextlib
from collections.abc import AsyncIterator
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from . import database
from .auth.routes import router as auth_router
from .booking.expiry import expire_regularly
from .booking.routes import router as booking_router
from .bookings_mgmt.routes import router as bookings_mgmt_router
from .flights.routes import router as flights_router
from .notifications.routes import router as notifications_router
from .payment.routes import router as payment_router
from .records.routes import router as records_router
from .search.routes import router as search_router

WEB_FOLDER = Path(__file__).parent / "web"


@contextlib.asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Runs the hold expiration task from the start of the application until it stops."""
    task = asyncio.create_task(expire_regularly(app.state.db_path))
    yield
    task.cancel()
    with contextlib.suppress(asyncio.CancelledError):
        await task


def create_app(db_path: str | None = None) -> FastAPI:
    app = FastAPI(title="Flight Booking System", version="1.0.0", lifespan=lifespan)
    app.state.db_path = db_path or database.database_path()
    database.create_tables(app.state.db_path)
    app.include_router(auth_router)
    app.include_router(flights_router)
    app.include_router(search_router)
    app.include_router(booking_router)
    app.include_router(payment_router)
    app.include_router(bookings_mgmt_router)
    app.include_router(notifications_router)
    app.include_router(records_router)
    app.mount("/", StaticFiles(directory=WEB_FOLDER, html=True), name="web")
    return app
