"""Flask HTTP transport for the versioned LAMBDA-studio REST contract."""

from __future__ import annotations

import logging
import sqlite3, secrets
from pathlib import Path
from typing import Any

from flask import Flask, jsonify, request, send_from_directory, g
from werkzeug.exceptions import BadRequest, HTTPException, RequestEntityTooLarge

from .errors import ApiError
from .lambda_rpc import register_rpc_routes
from .service import DatabaseService
from .store import MemoryStore, SQLiteStore, Store
from .auth import Auth, csrf_cookie_name, is_loopback_request, session_cookie_name, PH, now, iso
from .validation import (
    MAX_REQUEST_BYTES,
    validate_case,
    validate_collection,
    validate_identifier,
    validate_page_size,
    validate_program,
)

logger = logging.getLogger(__name__)


def create_app(store: Store | None = None) -> Flask:
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = MAX_REQUEST_BYTES
    app.json.sort_keys = False
    repository = store if store is not None else SQLiteStore(__import__('os').environ.get('DATABASE_PATH', str(Path(__file__).resolve().parent.parent / 'data' / 'lambda_studio.sqlite3')))
    app.extensions["database_store"] = repository
    anonymous_stores: dict[str, MemoryStore] = {}
    app.extensions["anonymous_stores"] = anonymous_stores
    auth = Auth(repository)
    app.extensions["database_service"] = None
    app.extensions["auth"] = auth
    register_rpc_routes(app)
    studio_dir = Path(__file__).resolve().parent.parent / "studio"

    @app.before_request
    def require_https_off_loopback():
        if not request.is_secure and not is_loopback_request():
            return jsonify({"error": {"code": "https_required", "message": "HTTPS is required outside loopback development."}}), 400

    @app.before_request
    def prepare_anonymous_store():
        anonymous_id = request.cookies.get("anonymous-id")
        if not anonymous_id or len(anonymous_id) > 128:
            anonymous_id = secrets.token_urlsafe(24)
            g.new_anonymous_id = anonymous_id
        g.anonymous_store = anonymous_stores.setdefault(anonymous_id, MemoryStore())

    @app.after_request
    def set_anonymous_cookie(response):
        anonymous_id = g.get("new_anonymous_id")
        if anonymous_id:
            response.set_cookie("anonymous-id", anonymous_id, httponly=True, samesite="Lax", path="/")
        return response

    @app.get("/")
    def studio_home():
        return send_from_directory(studio_dir, "index.html")

    @app.get("/signin")
    @app.get("/register")
    def auth_page():
        return send_from_directory(studio_dir, "index.html")

    @app.get("/studio/<path:filename>")
    def studio_asset(filename: str):
        return send_from_directory(studio_dir, filename)

    @app.errorhandler(ApiError)
    def api_error(error: ApiError):
        response = jsonify(error.body())
        response.status_code = error.status
        return response

    @app.errorhandler(RequestEntityTooLarge)
    def too_large(_error: RequestEntityTooLarge):
        return jsonify({"error": {"code": "invalid_request", "message": "Request body exceeds the 1000000-byte limit."}}), 413

    @app.errorhandler(BadRequest)
    def malformed_json(_error: BadRequest):
        return jsonify({"error": {"code": "invalid_request", "message": "Malformed JSON request body."}}), 400

    @app.errorhandler(HTTPException)
    def http_error(error: HTTPException):
        code = "record_not_found" if error.code == 404 else "method_not_allowed" if error.code == 405 else "invalid_request"
        return jsonify({"error": {"code": code, "message": error.name}}), error.code

    @app.errorhandler(Exception)
    def unexpected(error: Exception):
        logger.exception("Unexpected LAMBDA-studio service failure", exc_info=error)
        return jsonify({"error": {"code": "internal_error", "message": "An unexpected server error occurred."}}), 500

    def json_body() -> dict[str, Any]:
        if request.mimetype != "application/json":
            raise ApiError(415, "unsupported_media_type", "Content-Type must be application/json.")
        value = request.get_json(silent=False)
        if not isinstance(value, dict):
            raise ApiError(400, "invalid_request", "Request body must be a JSON object.")
        return value

    def page_parameters() -> tuple[int, str | None]:
        unknown = set(request.args.keys()) - {"limit", "cursor"}
        if unknown:
            raise ApiError(400, "invalid_request", f"Unknown query parameter(s): {', '.join(sorted(unknown))}.")
        for key in request.args:
            if len(request.args.getlist(key)) != 1:
                raise ApiError(400, "invalid_request", f"Query parameter '{key}' may appear only once.")
        return validate_page_size(request.args.get("limit")), request.args.get("cursor")

    def entity_response(key: str, row: dict[str, Any], status: int = 200):
        response = jsonify({key: row})
        response.status_code = status
        response.headers["ETag"] = f'"{row["revision"]}"'
        return response

    def collection_response(row: dict[str, Any], status: int = 200):
        return entity_response("collection", row, status)

    def program_response(row: dict[str, Any], status: int = 200):
        return entity_response("program", row, status)

    @app.get("/api/v1/health")
    def health():
        return jsonify({"status": "ok", "version": "1.0"})

    @app.get("/api/v1/auth/csrf")
    def csrf_bootstrap():
        token = auth.csrf_for_request(); response = jsonify({"csrf_token": token}); local_http = not request.is_secure and is_loopback_request(); response.set_cookie(csrf_cookie_name(), token, httponly=False, secure=not local_http, samesite="Lax", path="/", max_age=600); return response

    @app.post("/api/v1/auth/register")
    def register():
        auth.check_csrf(); body=json_body(); name,key=auth.normalize_username(body.get("username")); password=auth.validate_password(body.get("password")); auth.throttle("register", key)
        db=repository.connect()
        try:
            try:
                if not db.execute("SELECT 1 FROM accounts WHERE username_key=?",(key,)).fetchone():
                    db.execute("INSERT INTO accounts VALUES (?,?,?,?,?)",(secrets.token_urlsafe(18),name,key,PH.hash(password),iso(now()))); db.commit()
            except sqlite3.IntegrityError:
                db.rollback()
            auth.successful_attempt("register", key)
        finally: db.close()
        return jsonify({"message":"If the account can be created, registration succeeded."}),201

    @app.post("/api/v1/auth/login")
    def login():
        auth.check_csrf(); body=json_body(); row,token,csrf=auth.login(body.get("username"),body.get("password")); response=jsonify({"account":{"id":row['id'],"username":row['username']},"csrf_token":csrf}); return auth.set_cookie(response,token)

    @app.post("/api/v1/auth/logout")
    @auth.require
    def logout():
        if not g.get("account_id"):
            return jsonify({"error":{"code":"authentication_required","message":"Sign in to continue."}}),401
        auth.check_csrf(); db=repository.connect(); db.execute("UPDATE sessions SET revoked=1 WHERE id=?",(g.session_id,)); db.commit(); db.close(); response=jsonify({"message":"Signed out."}); response.delete_cookie(session_cookie_name(),path="/"); response.delete_cookie("__Host-session",path="/"); response.delete_cookie("session",path="/"); return response

    @app.get("/api/v1/auth/me")
    @auth.require
    def me():
        if not g.get("account_id"):
            return jsonify({"error":{"code":"authentication_required","message":"Sign in to continue."}}),401
        db=repository.connect(); row=db.execute("SELECT id,username FROM accounts WHERE id=?",(g.account_id,)).fetchone(); db.close(); return jsonify({"account":{"id":row['id'],"username":row['username']}})

    @app.put("/api/v1/auth/password")
    @auth.require
    def password_change():
        if not g.get("account_id"):
            return jsonify({"error":{"code":"authentication_required","message":"Sign in to continue."}}),401
        auth.check_csrf(); body=json_body(); current=auth.validate_password(body.get('current_password')); new=auth.validate_password(body.get('new_password')); auth.throttle("password", g.account_id); db=repository.connect(); row=db.execute("SELECT password_hash FROM accounts WHERE id=?",(g.account_id,)).fetchone()
        try: valid=PH.verify(row['password_hash'],current)
        except Exception: valid=False
        if not valid: db.close(); auth.failed_attempt("password", g.account_id); raise ApiError(400,"invalid_credentials","Current password is incorrect.")
        auth.successful_attempt("password", g.account_id)
        db.execute("UPDATE accounts SET password_hash=? WHERE id=?",(PH.hash(new),g.account_id)); db.execute("UPDATE sessions SET revoked=1 WHERE account_id=?",(g.account_id,)); token=secrets.token_urlsafe(32); csrf=secrets.token_urlsafe(32); t=now(); db.execute("INSERT INTO sessions(token_hash,account_id,csrf_hash,created_at,last_activity,expires_at) VALUES(?,?,?,?,?,?)",(__import__('hashlib').sha256(token.encode()).hexdigest(),g.account_id,__import__('hashlib').sha256(csrf.encode()).hexdigest(),iso(t),iso(t),iso(t+__import__('datetime').timedelta(hours=12)))); db.commit(); db.close(); response=jsonify({"message":"Password changed.","csrf_token":csrf}); return auth.set_cookie(response,token)

    @app.route("/api/v1/programs", methods=["GET", "POST"])
    @auth.require
    def programs():
        data_store = repository if g.get("account_id") else g.anonymous_store
        data_store.set_scope(g.get("account_id")); service = DatabaseService(data_store, g.get("account_id") or "anonymous")
        if request.method == "POST":
            auth.check_csrf()
            return program_response(service.create_program(validate_program(json_body())), 201)
        limit, cursor = page_parameters()
        return jsonify(service.list_records("programs", limit, cursor))

    @app.route("/api/v1/programs/<record_id>", methods=["GET", "PUT", "DELETE"])
    @auth.require
    def program(record_id: str):
        data_store = repository if g.get("account_id") else g.anonymous_store
        data_store.set_scope(g.get("account_id")); service = DatabaseService(data_store, g.get("account_id") or "anonymous")
        record_id = validate_identifier(record_id)
        if request.method == "GET":
            return program_response(service.get_program(record_id))
        if request.method == "PUT":
            auth.check_csrf()
            return program_response(service.update_program(record_id, validate_program(json_body()), request.headers.get("If-Match")))
        auth.check_csrf(); service.delete_program(record_id, request.headers.get("If-Match"))
        return "", 204

    @app.route("/api/v1/collections", methods=["GET", "POST"])
    @auth.require
    def collections():
        data_store = repository if g.get("account_id") else g.anonymous_store
        data_store.set_scope(g.get("account_id")); service = DatabaseService(data_store, g.get("account_id") or "anonymous")
        if request.method == "POST":
            auth.check_csrf()
            return collection_response(service.create_collection(validate_collection(json_body())), 201)
        limit, cursor = page_parameters()
        return jsonify(service.list_records("collections", limit, cursor))

    @app.route("/api/v1/collections/<collection_id>", methods=["GET", "PUT", "DELETE"])
    @auth.require
    def collection(collection_id: str):
        data_store = repository if g.get("account_id") else g.anonymous_store
        data_store.set_scope(g.get("account_id")); service = DatabaseService(data_store, g.get("account_id") or "anonymous")
        collection_id = validate_identifier(collection_id)
        if request.method == "GET":
            return collection_response(service.get_collection(collection_id))
        if request.method == "PUT":
            auth.check_csrf()
            row = service.update_collection(collection_id, validate_collection(json_body()), request.headers.get("If-Match"))
            return collection_response(row)
        auth.check_csrf(); service.delete_collection(collection_id, request.headers.get("If-Match"))
        return "", 204

    @app.route("/api/v1/collections/<collection_id>/cases", methods=["POST"])
    @auth.require
    def add_case(collection_id: str):
        data_store = repository if g.get("account_id") else g.anonymous_store
        data_store.set_scope(g.get("account_id")); service = DatabaseService(data_store, g.get("account_id") or "anonymous"); auth.check_csrf()
        row = service.add_case(
            validate_identifier(collection_id), validate_case(json_body()), request.headers.get("If-Match")
        )
        return collection_response(row, 201)

    @app.route("/api/v1/collections/<collection_id>/cases/<case_id>", methods=["PUT", "DELETE"])
    @auth.require
    def case(collection_id: str, case_id: str):
        data_store = repository if g.get("account_id") else g.anonymous_store
        data_store.set_scope(g.get("account_id")); service = DatabaseService(data_store, g.get("account_id") or "anonymous"); auth.check_csrf()
        collection_id = validate_identifier(collection_id)
        case_id = validate_identifier(case_id)
        if request.method == "PUT":
            row = service.update_case(collection_id, case_id, validate_case(json_body()), request.headers.get("If-Match"))
        else:
            row = service.delete_case(collection_id, case_id, request.headers.get("If-Match"))
        return collection_response(row)

    return app
