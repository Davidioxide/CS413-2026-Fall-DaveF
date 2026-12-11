from datetime import timedelta

from conftest import csrf, login, register, signed_in


def test_loopback_cookie_names_and_flags(client):
    response = client.get("/api/v1/auth/csrf")
    csrf_cookie = response.headers["Set-Cookie"]
    assert "csrf=" in csrf_cookie
    assert "Secure" not in csrf_cookie
    token = response.get_json()["csrf_token"]
    register(client, "cookieuser", "cookie-user-password")
    response = client.post(
        "/api/v1/auth/login",
        json={"username": "cookieuser", "password": "cookie-user-password"},
        headers={"X-CSRF-Token": token},
    )
    session_cookie = response.headers["Set-Cookie"]
    assert "session=" in session_cookie
    assert "HttpOnly" in session_cookie
    assert "SameSite=Lax" in session_cookie


def test_state_changes_require_csrf(client):
    signed_in(client)
    response = client.post("/api/v1/programs", json={"name": "p", "source": "1"})
    assert response.status_code == 403
    assert response.get_json()["error"]["code"] == "csrf_failed"


def test_csrf_bootstrap_refreshes_token_for_existing_session(client):
    signed_in(client)
    token = client.get("/api/v1/auth/csrf").get_json()["csrf_token"]
    response = client.post(
        "/api/v1/programs",
        json={"name": "after-refresh", "source": "1"},
        headers={"X-CSRF-Token": token},
    )
    assert response.status_code == 201


def test_pre_auth_login_accepts_valid_synchronizer_token_without_stale_cookie(client):
    register(client, "stale-cookie-user", "stale-cookie-password")
    token = csrf(client)
    client.delete_cookie("csrf")
    response = client.post(
        "/api/v1/auth/login",
        json={"username": "stale-cookie-user", "password": "stale-cookie-password"},
        headers={"X-CSRF-Token": token},
    )
    assert response.status_code == 200


def test_login_after_reopening_with_existing_session_cookie(client):
    signed_in(client, "reopen-user", "reopen-user-password")
    token = client.get("/api/v1/auth/csrf").get_json()["csrf_token"]
    response = client.post(
        "/api/v1/auth/login",
        json={"username": "reopen-user", "password": "reopen-user-password"},
        headers={"X-CSRF-Token": token},
    )
    assert response.status_code == 200


def test_login_after_idle_session_expiry_gets_anonymous_csrf_context(client):
    signed_in(client, "idle-user", "idle-user-password")
    store = client.application.extensions["database_store"]
    db = store.connect()
    db.execute("UPDATE sessions SET last_activity=?", ("2000-01-01T00:00:00Z",))
    db.commit(); db.close()
    token = client.get("/api/v1/auth/csrf").get_json()["csrf_token"]
    response = client.post(
        "/api/v1/auth/login",
        json={"username": "idle-user", "password": "idle-user-password"},
        headers={"X-CSRF-Token": token},
    )
    assert response.status_code == 200


def test_wrong_origin_is_rejected(client):
    token = signed_in(client)
    response = client.post(
        "/api/v1/programs",
        json={"name": "p", "source": "1"},
        headers={"X-CSRF-Token": token, "Origin": "http://evil.example"},
    )
    assert response.status_code == 403


def test_loopback_origin_alias_is_allowed(client):
    token = signed_in(client, "loopbackalias", "loopback-alias-password")
    response = client.post(
        "/api/v1/programs",
        json={"name": "local", "source": "1"},
        headers={"X-CSRF-Token": token, "Origin": "http://127.0.0.1:5000"},
        base_url="http://localhost:5000",
    )
    assert response.status_code == 201


def test_logout_revokes_session(client):
    token = signed_in(client)
    response = client.post("/api/v1/auth/logout", headers={"X-CSRF-Token": token})
    assert response.status_code == 200
    assert client.get("/api/v1/auth/me").status_code == 401


def test_password_change_rotates_current_session(client):
    token = signed_in(client, "changeuser", "old-password-01")
    old_cookie = client.get_cookie("session").value
    response = client.put(
        "/api/v1/auth/password",
        json={"current_password": "old-password-01", "new_password": "new-password-01"},
        headers={"X-CSRF-Token": token},
    )
    assert response.status_code == 200
    assert client.get_cookie("session").value != old_cookie
    assert client.get("/api/v1/auth/me").status_code == 200
