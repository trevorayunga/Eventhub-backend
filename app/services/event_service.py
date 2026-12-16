from datetime import timezone

from fastapi import HTTPException
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.models.category import Category
from app.models.event import Event
from app.models.user import User
from app.schemas.event import EventCreate, EventUpdate


def list_events(
    db: Session,
    page: int,
    limit: int,
    search: str | None = None,
    category_id: int | None = None,
):
    """Return one page of events plus the total count."""
    # The public list only shows published events (drafts and cancelled stay hidden)
    query = db.query(Event).filter(Event.status == "published")

    # Search: keep events whose title OR description contains the text.
    # icontains ignores upper/lower case. autoescape makes % and _ normal characters.
    if search and search.strip():
        word = search.strip()
        query = query.filter(
            or_(
                Event.title.icontains(word, autoescape=True),
                Event.description.icontains(word, autoescape=True),
            )
        )

    # Category filter (an id with no events just gives an empty list)
    if category_id is not None:
        query = query.filter(Event.category_id == category_id)

    # Count BEFORE cutting the page, so the frontend knows how many pages exist
    total = query.count()

    # Page 1 skips 0 rows, page 2 skips `limit` rows, and so on
    skip = (page - 1) * limit
    items = query.order_by(Event.start_time, Event.id).offset(skip).limit(limit).all()

    return {"items": items, "total": total, "page": page, "limit": limit}


def list_my_events(db: Session, user: User, page: int, limit: int):
    """Events the logged-in user organizes, including drafts and cancelled ones."""
    query = db.query(Event).filter(Event.organizer_id == user.id)
    total = query.count()
    skip = (page - 1) * limit
    items = query.order_by(Event.start_time, Event.id).offset(skip).limit(limit).all()
    return {"items": items, "total": total, "page": page, "limit": limit}


def get_event(db: Session, event_id: int):
    """Return one event, or a 404 if it does not exist."""
    event = db.query(Event).filter(Event.id == event_id).first()
    if event is None:
        # Our agreed error format is {"detail": "message"}
        raise HTTPException(status_code=404, detail="Event not found")
    # Any status is returned on purpose: an organizer must be able to open their
    # own draft to edit it, and a cancelled event should still show its page.
    return event


# ---------- new in this issue: create, update, delete ----------


def as_utc(value):
    """Some databases give back dates without a timezone. We treat those as UTC
    so they can be compared with dates sent by the client."""
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value


def check_times(start_time, end_time):
    """An event cannot end before it starts."""
    if as_utc(end_time) <= as_utc(start_time):
        raise HTTPException(status_code=400, detail="end_time must be after start_time")


def check_category(db: Session, category_id):
    """A category is optional, but if one is given it must exist."""
    if category_id is not None and db.get(Category, category_id) is None:
        raise HTTPException(status_code=400, detail="Category not found")


def check_can_manage(event: Event, user: User):
    """Only the organizer who owns the event, or an admin, may change it."""
    if user.role != "admin" and event.organizer_id != user.id:
        raise HTTPException(status_code=403, detail="Forbidden")


def create_event(db: Session, data: EventCreate, organizer: User):
    check_times(data.start_time, data.end_time)
    check_category(db, data.category_id)

    # organizer_id comes from the logged-in user, never from the client
    event = Event(**data.model_dump(), organizer_id=organizer.id)
    db.add(event)
    db.commit()
    db.refresh(event)
    return event


def update_event(db: Session, event_id: int, data: EventUpdate, user: User):
    event = get_event(db, event_id)
    check_can_manage(event, user)

    # Only the fields the client really sent (left out or null = unchanged)
    changes = data.model_dump(exclude_none=True)

    # Check the NEW values before saving anything. If only one date changes,
    # the other one comes from the saved event.
    new_start = changes.get("start_time", event.start_time)
    new_end = changes.get("end_time", event.end_time)
    check_times(new_start, new_end)
    if "category_id" in changes:
        check_category(db, changes["category_id"])

    for field, value in changes.items():
        setattr(event, field, value)

    db.commit()
    db.refresh(event)
    return event


def delete_event(db: Session, event_id: int, user: User):
    event = get_event(db, event_id)
    check_can_manage(event, user)
    db.delete(event)
    db.commit()
