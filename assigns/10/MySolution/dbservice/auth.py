"""Application-managed accounts, opaque sessions, and CSRF validation."""
from __future__ import annotations
import hashlib, re, secrets, sqlite3, unicodedata, time, threading
from datetime import datetime, timedelta, timezone
from functools import wraps
from urllib.parse import urlsplit
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError, InvalidHashError
from flask import request, jsonify, g
from .errors import ApiError

PH = PasswordHasher(time_cost=2, memory_cost=19456, parallelism=1)
USERNAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{2,31}$")
BLOCKED = {"passwordpassword", "correct horse battery staple", "letmein123456789", "qwertyuiopasdfgh"}
SECURE_COOKIE = "__Host-session"
LOCAL_COOKIE = "session"
def now(): return datetime.now(timezone.utc)
def iso(t): return t.isoformat(timespec="seconds").replace("+00:00", "Z")
def digest(value): return hashlib.sha256(value.encode()).hexdigest()
def generic(): raise ApiError(401, "invalid_credentials", "Username or password is incorrect.")

def is_loopback_request():
    host = request.host.split(":", 1)[0].strip("[]").lower()
    return host in {"localhost", "127.0.0.1", "::1"}

def _origin_parts(value):
    parsed = urlsplit(value)
    if parsed.scheme not in {"http", "https"} or parsed.username or parsed.password or parsed.path not in {"", "/"} or parsed.query or parsed.fragment or not parsed.hostname:
        return None
    port = parsed.port or (443 if parsed.scheme == "https" else 80)
    return parsed.scheme, parsed.hostname.strip("[]").lower(), port

def session_cookie_name():
    return SECURE_COOKIE if request.is_secure else LOCAL_COOKIE

def session_cookie_values():
    """Return the current cookie first, plus the former name for upgrades."""
    current = session_cookie_name()
    names = (current, SECURE_COOKIE) if current != SECURE_COOKIE else (current, LOCAL_COOKIE)
    return [request.cookies.get(name) for name in names]

def csrf_cookie_name():
    return "__Host-csrf" if request.is_secure else "csrf"

