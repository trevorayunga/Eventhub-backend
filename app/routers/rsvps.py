from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.rsvp import AttendeePage, MyRSVPPage, RSVPOut, RSVPStatusOut
from app.services import rsvp_service

# no thinking in this file, it only pass things to the service
router = APIRouter(tags=["rsvps"])


@router.post("/events/{event_id}/rsvp", response_model=RSVPOut)
def join_event(
    event_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return rsvp_service.join_event(db, user.id, event_id)


@router.delete("/events/{event_id}/rsvp", response_model=RSVPOut)
def cancel_rsvp(
    event_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return rsvp_service.cancel_rsvp(db, user.id, event_id)


@router.get("/events/{event_id}/rsvp", response_model=RSVPStatusOut)
def get_rsvp_status(
    event_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return rsvp_service.get_rsvp_status(db, user.id, event_id)


@router.get("/events/{event_id}/attendees", response_model=AttendeePage)
def list_attendees(
    event_id: int,
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=100),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return rsvp_service.list_attendees(db, event_id, user, page, limit)


@router.get("/users/me/rsvps", response_model=MyRSVPPage)
def list_my_rsvps(
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=100),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return rsvp_service.list_my_rsvps(db, user.id, page, limit)