# LAMBDA-studio API

The application serves the studio and API from one origin. Library records are
owned by the immutable account ID resolved from the server session; clients
never submit an owner ID. SQLite is the durable source of truth. CRUD routes
store LAMBDA source and expectations but never execute source.

## Public and authenticated routes

| Method | Route | Access and behavior |
|---|---|---|
| GET | `/api/v1/health` | Public health response. |
| GET | `/api/v1/auth/csrf` | Public CSRF bootstrap; returns `{csrf_token}` and sets a short-lived CSRF cookie. With a valid session it refreshes that session's token. |
| POST | `/api/v1/auth/register` | Pre-auth, CSRF and Origin protected. Creates an account and returns a generic acknowledgement. |
| POST | `/api/v1/auth/login` | Pre-auth, CSRF and Origin protected. Verifies credentials, sets an HttpOnly session cookie, and returns a session-bound CSRF token. |
| POST | `/api/v1/auth/logout` | Authenticated, CSRF and Origin protected. Revokes the session and clears cookies. |
| GET | `/api/v1/auth/me` | Authenticated. Returns only account ID and username. |
| PUT | `/api/v1/auth/password` | Authenticated, CSRF and Origin protected. Verifies the current password, revokes other sessions, and rotates the current session. |
| POST | `/rpc` | Public Assign07 JSON-RPC service; has no account or library access. |

All program, collection, and case routes are authenticated. Missing, malformed,
expired, or revoked sessions return JSON `401`; a valid session with an invalid
CSRF token or origin returns `403`. A valid account requesting another
account's record receives the same `404` as an unknown record.

## Session and CSRF contract

The session identifier is an opaque 256-bit value stored only as a SHA-256
verifier. HTTPS uses `__Host-session; Secure; HttpOnly; SameSite=Lax; Path=/`.
Loopback HTTP development uses a narrowly scoped `session` cookie because
browsers reject `__Host-` cookies without `Secure`. Session lifetime is 30
minutes idle and 12 hours absolute. Session rows are durable and are revoked on
logout and password change.

The browser obtains a token from `GET /api/v1/auth/csrf` or the login/password
response and sends it exactly as:

```http
X-CSRF-Token: <csrf_token>
```

For pre-authentication, the token is checked against a short-lived server-side
CSRF context; the readable CSRF cookie is defense in depth and is not required
when the synchronizer token itself is valid. Every state-changing request requires that header and an allowed same-origin
`Origin` when supplied. Session cookies are never readable by JavaScript or
placed in URLs/storage.

Passwords are NFC-normalized, 15–256 Unicode code points, checked against the
blocklist `passwordpassword`, `correct horse battery staple`,
`letmein123456789`, and `qwertyuiopasdfgh`, and hashed with Argon2id using 19 MiB,
two iterations, and one lane. Login, registration, and password changes use
bounded account/client throttling.

## Library routes and invariants

The retained Assign09 routes are:

```text
POST/GET  /api/v1/programs
GET/PUT/DELETE /api/v1/programs/{id}
POST/GET  /api/v1/collections
GET/PUT/DELETE /api/v1/collections/{id}
POST /api/v1/collections/{id}/cases
PUT/DELETE /api/v1/collections/{id}/cases/{case_id}
```

Programs, collections, and cases retain their Assign09 schemas, validation,
ETags, `If-Match`, revisions, duplicate-name rules, ordered cases, and atomic
mutations. Names are trimmed and case-sensitive; source is limited to 100,000
Unicode characters, descriptions to 2,000, names to 200, collections to 500
cases, and each account to 10,000 total records. Page limits are 1–100,
defaulting to 50.

Cursor snapshots contain full representations and are bound to the account that
created them. Cursor tokens are opaque and process-local; they expire on a
service restart. IDs, timestamps, and revisions are server managed.

## Error envelope and examples

```json
{"error":{"code":"authentication_required","message":"Sign in to continue."}}
```

Common statuses are `400` validation, `401` authentication, `403` CSRF/origin,
`404` missing or foreign record, `409` duplicate/stale/capacity conflict,
`413` request limit, `415` media type, `428` missing `If-Match`, and `500`
internal error. API errors never redirect to HTML.

Authenticated mutation example:

```http
POST /api/v1/programs
Cookie: session=<browser-managed-cookie>
X-CSRF-Token: <session-bound-token>
Content-Type: application/json

{"name":"sum","source":"20 + 22"}
```

The separate `/rpc` schemas, methods, limits, and examples are in
[Assig07/RPC.md](Assig07/RPC.md).
