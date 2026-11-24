#!/usr/bin/env python3
"""Install or restore the staged OpenClaw modules while the gateway is stopped."""
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile

HOME = Path.home()
ROOT = HOME / '.openclaw/runtime/node_modules/openclaw'
STAGE = HOME / '.local/state/hermes-migration/cross-provider-fallback-20261115-v3'
HASHES = {
    'run-admission-BcQNsx3J.mjs': ('620c8aa77234b25e3b9b45c012b9aa1bd3e36db16ad82c8f14dc4a8797d7a746', 'f8f612fc049b96ab12874c350255e764e7547cbc391e91dc6fdf831125f3fb2c'),
    'run-executor.runtime-A8Y7ZF-V.mjs': ('e9633f3a7405ced6777b07c7d0e64c809757015bbc28859c3387b442ec449f7a', 'aae2177b960693ec21e93a5d5b1c94f42da79667e4bbf45b69fdee3a67acaf16'),
    'agent-runner-run-D5_C48CD.mjs': ('5419cd6c13401e98634e1dbfda5d184109e2ade98a97bcf4a5155b526473b1c2', '8bd66c889fd099787fe308114741ed5f4dca685cc33050724ed368d55955e205'),
    'run-entry-CXtx3GaL.mjs': ('2c2b4a38cd13952b2d9159b7edddb031c47b57c549073d3a7a58944c52be32fd', '171f69e35939fe555b0146f40dad8d00b2d1a68809328749c5d3ef576f69fd11'),
    'model-fallback-runner-DC_EqCLW.mjs': ('bd5483ad6db9c993dda0bfa39e0d29f0148123a69eb4e5914cb9272cf4ecd5c4', '98d2f5e1c87592b56ed186820a77c5bcd2180f84ddef8a28f7301a545a35e224'),
}


def digest(path):
    if path.is_symlink() or not path.is_file():
        raise RuntimeError(f'Not a regular file: {path}')
    return hashlib.sha256(path.read_bytes()).hexdigest()


def gateway_stopped():
    result = subprocess.run(['systemctl', '--user', 'show', 'openclaw-gateway.service',
                             '--property=LoadState,ActiveState,SubState,MainPID'],
                            check=True, capture_output=True, text=True)
    props = dict(line.split('=', 1) for line in result.stdout.splitlines() if '=' in line)
    if props.get('LoadState') != 'loaded' or props.get('ActiveState') not in ('inactive', 'failed') or props.get('MainPID') != '0':
        raise RuntimeError(f'Gateway is not stopped: {props}')
    # Also refuse an independently launched gateway outside the service.
    for proc in Path('/proc').iterdir():
        if not proc.name.isdigit():
            continue
        try:
            args = (proc / 'cmdline').read_bytes().split(b'\0')
        except (FileNotFoundError, ProcessLookupError):
            continue
        if any(b'openclaw/dist/index.js' in arg for arg in args) and b'gateway' in args:
            raise RuntimeError(f'OpenClaw gateway process still running: pid {proc.name}')


def prerequisites():
    if json.loads((ROOT / 'package.json').read_text()).get('version') != '2026.11.2':
        raise RuntimeError('Wrong installed OpenClaw version')
    if json.loads((HOME / '.openclaw/openclaw.json').read_text()).get('cron', {}).get('enabled') is not False:
        raise RuntimeError('cron.enabled must be explicitly false')
    gateway_stopped()


def replace_file(target, source):
    mode = stat.S_IMODE(target.stat().st_mode)
    fd, tmp = tempfile.mkstemp(prefix='.fallback-', dir=target.parent)
    try:
        with os.fdopen(fd, 'wb') as out:
            out.write(source.read_bytes())
            out.flush()
            os.fchmod(out.fileno(), mode)
            os.fsync(out.fileno())
        os.replace(tmp, target)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def main(action):
    if action not in ('activate', 'rollback'):
        raise RuntimeError('Use activate or rollback')
    prerequisites()
    before, after = (0, 1) if action == 'activate' else (1, 0)
    source_dir = 'patched' if action == 'activate' else 'originals'
    rollback_dir = 'originals' if action == 'activate' else 'patched'
    for name, hashes in HASHES.items():
        for directory, index in (('originals', 0), ('patched', 1)):
            if digest(STAGE / directory / name) != hashes[index]:
                raise RuntimeError(f'Staged {directory} hash mismatch: {name}')
        if digest(ROOT / 'dist' / name) != hashes[before]:
            raise RuntimeError(f'Installed hash mismatch: {name}')
    changed = []
    try:
        for name, hashes in HASHES.items():
            prerequisites()
            target = ROOT / 'dist' / name
            if digest(target) != hashes[before]:
                raise RuntimeError(f'Installed file changed during operation: {name}')
            replace_file(target, STAGE / source_dir / name)
            changed.append(name)
            if digest(target) != hashes[after]:
                raise RuntimeError(f'Installed file verification failed: {name}')
    except Exception:
        for name in reversed(changed):
            replace_file(ROOT / 'dist' / name, STAGE / rollback_dir / name)
        raise
    print(f'{action} complete; module hashes verified; gateway remains stopped and cron remains paused')


if __name__ == '__main__':
    try:
        if len(sys.argv) != 2:
            raise RuntimeError('Use activate or rollback')
        main(sys.argv[1])
    except Exception as error:
        print(f'REFUSED: {error}', file=sys.stderr)
        sys.exit(1)
