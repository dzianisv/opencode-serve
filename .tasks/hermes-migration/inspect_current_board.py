#!/usr/bin/env python3
"""Read-only consistency and preservation metadata for the quiesced board."""
import datetime
import hashlib
import json
from pathlib import Path
import sqlite3

home = Path.home()
db = home / '.hermes/kanban.db'
wal = db.with_name('kanban.db-wal')
wake = home / '.hermes/.openclaw-kanban-wake'
wal_bytes = wal.stat().st_size if wal.exists() else 0
# An empty WAL permits immutable reads without creating/updating sidecars.
uri = db.as_uri() + ('?mode=ro&immutable=1' if wal_bytes == 0 else '?mode=ro')
connection = sqlite3.connect(uri, uri=True, timeout=15)
connection.execute('PRAGMA query_only=ON')
try:
    if [row[0] for row in connection.execute('PRAGMA quick_check')] != ['ok']:
        raise SystemExit('Current board consistency check failed')
    tables = ('tasks', 'task_comments', 'task_events', 'task_runs', 'task_links',
              'task_attachments', 'kanban_notify_subs', 'task_review_records')
    counts = {name: connection.execute('SELECT count(*) FROM "' + name + '"').fetchone()[0]
              for name in tables}
    maximum = connection.execute('SELECT max(id) FROM task_events').fetchone()[0]
finally:
    connection.close()
if not wake.is_dir() or wake.is_symlink():
    raise SystemExit('Current wake state is missing or not a real directory')
hashes = {path.name: hashlib.sha256(path.read_bytes()).hexdigest()
          for path in wake.iterdir() if path.is_file() and not path.is_symlink()}
result = {'at': datetime.datetime.now(datetime.timezone.utc).isoformat(),
          'quick_check': 'ok', 'main_db_bytes': db.stat().st_size,
          'main_db_sha256': hashlib.sha256(db.read_bytes()).hexdigest(),
          'wal_bytes': wal.stat().st_size if wal.exists() else 0,
          'row_counts': counts, 'max_event_id': maximum, 'wake_file_sha256': hashes}
output = home / '.local/state/hermes-migration/current-board-state-before-move.json'
output.write_text(json.dumps(result, indent=2) + '\n')
output.chmod(0o600)
print(json.dumps(result))
