PYTHON ?= python3
HOST ?= 127.0.0.1
PORT ?= 8080

.PHONY: check test test-live start stop clean
check:
	$(PYTHON) -m py_compile app.py storage.py validation.py launcher.py
	$(PYTHON) -c "import pathlib; assert 'fetch' in pathlib.Path('static/app.js').read_text()"
test:
	$(PYTHON) -m unittest discover -s tests -v
test-live:
	@PYTHON_BIN="$(PYTHON)" HOST="$(HOST)" PORT="$(PORT)" $(PYTHON) launcher.py start
	@trap 'PYTHON_BIN="$(PYTHON)" $(PYTHON) launcher.py stop' EXIT INT TERM; RUN_LIVE=1 LAMBDA3_URL="$${LAMBDA3_URL:-http://127.0.0.1:8000/rpc}" $(PYTHON) -m unittest discover -s tests -p 'test_studio.py' -v
start:
	@PYTHON_BIN="$(PYTHON)" HOST="$(HOST)" PORT="$(PORT)" $(PYTHON) launcher.py start
stop:
	@PYTHON_BIN="$(PYTHON)" $(PYTHON) launcher.py stop
clean:
	# Remove only generated runtime/build artifacts; source and submission files remain untouched.
	@PYTHON_BIN="$(PYTHON)" $(PYTHON) launcher.py stop >/dev/null 2>&1 || true
	@rm -rf build
	@find . -type d -name __pycache__ -prune -exec rm -rf {} +
	@find . -type f \( -name '*.pyc' -o -name '*.pyo' \) -delete
	@echo "Generated files removed"
