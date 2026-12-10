from __future__ import annotations

import pytest

from dbservice import create_app
from dbservice.store import SQLiteStore


@pytest.fixture
def app(tmp_path):
    app = create_app(SQLiteStore(str(tmp_path / "test.sqlite3")))
    app.config.update(TESTING=True)
    return app


@pytest.fixture
def client(app):
    return app.test_client()


def csrf(client):
    response = client.get("/api/v1/auth/csrf")
    assert response.status_code == 200
    return response.get_json()["csrf_token"]


def register(client, username="Alice_1", password="correct-password"):
    token = csrf(client)
    response = client.post(
        "/api/v1/auth/register",
        json={"username": username, "password": password},
        headers={"X-CSRF-Token": token},
    )
    assert response.status_code == 201
    return password


def login(client, username="Alice_1", password="correct-password"):
    token = csrf(client)
    response = client.post(
        "/api/v1/auth/login",
        json={"username": username, "password": password},
        headers={"X-CSRF-Token": token},
    )
    assert response.status_code == 200
    return response.get_json()["csrf_token"]


def signed_in(client, username="Alice_1", password="correct-password"):
    register(client, username, password)
    return login(client, username, password)


def create_program(client, name="Example", source="1 + 2"):
    response = client.post("/api/v1/programs", json={"name": name, "source": source})
    assert response.status_code == 201
    return response.get_json()["program"]


def create_collection(client, name="Checks"):
    response = client.post("/api/v1/collections", json={"name": name})
    assert response.status_code == 201
    return response.get_json()["collection"]
