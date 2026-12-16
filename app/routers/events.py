from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.event import EventOut, EventPage
from app.services import event_service

# No thinking in this file, it only passes things to the service
router = APIRouter(prefix="/events", tags=["events"])


@router.get("", response_model=EventPage, summary="List events (paginated)")
def list_events(
    page: int = Query(1, ge=1),            # page number, minimum 1
    limit: int = Query(10, ge=1, le=100),  # items per page, 1 to 100
    db: Session = Depends(get_db),
):
    return event_service.list_events(db, page, limit)


@router.get("/{event_id}", response_model=EventOut, summary="Get one event")
def get_event(event_id: int, db: Session = Depends(get_db)):
    return event_service.get_event(db, event_id)
