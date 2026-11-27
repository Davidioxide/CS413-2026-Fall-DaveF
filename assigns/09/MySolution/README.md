# LAMBDA-studio database service

Python 3.12+ standard library implementation of Assignment 9. It provides a REST API and browser studio at `http://127.0.0.1:8080/`.

## Run

```sh
cd MySolution
make check
make test
make start
# later, stop the background server with:
make stop
# with Assign07 installed, run the real end-to-end integration test:
make test-live
```

`make start` launches Assign07 first, waits for its JSON-RPC health response, then launches Assign09 in the background and returns immediately. PID files and logs are stored in `build/lambda3.pid`, `build/lambda3.log`, `build/server.pid`, and `build/server.log`; use `make stop` to stop the services started by this launcher. If either service is already healthy, it is reused rather than duplicated. If another service owns a port, use `LAMBDA3_PORT=8001` or `PORT=8081` as appropriate. Open the Assign09 URL in a browser. Use New, edit the fields, and save. The studio uses a `StoreClient` adapter so HTTP/ETag/error details stay out of the UI workflow. It marks edits as unsaved, reports stale revision conflicts, and offers Reload. Collection cases are stored as source snapshots.

The browser calls Assign09’s same-origin `/api/v1/lambda-rpc` proxy, which forwards to `LAMBDA3_URL` (default `http://127.0.0.1:8000/rpc`). This avoids browser CORS failures while keeping LAMBDA execution in Assign07. Configure another endpoint with `LAMBDA3_URL=http://host:port/rpc make start`. The launcher checks Assign07’s declared `requirements.txt` and installs missing FastAPI/uvicorn dependencies with the selected Python interpreter before starting it; first startup may require network access. If dependency installation or either service startup fails, the launcher stops any process it started and does not leave a partially started Assign09 service. If Assign07 is unavailable after startup, the studio reports a clear service-unavailable failure rather than `Failed to fetch`.

Use `make clean` when you want to return the working directory to a source-only state. It removes the generated `build/` directory containing server logs and PIDs, plus Python bytecode (`.pyc`/`.pyo`) and `__pycache__` directories created by checks or tests. It does not remove source code, documentation, tests, or the in-memory database contents; database contents disappear only when the server process stops.

The database is intentionally in memory: browser reloads and separate HTTP requests retain data while this process runs, but stopping/restarting it clears records and cursors. No persistence layer is used.

Limits, schemas, examples, error codes, ETags, and snapshot pagination are in [API.md](API.md); machine-readable route documentation is [openapi.yaml](openapi.yaml). The architecture is in [architecture.md](architecture.md), and test mapping is in [TESTING.md](TESTING.md).

## Interactive web-app smoke test

Use four cases for an adequate manual demonstration. Start both services through the Assign09 launcher:

```sh
make -C ../../07/MySolution install
make start
```

Open `http://127.0.0.1:8080/` and create/save a program named `Interactive demo` with source `20 + 22`. Create/save a collection named `Four checks`, then add these cases in order:

| Case | Source | Expected outcome |
|---|---|---|
| addition | `20 + 22` | value `42` |
| tuple | `(1, true)` | value `(1, true)` |
| syntax failure | `if then` | syntax error |
| type failure | `1 + true` | type error |

Click **Run collection**. All four cases should display `PASS`, including both error cases, and execution should continue through the entire collection. Reload the page, reopen `Interactive demo` and `Four checks`, and confirm the saved data remains available. Finally run `make stop`.

If Assign07 is unavailable, the cases should report a clear `LAMBDA3 service is unavailable` message; that indicates a service-startup problem, not invalid test input.
