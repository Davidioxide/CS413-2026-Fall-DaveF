# Testing

## Automated solver tests

From `08/MySolution`:

```sh
make test
```

The tests verify that:

- opening a size-10 stream creates only the first `try` cell;
- the size-4 search returns the two known solutions and one `done` event;
- the size-8 search returns exactly 92 distinct solutions.

The LAMBDA3 reference can be parsed, type-checked, and evaluated with:

```sh
PYTHONPATH=../LAMBDA3 python3 - <<'PY'
from pathlib import Path
import lambda3 as L
expression, typ = L.d0exp_parse_and_typecheck(Path('lambda_queens.lam').read_text())
print(L.format_type(typ))
print(L.d0val_format(L.d0exp_evaluate(expression)))
PY
```

Expected output includes `Lazy[Stcn[(sint, sint, List[sint])]]` and `<lazy>`.

## Manual RPC checks

Start the server with `python3 server.py`, then send JSON-RPC requests using a
client such as `curl`:

```sh
curl -s -H 'Content-Type: application/json' \
  -d '{"jsonrpc":"2.0","method":"service.health","params":{},"id":1}' \
  http://127.0.0.1:8000/rpc

curl -s -H 'Content-Type: application/json' \
  -d '{"jsonrpc":"2.0","method":"queens.open","params":{"size":8},"id":2}' \
  http://127.0.0.1:8000/rpc
```

Use the returned `stream_id` with `queens.next` and a limit from 1 through 32.
The first event is a `try` event. A completed response contains exactly one
`done` event and has `done: true`; a subsequent `queens.next` returns an empty
event list with `done: true`. `queens.close` releases an open stream.

Also check invalid sizes, limits, unknown IDs, malformed JSON-RPC envelopes,
notifications, and unsupported methods. The documented error codes are
`-32600`, `-32601`, `-32602`, `-32603`, and application code `-32004` for an
unknown or expired stream ID.

## Browser checks

Open the local page and verify Start, Step, Play/Pause, Next solution, and
Reset. Confirm that `try`, `place`, `reject`, `backtrack`, and `solution` have
distinct visual states, the solution count increases only on solution events,
and completion is reported separately from finding a solution.
