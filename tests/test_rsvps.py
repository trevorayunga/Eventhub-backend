from app.models.rsvp import RSVP


def rsvp_url(event):
    return "/api/v1/events/" + str(event.id) + "/rsvp"


def join(api, user, event):
    return api.as_user(user).post(rsvp_url(event))


def cancel(api, user, event):
    return api.as_user(user).delete(rsvp_url(event))


def get_status(db, user, event):
    rsvp = db.query(RSVP).filter(RSVP.user_id == user.id, RSVP.event_id == event.id).first()
    return rsvp.status


def test_first_people_get_seats_then_waitlist(api, make_user, make_event):
    boss = make_user("Boss")
    event = make_event(boss, capacity=2)
    amina = make_user("Amina")
    brian = make_user("Brian")
    carol = make_user("Carol")

    assert join(api, amina, event).json()["status"] == "going"
    assert join(api, brian, event).json()["status"] == "going"
    assert join(api, carol, event).json()["status"] == "waitlist"


def test_joining_twice_keeps_one_row(db, api, make_user, make_event):
    boss = make_user("Boss")
    event = make_event(boss)
    amina = make_user("Amina")

    join(api, amina, event)
    join(api, amina, event)

    assert db.query(RSVP).count() == 1


def test_cancel_moves_oldest_waiting_person_up(db, api, make_user, make_event):
    boss = make_user("Boss")
    event = make_event(boss, capacity=1)
    amina = make_user("Amina")
    brian = make_user("Brian")
    carol = make_user("Carol")
    join(api, amina, event)
    join(api, brian, event)
    join(api, carol, event)

    response = cancel(api, amina, event)

    assert response.json()["status"] == "cancelled"
    assert get_status(db, brian, event) == "going"
    assert get_status(db, carol, event) == "waitlist"


def test_cancel_waitlist_does_not_promote_anyone(db, api, make_user, make_event):
    boss = make_user("Boss")
    event = make_event(boss, capacity=1)
    amina = make_user("Amina")
    brian = make_user("Brian")
    join(api, amina, event)
    join(api, brian, event)

    cancel(api, brian, event)

    assert get_status(db, amina, event) == "going"


def test_rejoin_goes_to_back_of_the_line(db, api, make_user, make_event):
    boss = make_user("Boss")
    event = make_event(boss, capacity=1)
    amina = make_user("Amina")
    brian = make_user("Brian")
    carol = make_user("Carol")
    join(api, amina, event)
    join(api, brian, event)
    join(api, carol, event)
    cancel(api, brian, event)
    join(api, brian, event)

    cancel(api, amina, event)

    assert get_status(db, carol, event) == "going"
    assert get_status(db, brian, event) == "waitlist"


def test_cannot_join_draft_event(api, make_user, make_event):
    boss = make_user("Boss")
    event = make_event(boss, status="draft")
    amina = make_user("Amina")

    assert join(api, amina, event).status_code == 400


def test_cannot_join_event_that_is_over(api, make_user, make_event):
    boss = make_user("Boss")
    event = make_event(boss, days=-3)
    amina = make_user("Amina")

    assert join(api, amina, event).status_code == 400


def test_unknown_event_gives_404(api, make_user):
    amina = make_user("Amina")

    assert api.as_user(amina).post("/api/v1/events/999/rsvp").status_code == 404


def test_cancel_without_rsvp_gives_404(api, make_user, make_event):
    boss = make_user("Boss")
    event = make_event(boss)
    amina = make_user("Amina")

    assert cancel(api, amina, event).status_code == 404


def test_status_shows_seats_left_and_my_status(api, make_user, make_event):
    boss = make_user("Boss")
    event = make_event(boss, capacity=3)
    amina = make_user("Amina")
    brian = make_user("Brian")
    join(api, amina, event)

    mine = api.as_user(amina).get(rsvp_url(event)).json()
    other = api.as_user(brian).get(rsvp_url(event)).json()

    assert mine == {"seats_left": 2, "my_status": "going"}
    assert other == {"seats_left": 2, "my_status": None}


def test_attendees_only_for_organizer_or_admin(api, make_user, make_event):
    boss = make_user("Boss")
    admin = make_user("Root", role="admin")
    event = make_event(boss)
    amina = make_user("Amina")
    join(api, amina, event)
    url = "/api/v1/events/" + str(event.id) + "/attendees"

    assert api.as_user(amina).get(url).status_code == 403

    body = api.as_user(boss).get(url).json()
    assert body["total"] == 1
    assert body["items"][0]["name"] == "Amina"

    assert api.as_user(admin).get(url).status_code == 200


def test_my_rsvps_lists_only_active_ones(api, make_user, make_event):
    boss = make_user("Boss")
    first = make_event(boss, days=3)
    second = make_event(boss, days=5)
    amina = make_user("Amina")
    join(api, amina, first)
    join(api, amina, second)
    cancel(api, amina, second)

    body = api.as_user(amina).get("/api/v1/users/me/rsvps").json()

    assert body["total"] == 1
    assert body["items"][0]["event_id"] == first.id