from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from app.core import deps
from app.core.deps import get_decoded_token, require_role
from app.db.session import get_db


def test_root(client):
    assert client.get("/").status_code == 200


def test_sync_creates_user(client, as_firebase_user):
    r = client.post("/api/v1/auth/sync")
    assert r.status_code == 200
    body = r.json()
    assert body["email"] == "user@test.com"
    assert body["firebase_uid"] == "uid-123"
    assert body["role"] == "user"


def test_sync_is_idempotent(client, as_firebase_user):
    first = client.post("/api/v1/auth/sync").json()
    second = client.post("/api/v1/auth/sync").json()
    assert first["id"] == second["id"]


def test_sync_links_existing_email(client, as_firebase_user, make_user):
    existing = make_user(uid="old-uid")
    body = client.post("/api/v1/auth/sync").json()
    assert body["id"] == existing.id
    assert body["firebase_uid"] == "uid-123"


def test_sync_name_falls_back_to_email_prefix(client):
    client.app.dependency_overrides[get_decoded_token] = lambda: {
        "uid": "u2",
        "email": "jane@test.com",
    }
    assert client.post("/api/v1/auth/sync").json()["name"] == "jane"


def test_me_returns_synced_user(client, as_firebase_user, make_user):
    make_user()
    r = client.get("/api/v1/auth/me")
    assert r.status_code == 200
    assert r.json()["email"] == "user@test.com"


def test_me_requires_synced_user(client, as_firebase_user):
    r = client.get("/api/v1/auth/me")
    assert r.status_code == 401


def test_me_without_token(client):
    assert client.get("/api/v1/auth/me").status_code in (401, 403)


def test_me_with_invalid_token(client, monkeypatch):
    def boom(_token):
        raise ValueError("bad token")

    monkeypatch.setattr(deps, "verify_token", boom)
    r = client.get("/api/v1/auth/me", headers={"Authorization": "Bearer bad"})
    assert r.status_code == 401
    assert r.json()["detail"] == "Invalid or expired token"


def test_me_with_valid_token(client, monkeypatch, make_user):
    make_user()
    monkeypatch.setattr(deps, "verify_token", lambda _t: {"uid": "uid-123"})
    r = client.get("/api/v1/auth/me", headers={"Authorization": "Bearer ok"})
    assert r.status_code == 200


def test_require_role(db_session, make_user):
    make_user(uid="org", email="o@test.com", role="organizer")
    make_user(uid="usr", email="u@test.com", role="user")

    mini = FastAPI()

    @mini.get("/organizer-only")
    def organizer_only(user=Depends(require_role("organizer", "admin"))):
        return {"email": user.email}

    current = {"uid": "org"}
    mini.dependency_overrides[get_db] = lambda: db_session
    mini.dependency_overrides[get_decoded_token] = lambda: current
    c = TestClient(mini)

    assert c.get("/organizer-only").status_code == 200
    current["uid"] = "usr"
    assert c.get("/organizer-only").status_code == 403