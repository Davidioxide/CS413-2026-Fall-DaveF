from dbservice import create_app
from dbservice.store import SQLiteStore
from conftest import signed_in


def test_accounts_and_records_survive_application_restart(tmp_path):
    path = str(tmp_path / "durable.sqlite3")
    first_app = create_app(SQLiteStore(path)); first_app.config["TESTING"] = True
    first = first_app.test_client(); token = signed_in(first, "durableuser", "durable-user-password")
    created = first.post("/api/v1/programs", json={"name": "survives", "source": "1"}, headers={"X-CSRF-Token": token}).get_json()["program"]

    second_app = create_app(SQLiteStore(path)); second_app.config["TESTING"] = True
    second = second_app.test_client(); token = signed_in(second, "durableuser", "durable-user-password")
    fetched = second.get(f"/api/v1/programs/{created['id']}")
    assert fetched.status_code == 200
    assert fetched.get_json()["program"]["name"] == "survives"


def test_sqlite_integrity_and_backup(tmp_path):
    path = str(tmp_path / "source.sqlite3"); backup = str(tmp_path / "backup.sqlite3")
    store = SQLiteStore(path)
    assert store.integrity_check() == "ok"
    store.backup(backup)
    assert SQLiteStore(backup).integrity_check() == "ok"


def test_transaction_failure_rolls_back_complete_mutation(tmp_path, monkeypatch):
    path = str(tmp_path / "rollback.sqlite3")
    app = create_app(SQLiteStore(path)); app.config["TESTING"] = True
    client = app.test_client(); token = signed_in(client, "rollbackuser", "rollback-user-password")
    store = app.extensions["database_store"]
    original_save = store._save
    def fail_after_prepare(db):
        original_save(db)
        raise RuntimeError("controlled commit failure")
    monkeypatch.setattr(store, "_save", fail_after_prepare)
    response = client.post("/api/v1/programs", json={"name": "not-committed", "source": "1"}, headers={"X-CSRF-Token": token})
    assert response.status_code == 500
    restarted = create_app(SQLiteStore(path)); restarted.config["TESTING"] = True
    assert restarted.test_client().get("/api/v1/health").status_code == 200
    db = restarted.extensions["database_store"].connect()
    assert db.execute("SELECT count(*) FROM programs").fetchone()[0] == 0
    db.close()
