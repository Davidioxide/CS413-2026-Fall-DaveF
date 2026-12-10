"""Local SQLite backup and integrity commands; no HTTP credentials involved."""
import argparse, os
from dbservice.store import SQLiteStore

parser = argparse.ArgumentParser()
parser.add_argument('command', choices=['backup','check'])
parser.add_argument('--database', default=os.environ.get('DATABASE_PATH','data/lambda_studio.sqlite3'))
parser.add_argument('--destination', default='data/lambda_studio.backup.sqlite3')
args = parser.parse_args()
store = SQLiteStore(args.database)
if args.command == 'backup':
    store.backup(args.destination); check = SQLiteStore(args.destination).integrity_check()
    if check != 'ok': raise SystemExit(f'backup integrity failed: {check}')
    print(f'created and validated {args.destination}')
else:
    result = store.integrity_check(); print(result)
    raise SystemExit(0 if result == 'ok' else 1)