class Auth:
    def __init__(self, store):
        self.store = store
        self._attempts = {}
        self._attempt_lock = threading.Lock()
    def db(self): return self.store.connect()
    def normalize_username(self, value):
        if not isinstance(value, str): raise ApiError(400, "invalid_request", "Username and password are required.")
        value = value.strip()
        if not USERNAME.fullmatch(value): raise ApiError(400, "invalid_request", "Username must be 3–32 ASCII letters, digits, '_' or '-'.")
        return value, value.casefold()
    def validate_password(self, value):
        if not isinstance(value, str): raise ApiError(400, "invalid_request", "Username and password are required.")
        value = unicodedata.normalize("NFC", value)
        if not (15 <= len(value) <= 256): raise ApiError(400, "invalid_request", "Password must contain 15–256 Unicode characters.")
        if value.casefold() in BLOCKED: raise ApiError(400, "common_password", "Choose a less common password.")
        return value
    def throttle(self, action, account_key):
        client_key = request.remote_addr or "unknown"
        now_value = time.monotonic()
        with self._attempt_lock:
            for key in ((action, "account", account_key), (action, "client", client_key)):
                recent = [stamp for stamp in self._attempts.get(key, []) if now_value - stamp < 60]
                self._attempts[key] = recent
                if len(recent) >= 5:
                    delay = min(2.0, 0.25 * (len(recent) - 4))
                    time.sleep(delay)
    def failed_attempt(self, action, account_key):
        now_value = time.monotonic()
        with self._attempt_lock:
            for key in ((action, "account", account_key), (action, "client", request.remote_addr or "unknown")):
                self._attempts.setdefault(key, []).append(now_value)
    def successful_attempt(self, action, account_key):
        with self._attempt_lock:
            self._attempts.pop((action, "account", account_key), None)
    def csrf(self):
        raw = secrets.token_urlsafe(32); db = self.db(); t = now(); db.execute("DELETE FROM csrf_contexts WHERE expires_at < ?", (iso(t),)); db.execute("INSERT INTO csrf_contexts VALUES (?,?,?)", (digest(raw), iso(t), iso(t+timedelta(minutes=10)))); db.commit(); db.close(); return raw
    def csrf_for_request(self):
        """Create an anonymous token or rotate the token for the active session."""
        raw = secrets.token_urlsafe(32); session = next((value for value in session_cookie_values() if value), None)
        db = self.db(); t = now()
        if session:
            row = db.execute("SELECT id,expires_at,last_activity,revoked FROM sessions WHERE token_hash=?", (digest(session),)).fetchone()
            active = row and not row["revoked"] and datetime.fromisoformat(row["expires_at"].replace("Z", "+00:00")) > t and (t - datetime.fromisoformat(row["last_activity"].replace("Z", "+00:00"))).total_seconds() < 1800
            if active:
                db.execute("UPDATE sessions SET csrf_hash=? WHERE id=?", (digest(raw), row["id"])); db.commit(); db.close(); return raw
        db.execute("DELETE FROM csrf_contexts WHERE expires_at < ?", (iso(t),)); db.execute("INSERT INTO csrf_contexts VALUES (?,?,?)", (digest(raw), iso(t), iso(t+timedelta(minutes=10)))); db.commit(); db.close(); return raw
    def origin_ok(self):
        origin = request.headers.get("Origin")
        if not origin: return
        expected = _origin_parts(request.host_url.rstrip("/")); supplied = _origin_parts(origin)
        if supplied == expected: return
        # Local development commonly alternates between localhost and
        # 127.0.0.1. Treat those loopback aliases as the same origin only when
        # scheme and effective port also match; never broaden this for remote
        # hosts or a different port.
        loopback = {"localhost", "127.0.0.1", "::1"}
        if expected and supplied and expected[0] == supplied[0] and expected[2] == supplied[2] and expected[1] in loopback and supplied[1] in loopback:
            return
        raise ApiError(403, "csrf_failed", "Request origin is not allowed.")
    def check_csrf(self):
        self.origin_ok(); token = request.headers.get("X-CSRF-Token")
        if not token: raise ApiError(403, "csrf_failed", "A valid CSRF token is required.")
        if g.get("account_id"):
            if digest(token) != g.get("csrf_hash"): raise ApiError(403, "csrf_failed", "A valid CSRF token is required.")
        else:
            # Pre-authentication uses a server-side synchronizer-token context.
            # The readable CSRF cookie is useful defense in depth, but it must
            # not be authoritative: browsers can retain an old cookie, block
            # it, or restore a page with cookie state different from the fresh
            # token returned by /auth/csrf. If an old session cookie is still
            # valid, /auth/csrf refreshes that session's token rather than
            # creating an anonymous context; accept that token for login too.
            db = self.db(); current = now()
            context = db.execute("SELECT 1 FROM csrf_contexts WHERE token_hash=? AND expires_at>=?", (digest(token), iso(current))).fetchone()
            session_ok = False
            session = next((value for value in session_cookie_values() if value), None)
            if session:
                session_row = db.execute("SELECT csrf_hash,expires_at,last_activity,revoked FROM sessions WHERE token_hash=?", (digest(session),)).fetchone()
                if session_row:
                    expires = datetime.fromisoformat(session_row["expires_at"].replace("Z", "+00:00"))
                    last_activity = datetime.fromisoformat(session_row["last_activity"].replace("Z", "+00:00"))
                    session_ok = (
                        not session_row["revoked"]
                        and expires > current
                        and (current - last_activity).total_seconds() < 1800
                        and digest(token) == session_row["csrf_hash"]
                    )
            db.close()
            if not context and not session_ok: raise ApiError(403, "csrf_failed", "A valid CSRF token is required.")
    def login(self, username, password):
        name, key = self.normalize_username(username); password = self.validate_password(password); db=self.db(); row=db.execute("SELECT * FROM accounts WHERE username_key=?", (key,)).fetchone()
        self.throttle("login", key)
        try: ok = row is not None and PH.verify(row["password_hash"], password)
        except (VerificationError, InvalidHashError, Exception): ok = False
        if not ok: db.close(); self.failed_attempt("login", key); generic()
        self.successful_attempt("login", key)
        if PH.check_needs_rehash(row["password_hash"]):
            db.execute("UPDATE accounts SET password_hash=? WHERE id=?", (PH.hash(password), row["id"]))
        token=secrets.token_urlsafe(32); csrf=secrets.token_urlsafe(32); t=now(); db.execute("INSERT INTO sessions(token_hash,account_id,csrf_hash,created_at,last_activity,expires_at) VALUES(?,?,?,?,?,?)", (digest(token),row['id'],digest(csrf),iso(t),iso(t),iso(t+timedelta(hours=12)))); db.commit(); db.close(); return row,token,csrf
    def require(self, fn):
        @wraps(fn)
        def wrapped(*args, **kwargs):
            raw=next((value for value in session_cookie_values() if value), None); row=None
            if raw:
                db=self.db(); row=db.execute("SELECT * FROM sessions WHERE token_hash=? AND revoked=0", (digest(raw),)).fetchone()
                if row and (datetime.fromisoformat(row['expires_at'].replace('Z','+00:00'))-now()).total_seconds()>0 and (now()-datetime.fromisoformat(row['last_activity'].replace('Z','+00:00'))).total_seconds()<1800:
                    db.execute("UPDATE sessions SET last_activity=? WHERE id=?",(iso(now()),row['id'])); db.commit()
                else: row=None
                db.close()
            if not row: return jsonify({"error":{"code":"authentication_required","message":"Sign in to continue."}}),401
            g.account_id=row['account_id']; g.csrf_hash=row['csrf_hash']; g.session_id=row['id']; return fn(*args,**kwargs)
        return wrapped
    def set_cookie(self, response, token):
        # Plain HTTP cookies are permitted only for loopback development. A
        # non-loopback HTTP deployment receives a Secure cookie that browsers
        # will not send, rather than silently weakening session security.
        local_http = not request.is_secure and is_loopback_request()
        response.set_cookie(session_cookie_name(), token, httponly=True, secure=not local_http, samesite="Lax", path="/", max_age=43200)
        return response
