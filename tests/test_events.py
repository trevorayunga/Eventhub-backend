from app.models.category import Category


def test_list_returns_our_page_format(api, make_user, make_event):
    boss = make_user("Boss")
    for _ in range(3):
        make_event(boss)

    body = api.get("/api/v1/events?page=1&limit=2").json()

    assert body["total"] == 3
    assert len(body["items"]) == 2
    assert body["page"] == 1
    assert body["limit"] == 2


def test_second_page_holds_the_rest(api, make_user, make_event):
    boss = make_user("Boss")
    for _ in range(3):
        make_event(boss)

    body = api.get("/api/v1/events?page=2&limit=2").json()

    assert body["total"] == 3
    assert len(body["items"]) == 1


def test_draft_events_are_hidden_from_the_list(api, make_user, make_event):
    boss = make_user("Boss")
    make_event(boss)
    make_event(boss, status="draft")

    body = api.get("/api/v1/events").json()

    assert body["total"] == 1


def test_page_zero_is_rejected(api):
    assert api.get("/api/v1/events?page=0").status_code == 422


def test_get_one_event(api, make_user, make_event):
    boss = make_user("Boss")
    event = make_event(boss)

    response = api.get("/api/v1/events/" + str(event.id))

    assert response.status_code == 200
    body = response.json()
    assert body["id"] == event.id
    assert body["title"] == "Test event"
    assert body["organizer_id"] == boss.id


def test_unknown_event_gives_404_with_detail(api):
    response = api.get("/api/v1/events/999")

    assert response.status_code == 404
    assert response.json() == {"detail": "Event not found"}


# ---------- create, edit, delete ----------

def event_payload(**changes):
    """A valid body for POST /events. Pass keyword arguments to change a field."""
    payload = {
        "title": "New event",
        "venue": "Main hall",
        "start_time": "2027-01-10T09:00:00Z",
        "end_time": "2027-01-10T12:00:00Z",
        "capacity": 20,
    }
    payload.update(changes)
    return payload


def test_organizer_can_create_event(api, make_user):
    organizer = make_user("Olivia", role="organizer")

    response = api.as_user(organizer).post("/api/v1/events", json=event_payload())

    assert response.status_code == 201
    body = response.json()
    assert body["title"] == "New event"
    assert body["organizer_id"] == organizer.id  # set by the server
    assert body["status"] == "published"


def test_normal_user_cannot_create_event(api, make_user):
    amina = make_user("Amina")

    response = api.as_user(amina).post("/api/v1/events", json=event_payload())

    assert response.status_code == 403


def test_create_rejects_end_before_start(api, make_user):
    organizer = make_user("Olivia", role="organizer")
    bad = event_payload(end_time="2027-01-10T08:00:00Z")

    response = api.as_user(organizer).post("/api/v1/events", json=bad)

    assert response.status_code == 400


def test_create_rejects_unknown_category(api, make_user):
    organizer = make_user("Olivia", role="organizer")

    response = api.as_user(organizer).post("/api/v1/events", json=event_payload(category_id=999))

    assert response.status_code == 400
    assert response.json() == {"detail": "Category not found"}


def test_owner_can_edit_only_the_fields_sent(api, make_user, make_event):
    organizer = make_user("Olivia", role="organizer")
    event = make_event(organizer)

    response = api.as_user(organizer).put(
        "/api/v1/events/" + str(event.id), json={"title": "Renamed"}
    )

    assert response.status_code == 200
    body = response.json()
    assert body["title"] == "Renamed"
    assert body["venue"] == "Test hall"  # untouched


def test_edit_checks_new_end_against_saved_start(api, make_user, make_event):
    organizer = make_user("Olivia", role="organizer")
    event = make_event(organizer)

    response = api.as_user(organizer).put(
        "/api/v1/events/" + str(event.id), json={"end_time": "2020-01-01T00:00:00Z"}
    )

    assert response.status_code == 400


def test_other_organizer_cannot_edit_or_delete(api, make_user, make_event):
    owner = make_user("Olivia", role="organizer")
    other = make_user("Oscar", role="organizer")
    event = make_event(owner)
    url = "/api/v1/events/" + str(event.id)

    assert api.as_user(other).put(url, json={"title": "Hijacked"}).status_code == 403
    assert api.as_user(other).delete(url).status_code == 403


def test_admin_can_edit_any_event(api, make_user, make_event):
    owner = make_user("Olivia", role="organizer")
    admin = make_user("Root", role="admin")
    event = make_event(owner)

    response = api.as_user(admin).put("/api/v1/events/" + str(event.id), json={"title": "By admin"})

    assert response.status_code == 200
    assert response.json()["title"] == "By admin"


def test_owner_can_delete_event(api, make_user, make_event):
    organizer = make_user("Olivia", role="organizer")
    event = make_event(organizer)
    url = "/api/v1/events/" + str(event.id)

    assert api.as_user(organizer).delete(url).status_code == 204
    assert api.get(url).status_code == 404


def test_edit_unknown_event_gives_404(api, make_user):
    organizer = make_user("Olivia", role="organizer")

    response = api.as_user(organizer).put("/api/v1/events/999", json={"title": "x"})

    assert response.status_code == 404

