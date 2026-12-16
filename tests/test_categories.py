import pytest


@pytest.fixture()
def admin_api(api, make_user):
    return api.as_user(make_user("Boss", role="admin"))


def test_create_list_and_get(admin_api):
    created = admin_api.post("/api/v1/categories/", json={"name": "Tech"})
    assert created.status_code == 201
    category_id = created.json()["id"]

    assert [c["name"] for c in admin_api.get("/api/v1/categories/").json()] == ["Tech"]
    assert admin_api.get(f"/api/v1/categories/{category_id}").json()["name"] == "Tech"


def test_update_and_delete(admin_api):
    category_id = admin_api.post("/api/v1/categories/", json={"name": "Tech"}).json()["id"]

    updated = admin_api.put(f"/api/v1/categories/{category_id}", json={"name": "Art"})
    assert updated.json()["name"] == "Art"

    assert admin_api.delete(f"/api/v1/categories/{category_id}").status_code == 204
    assert admin_api.get(f"/api/v1/categories/{category_id}").status_code == 404


def test_missing_category(admin_api):
    assert admin_api.get("/api/v1/categories/999").status_code == 404
    assert admin_api.put("/api/v1/categories/999", json={"name": "X"}).status_code == 404
    assert admin_api.delete("/api/v1/categories/999").status_code == 404


def test_normal_user_cannot_change_categories(api, make_user):
    api.as_user(make_user("Amina"))
    assert api.post("/api/v1/categories/", json={"name": "X"}).status_code == 403
    assert api.put("/api/v1/categories/1", json={"name": "X"}).status_code == 403
    assert api.delete("/api/v1/categories/1").status_code == 403
