"""Assignment 9 REST API and static studio, using only Python's standard library."""
from __future__ import annotations
import json
from http import HTTPStatus
import os
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from urllib.parse import parse_qs
from wsgiref.simple_server import make_server

from storage import InMemoryDatabase, StoreError
import validation

DB = InMemoryDatabase()
ROOT = Path(__file__).parent
LAMBDA3_URL = os.environ.get("LAMBDA3_URL", "http://127.0.0.1:8000/rpc")

def _json(status, payload=None, headers=None):
    data = b"" if payload is None else json.dumps(payload, separators=(",", ":")).encode()
    h = [("Content-Type", "application/json"), ("Content-Length", str(len(data)))]
    if headers: h.extend(headers)
    return status, h, data

def _error(exc):
    extra = dict(exc.extra)
    return _json(exc.status, {"error": {"code": exc.code, "message": exc.message, **extra}})

def _read_json(environ):
    ctype = environ.get("CONTENT_TYPE", "").split(";", 1)[0].strip().lower()
    if ctype != "application/json": raise StoreError("invalid_request", "request body must use application/json", 415)
    try: length = int(environ.get("CONTENT_LENGTH", "0"))
    except ValueError: raise StoreError("invalid_request", "invalid content length", 400)
    if length > validation.MAX_BODY: raise StoreError("invalid_request", "request body is too large", 413)
    try: raw = environ["wsgi.input"].read(length); return json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError, ValueError): raise StoreError("invalid_request", "malformed JSON", 400)

def _etag(item): return [("ETag", f'"{item["revision"]}"')]

def _lambda_rpc(environ):
    """Forward JSON-RPC to Assign07 without interpreting its source locally."""
    payload = _read_json(environ)
    request = Request(LAMBDA3_URL, data=json.dumps(payload).encode("utf-8"),
                      headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urlopen(request, timeout=10) as response:
            raw = response.read(validation.MAX_BODY + 1)
            if len(raw) > validation.MAX_BODY:
                raise StoreError("invalid_request", "LAMBDA3 response is too large", 502)
            decoded = json.loads(raw.decode("utf-8"))
            return _json(response.status, decoded)
    except HTTPError as exc:
        raise StoreError("lambda_service_unavailable", "LAMBDA3 service returned an HTTP error", 502) from exc
    except (URLError, TimeoutError, OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise StoreError("lambda_service_unavailable", "LAMBDA3 service is unavailable", 502) from exc

def _route(method, path, query, environ):
    parts = [x for x in path.split("/") if x]
    if parts == ["api", "v1", "health"]:
        if method != "GET": raise StoreError("record_not_found", "route does not support this method", 405)
        return _json(200, {"status": "ok", "version": "1.0"})
    if len(parts) < 3 or parts[:2] != ["api", "v1"]: raise StoreError("record_not_found", "route not found", 404)
    resource = parts[2]
    if resource not in {"programs", "collections"}: raise StoreError("record_not_found", "route not found", 404)
    kind = "program" if resource == "programs" else "collection"
    mapping = DB.get_program if kind == "program" else DB.get_collection
    if len(parts) == 3:
        if method == "GET":
            limit, cursor = validation.page_params(query); items, next_cursor = DB.list_records(kind, limit, cursor)
            return _json(200, {"items": items, "next_cursor": next_cursor})
        if method == "POST":
            data = _read_json(environ); args = validation.program(data) if kind == "program" else validation.collection(data)
            item = DB.create_program(*args) if kind == "program" else DB.create_collection(*args)
            return _json(201, {kind: item}, _etag(item))
        raise StoreError("record_not_found", "route does not support this method", 405)
    ident = parts[3]
    if len(parts) == 4:
        if method == "GET":
            item = mapping(ident); return _json(200, {kind: item}, _etag(item))
        # Resolve existence before checking the precondition, as required by the contract.
        mapping(ident)
        rev = validation.revision_header(environ.get("HTTP_IF_MATCH"))
        if method == "PUT":
            data = _read_json(environ); args = validation.program(data) if kind == "program" else validation.collection(data)
            item = DB.update_program(ident, *args, rev) if kind == "program" else DB.update_collection(ident, *args, rev)
            return _json(200, {kind: item}, _etag(item))
        if method == "DELETE":
            DB.delete_program(ident, rev) if kind == "program" else DB.delete_collection(ident, rev); return _json(204)
        raise StoreError("record_not_found", "route does not support this method", 405)
    if kind == "collection" and len(parts) == 5 and parts[4] == "cases":
        if method != "POST": raise StoreError("record_not_found", "route does not support this method", 405)
        data = _read_json(environ); collection = mapping(ident); rev = validation.revision_header(environ.get("HTTP_IF_MATCH"))
        item = DB.add_case(ident, validation.case(data), rev)
        return _json(201, {"collection": item}, _etag(item))
    if kind != "collection" or len(parts) != 6 or parts[4] != "cases": raise StoreError("record_not_found", "route not found", 404)
    case_id = parts[5]
    if method not in {"PUT", "DELETE"}: raise StoreError("record_not_found", "route does not support this method", 405)
    collection = mapping(ident)
    if not any(case["id"] == case_id for case in collection["cases"]): raise StoreError("record_not_found", "test case not found", 404)
    rev = validation.revision_header(environ.get("HTTP_IF_MATCH"))
    if method == "PUT":
        data = _read_json(environ); item = DB.update_case(ident, case_id, validation.case(data), rev)
        return _json(200, {"collection": item}, _etag(item))
    item = DB.delete_case(ident, case_id, rev); return _json(200, {"collection": item}, _etag(item))

def application(environ, start_response):
    method, path = environ.get("REQUEST_METHOD", "GET"), environ.get("PATH_INFO", "")
    query = parse_qs(environ.get("QUERY_STRING", ""), keep_blank_values=True)
    try:
        if path == "/api/v1/lambda-rpc":
            if method != "POST": raise StoreError("record_not_found", "route does not support this method", 405)
            status, headers, body = _lambda_rpc(environ)
        else:
            status, headers, body = _route(method, path, query, environ)
    except StoreError as exc: status, headers, body = _error(exc)
    except Exception:
        status, headers, body = _error(StoreError("internal_error", "internal server error", 500))
    start_response(f"{status} {HTTPStatus(status).phrase}", headers)
    return [body]

def static_app(environ, start_response):
    path = environ.get("PATH_INFO", "/")
    if path == "/" or path == "/index.html": path = "/index.html"
    file = ROOT / "static" / path.lstrip("/")
    if not file.is_file() or file.parent != (ROOT / "static"):
        start_response("404 Not Found", [("Content-Type", "text/plain")]); return [b"Not found"]
    content = file.read_bytes(); ctype = "text/html" if file.suffix == ".html" else "text/css" if file.suffix == ".css" else "application/javascript"
    start_response("200 OK", [("Content-Type", ctype), ("Content-Length", str(len(content)))])
    return [content]

def app(environ, start_response):
    if environ.get("PATH_INFO", "").startswith("/api/"): return application(environ, start_response)
    return static_app(environ, start_response)

if __name__ == "__main__":
    import argparse
    import errno
    p = argparse.ArgumentParser(); p.add_argument("--host", default="127.0.0.1"); p.add_argument("--port", type=int, default=8080); args = p.parse_args()
    try:
        make_server(args.host, args.port, app).serve_forever()
    except OSError as exc:
        if exc.errno == errno.EADDRINUSE:
            print(f"Cannot start LAMBDA-studio: {args.host}:{args.port} is already in use.", flush=True)
            raise SystemExit(1)
        raise
