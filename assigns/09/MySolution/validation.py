"""Strict request validation kept independent of HTTP routing."""
from storage import StoreError

MAX_SOURCE = 64 * 1024
MAX_DESCRIPTION = 10 * 1024
MAX_BODY = 256 * 1024
MAX_PAGE = 100

def _fail(message): raise StoreError("invalid_request", message, 400)

def body_fields(data, allowed, required):
    if not isinstance(data, dict): _fail("request body must be a JSON object")
    unknown = set(data) - set(allowed)
    if unknown: _fail("unknown request field")
    missing = set(required) - set(data)
    if missing: _fail("missing required request field")

def text(data, field, *, nonempty=False, max_bytes=None, trim=False):
    value = data.get(field)
    if not isinstance(value, str): _fail(f"{field} must be a string")
    if nonempty and not value.strip(): _fail(f"{field} must be nonempty")
    if max_bytes is not None and len(value.encode("utf-8")) > max_bytes: _fail(f"{field} exceeds its size limit")
    return value.strip() if trim else value

def program(data):
    body_fields(data, {"name", "source", "description"}, {"name", "source"})
    return text(data, "name", nonempty=True, max_bytes=200, trim=True), text(data, "source", nonempty=True, max_bytes=MAX_SOURCE), text(data, "description", max_bytes=MAX_DESCRIPTION) if "description" in data else ""

def collection(data):
    body_fields(data, {"name", "description"}, {"name"})
    return text(data, "name", nonempty=True, max_bytes=200, trim=True), text(data, "description", max_bytes=MAX_DESCRIPTION) if "description" in data else ""

def expected(value):
    if not isinstance(value, dict): _fail("expected must be an object")
    kind = value.get("kind")
    if kind == "value" and set(value) == {"kind", "value"} and isinstance(value["value"], str): return {"kind": "value", "value": value["value"]}
    if kind == "error" and set(value) == {"kind", "category"} and value["category"] in {"syntax", "type"}: return {"kind": "error", "category": value["category"]}
    _fail("expected does not match an allowed outcome shape")

def case(data):
    body_fields(data, {"name", "source", "expected", "description"}, {"name", "source", "expected"})
    return {"name": text(data, "name", nonempty=True, max_bytes=200, trim=True), "source": text(data, "source", nonempty=True, max_bytes=MAX_SOURCE), "expected": expected(data["expected"]), "description": text(data, "description", max_bytes=MAX_DESCRIPTION) if "description" in data else ""}

def revision_header(value):
    if value is None: raise StoreError("precondition_required", "If-Match is required", 428)
    if not isinstance(value, str) or len(value) < 3 or value[0] != '"' or value[-1] != '"' or not value[1:-1].isdigit() or int(value[1:-1]) <= 0:
        raise StoreError("invalid_request", "If-Match must be a quoted positive revision", 400)
    return int(value[1:-1])

def page_params(query):
    limit = query.get("limit", ["50"])[0]
    if not limit.isdigit() or not 1 <= int(limit) <= MAX_PAGE: _fail(f"limit must be an integer from 1 to {MAX_PAGE}")
    cursors = query.get("cursor", [])
    if len(cursors) > 1: _fail("cursor may occur only once")
    return int(limit), cursors[0] if cursors else None
