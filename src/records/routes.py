"""HTTP endpoints for the lists of users and bookings. Only the System Manager can use them."""

from decimal import Decimal

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from ..auth.access import Database, require_role
from ..auth.service import SYSTEM_MANAGER
from ..flights.models import price_in_jod
from . import service

router = APIRouter(prefix="/api/records", dependencies=[Depends(require_role(SYSTEM_MANAGER))])


class UserRecord(BaseModel):
    id: int
    name: str
    email: str
    role: str
    is_active: bool
    created_at: str


class BookingRecord(BaseModel):
    id: int
    status: str
    customer: str
    email: str
    flight_number: str
    origin: str
    destination: str
    departure_time: str
    seat_number: str
    total: Decimal
    created_at: str


@router.get("/users")
def users(db: Database) -> list[UserRecord]:
    return [UserRecord(**user) for user in service.list_users(db)]


@router.get("/bookings")
def bookings(db: Database) -> list[BookingRecord]:
    return [
        BookingRecord(**booking, total=price_in_jod(booking["total_fils"])) for booking in service.list_all_bookings(db)
    ]
