# Assignment 08: Animated N-Queens

This directory contains the CPS/lazy-stream N-Queens solver, its JSON-RPC
service, and a browser animation client. The required board size is 8; the
solver and service also accept sizes 4 through 10.

## Run locally

From this directory:

```sh
python3 -m pip install -r requirements.txt
python3 server.py
```

Open `http://127.0.0.1:8000/` in a browser. The server exposes `POST /rpc`.
The browser requests event batches incrementally; it does not download the
complete search trace.

The main files are:

- `solver.py` — CPS search and memoized lazy event stream.
- `lambda_queens.lam` — supplied-LAMBDA3 executable reference stream.
- `server.py` — fixed JSON-RPC service and process-local stream table.
- `index.html`, `style.css`, `app.js` — browser animation.
- `DESIGN.md` — state, continuation, event, RPC, and component design.
- `TESTING.md` — verification commands and expected results.

The service evaluates only this fixed reviewed solver. It never accepts or
executes LAMBDA source code from HTTP requests.
