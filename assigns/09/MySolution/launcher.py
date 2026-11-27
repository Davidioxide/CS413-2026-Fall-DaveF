"""Start and stop the Assign09 server together with its Assign07 dependency."""
from __future__ import annotations

import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time
from urllib.error import URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent
BUILD = ROOT / "build"

def _url(name, default):
    return os.environ.get(name, default).rstrip("/")

def lambda_url():
    return _url("LAMBDA3_URL", "http://127.0.0.1:8000/rpc")

def studio_url():
    host = os.environ.get("HOST", "127.0.0.1")
    port = os.environ.get("PORT", "8080")
    return f"http://{host}:{port}"

def _pid_file(name): return BUILD / f"{name}.pid"

def _pid(name):
    try: return int(_pid_file(name).read_text().strip())
    except (FileNotFoundError, ValueError): return None

def _alive(pid):
    if pid is None: return False
    try: os.kill(pid, 0); return True
    except OSError: return False

def _probe(url, payload):
    try:
        request = Request(url, data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"})
        with urlopen(request, timeout=0.7) as response:
            body = json.loads(response.read().decode())
        return response.status == 200 and body.get("result") == {"status": "ok", "version": "1.0"}
    except (OSError, URLError, ValueError, json.JSONDecodeError):
        return False

def lambda_ready(): return _probe(lambda_url(), {"jsonrpc": "2.0", "id": "health", "method": "service.health", "params": {}})

def studio_ready():
    try:
        with urlopen(studio_url() + "/api/v1/health", timeout=0.7) as response:
            return response.status == 200 and json.loads(response.read().decode()).get("status") == "ok"
    except (OSError, URLError, ValueError, json.JSONDecodeError):
        return False

def _wait(check, label, timeout=10):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if check(): return
        time.sleep(0.1)
    raise RuntimeError(f"{label} did not become ready; see build/{label}.log")

def _start(name, command, log_name):
    BUILD.mkdir(exist_ok=True)
    log = (BUILD / log_name).open("ab")
    try:
        process = subprocess.Popen(command, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
    finally:
        log.close()
    _pid_file(name).write_text(str(process.pid))
    return process.pid

def _stop(name):
    pid = _pid(name)
    if not pid:
        _pid_file(name).unlink(missing_ok=True)
        return False
    try:
        os.kill(pid, signal.SIGTERM)
    except ProcessLookupError:
        pass
    deadline = time.monotonic() + 3
    while _alive(pid) and time.monotonic() < deadline: time.sleep(0.05)
    if _alive(pid):
        try: os.kill(pid, signal.SIGKILL)
        except ProcessLookupError: pass
    _pid_file(name).unlink(missing_ok=True)
    return True

def _lambda_command(python=None):
    parsed = urlsplit(lambda_url())
    host = os.environ.get("LAMBDA3_HOST", parsed.hostname or "127.0.0.1")
    port = os.environ.get("LAMBDA3_PORT", str(parsed.port or 8000))
    assign07 = Path(os.environ.get("ASSIGN07_DIR", str(ROOT.parent.parent / "07" / "MySolution"))).expanduser()
    server = assign07 / "server.py"
    if not server.is_file(): raise RuntimeError(f"Assign07 server not found: {server}")
    python = python or _assign07_python()
    return [python, str(server), "--host", host, "--port", port]

def _assign07_python():
    base = os.environ.get("PYTHON_BIN", sys.executable)
    candidate = BUILD / "assign07-venv" / "bin" / "python"
    return str(candidate) if candidate.is_file() else base

def _ensure_lambda_dependencies():
    assign07 = Path(os.environ.get("ASSIGN07_DIR", str(ROOT.parent.parent / "07" / "MySolution"))).expanduser()
    requirements = assign07 / "requirements.txt"
    base = os.environ.get("PYTHON_BIN", sys.executable)
    BUILD.mkdir(exist_ok=True)
    python = _assign07_python()
    check = subprocess.run([python, "-c", "import fastapi, uvicorn"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if check.returncode == 0: return python
    if not requirements.is_file(): raise RuntimeError(f"Assign07 dependency file not found: {requirements}")
    venv = BUILD / "assign07-venv"
    print(f"Creating Assign07 environment at {venv}")
    subprocess.run([base, "-m", "venv", str(venv)], check=True)
    python = _assign07_python()
    print(f"Installing Assign07 dependencies from {requirements}")
    subprocess.run([python, "-m", "pip", "install", "--disable-pip-version-check", "-r", str(requirements)], check=True)
    return python

def start():
    started = []
    try:
        if not lambda_ready():
            lambda_python = _ensure_lambda_dependencies()
            if not _alive(_pid("lambda3")):
                _start("lambda3", _lambda_command(lambda_python), "lambda3.log"); started.append("lambda3")
            _wait(lambda_ready, "lambda3")
        if not studio_ready():
            if not _alive(_pid("server")):
                python = os.environ.get("PYTHON_BIN", sys.executable)
                _start("server", [python, str(ROOT / "app.py"), "--host", os.environ.get("HOST", "127.0.0.1"), "--port", os.environ.get("PORT", "8080")], "server.log"); started.append("server")
            _wait(studio_ready, "server")
        print(f"Assign07 ready at {lambda_url()}")
        print(f"Assign09 ready at {studio_url()}/")
    except Exception:
        for name in reversed(started): _stop(name)
        raise

def stop():
    stopped_server, stopped_lambda = _stop("server"), _stop("lambda3")
    print("Assign09 stopped" if stopped_server else "Assign09 was not managed by this launcher")
    print("Assign07 stopped" if stopped_lambda else "Assign07 was not managed by this launcher")

if __name__ == "__main__":
    try:
        if len(sys.argv) != 2 or sys.argv[1] not in {"start", "stop"}: raise RuntimeError("usage: launcher.py start|stop")
        start() if sys.argv[1] == "start" else stop()
    except Exception as exc:
        print(f"startup error: {exc}", file=sys.stderr)
        raise SystemExit(1)
