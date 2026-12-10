PYTHON ?= python3
export PYTHONPATH := .

test:
	$(PYTHON) -m pytest -q

run:
	$(PYTHON) app.py

backup:
	$(PYTHON) tools/db_admin.py backup --database "$${DATABASE_PATH:-data/lambda_studio.sqlite3}" --destination "$${BACKUP_PATH:-data/lambda_studio.backup.sqlite3}"

integrity:
	$(PYTHON) tools/db_admin.py check --database "$${DATABASE_PATH:-data/lambda_studio.sqlite3}"
