from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.event import Event


def list_events(db: Session, page: int, limit: int):
    """Return one page of events plus the total count."""
    # The public list only shows published events (drafts and cancelled stay hidden)
    query = db.query(Event).filter(Event.status == "published")

    # Count BEFORE cutting the page, so the frontend knows how many pages exist
    total = query.count()

    # Page 1 skips 0 rows, page 2 skips `limit` rows, and so on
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
