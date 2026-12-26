"""HTTP endpoints for payments and e-tickets. All of them require a logged-in customer."""

from decimal import Decimal

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from ..auth.access import CurrentUser, Database, require_role
from ..auth.service import CUSTOMER
from ..booking.routes import BookingView, booking_errors, booking_view
from ..flights.models import price_in_jod
from . import service
from .models import NewPayment

router = APIRouter(prefix="/api", dependencies=[Depends(require_role(CUSTOMER)), Depends(booking_errors)])


class TicketView(BaseModel):
    ticket_number: str
    passenger_name: str
    flight_number: str
    origin: str
    destination: str
    departure_time: str
    arrival_time: str
    seat_number: str
    amount_paid: Decimal
    issued_at: str


class PaymentView(BaseModel):
    status: str
    booking: BookingView
    ticket: TicketView | None


def ticket_view(db: Database, user_id: int, booking_id: int) -> TicketView:
    ticket = service.get_ticket(db, user_id, booking_id)
    return TicketView(**ticket, amount_paid=price_in_jod(ticket["amount_fils"]))


@router.post("/payments", status_code=201)
def pay(payment: NewPayment, user: CurrentUser, db: Database) -> PaymentView:
    status = service.pay(db, user["id"], payment.booking_id, payment.result)
    return PaymentView(
        status=status,
        booking=booking_view(db, user["id"], payment.booking_id),
        ticket=ticket_view(db, user["id"], payment.booking_id) if status == "SUCCESSFUL" else None,
    )


@router.get("/bookings/{booking_id}/ticket")
def read_ticket(booking_id: int, user: CurrentUser, db: Database) -> TicketView:
    return ticket_view(db, user["id"], booking_id)
