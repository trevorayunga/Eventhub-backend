import os

os.environ.setdefault("DATABASE_URL", "sqlite://")

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app import models  # noqa: F401  (registers all tables)
from app.core.deps import get_decoded_token
from app.db.base import Base
from app.db.session import get_db
from app.main import app as fastapi_app
from app.models.user import User


@pytest.fixture()
def db_session():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    session = sessionmaker(bind=engine, autoflush=False, autocommit=False)()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(engine)
        engine.dispose()


@pytest.fixture()
def client(db_session):
    fastapi_app.dependency_overrides[get_db] = lambda: db_session
    yield TestClient(fastapi_app)
    fastapi_app.dependency_overrides.clear()


@pytest.fixture()
def fake_token():
    return {"uid": "uid-123", "email": "user@test.com", "name": "Test User"}


@pytest.fixture()
def as_firebase_user(client, fake_token):
    """Pretend Firebase verified a token for fake_token's user."""
    client.app.dependency_overrides[get_decoded_token] = lambda: fake_token
    return fake_token


@pytest.fixture()
def make_user(db_session):
    def _make(uid="uid-123", email="user@test.com", role="user", name="Test User"):
        user = User(firebase_uid=uid, email=email, role=role, name=name)
        db_session.add(user)
        db_session.commit()
        db_session.refresh(user)
        return user

    return _make