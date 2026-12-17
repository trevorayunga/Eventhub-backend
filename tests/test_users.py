def test_update_name(client, as_firebase_user, make_user):
    make_user()
    r = client.patch("/api/v1/users/me", json={"name": "New Name"})
    assert r.status_code == 200
    assert r.json()["name"] == "New Name"


def test_update_name_rejects_blank(client, as_firebase_user, make_user):
    make_user()
    r = client.patch("/api/v1/users/me", json={"name": "   "})
    assert r.status_code == 422


def test_update_name_requires_sync(client, as_firebase_user):
    r = client.patch("/api/v1/users/me", json={"name": "New Name"})
    assert r.status_code == 401