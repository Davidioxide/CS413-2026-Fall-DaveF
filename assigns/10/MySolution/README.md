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
required for `/rpc`.

Passwords are NFC-normalized, 6–256 Unicode code points, and checked against a
common-password blocklist. Argon2id uses 19 MiB, two iterations, one lane.
Sessions use 256-bit opaque IDs, are hashed in SQLite, expire after 30 minutes
idle or 12 hours absolute, and are revoked on logout/password change. CSRF
tokens come from `GET /api/v1/auth/csrf` and login and are sent as
`X-CSRF-Token`; unsafe requests also require an exact same-origin `Origin` when
supplied. Password reset, email verification, MFA, social login, and recovery
are out of scope.

For loopback HTTP development only, the app uses `session` and `csrf` cookies
with `Secure` disabled so browsers accept them. HTTPS uses `__Host-session` and
`__Host-csrf` with `Secure`; non-loopback HTTP never receives usable insecure
session cookies.

SQLite uses foreign keys, WAL, `synchronous=FULL`, parameterized operations,
and one transaction per mutation. Run `make integrity` for an integrity check;
use `tools/backup_restore.py` for safe online backups. Keep backups outside
`data/` and never include environment files, keys, or raw sessions.

```sh
make setup       # create/update .venv and install dependencies
make run         # start the local Flask service
make test        # run all automated tests
make integrity   # validate the live SQLite database
make backup      # create and validate an online SQLite backup
make clean       # remove caches/intermediate files; preserve data
make clean-all   # clean plus remove .venv; preserve data
```

`clean` removes Python bytecode caches, pytest coverage/cache output, generated
build contents, and SQLite WAL/SHM temporary files. It does not remove
`data/lambda_studio.sqlite3`. `clean-all` also removes the local virtual
environment; run `make setup` afterward to recreate it.

See [API.md](API.md), [openapi.yaml](openapi.yaml), and [TESTING.md](TESTING.md).
