# Testing

Run `make test`. The Makefile creates/updates `.venv`, installs the declared
dependencies, and runs every suite against isolated temporary SQLite databases.

| Suite | Coverage |
|---|---|
| `test_authentication.py` | Registration validation, 15-character password policy, normalization, generic credentials, malformed verifiers, public account fields |
| `test_sessions_csrf.py` | Cookie attributes, CSRF/origin checks, session revocation, password rotation, CSRF refresh, authenticated saves |
| `test_authorization.py` | Per-account program/collection/case isolation, authenticated route protection, session-derived ownership |
| `test_persistence.py` | Restart durability, SQLite integrity, online backup validation |
| `test_api_invariants.py` | ETags, stale writes, duplicate names, ordered cases |
| `test_rpc.py` | Public JSON-RPC health, parameter validation, unknown methods |
| `test_api.py` | HTTP and studio asset smoke tests |

Static checks:

```sh
python3 -m py_compile dbservice/*.py tests/*.py tools/*.py app.py
node --check studio/app.js
```

Database recovery checks:

```sh
make integrity
BACKUP_PATH=/secure/path/lambda-studio.sqlite3.backup make backup
# Stop the service before restoring.
BACKUP_PATH=/secure/path/lambda-studio.sqlite3.backup make restore
```

The restore command validates the source and a temporary restored copy before
atomically replacing the live database. The real Assign07 LAMBDA3 integration
demo is run separately after starting the service:

```sh
make run
python tools/integration_demo.py
```

The demo registers a temporary account, authenticates with cookies and CSRF,
saves/reloads a program, creates value and syntax-error cases, executes them
through the real `/rpc` interpreter, and removes its records. It must not be
run against a production database.
