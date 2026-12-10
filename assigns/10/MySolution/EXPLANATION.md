# Design explanation

The browser uses an authentication adapter for CSRF and cookie auth and a
storage adapter for REST. Flask resolves each session to an account and
constructs an account-scoped `DatabaseService`. `SQLiteStore` loads only that
account's records inside a `BEGIN IMMEDIATE` transaction and commits complete
mutations with WAL/full synchronization.

Argon2id verifiers and SHA-256 session verifiers are server-side; credentials
are never returned. Cursor snapshots are process-local and expire on restart,
while accounts and library records are durable. Assign07's RPC adapter remains
separate and is the only LAMBDA execution boundary.
