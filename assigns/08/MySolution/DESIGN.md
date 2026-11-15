# Animated N-Queens Search Design

## State and invariant

The solver state is `(size, row, board)`. `board` is an immutable tuple whose
index is the row and whose value is the queen column; it contains exactly one
queen for each row below `row`, and those queens are mutually non-attacking.
Candidates are tried in column order `0 .. size-1`.

## CPS and laziness

`search(row, board, on_solution, on_exhausted)` has the conceptual type
`(Board, (Board, unit -> Stream) -> Stream, unit -> Stream) -> Stream`.
`on_solution(board, resume)` emits a solution and stores `resume` as its lazy
tail. Failure continuations have type `unit -> Stream`: a nested failure first
emits `backtrack`, then resumes the next column; exhausting the root emits the
single `done` event. The safety checker calls either `on_safe` or
`on_conflict`, never returning a Boolean to search.

Each `LazyStream` cell stores its event immediately and a memoized tail thunk.
Thus `make_stream` only creates the first `try` cell. Forcing a tail performs
only enough CPS work to create the next event; no complete solution list is
materialized. `lambda_queens.lam` is the executable LAMBDA3 reference for the
same stream discipline; `solver.py` adds the complete event trace and variable
board size required by the service.

## Event schema

Every event has `event`; `try`, `place`, `reject`, and `backtrack` also have
`column`, `row`, and `board`; `solution` has `board`; `done` has no extra data.
Boards are JSON arrays in row order.

## RPC examples

```json
{"jsonrpc":"2.0","method":"service.health","params":{},"id":1}
{"jsonrpc":"2.0","method":"queens.open","params":{"size":8},"id":2}
{"jsonrpc":"2.0","method":"queens.next","params":{"stream_id":"...","limit":2},"id":3}
{"jsonrpc":"2.0","method":"queens.close","params":{"stream_id":"..."},"id":4}
```

The corresponding result objects are `{status:"ok",version:"1.0"}`, an
unguessable stream ID and size, an events array with `done`, and
`{closed:true}`. Notifications receive HTTP 204 and no body. Invalid envelopes,
methods, parameters, and stream IDs use JSON-RPC `-32600`, `-32601`, `-32602`,
and application code `-32004` respectively. Streams expire after 30 minutes of
inactivity, are removed on close or exhaustion, and are process-local.

## Components

```text
Browser (HTML/CSS/JS)
        | POST JSON-RPC /rpc
        v
HTTP endpoint -> dispatcher -> stream table (UUID, LazyStream, last-used)
                                      |
                                      v
                              CPS LAMBDA3-style solver
                                      |
                               memoized lazy stream
```

The browser asks for small batches while playing, so transport, search, and
rendering remain incremental and independently testable.
