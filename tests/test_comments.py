def test_post_and_list_comments(api, make_user, make_event):
    user = make_user("Amina")
    event = make_event(user)
    api.as_user(user)

    created = api.post("/api/v1/comments/", json={"event_id": event.id, "body": "Nice"})
    assert created.status_code == 201
    assert created.json()["user_id"] == user.id

    listed = api.get(f"/api/v1/comments/?event_id={event.id}")
    assert [c["body"] for c in listed.json()] == ["Nice"]


def test_comment_on_missing_event(api, make_user):
    api.as_user(make_user("Amina"))
    response = api.post("/api/v1/comments/", json={"event_id": 999, "body": "Hi"})
    assert response.status_code == 404


def test_comment_needs_login(api):
    response = api.post("/api/v1/comments/", json={"event_id": 1, "body": "Hi"})
    assert response.status_code in (401, 403)
