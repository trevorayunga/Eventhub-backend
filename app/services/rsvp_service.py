from datetime import UTC, datetime

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.event import Event
from app.models.rsvp import RSVP
from app.models.user import User

GOING = "going"
WAITLIST = "waitlist"
CANCELLED = "cancelled"


def get_now():
    return datetime.now(UTC)


def event_is_over(event):
    end = event.end_time
    # some databases gives back dates without timezone
    if end.tzinfo is None:
        end = end.replace(tzinfo=UTC)
    # this give True when the end time already pass
    return end < get_now()


def get_event(db: Session, event_id: int):
    event = db.query(Event).filter(Event.id == event_id).first()
    if event is None:
        raise HTTPException(status_code=404, detail="Event not found")
    return event


def get_event_locked(db: Session, event_id: int):
    # FOR UPDATE make other requests wait here, so two people cant take the last seat
    event = db.query(Event).filter(Event.id == event_id).with_for_update().first()
    if event is None:
        raise HTTPException(status_code=404, detail="Event not found")
    return event


def count_going(db: Session, event_id: int):
    going_rows = db.query(RSVP).filter(RSVP.event_id == event_id, RSVP.status == GOING)
    return going_rows.count()


def find_rsvp(db: Session, user_id: int, event_id: int):
    return db.query(RSVP).filter(RSVP.user_id == user_id, RSVP.event_id == event_id).first()


def join_event(db: Session, user_id: int, event_id: int):
    event = get_event_locked(db, event_id)

    if event.status != "published":
        raise HTTPException(status_code=400, detail="Event is not open for RSVP")
    if event_is_over(event):
        raise HTTPException(status_code=400, detail="Event is already over")

    rsvp = find_rsvp(db, user_id, event_id)

    # already in, nothing to do
    if rsvp is not None and rsvp.status != CANCELLED:
        return rsvp

    going = count_going(db, event_id)
    if going < event.capacity:
        new_status = GOING
    else:
        new_status = WAITLIST

    # first time ever, so make a new row
    if rsvp is None:
        rsvp = RSVP(user_id=user_id, event_id=event_id)
        db.add(rsvp)

    rsvp.status = new_status
    # new time means he go to the back of the line
    rsvp.created_at = get_now()
    db.commit()
    db.refresh(rsvp)
    return rsvp


def cancel_rsvp(db: Session, user_id: int, event_id: int):
    # same lock here also, so the line dont get mixed up
    get_event_locked(db, event_id)

    rsvp = find_rsvp(db, user_id, event_id)
    if rsvp is None or rsvp.status == CANCELLED:
        raise HTTPException(status_code=404, detail="You have no RSVP for this event")

    was_going = rsvp.status == GOING
    rsvp.status = CANCELLED

    # a seat is free now, so the person who wait the longest move up
    if was_going:
        waiting = db.query(RSVP).filter(RSVP.event_id == event_id, RSVP.status == WAITLIST)
        first_in_line = waiting.order_by(RSVP.created_at, RSVP.id).first()
        if first_in_line is not None:
            first_in_line.status = GOING

    db.commit()
    db.refresh(rsvp)
    return rsvp


def get_rsvp_status(db: Session, user_id: int, event_id: int):
    event = get_event(db, event_id)
    going = count_going(db, event_id)
    seats_left = event.capacity - going
    # never show a number which is below zero to the user
    seats_left = max(seats_left, 0)

    my_status = None
    rsvp = find_rsvp(db, user_id, event_id)
    if rsvp is not None and rsvp.status != CANCELLED:
        my_status = rsvp.status

    return {"seats_left": seats_left, "my_status": my_status}


def list_attendees(db: Session, event_id: int, current_user: User, page: int, limit: int):
    event = get_event(db, event_id)

    # only the organizer of this event or an admin can see the list
    is_admin = current_user.role == "admin"
    is_organizer = event.organizer_id == current_user.id
    if not is_admin and not is_organizer:
        raise HTTPException(status_code=403, detail="Forbidden")

    query = db.query(RSVP, User)
    query = query.join(User, User.id == RSVP.user_id)
    query = query.filter(RSVP.event_id == event_id, RSVP.status != CANCELLED)

    total = query.count()
    skip = (page - 1) * limit
    rows = query.order_by(RSVP.created_at, RSVP.id).offset(skip).limit(limit).all()

    items = []
    for rsvp, user in rows:
        items.append(
            {
                "user_id": user.id,
                "name": user.name,
                "status": rsvp.status,
                "created_at": rsvp.created_at,
            }
        )
    return {"items": items, "total": total, "page": page, "limit": limit}


def list_my_rsvps(db: Session, user_id: int, page: int, limit: int):
    query = db.query(RSVP, Event)
    query = query.join(Event, Event.id == RSVP.event_id)
    query = query.filter(RSVP.user_id == user_id, RSVP.status != CANCELLED)

    total = query.count()
    skip = (page - 1) * limit
    rows = query.order_by(Event.start_time).offset(skip).limit(limit).all()

    items = []
    for rsvp, event in rows:
        items.append(
            {
                "event_id": event.id,
                "event_title": event.title,
                "start_time": event.start_time,
                "status": rsvp.status,
            }
        )
    return {"items": items, "total": total, "page": page, "limit": limit}