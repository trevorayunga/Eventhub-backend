import os
from datetime import UTC, datetime, timedelta

# must be set before the app is imported
os.environ.setdefault("DATABASE_URL", "sqlite://")

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app import models  # noqa: F401  (registers all tables)
from app.core.deps import get_current_user, get_decoded_token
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
def db_session(db):
    # same database, the name the auth tests use
    return db


@pytest.fixture()
def api(db):
    # swap the real database for the test one
    app.dependency_overrides[get_db] = lambda: db
    # dont use "with ApiClient(app)", it would start firebase and crash
    client = ApiClient(app)
    yield client
    app.dependency_overrides.clear()


@pytest.fixture()
def client(api):
    # same client, the name the auth tests use
    return api


@pytest.fixture()
def fake_token():
    return {"uid": "uid-123", "email": "user@test.com", "name": "Test User"}


@pytest.fixture()
def as_firebase_user(client, fake_token):
    """Pretend Firebase verified a token for fake_token's user."""
    app.dependency_overrides[get_decoded_token] = lambda: fake_token
    return fake_token


@pytest.fixture()
def make_user(db):
    # make_user("Amina") or make_user(uid="abc", email="a@test.com")
    def make(name=None, role="user", uid=None, email=None):
        user = User(
            firebase_uid=uid or ("uid-" + name if name else "uid-123"),
            name=name or "Test User",
            email=email or (name.lower() + "@test.com" if name else "user@test.com"),
            role=role,
        )
        db.add(user)
        db.commit()
        db.refresh(user)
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
