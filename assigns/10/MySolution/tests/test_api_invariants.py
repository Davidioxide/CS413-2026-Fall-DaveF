from conftest import signed_in


def test_etag_preconditions_and_stale_write(client):
    token = signed_in(client)
    created = client.post("/api/v1/programs", json={"name": "revision", "source": "1"}, headers={"X-CSRF-Token": token})
    row = created.get_json()["program"]
    missing = client.put(f"/api/v1/programs/{row['id']}", json={"name": "changed", "source": "2"}, headers={"X-CSRF-Token": token})
    assert missing.status_code == 428
    stale = client.put(f"/api/v1/programs/{row['id']}", json={"name": "changed", "source": "2"}, headers={"If-Match": '"0"', "X-CSRF-Token": token})
    assert stale.status_code == 409
    assert client.get(f"/api/v1/programs/{row['id']}").get_json()["program"] == row


def test_duplicate_names_are_scoped_and_atomic(client):
    token = signed_in(client)
    first = client.post("/api/v1/programs", json={"name": "same", "source": "1"}, headers={"X-CSRF-Token": token}).get_json()["program"]
    second = client.post("/api/v1/programs", json={"name": "other", "source": "2"}, headers={"X-CSRF-Token": token}).get_json()["program"]
    duplicate = client.put(f"/api/v1/programs/{second['id']}", json={"name": "same", "source": "changed"}, headers={"If-Match": '"1"', "X-CSRF-Token": token})
    assert duplicate.status_code == 409
    assert client.get(f"/api/v1/programs/{second['id']}").get_json()["program"] == second
    assert client.get(f"/api/v1/programs/{first['id']}").status_code == 200


def test_collection_case_order_and_revision(client):
    token = signed_in(client)
    response = client.post("/api/v1/collections", json={"name": "ordered"}, headers={"X-CSRF-Token": token})
    collection = response.get_json()["collection"]; etag = response.headers["ETag"]
    for name in ("first", "second"):
        response = client.post(f"/api/v1/collections/{collection['id']}/cases", json={"name": name, "source": "1", "expected": {"kind": "value", "value": "1"}}, headers={"X-CSRF-Token": token, "If-Match": etag})
        assert response.status_code == 201
        collection = response.get_json()["collection"]; etag = response.headers["ETag"]
    assert [case["name"] for case in collection["cases"]] == ["first", "second"]
    assert collection["revision"] == 3
