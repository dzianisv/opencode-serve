#!/usr/bin/env python3
"""Install only staged, hash-pinned code and instructions; never touch keys."""
import hashlib
import json
import os
from pathlib import Path
import secrets
import sys

home = Path('/home/engineer')
os.umask(0o077)
stage = Path(sys.argv[1])
if stage.parent != home / '.local/state' or not stage.name.startswith('github-app-auth.'):
    raise SystemExit('unsafe stage path')
if stage.is_symlink() or stage.stat().st_uid != os.getuid() or stage.stat().st_mode & 0o777 != 0o700:
    raise SystemExit('unsafe stage owner or mode')

payloads = {
    'native-github-app.mjs': 'baebcbcc9b478ca2eca658452e0824e37ad23ca03c2cf3b977857bb7e6ba8c59',
    'gh-env.sh': '94f5f5510575fd54e2613a8c3b3c1cbbee9671963d46789f2532fded17157446',
    'native-github-app.test.mjs': '27b38275c7c37088364f7968a55b31e8af947e40ca9fce223365553053404de1',
    'software-engineer-github-auth.SKILL.md': '43017d0ca44cb79f4c319980afc0d7424f5d5caaf13cc5c8e19e98fbfbd5d31c',
    'reviewer.AGENTS.md': 'cf88948a5f1ee87cd09a61f560510e5f3a06629168ed0559034147f2206e522c',
}

def digest(data):
    return hashlib.sha256(data).hexdigest()

contents = {}
for name, expected in payloads.items():
    p = stage / name
    if p.is_symlink() or p.stat().st_uid != os.getuid():
        raise SystemExit('unsafe staged payload: ' + name)
    data = p.read_bytes()
    if digest(data) != expected:
        raise SystemExit('staged payload hash mismatch: ' + name)
    contents[name] = data

roles = ['corporate-lawyer', 'marketing-manager', 'product-lead-agentpod',
         'product-lead-vibebrowser', 'software-engineer', 'support-engineer']
workspace = home / '.openclaw/workspaces'
original_shell = '1076c353f4e7d25da9d85b9e51616dadcb1e8fd138bf277d87082967c91bd98a'
changes = []
for role in roles:
    for skill in ['github', 'github-auth']:
        changes.append((workspace / role / 'skills' / skill / 'scripts/gh-env.sh',
                        'gh-env.sh', original_shell, 0o755))
changes.extend([
    (workspace / 'software-engineer/skills/github-auth/SKILL.md',
     'software-engineer-github-auth.SKILL.md', 'c61967799d9eaa2609b0ae5ea39238d2e0b8f5e1573d1856142b2aa6afb697cb', None),
    (workspace / 'reviewer/AGENTS.md', 'reviewer.AGENTS.md',
     '64d5729c6f8bc7155fdd1c90ab374ac3fd580a14e088f0c24931d9fd1d5f54cf', None),
    (home / '.config/openclaw/github-apps/native-github-app.mjs', 'native-github-app.mjs', None, 0o644),
    (workspace / 'reviewer/skills/github-auth/scripts/gh-env.sh', 'gh-env.sh', None, 0o755),
])

originals = {}
for target, _payload, expected, required_mode in changes:
    if expected is None:
        if os.path.lexists(target): raise SystemExit('new target already exists: ' + str(target))
        continue
    if target.is_symlink(): raise SystemExit('target is a symlink: ' + str(target))
    st = target.stat()
    if not target.is_file() or st.st_uid != os.getuid() or (required_mode is not None and st.st_mode & 0o777 != required_mode):
        raise SystemExit('unexpected target owner/type/mode: ' + str(target))
    old = target.read_bytes()
    if digest(old) != expected: raise SystemExit('original hash mismatch: ' + str(target))
    originals[str(target)] = {'sha256': expected, 'mode': st.st_mode & 0o777, 'uid': st.st_uid, 'bytes': old}

backup = stage / 'backup'
backup.mkdir(mode=0o700)
for target, _payload, _expected, _mode in changes:
    old = originals.get(str(target))
    if old is None: continue
    dest = backup / target.relative_to(home)
    dest.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    fd = os.open(dest, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, 'wb') as f:
        f.write(old['bytes']); f.flush(); os.fsync(f.fileno())
    if digest(dest.read_bytes()) != old['sha256']: raise SystemExit('backup hash mismatch: ' + str(target))

receipts = []
for target, payload, expected, new_mode in changes:
    old = originals.get(str(target))
    if old is not None:
        if target.is_symlink() or digest(target.read_bytes()) != expected: raise SystemExit('target changed after backup: ' + str(target))
        mode = old['mode']
    else:
        if os.path.lexists(target): raise SystemExit('new target appeared: ' + str(target))
        target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        mode = new_mode
    temp = target.parent / ('.github-app-code-' + secrets.token_hex(12))
    fd = os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, mode)
    with os.fdopen(fd, 'wb') as f:
        f.write(contents[payload]); f.flush(); os.fchmod(f.fileno(), mode); os.fsync(f.fileno())
    os.replace(temp, target)
    actual = digest(target.read_bytes())
    if actual != payloads[payload]: raise SystemExit('installed hash mismatch: ' + str(target))
    receipts.append({'path': str(target), 'before': expected, 'after': actual, 'mode': oct(mode)})

manifest = {'backup': str(backup), 'files': receipts}
fd = os.open(stage / 'receipt.json', os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
with os.fdopen(fd, 'w') as f: json.dump(manifest, f, indent=2)
print(json.dumps(manifest, indent=2))
