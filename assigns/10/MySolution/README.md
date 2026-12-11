# Password-authenticated LAMBDA-studio

This Flask application adapts Assign09's REST API and real Assign07 `/rpc`
service to application-managed accounts and durable SQLite storage. Records
are scoped by immutable account ID resolved from an HttpOnly session cookie;
CRUD routes never execute LAMBDA source.

## Setup

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt pytest
make run
```

The service listens on `http://127.0.0.1:5000`. `DATABASE_PATH` defaults to
`data/lambda_studio.sqlite3`; `APP_HOST` and `APP_PORT` default to
`127.0.0.1` and `5000`. The sibling Assign07 `07/LAMBDA3` implementation is
required for `/rpc`. The studio's LAMBDA3 endpoint defaults to same-origin
`/rpc` and can be changed in the studio endpoint field.

Passwords are NFC-normalized, 15–256 Unicode code points, and checked against
the blocklist `passwordpassword`, `correct horse battery staple`,
`letmein123456789`, and `qwertyuiopasdfgh`. Argon2id uses 19 MiB, two
iterations, one lane.
Sessions use 256-bit opaque IDs, are hashed in SQLite, expire after 30 minutes
idle or 12 hours absolute, and are revoked on logout/password change. CSRF
tokens come from `GET /api/v1/auth/csrf` and login and are sent as
`X-CSRF-Token`; unsafe requests also require an exact same-origin `Origin` when
supplied. Password reset, email verification, MFA, social login, and recovery
are out of scope.

For loopback HTTP development only, the app uses `session` and `csrf` cookies
with `Secure` disabled so browsers accept them. HTTPS uses `__Host-session` and
`__Host-csrf` with `Secure`; non-loopback HTTP never receives usable insecure
session cookies. The server rejects non-loopback HTTP requests with an
`https_required` error.

SQLite uses foreign keys, WAL, `synchronous=FULL`, parameterized operations,
and one transaction per mutation. The schema is an initial schema created
idempotently at startup; future changes must use a versioned migration before
deployment. Run `make integrity` for an integrity check.

Create an online backup and validate it:

```sh
BACKUP_PATH=/secure/path/lambda-studio.sqlite3.backup make backup
```

Restore only while the service is stopped; the command validates the source,
copies it to a temporary file, validates the copy, and atomically replaces the
live database:

```sh
BACKUP_PATH=/secure/path/lambda-studio.sqlite3.backup make restore
```

Backups contain sensitive password/session verifiers and require restricted
access. They contain no usable raw session IDs, deployment keys, or environment
files. Accounts have no public deletion endpoint; the retention policy is to
retain records until an operator performs a controlled account/data deletion
from a validated backup or maintenance procedure.

```sh
make setup       # create/update .venv and install dependencies
make run         # start the local Flask service
make test        # run all automated tests
make integrity   # validate the live SQLite database
make backup      # create and validate an online SQLite backup
BACKUP_PATH=/path/to/backup make restore  # restore after stopping the service
make clean       # remove caches/intermediate files; preserve data
make clean-all   # clean plus remove .venv; preserve data
```

`clean` removes Python bytecode caches, pytest coverage/cache output, generated
build contents, and SQLite WAL/SHM temporary files. It does not remove
`data/lambda_studio.sqlite3`. `clean-all` also removes the local virtual
environment; run `make setup` afterward to recreate it.

See [API.md](API.md), [openapi.yaml](openapi.yaml), and [TESTING.md](TESTING.md).
