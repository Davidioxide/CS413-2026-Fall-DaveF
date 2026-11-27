"""Replaceable in-memory storage and business operations for Assignment 9."""
from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone
import threading
import uuid


class StoreError(Exception):
    def __init__(self, code: str, message: str, status: int, **extra):
        super().__init__(message)
        self.code, self.message, self.status, self.extra = code, message, status, extra


class InMemoryDatabase:
    """One process-local store. Every public mutation is lock-protected and atomic."""
    def __init__(self, *, max_records=1000, max_cases=100):
        self.programs = {}
        self.collections = {}
        self._snapshots = {}
        self._lock = threading.RLock()
        self.max_records, self.max_cases = max_records, max_cases

    @staticmethod
    def _now():
        return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")

    @staticmethod
    def _id():
        return uuid.uuid4().hex

    def _representation(self, record, kind):
        if kind == "program":
            return {k: record[k] for k in ("id", "name", "source", "description", "created_at", "updated_at", "revision")}
        return {k: record[k] for k in ("id", "name", "description", "created_at", "updated_at", "revision", "cases")}

    def _count(self):
        return len(self.programs) + len(self.collections)

    def _unique(self, mapping, name, current_id=None):
        return any(item["name"] == name and item["id"] != current_id for item in mapping.values())

    def create_program(self, name, source, description):
        with self._lock:
            if self._count() >= self.max_records: raise StoreError("capacity_limit", "record capacity reached", 409)
            if self._unique(self.programs, name): raise StoreError("duplicate_name", "program name is already in use", 409)
            now = self._now(); item = {"id": self._id(), "name": name, "source": source, "description": description,
                "created_at": now, "updated_at": now, "revision": 1}
            self.programs[item["id"]] = item
            return deepcopy(self._representation(item, "program"))

    def create_collection(self, name, description):
        with self._lock:
            if self._count() >= self.max_records: raise StoreError("capacity_limit", "record capacity reached", 409)
            if self._unique(self.collections, name): raise StoreError("duplicate_name", "collection name is already in use", 409)
            now = self._now(); item = {"id": self._id(), "name": name, "description": description,
                "created_at": now, "updated_at": now, "revision": 1, "cases": []}
            self.collections[item["id"]] = item
            return deepcopy(self._representation(item, "collection"))

    def _get(self, mapping, ident, kind):
        item = mapping.get(ident)
        if item is None: raise StoreError("record_not_found", f"{kind} not found", 404)
        return item

    def get_program(self, ident):
        with self._lock: return deepcopy(self._representation(self._get(self.programs, ident, "program"), "program"))

    def get_collection(self, ident):
        with self._lock: return deepcopy(self._representation(self._get(self.collections, ident, "collection"), "collection"))

    def update_program(self, ident, name, source, description, revision):
        with self._lock:
            item = self._get(self.programs, ident, "program")
            self._check_revision(item, revision)
            if self._unique(self.programs, name, ident): raise StoreError("duplicate_name", "program name is already in use", 409)
            item.update(name=name, source=source, description=description, revision=item["revision"] + 1, updated_at=self._now())
            return deepcopy(self._representation(item, "program"))

    def update_collection(self, ident, name, description, revision):
        with self._lock:
            item = self._get(self.collections, ident, "collection")
            self._check_revision(item, revision)
            if self._unique(self.collections, name, ident): raise StoreError("duplicate_name", "collection name is already in use", 409)
            item.update(name=name, description=description, revision=item["revision"] + 1, updated_at=self._now())
            return deepcopy(self._representation(item, "collection"))

    @staticmethod
    def _check_revision(item, revision):
        if revision != item["revision"]:
            raise StoreError("revision_conflict", "the record has changed", 409, current_revision=item["revision"])

    def delete_program(self, ident, revision):
        with self._lock:
            item = self._get(self.programs, ident, "program"); self._check_revision(item, revision); del self.programs[ident]

    def delete_collection(self, ident, revision):
        with self._lock:
            item = self._get(self.collections, ident, "collection"); self._check_revision(item, revision); del self.collections[ident]

    def add_case(self, ident, case, revision):
        with self._lock:
            collection = self._get(self.collections, ident, "collection"); self._check_revision(collection, revision)
            if len(collection["cases"]) >= self.max_cases: raise StoreError("capacity_limit", "collection case capacity reached", 409)
            if any(c["name"] == case["name"] for c in collection["cases"]): raise StoreError("duplicate_name", "case name is already in use", 409)
            case = dict(case, id=self._id()); collection["cases"].append(case); collection["revision"] += 1; collection["updated_at"] = self._now()
            return deepcopy(self._representation(collection, "collection"))

    def update_case(self, ident, case_id, case, revision):
        with self._lock:
            collection = self._get(self.collections, ident, "collection"); self._check_revision(collection, revision)
            old = next((c for c in collection["cases"] if c["id"] == case_id), None)
            if old is None: raise StoreError("record_not_found", "test case not found", 404)
            if any(c["name"] == case["name"] and c["id"] != case_id for c in collection["cases"]): raise StoreError("duplicate_name", "case name is already in use", 409)
            old.update(case); collection["revision"] += 1; collection["updated_at"] = self._now()
            return deepcopy(self._representation(collection, "collection"))

    def delete_case(self, ident, case_id, revision):
        with self._lock:
            collection = self._get(self.collections, ident, "collection"); self._check_revision(collection, revision)
            for i, case in enumerate(collection["cases"]):
                if case["id"] == case_id:
                    collection["cases"].pop(i); collection["revision"] += 1; collection["updated_at"] = self._now()
                    return deepcopy(self._representation(collection, "collection"))
            raise StoreError("record_not_found", "test case not found", 404)

    def list_records(self, kind, limit, cursor=None):
        with self._lock:
            mapping = self.programs if kind == "program" else self.collections
            if cursor is None:
                reps = [self._representation(x, kind) for x in sorted(mapping.values(), key=lambda x: (x["name"].casefold(), x["id"]))]
                token = uuid.uuid4().hex; self._snapshots[token] = (kind, reps, 0)
            else:
                state = self._snapshots.get(cursor)
                if state is None or state[0] != kind: raise StoreError("invalid_request", "cursor is unknown or expired", 400)
                token, reps, _ = cursor, state[1], state[2]
            state = self._snapshots[token]
            start = state[2]; page = deepcopy(reps[start:start + limit]); end = start + len(page)
            self._snapshots.pop(token, None)
            next_cursor = None
            if end < len(reps):
                next_cursor = uuid.uuid4().hex; self._snapshots[next_cursor] = (kind, reps, end)
            return page, next_cursor
