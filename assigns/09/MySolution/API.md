# LAMBDA-studio database API

Base URL: `http://127.0.0.1:8080`, JSON over HTTP, version `v1`. The service stores only source text and expected-outcome data; it never parses or runs LAMBDA.

## Limits and common rules

| Item | Limit |
|---|---:|
| Source UTF-8 bytes | 65,536 |
| Description UTF-8 bytes | 10,240 |
| Request body bytes | 262,144 |
| Page size | 1–100, default 50 |
| Cases per collection | 100 |
| Programs plus collections | 1,000 |

Names are trimmed, stored trimmed, and unique within their kind (or within one collection for cases). IDs are server-generated opaque UUID strings. Timestamps are UTC ISO-8601 strings ending in `Z`. New records have revision `1`; every successful update has revision +1. `ETag` is the strong quoted decimal revision, and every update/delete/case mutation requires the exact current value in `If-Match`. Missing records return `404` before precondition checking; a missing precondition on an existing record returns `428`; a stale one returns `409` with `current_revision`.

Successful JSON responses have `Content-Type: application/json`. Errors use `{ "error": { "code": "...", "message": "..." } }`. Codes are `invalid_request`, `record_not_found`, `duplicate_name`, `revision_conflict`, `capacity_limit`, `precondition_required`, `lambda_service_unavailable`, and `internal_error`.

## Routes

| Method | Path | Success |
|---|---|---|
| GET | `/api/v1/health` | `200 {status:"ok",version:"1.0"}` |
| POST | `/api/v1/programs` | `201 {program}` |
| GET | `/api/v1/programs?limit=50&cursor=...` | `200 {items,next_cursor}` |
| GET/PUT/DELETE | `/api/v1/programs/{id}` | `200 {program}` / `200 {program}` / `204` |
| POST | `/api/v1/collections` | `201 {collection}` |
| GET | `/api/v1/collections?limit=50&cursor=...` | `200 {items,next_cursor}` |
| GET/PUT/DELETE | `/api/v1/collections/{id}` | `200 {collection}` / `200 {collection}` / `204` |
| POST | `/api/v1/collections/{id}/cases` | `201 {collection}` |
| PUT/DELETE | `/api/v1/collections/{id}/cases/{case_id}` | `200 {collection}` / `200 {collection}` |
| POST | `/api/v1/lambda-rpc` | Forwards JSON-RPC to Assign07 and returns its JSON response |

Create/update bodies reject unknown fields. A program body is `{name, source, description?}`. A collection body is `{name, description?}`. A case body is `{name, source, expected, description?}`. Descriptions default to `""`.

Program: `id,name,source,description,created_at,updated_at,revision`.

Collection: `id,name,description,created_at,updated_at,revision,cases`; cases retain insertion order. A case is `id,name,source,expected,description`.

Expected values are exactly one of:

```json
{"kind":"value","value":"720"}
{"kind":"error","category":"syntax"}
{"kind":"error","category":"type"}
```

## Pagination

The first list request captures full representations, ordered by case-folded name then ID. It returns at most `limit` items and an opaque, server-generated `next_cursor`. Each next cursor represents the next position in that original snapshot; additions, updates, and deletions after the first request do not affect it. Cursor state is process-local and one-use. Unknown, malformed, reused, or post-restart cursors return `400 invalid_request`. Snapshots have no persistence and are cleared with the process.

## Examples

```http
POST /api/v1/programs
Content-Type: application/json

{"name":"identity","source":"\\x.x","description":"demo"}
```

```json
{"program":{"id":"…","name":"identity","source":"\\x.x","description":"demo","created_at":"2026-11-27T12:00:00.000Z","updated_at":"2026-11-27T12:00:00.000Z","revision":1}}
```

```http
GET /api/v1/programs?limit=1
```

```json
{"items":[{"id":"…","name":"identity","source":"\\x.x","description":"demo","created_at":"…","updated_at":"…","revision":1}],"next_cursor":"…"}
```

```http
PUT /api/v1/programs/…
If-Match: "1"
Content-Type: application/json

{"name":"identity-v2","source":"42"}
```

```json
{"error":{"code":"revision_conflict","message":"the record has changed","current_revision":2}}
```

An invalid `limit=0` returns `400` with `invalid_request`. Unsupported media type is `415`; oversized body is `413`; duplicate names and capacity are `409`; missing routes/records are `404`; unsupported methods on known routes are `405`; unexpected failures are `500`.

## LAMBDA3 integration proxy

The studio calls `POST /api/v1/lambda-rpc` on its own origin. Assign09 forwards that JSON-RPC payload to the Assign07 service configured by the `LAMBDA3_URL` environment variable, defaulting to `http://127.0.0.1:8000/rpc`. This avoids browser cross-origin restrictions. Assign09 transports the source and response only; it does not parse, type-check, interpret, or execute LAMBDA. The `make start` launcher starts Assign07 first, waits for its `service.health` response, and then starts Assign09. If Assign07 cannot start or is not ready, Assign09 is not started and the launcher reports the failure.

## OpenAPI

The machine-readable contract is in [`openapi.yaml`](openapi.yaml). The implementation uses a single `InMemoryDatabase` instance for the server lifetime. Stopping the Python process clears all records and cursors; there is intentionally no file, browser, SQLite, or cloud persistence.
