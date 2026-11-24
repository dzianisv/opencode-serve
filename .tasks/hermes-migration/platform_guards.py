#!/usr/bin/env python3
"""Non-destructive platform checks. Findings are emitted to the scheduled job."""
import argparse
import os
import shlex
import shutil
import sqlite3
import subprocess
from pathlib import Path

ROOT = Path.home() / '.local/share/openclaw-board-archive'


def disk():
    free = shutil.disk_usage('/').free / (1024 ** 3)
    if free < 6:
        print(f'DISK LOW: {free:.1f} GiB free; floor 6 GiB. Investigate safe cache reclamation; preserve active workspaces.')


def credentials():
    # Probe both the gateway's inherited environment and the env file explicitly
    # sourced by the VibeBrowser CI monitor, without logging tokens or stderr.
    envs = [('gateway', dict(os.environ))]
    path = Path.home() / '.env.d/github.env'
    if path.exists():
        env = dict(os.environ)
        env.pop('GH_TOKEN', None)
        env.pop('GITHUB_TOKEN', None)
        try:
            for line in path.read_text().splitlines():
                line = line.strip().removeprefix('export ')
                key, sep, value = line.partition('=')
                if sep and key in ('GH_TOKEN', 'GITHUB_TOKEN'):
                    words = shlex.split(value, comments=True)
                    if len(words) != 1 or '$' in words[0] or '`' in words[0]:
                        raise ValueError('nonliteral value')
                    env['GH_TOKEN'] = words[0]
                    break
            envs.append(('github.env', env))
        except (OSError, ValueError):
            print('GH AUTH UNKNOWN: cannot safely parse github.env; check worker auth manually.')
    for name, env in envs:
        try:
            r = subprocess.run(['gh', 'api', 'user', '--jq', '.login'], capture_output=True, text=True, timeout=25, env=env)
        except (OSError, subprocess.TimeoutExpired) as e:
            print(f'GH AUTH UNKNOWN: {name} probe failed ({type(e).__name__}).')
            continue
        if r.returncode:
            print(f'GH AUTH ERROR: {name} authentication failed; check token shadowing and connectivity without exposing credentials.')


def workspace():
    for db in sorted(ROOT.glob('*/kanban.db')):
        c = sqlite3.connect(f'file:{db}?mode=ro', uri=True)
        for task, status, path in c.execute("SELECT id,status,workspace_path FROM tasks WHERE workspace_kind='worktree' AND status IN ('running','ready','scheduled')"):
            try:
                exists = bool(path) and Path(path).is_dir()
            except OSError as exc:
                print(f'WORKSPACE UNKNOWN: {db.parent.name}/{task}: {type(exc).__name__} inspecting {path}')
                continue
            if not exists:
                print(f'WORKSPACE MISSING: {db.parent.name}/{task} ({status}): {path or "unset"}; preserve task and recover workspace before dispatch.')
                continue
            try:
                r = subprocess.run(['git', '-C', path, 'config', '--get', 'remote.origin.url'], capture_output=True, text=True, timeout=15)
            except (OSError, subprocess.TimeoutExpired):
                print(f'WORKSPACE UNKNOWN: {db.parent.name}/{task}: cannot inspect origin')
                continue
            if r.returncode:
                print(f'WORKSPACE UNKNOWN: {db.parent.name}/{task}: cannot inspect origin')
            elif 'VibeWebAgent' in r.stdout and not (Path(path, '.git').exists() and Path(path, 'lib/extension/tools').is_dir()):
                print(f'WORKSPACE STUB: {db.parent.name}/{task} ({status}) {path}; recover the correct checkout before dispatch.')
        c.close()


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('guard', choices=('disk', 'credentials', 'workspace'))
    a = p.parse_args()
    {'disk': disk, 'credentials': credentials, 'workspace': workspace}[a.guard]()
