from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, require_role
from app.db.session import get_db
from app.models.user import User
from app.schemas.event import EventCreate, EventOut, EventPage, EventUpdate
from app.services import event_service

# No thinking in this file, it only passes things to the service
router = APIRouter(prefix="/events", tags=["events"])


@router.get("", response_model=EventPage, summary="List events (paginated)")
def list_events(
    page: int = Query(1, ge=1),            # page number, minimum 1
    limit: int = Query(10, ge=1, le=100),  # items per page, 1 to 100
    search: str | None = Query(None, max_length=100),  # text to look for
    category_id: int | None = None,        # show only this category
    db: Session = Depends(get_db),
):
    return event_service.list_events(db, page, limit, search, category_id)


# "/mine" must stay ABOVE "/{event_id}". FastAPI checks routes from top to
# bottom, so otherwise "mine" would be read as an event id.
@router.get("/mine", response_model=EventPage, summary="List my events (logged in)")
def list_my_events(
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=100),
    user: User = Depends(get_current_user),  # who is asking comes from the token
    db: Session = Depends(get_db),
):
    return event_service.list_my_events(db, user, page, limit)


@router.get("/{event_id}", response_model=EventOut, summary="Get one event")
def get_event(event_id: int, db: Session = Depends(get_db)):
    return event_service.get_event(db, event_id)


@router.post("", response_model=EventOut, status_code=201, summary="Create an event (organizer or admin)")
def create_event(
    data: EventCreate,
    user: User = Depends(require_role("organizer", "admin")),
    db: Session = Depends(get_db),
):
    return event_service.create_event(db, data, user)


@router.put("/{event_id}", response_model=EventOut, summary="Edit an event (owner or admin)")
def update_event(
    event_id: int,
    data: EventUpdate,
    user: User = Depends(require_role("organizer", "admin")),
    db: Session = Depends(get_db),
):
    return event_service.update_event(db, event_id, data, user)


@router.delete("/{event_id}", status_code=204, summary="Delete an event (owner or admin)")
def delete_event(
    event_id: int,
    user: User = Depends(require_role("organizer", "admin")),
    db: Session = Depends(get_db),
):
    event_service.delete_event(db, event_id, user)
