from app.core import firebase


def test_init_firebase_initialises_when_empty(monkeypatch):
    calls = []
    monkeypatch.setattr(firebase.firebase_admin, "_apps", {})
    monkeypatch.setattr(firebase.credentials, "Certificate", lambda path: f"cert:{path}")
    monkeypatch.setattr(firebase.firebase_admin, "initialize_app", calls.append)
    monkeypatch.setenv("FIREBASE_CREDENTIALS_PATH", "key.json")

    firebase.init_firebase()

    assert calls == ["cert:key.json"]


def test_init_firebase_skips_when_already_initialised(monkeypatch):
    calls = []
    monkeypatch.setattr(firebase.firebase_admin, "_apps", {"default": object()})
    monkeypatch.setattr(firebase.firebase_admin, "initialize_app", calls.append)

    firebase.init_firebase()

    assert calls == []


def test_verify_token_delegates_to_firebase(monkeypatch):
    monkeypatch.setattr(firebase.fb_auth, "verify_id_token", lambda t: {"uid": t})
    assert firebase.verify_token("abc") == {"uid": "abc"}