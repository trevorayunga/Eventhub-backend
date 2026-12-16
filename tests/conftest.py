from datetime import UTC, datetime, timedelta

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
from app.models.user import User

# shared setup for ALL test files, so nobody need to copy paste it again


class ApiClient(TestClient):
    def as_user(self, user):
        # pretend this user is logged in, so no real firebase token is needed
        app.dependency_overrides[get_current_user] = lambda: user
        return self


@pytest.fixture()
def db():
    # a brand new empty database in memory for every test
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    session = sessionmaker(bind=engine)()
    yield session
    session.close()
    engine.dispose()


@pytest.fixture()
def api(db):
    # swap the real database for the test one
    app.dependency_overrides[get_db] = lambda: db
    # dont use "with ApiClient(app)", it would start firebase and crash
    client = ApiClient(app)
    yield client
    app.dependency_overrides.clear()


@pytest.fixture()
def make_user(db):
    def make(name, role="user"):
        user = User(
            firebase_uid="uid-" + name,
            name=name,
            email=name.lower() + "@test.com",
            role=role,
        )
        db.add(user)
        db.commit()
        return user

    return make


@pytest.fixture()
def make_event(db):
    # days is how far in the future it start, negative means already over
    def make(organizer, capacity=2, status="published", days=7):
        start = datetime.now(UTC) + timedelta(days=days)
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

    return make