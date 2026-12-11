"""SQLite-backed repository with atomic transactions."""
from __future__ import annotations
import json, sqlite3, threading, contextvars
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

class SQLiteStore:
    def __init__(self, path: str):
        self.path = path; self._lock = threading.RLock()
        self._scope = contextvars.ContextVar("sqlite_owner_scope", default=None)
        Path(path).parent.mkdir(parents=True, exist_ok=True); self._init()
        self.programs = {}; self.collections = {}; self.snapshots = {}; self.snapshot_owners = {}; self.cursors = {}
    def connect(self):
        db = sqlite3.connect(self.path, timeout=10, isolation_level=None)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON"); db.execute("PRAGMA journal_mode=WAL"); db.execute("PRAGMA synchronous=FULL")
        return db
    def _init(self):
        db = self.connect(); db.executescript('''
        CREATE TABLE IF NOT EXISTS accounts(id TEXT PRIMARY KEY, username TEXT NOT NULL UNIQUE, username_key TEXT NOT NULL UNIQUE, password_hash TEXT NOT NULL, created_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS sessions(id INTEGER PRIMARY KEY, token_hash TEXT NOT NULL UNIQUE, account_id TEXT NOT NULL REFERENCES accounts(id) ON DELETE CASCADE, csrf_hash TEXT NOT NULL, created_at TEXT NOT NULL, last_activity TEXT NOT NULL, expires_at TEXT NOT NULL, revoked INTEGER NOT NULL DEFAULT 0);
        CREATE TABLE IF NOT EXISTS csrf_contexts(token_hash TEXT PRIMARY KEY, created_at TEXT NOT NULL, expires_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS programs(id TEXT PRIMARY KEY, owner_id TEXT NOT NULL REFERENCES accounts(id) ON DELETE CASCADE, body TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS collections(id TEXT PRIMARY KEY, owner_id TEXT NOT NULL REFERENCES accounts(id) ON DELETE CASCADE, body TEXT NOT NULL);'''); db.close()
    @contextmanager
    def transaction(self) -> Iterator[None]:
        with self._lock:
            db = self.connect(); db.execute("BEGIN IMMEDIATE")
            try: self._load(db); yield; self._save(db); db.commit()
            except Exception: db.rollback(); raise
            finally: db.close()
    def _load(self, db):
        self.programs = {r['id']: json.loads(r['body']) for r in db.execute('SELECT * FROM programs')}
        self.collections = {r['id']: json.loads(r['body']) for r in db.execute('SELECT * FROM collections')}
        self._db_owner = {r['id']: r['owner_id'] for r in db.execute('SELECT id,owner_id FROM programs')}
        self._db_collection_owner = {r['id']: r['owner_id'] for r in db.execute('SELECT id,owner_id FROM collections')}
        owner = self._scope.get()
        if owner is not None:
            self._owner_programs = {k:v for k,v in self._db_owner.items() if v == owner}
            self._owner_collections = {k:v for k,v in self._db_collection_owner.items() if v == owner}
            self.programs = {k:v for k,v in self.programs.items() if k in self._owner_programs}
            self.collections = {k:v for k,v in self.collections.items() if k in self._owner_collections}
    def _save(self, db):
        owner = self._scope.get()
        if owner is None:
            return
        db.execute('DELETE FROM programs WHERE owner_id=?', (owner,))
        db.execute('DELETE FROM collections WHERE owner_id=?', (owner,))
        for key, row in self.programs.items():
            db.execute('INSERT INTO programs VALUES (?,?,?)', (key, self._owner_programs[key], json.dumps(row, separators=(',',':'))))
        for key, row in self.collections.items():
            db.execute('INSERT INTO collections VALUES (?,?,?)', (key, self._owner_collections[key], json.dumps(row, separators=(',',':'))))
    def set_scope(self, owner_id):
        self._scope.set(owner_id)
        if not hasattr(self, '_db_owner'):
            db = self.connect()
            self._db_owner = {r['id']: r['owner_id'] for r in db.execute('SELECT id,owner_id FROM programs')}
            self._db_collection_owner = {r['id']: r['owner_id'] for r in db.execute('SELECT id,owner_id FROM collections')}
            db.close()
        self._owner_programs = {k:v for k,v in self._db_owner.items() if v == owner_id}; self._owner_collections = {k:v for k,v in self._db_collection_owner.items() if v == owner_id}

    def current_owner(self):
        return self._scope.get()
    def persist_new(self, kind, key, owner): (self._owner_programs if kind == 'program' else self._owner_collections)[key] = owner
    def backup(self, destination):
        source = self.connect(); target = sqlite3.connect(destination)
        with target: source.backup(target)
        target.close(); source.close()
    def integrity_check(self):
        db = self.connect(); value = db.execute('PRAGMA integrity_check').fetchone()[0]; db.close(); return value

Store = SQLiteStore


class MemoryStore:
    """Transient repository used for requests from anonymous browsers."""

    def __init__(self):
        self.programs = {}
        self.collections = {}
        self.snapshots = {}
        self.snapshot_owners = {}
        self.cursors = {}

    @contextmanager
    def transaction(self) -> Iterator[None]:
        yield

    def set_scope(self, _owner_id):
        return None

    def persist_new(self, _kind, _key, _owner):
        return None
