import pytest


@pytest.fixture()
def admin(make_user):
    return make_user("Boss", role="admin")


def test_list_users(api, admin, make_user):
    make_user("Amina")
    response = api.as_user(admin).get("/api/v1/admin/users")
    assert [u["name"] for u in response.json()] == ["Boss", "Amina"]


def test_normal_user_is_blocked(api, make_user):
    response = api.as_user(make_user("Amina")).get("/api/v1/admin/users")
    assert response.status_code == 403


def test_change_role(api, admin, make_user):
    user = make_user("Amina")
    response = api.as_user(admin).patch(
        f"/api/v1/admin/users/{user.id}/role", json={"role": "organizer"}
    )
    assert response.json()["role"] == "organizer"


def test_change_role_errors(api, admin):
    api.as_user(admin)
    missing = api.patch("/api/v1/admin/users/999/role", json={"role": "user"})
    assert missing.status_code == 404

    own = api.patch(f"/api/v1/admin/users/{admin.id}/role", json={"role": "user"})
    assert own.status_code == 400


def test_delete_comment(api, admin, make_event):
    event = make_event(admin)
    api.as_user(admin)
    comment = api.post("/api/v1/comments/", json={"event_id": event.id, "body": "Spam"})
    url = f"/api/v1/admin/comments/{comment.json()['id']}"

    assert api.delete(url).status_code == 204
    assert api.delete(url).status_code == 404
