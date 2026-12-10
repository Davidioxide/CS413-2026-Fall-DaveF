from dbservice import create_app
from dbservice.store import SQLiteStore
from conftest import signed_in


def test_accounts_and_records_survive_application_restart(tmp_path):
    path = str(tmp_path / "durable.sqlite3")
    first_app = create_app(SQLiteStore(path)); first_app.config["TESTING"] = True
    first = first_app.test_client(); token = signed_in(first, "durableuser", "password1")
    created = first.post("/api/v1/programs", json={"name": "survives", "source": "1"}, headers={"X-CSRF-Token": token}).get_json()["program"]

    second_app = create_app(SQLiteStore(path)); second_app.config["TESTING"] = True
    second = second_app.test_client(); token = signed_in(second, "durableuser", "password1")
    fetched = second.get(f"/api/v1/programs/{created['id']}")
    assert fetched.status_code == 200
    assert fetched.get_json()["program"]["name"] == "survives"


def test_sqlite_integrity_and_backup(tmp_path):
    path = str(tmp_path / "source.sqlite3"); backup = str(tmp_path / "backup.sqlite3")
    store = SQLiteStore(path)
    assert store.integrity_check() == "ok"
    store.backup(backup)
    assert SQLiteStore(backup).integrity_check() == "ok"
