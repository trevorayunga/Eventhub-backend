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
