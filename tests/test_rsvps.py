from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.deps import get_current_user
from app.db.base import Base
from app.db.session import get_db
from app.main import app
from app.models.event import Event
from app.models.rsvp import RSVP
from app.models.user import User

# these two variables are shared by the fixtures and the tests
test_db = {"session": None}
logged_in = {"user": None}


def make_user(db, name, role="user"):
    user = User(
        firebase_uid="uid-" + name,
        name=name,
        email=name.lower() + "@test.com",
        role=role,
    )
    db.add(user)
    db.commit()
    return user


def make_event(db, organizer, capacity=2, status="published", days=7):
    start = datetime.now(timezone.utc) + timedelta(days=days)
    event = Event(
        title="Test event",
        venue="Test hall",
        start_time=start,
        end_time=start + timedelta(hours=2),
        capacity=capacity,
        status=status,
        organizer_id=organizer.id,
    )
    db.add(event)
    db.commit()
    return event


def fake_get_db():
    return test_db["session"]


def fake_get_current_user():
    return logged_in["user"]


@pytest.fixture()
def db():
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    session = sessionmaker(bind=engine)()
    test_db["session"] = session
    yield session
    session.close()


@pytest.fixture()
def api(db):
    app.dependency_overrides[get_db] = fake_get_db
    app.dependency_overrides[get_current_user] = fake_get_current_user
    client = TestClient(app)
    yield client
    app.dependency_overrides.clear()


def join(api, user, event):
    logged_in["user"] = user
    return api.post("/api/v1/events/" + str(event.id) + "/rsvp")


def cancel(api, user, event):
    logged_in["user"] = user
    return api.delete("/api/v1/events/" + str(event.id) + "/rsvp")


def get_status(db, user, event):
    rsvp = db.query(RSVP).filter(RSVP.user_id == user.id, RSVP.event_id == event.id).first()
    return rsvp.status


def test_first_people_get_seats_then_waitlist(db, api):
    boss = make_user(db, "Boss")
    event = make_event(db, boss, capacity=2)
    amina = make_user(db, "Amina")
    brian = make_user(db, "Brian")
    carol = make_user(db, "Carol")

    assert join(api, amina, event).json()["status"] == "going"
    assert join(api, brian, event).json()["status"] == "going"
    assert join(api, carol, event).json()["status"] == "waitlist"


def test_joining_twice_keeps_one_row(db, api):
    boss = make_user(db, "Boss")
    event = make_event(db, boss)
    amina = make_user(db, "Amina")

    join(api, amina, event)
    join(api, amina, event)

    assert db.query(RSVP).count() == 1


def test_cancel_moves_oldest_waiting_person_up(db, api):
    boss = make_user(db, "Boss")
    event = make_event(db, boss, capacity=1)
    amina = make_user(db, "Amina")
    brian = make_user(db, "Brian")
    carol = make_user(db, "Carol")
    join(api, amina, event)
    join(api, brian, event)
    join(api, carol, event)

    response = cancel(api, amina, event)

    assert response.json()["status"] == "cancelled"
    assert get_status(db, brian, event) == "going"
    assert get_status(db, carol, event) == "waitlist"


def test_cancel_waitlist_does_not_promote_anyone(db, api):
    boss = make_user(db, "Boss")
    event = make_event(db, boss, capacity=1)
    amina = make_user(db, "Amina")
    brian = make_user(db, "Brian")
    join(api, amina, event)
    join(api, brian, event)

    cancel(api, brian, event)

    assert get_status(db, amina, event) == "going"


def test_rejoin_goes_to_back_of_the_line(db, api):
    boss = make_user(db, "Boss")
    event = make_event(db, boss, capacity=1)
    amina = make_user(db, "Amina")
    brian = make_user(db, "Brian")
    carol = make_user(db, "Carol")
    join(api, amina, event)
    join(api, brian, event)
    join(api, carol, event)
    cancel(api, brian, event)
    join(api, brian, event)

    cancel(api, amina, event)

    assert get_status(db, carol, event) == "going"
    assert get_status(db, brian, event) == "waitlist"


def test_cannot_join_draft_event(db, api):
    boss = make_user(db, "Boss")
    event = make_event(db, boss, status="draft")
    amina = make_user(db, "Amina")

    assert join(api, amina, event).status_code == 400


def test_cannot_join_event_that_is_over(db, api):
    boss = make_user(db, "Boss")
    event = make_event(db, boss, days=-3)
    amina = make_user(db, "Amina")

    assert join(api, amina, event).status_code == 400


def test_unknown_event_gives_404(db, api):
    amina = make_user(db, "Amina")
    logged_in["user"] = amina

    assert api.post("/api/v1/events/999/rsvp").status_code == 404


def test_cancel_without_rsvp_gives_404(db, api):
    boss = make_user(db, "Boss")
    event = make_event(db, boss)
    amina = make_user(db, "Amina")

    assert cancel(api, amina, event).status_code == 404


def test_status_shows_seats_left_and_my_status(db, api):
    boss = make_user(db, "Boss")
    event = make_event(db, boss, capacity=3)
    amina = make_user(db, "Amina")
    brian = make_user(db, "Brian")
    join(api, amina, event)
    url = "/api/v1/events/" + str(event.id) + "/rsvp"

    logged_in["user"] = amina
    mine = api.get(url).json()
    logged_in["user"] = brian
    other = api.get(url).json()

    assert mine == {"seats_left": 2, "my_status": "going"}
    assert other == {"seats_left": 2, "my_status": None}


def test_attendees_only_for_organizer_or_admin(db, api):
    boss = make_user(db, "Boss")
    admin = make_user(db, "Root", role="admin")
    event = make_event(db, boss)
    amina = make_user(db, "Amina")
    join(api, amina, event)
    url = "/api/v1/events/" + str(event.id) + "/attendees"

    logged_in["user"] = amina
    assert api.get(url).status_code == 403

    logged_in["user"] = boss
    body = api.get(url).json()
    assert body["total"] == 1
    assert body["items"][0]["name"] == "Amina"

    logged_in["user"] = admin
    assert api.get(url).status_code == 200


def test_my_rsvps_lists_only_active_ones(db, api):
    boss = make_user(db, "Boss")
    first = make_event(db, boss, days=3)
    second = make_event(db, boss, days=5)
    amina = make_user(db, "Amina")
    join(api, amina, first)
    join(api, amina, second)
    cancel(api, amina, second)

    logged_in["user"] = amina
    body = api.get("/api/v1/users/me/rsvps").json()

    assert body["total"] == 1
    assert body["items"][0]["event_id"] == first.id