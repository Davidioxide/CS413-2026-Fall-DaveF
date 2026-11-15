"""Small JSON-RPC 2.0 HTTP service for the fixed lazy queen solver."""
from __future__ import annotations

import json
import logging
from pathlib import Path
import time
import uuid
from dataclasses import dataclass
from typing import Any

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, Response
from fastapi.staticfiles import StaticFiles
import uvicorn

from solver import LazyStream, make_stream

app = FastAPI(title="Animated N-Queens", version="1.0")
log = logging.getLogger("queens-rpc")
STREAM_TTL = 30 * 60


class ServiceError(Exception):
    def __init__(self, code: int, message: str, data: dict[str, Any] | None = None):
        self.code, self.message, self.data = code, message, data


@dataclass
class Entry:
    stream: LazyStream
    size: int
    touched: float


streams: dict[str, Entry] = {}
finished: set[str] = set()


def rpc_body(request_id: Any, result: Any = None, error: dict[str, Any] | None = None):
    body = {"jsonrpc": "2.0", "id": request_id}
    body["error" if error is not None else "result"] = error if error is not None else result
    return body


def rpc_error(exc: ServiceError):
    body = {"code": exc.code, "message": exc.message}
    if exc.data is not None:
        body["data"] = exc.data
    return body


def valid_id(value: Any) -> bool:
    return value is None or (isinstance(value, (str, int, float)) and not isinstance(value, bool))


def dispatch(payload: Any):
    if not isinstance(payload, dict) or payload.get("jsonrpc") != "2.0" \
            or not isinstance(payload.get("method"), str) \
            or ("id" in payload and not valid_id(payload["id"])) \
            or ("params" in payload and not isinstance(payload["params"], dict)):
        return rpc_body(None, error={"code": -32600, "message": "Invalid Request"}), False
    request_id = payload.get("id")
    notification = "id" not in payload
    params = payload.get("params", {})
    try:
        method = payload["method"]
        if method == "service.health":
            if params:
                raise ServiceError(-32602, "Invalid params")
            result = {"status": "ok", "version": "1.0"}
        elif method == "queens.open":
            size = params.get("size")
            if isinstance(size, bool) or not isinstance(size, int) or not 4 <= size <= 10:
                raise ServiceError(-32602, "Invalid params", {"field": "size", "expected": "integer 4 through 10"})
            stream_id = str(uuid.uuid4())
            streams[stream_id] = Entry(make_stream(size), size, time.monotonic())
            result = {"stream_id": stream_id, "size": size}
        elif method == "queens.next":
            stream_id, limit = params.get("stream_id"), params.get("limit")
            if not isinstance(stream_id, str) or isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 32:
                raise ServiceError(-32602, "Invalid params", {"fields": "stream_id and limit"})
            entry = streams.get(stream_id)
            if entry is None and stream_id in finished:
                result = {"events": [], "done": True}
                return (None if notification else rpc_body(request_id, result=result)), True
            if entry is None or time.monotonic() - entry.touched > STREAM_TTL:
                streams.pop(stream_id, None)
                raise ServiceError(-32004, "Unknown or expired stream ID")
            entry.touched = time.monotonic()
            events = []
            current = entry.stream
            complete = False
            for _ in range(limit):
                event = current.event
                events.append(event)
                if event["event"] == "done":
                    complete = True
                    streams.pop(stream_id, None)
                    finished.add(stream_id)
                    break
                try:
                    current = current.tail
                except StopIteration:
                    complete = True
                    streams.pop(stream_id, None)
                    finished.add(stream_id)
                    break
            if not complete:
                entry.stream = current
            result = {"events": events, "done": complete}
        elif method == "queens.close":
            stream_id = params.get("stream_id")
            if not isinstance(stream_id, str):
                raise ServiceError(-32602, "Invalid params", {"field": "stream_id"})
            streams.pop(stream_id, None)
            finished.discard(stream_id)
            result = {"closed": True}
        else:
            raise ServiceError(-32601, "Method not found")
    except ServiceError as exc:
        return (None if notification else rpc_body(request_id, error=rpc_error(exc))), True
    except Exception:
        log.exception("Unhandled RPC failure")
        return (None if notification else rpc_body(request_id, error={"code": -32603, "message": "Internal error"})), True
    return (None if notification else rpc_body(request_id, result=result)), True


@app.post("/rpc")
async def rpc(request: Request):
    if request.headers.get("content-type", "").split(";", 1)[0].strip().lower() != "application/json":
        return JSONResponse({"detail": "Content-Type must be application/json"}, status_code=415)
    try:
        payload = json.loads((await request.body()).decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        return JSONResponse(rpc_body(None, error={"code": -32700, "message": "Parse error"}))
    if isinstance(payload, list):
        if not payload:
            return JSONResponse(rpc_body(None, error={"code": -32600, "message": "Invalid Request"}))
        bodies = [body for item in payload for body, _ in [dispatch(item)] if body is not None]
        return Response(status_code=204) if not bodies else JSONResponse(bodies)
    body, _ = dispatch(payload)
    return Response(status_code=204) if body is None else JSONResponse(body)


# Serve the local browser client from the same process.  This mount is added
# after /rpc so the JSON-RPC route remains available to the client.
app.mount("/", StaticFiles(directory=Path(__file__).parent, html=True), name="web")


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000)
