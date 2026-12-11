PYTHON ?= .venv/bin/python
PIP ?= .venv/bin/pip
export PYTHONPATH := .

.PHONY: setup test run backup restore integrity clean clean-all

setup:
	@test -x .venv/bin/python || python3 -m venv .venv
	$(PIP) install -r requirements.txt pytest

test:
	$(MAKE) setup
	$(PYTHON) -m pytest -q

run:
	$(MAKE) setup
	$(PYTHON) app.py

backup:
	$(MAKE) setup
	$(PYTHON) tools/db_admin.py backup --database "$${DATABASE_PATH:-data/lambda_studio.sqlite3}" --destination "$${BACKUP_PATH:-data/lambda_studio.backup.sqlite3}"

integrity:
	$(MAKE) setup
	$(PYTHON) tools/db_admin.py check --database "$${DATABASE_PATH:-data/lambda_studio.sqlite3}"

restore:
	$(MAKE) setup
	@test -n "$${BACKUP_PATH:-}" || (echo 'Set BACKUP_PATH to a validated SQLite backup.'; exit 1)
	$(PYTHON) tools/db_admin.py restore --database "$${DATABASE_PATH:-data/lambda_studio.sqlite3}" --source "$${BACKUP_PATH}" --force

# Remove generated caches and intermediate files, but preserve the live database.
clean:
	find . -type d -name __pycache__ -prune -exec rm -rf {} +
	rm -rf .pytest_cache .coverage .coverage.*
	@if [ -d build ]; then find build -mindepth 1 -maxdepth 1 -exec rm -rf {} +; fi
	@if [ -d data ]; then find data -type f \( -name '*.sqlite3-shm' -o -name '*.sqlite3-wal' \) -delete; fi

# Remove generated files and the local virtual environment. The database remains.
clean-all: clean
	rm -rf .venv
