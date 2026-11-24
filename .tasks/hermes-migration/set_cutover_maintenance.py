#!/usr/bin/env python3
"""Temporarily inhibit uncoordinated systemd starts; no credential operations."""
import datetime
import json
import os
from pathlib import Path
import subprocess
import sys

home = Path.home()
lock = home / '.local/state/hermes-migration/cutover-maintenance.lock'
dropin = home / '.config/systemd/user/openclaw-gateway.service.d/90-hermes-cutover-maintenance.conf'
expected = b'[Unit]\nConditionPathExists=!/home/engineer/.local/state/hermes-migration/cutover-maintenance.lock\n'
if os.getuid() != 1002 or home != Path('/home/engineer'):
    raise SystemExit('Run only as engineer on the migration source')
action = sys.argv[1] if len(sys.argv) == 2 else ''
if action == 'enable':
    if lock.exists() or dropin.exists() or lock.is_symlink() or dropin.is_symlink():
        raise SystemExit('Maintenance target exists; inspect rather than overwrite')
    dropin.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    with os.fdopen(fd, 'w') as out:
        json.dump({'owner': 'agents-serve issue #4 migration', 'scope': 'temporary cutover start guard',
                   'started_at': datetime.datetime.now(datetime.timezone.utc).isoformat()}, out)
        out.write('\n')
    fd = os.open(dropin, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o644)
    with os.fdopen(fd, 'wb') as out:
        out.write(expected)
elif action == 'release':
    if lock.is_symlink() or dropin.is_symlink() or dropin.read_bytes() != expected:
        raise SystemExit('Maintenance guard differs; no change made')
    data = json.loads(lock.read_text())
    if data.get('owner') != 'agents-serve issue #4 migration':
        raise SystemExit('Maintenance owner differs; no change made')
    lock.unlink()
    dropin.unlink()
else:
    raise SystemExit('Use enable or release')
subprocess.run(['systemctl', '--user', 'daemon-reload'], check=True, capture_output=True, timeout=30)
print('cutover_start_guard=' + ('enabled' if action == 'enable' else 'released'))
