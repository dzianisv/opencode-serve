#!/usr/bin/env python3
"""Read the preserved board SQLite files without the former scheduler."""
import argparse
import json
import sqlite3
from pathlib import Path

ROOT = Path.home() / '.local/share/openclaw-board-archive'


def main():
    p = argparse.ArgumentParser()
    p.add_argument('board', choices=('default', 'vibebrowser', 'xsense-telegram-worker', 'agentic-trading', 'codebridge', 'content-machine', 'replay-other'))
    p.add_argument('action', choices=('list', 'show'))
    p.add_argument('id', nargs='?')
    p.add_argument('--status')
    a = p.parse_args()
    db = ROOT / a.board / 'kanban.db'
    c = sqlite3.connect(f'file:{db}?mode=ro', uri=True)
    c.row_factory = sqlite3.Row
    if a.action == 'list':
        sql = 'SELECT * FROM tasks' + (' WHERE status = ?' if a.status else '') + ' ORDER BY created_at DESC'
        print(json.dumps([dict(r) for r in c.execute(sql, (a.status,) if a.status else ())], default=str))
    else:
        if not a.id:
            p.error('show requires an id')
        task = c.execute('SELECT * FROM tasks WHERE id = ?', (a.id,)).fetchone()
        if task is None:
            raise SystemExit('task not found')
        result = {'task': dict(task)}
        for table in ('task_comments', 'task_events', 'task_runs'):
            result[table] = [dict(r) for r in c.execute(f'SELECT * FROM {table} WHERE task_id = ? ORDER BY id', (a.id,))]
        print(json.dumps(result, default=str))


if __name__ == '__main__':
    main()
