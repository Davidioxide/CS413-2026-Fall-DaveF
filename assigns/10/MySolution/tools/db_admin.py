"""Local SQLite backup and integrity commands; no HTTP credentials involved."""
import argparse, os, sqlite3, tempfile
from pathlib import Path
from dbservice.store import SQLiteStore

parser = argparse.ArgumentParser()
parser.add_argument('command', choices=['backup','check','restore'])
parser.add_argument('--database', default=os.environ.get('DATABASE_PATH','data/lambda_studio.sqlite3'))
parser.add_argument('--destination', default='data/lambda_studio.backup.sqlite3')
parser.add_argument('--source', help='validated SQLite backup to restore')
parser.add_argument('--force', action='store_true', help='replace the live database')
args = parser.parse_args()
store = SQLiteStore(args.database)
if args.command == 'backup':
    store.backup(args.destination); check = SQLiteStore(args.destination).integrity_check()
    if check != 'ok': raise SystemExit(f'backup integrity failed: {check}')
    print(f'created and validated {args.destination}')
elif args.command == 'check':
    result = store.integrity_check(); print(result)
    raise SystemExit(0 if result == 'ok' else 1)
else:
    if not args.source: parser.error('restore requires --source')
    source = Path(args.source).resolve(); target = Path(args.database).resolve()
    if source == target: parser.error('source and database must be different files')
    if not source.exists(): parser.error(f'backup does not exist: {source}')
    if SQLiteStore(str(source)).integrity_check() != 'ok': parser.error('backup failed integrity validation')
    if target.exists() and not args.force: parser.error('live database exists; use --force after validating the backup')
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=f".{target.name}.restore-", dir=target.parent)
    os.close(fd); os.unlink(temporary)
    source_db = sqlite3.connect(str(source)); target_db = sqlite3.connect(temporary)
    try:
        with target_db: source_db.backup(target_db)
    finally:
        source_db.close(); target_db.close()
    if SQLiteStore(temporary).integrity_check() != 'ok':
        os.unlink(temporary); parser.error('restored temporary database failed integrity validation')
    os.replace(temporary, target)
    print(f'restored validated backup to {target}')
