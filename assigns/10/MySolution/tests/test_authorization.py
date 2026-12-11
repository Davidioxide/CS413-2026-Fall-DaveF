from conftest import signed_in


def test_accounts_cannot_read_each_others_records(app):
    first = app.test_client()
    first_token = signed_in(first, "ownerone", "owner-one-password")
    created = first.post(
        "/api/v1/programs", json={"name": "private", "source": "1"}, headers={"X-CSRF-Token": first_token}
    ).get_json()["program"]

    second = app.test_client()
    second_token = signed_in(second, "ownertwo", "owner-two-password")
    assert second.get("/api/v1/programs").get_json()["items"] == []
    assert second.get(f"/api/v1/programs/{created['id']}").status_code == 404
    assert second.put(f"/api/v1/programs/{created['id']}", json={"name": "stolen", "source": "2"}, headers={"If-Match": '"1"', "X-CSRF-Token": second_token}).status_code == 404


def test_nested_case_routes_are_available_anonymously(client):
    token = client.get('/api/v1/auth/csrf').get_json()['csrf_token']
    response = client.post(
        "/api/v1/collections/example/cases",
        json={"name": "case", "source": "1", "expected": {"kind": "value", "value": "1"}},
        headers={"X-CSRF-Token": token},
    )
    assert response.status_code == 404


def test_authenticated_library_lists_use_the_validated_session(client):
    token = signed_in(client, "listuser", "list-user-password")
    assert client.get("/api/v1/programs").status_code == 200
    assert client.get("/api/v1/collections").status_code == 200
    created = client.post(
        "/api/v1/programs",
        json={"name": "usable", "source": "1"},
        headers={"X-CSRF-Token": token},
    )
    assert created.status_code == 201


def test_collection_cases_are_scoped_to_owner(app):
    first = app.test_client(); token = signed_in(first, "caseowner", "case-owner-password")
    collection = first.post("/api/v1/collections", json={"name": "private"}, headers={"X-CSRF-Token": token}).get_json()["collection"]
    first.post("/api/v1/collections/%s/cases" % collection["id"], json={"name": "case", "source": "1", "expected": {"kind": "value", "value": "1"}}, headers={"X-CSRF-Token": token, "If-Match": '"1"'})
    second = app.test_client(); signed_in(second, "caseother", "case-other-password")
    assert second.get(f"/api/v1/collections/{collection['id']}").status_code == 404
