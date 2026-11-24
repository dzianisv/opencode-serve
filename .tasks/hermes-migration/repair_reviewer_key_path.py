#!/usr/bin/env python3
"""Repair only the retired key path; do not rotate any credential."""
import os
from pathlib import Path
import re
import shlex
import stat
import tempfile

home = Path.home()
path = home / '.env.d/gh-app-review.env'
target = home / '.config/openclaw/github-apps/reviewer/private-key.pem'
info = path.lstat()
if path.is_symlink() or not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid():
    raise SystemExit('Refused unexpected reviewer environment file')
key_info = target.lstat()
if target.is_symlink() or not stat.S_ISREG(key_info.st_mode) or key_info.st_uid != os.getuid() or stat.S_IMODE(key_info.st_mode) != 0o600:
    raise SystemExit('Existing native reviewer key is not owner-private')
original = path.read_bytes()
text = original.decode()
values = {}
for line in text.splitlines():
    match = re.match(r'\s*(?:export\s+)?(GH_APP_ID|GH_APP_PRIVATE_KEY_PATH)=(.*)$', line)
    if match:
        parts = shlex.split(match[2], comments=True)
        if len(parts) != 1 or match[1] in values:
            raise SystemExit('Ambiguous reviewer environment assignment')
        values[match[1]] = parts[0]
if values.get('GH_APP_ID') != '4995920':
    raise SystemExit('Reviewer App ID differs from the verified identity')
current = values.get('GH_APP_PRIVATE_KEY_PATH')
if current == str(target):
    print('reviewer_key_path_already_native=true credential_rotated=false')
    raise SystemExit(0)
allowed = {'/Users/engineer/.hermes/profiles/reviewer/secrets/agentpodreviewer.pem',
           '/home/engineer/.hermes/profiles/reviewer/secrets/agentpodreviewer.pem'}
if current not in allowed:
    raise SystemExit('Unexpected reviewer key path; no change made')
changed, count = re.subn(r'(?m)^(\s*(?:export\s+)?GH_APP_PRIVATE_KEY_PATH=).*$',
                        lambda m: m[1] + shlex.quote(str(target)), text)
if count != 1:
    raise SystemExit('Reviewer key assignment not unique')
backup = home / '.local/state/hermes-migration/reviewer-env-path-backup-20261116.env'
with backup.open('xb') as out:
    os.fchmod(out.fileno(), 0o600)
    out.write(original)
fd, temp = tempfile.mkstemp(prefix='.reviewer-path-', dir=path.parent)
try:
    with os.fdopen(fd, 'wb') as out:
        os.fchmod(out.fileno(), stat.S_IMODE(info.st_mode))
        out.write(changed.encode())
        out.flush()
        os.fsync(out.fileno())
    if path.stat().st_ino != info.st_ino or path.read_bytes() != original:
        raise RuntimeError('Reviewer configuration changed concurrently')
    os.replace(temp, path)
finally:
    if os.path.exists(temp):
        os.unlink(temp)
print('reviewer_key_path_native=true credential_rotated=false source_unchanged=true')
