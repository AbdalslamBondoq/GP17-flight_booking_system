"""HTTP endpoint for the customer's notifications. It requires a logged-in customer."""

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from ..auth.access import CurrentUser, Database, require_role
from ..auth.service import CUSTOMER
from . import service

router = APIRouter(prefix="/api", dependencies=[Depends(require_role(CUSTOMER))])


class NotificationView(BaseModel):
    id: int
    booking_id: int
    message: str
    created_at: str


@router.get("/notifications")
def list_notifications(user: CurrentUser, db: Database) -> list[NotificationView]:
    return [NotificationView(**row) for row in service.list_notifications(db, user["id"])]