# ---------- create, edit, delete ----------

def event_payload(**changes):
    """A valid body for POST /events. Pass keyword arguments to change a field."""
    payload = {
        "title": "New event",
        "venue": "Main hall",
        "start_time": "2027-01-10T09:00:00Z",
        "end_time": "2027-01-10T12:00:00Z",
        "capacity": 20,
    }
    payload.update(changes)
    return payload


def test_organizer_can_create_event(api, make_user):
    organizer = make_user("Olivia", role="organizer")

    response = api.as_user(organizer).post("/api/v1/events", json=event_payload())

    assert response.status_code == 201
    body = response.json()
    assert body["title"] == "New event"
    assert body["organizer_id"] == organizer.id  # set by the server
    assert body["status"] == "published"


def test_normal_user_cannot_create_event(api, make_user):
    amina = make_user("Amina")

    response = api.as_user(amina).post("/api/v1/events", json=event_payload())

    assert response.status_code == 403


def test_create_rejects_end_before_start(api, make_user):
    organizer = make_user("Olivia", role="organizer")
    bad = event_payload(end_time="2027-01-10T08:00:00Z")

    response = api.as_user(organizer).post("/api/v1/events", json=bad)

    assert response.status_code == 400


def test_create_rejects_unknown_category(api, make_user):
    organizer = make_user("Olivia", role="organizer")

    response = api.as_user(organizer).post("/api/v1/events", json=event_payload(category_id=999))

    assert response.status_code == 400
    assert response.json() == {"detail": "Category not found"}


def test_owner_can_edit_only_the_fields_sent(api, make_user, make_event):
    organizer = make_user("Olivia", role="organizer")
    event = make_event(organizer)

    response = api.as_user(organizer).put(
        "/api/v1/events/" + str(event.id), json={"title": "Renamed"}
    )

    assert response.status_code == 200
    body = response.json()
    assert body["title"] == "Renamed"
    assert body["venue"] == "Test hall"  # untouched


def test_edit_checks_new_end_against_saved_start(api, make_user, make_event):
    organizer = make_user("Olivia", role="organizer")
    event = make_event(organizer)

    response = api.as_user(organizer).put(
        "/api/v1/events/" + str(event.id), json={"end_time": "2020-01-01T00:00:00Z"}
    )

    assert response.status_code == 400


def test_other_organizer_cannot_edit_or_delete(api, make_user, make_event):
    owner = make_user("Olivia", role="organizer")
    other = make_user("Oscar", role="organizer")
    event = make_event(owner)
    url = "/api/v1/events/" + str(event.id)

    assert api.as_user(other).put(url, json={"title": "Hijacked"}).status_code == 403
    assert api.as_user(other).delete(url).status_code == 403


def test_admin_can_edit_any_event(api, make_user, make_event):
    owner = make_user("Olivia", role="organizer")
    admin = make_user("Root", role="admin")
    event = make_event(owner)

    response = api.as_user(admin).put("/api/v1/events/" + str(event.id), json={"title": "By admin"})

    assert response.status_code == 200
    assert response.json()["title"] == "By admin"


def test_owner_can_delete_event(api, make_user, make_event):
    organizer = make_user("Olivia", role="organizer")
    event = make_event(organizer)
    url = "/api/v1/events/" + str(event.id)

    assert api.as_user(organizer).delete(url).status_code == 204
    assert api.get(url).status_code == 404


def test_edit_unknown_event_gives_404(api, make_user):
    organizer = make_user("Olivia", role="organizer")

    response = api.as_user(organizer).put("/api/v1/events/999", json={"title": "x"})

    assert response.status_code == 404


# ---------- search and category filter ----------

def test_search_matches_title_or_description_ignoring_case(api, db, make_user, make_event):
    boss = make_user("Boss")
    by_title = make_event(boss)
    by_description = make_event(boss)
    make_event(boss)  # matches nothing
    by_title.title = "Python Meetup"
    by_description.description = "We talk about PYTHON"
    db.commit()

    body = api.get("/api/v1/events?search=python").json()

    assert body["total"] == 2
    assert {item["id"] for item in body["items"]} == {by_title.id, by_description.id}


def test_search_treats_percent_as_normal_text(api, make_user, make_event):
    make_event(make_user("Boss"))

    assert api.get("/api/v1/events?search=%25").json()["total"] == 0  # %25 means %


def test_search_keeps_drafts_hidden(api, make_user, make_event):
    make_event(make_user("Boss"), status="draft")

    assert api.get("/api/v1/events?search=test").json()["total"] == 0


def test_category_filter_works_with_search_and_pages(api, db, make_user, make_event):
    boss = make_user("Boss")
    music = Category(name="Music")
    db.add(music)
    db.commit()
    for _ in range(3):
        event = make_event(boss)
        event.category_id = music.id
    make_event(boss)  # no category
    db.commit()

    url = "/api/v1/events?search=test&limit=2&category_id=" + str(music.id)
    body = api.get(url).json()

    assert body["total"] == 3  # counts every match, not just this page
    assert len(body["items"]) == 2
