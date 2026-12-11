from conftest import csrf, login, register


def test_registration_accepts_fifteen_character_password(client):
    token = csrf(client)
    response = client.post(
        "/api/v1/auth/register",
        json={"username": "longpass", "password": "123456789012345"},
        headers={"X-CSRF-Token": token},
    )
    assert response.status_code == 201


def test_registration_rejects_short_password(client):
    token = csrf(client)
    response = client.post(
        "/api/v1/auth/register",
        json={"username": "shortpass", "password": "12345678901234"},
        headers={"X-CSRF-Token": token},
    )
    assert response.status_code == 400
    assert response.get_json()["error"]["code"] == "invalid_request"


def test_username_is_trimmed_and_case_insensitive(client):
    register(client, "  Alice_1  ", "alice-one-password")
    token = csrf(client)
    duplicate = client.post(
        "/api/v1/auth/register",
        json={"username": "alice_1", "password": "alice-two-password"},
        headers={"X-CSRF-Token": token},
    )
    assert duplicate.status_code == 201
    assert login(client, "ALICE_1", "alice-one-password")


def test_wrong_and_unknown_credentials_are_generic(client):
    register(client, "knownuser", "known-user-password")
    token = csrf(client)
    wrong = client.post(
        "/api/v1/auth/login",
        json={"username": "knownuser", "password": "wrong-password-1"},
        headers={"X-CSRF-Token": token},
    )
    unknown = client.post(
        "/api/v1/auth/login",
        json={"username": "unknownuser", "password": "wrong-password-1"},
        headers={"X-CSRF-Token": token},
    )
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.get_json() == unknown.get_json()


def test_malformed_password_verifier_fails_closed(client):
    register(client, "malformed", "malformed-password")
    store = client.application.extensions["database_store"]
    db = store.connect()
    db.execute("UPDATE accounts SET password_hash=? WHERE username_key=?", ("not-an-argon2-verifier", "malformed"))
    db.commit(); db.close()
    token = csrf(client)
    response = client.post(
        "/api/v1/auth/login",
        json={"username": "malformed", "password": "malformed-password"},
        headers={"X-CSRF-Token": token},
    )
    assert response.status_code == 401


def test_current_user_exposes_only_public_account_fields(client):
    register(client, "publicuser", "public-user-password")
    login(client, "publicuser", "public-user-password")
    payload = client.get("/api/v1/auth/me").get_json()
    assert set(payload["account"]) == {"id", "username"}
    assert "password_hash" not in str(payload)
