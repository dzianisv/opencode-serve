#!/usr/bin/env python3
"""Reversibly stop the retired launcher from bootstrapping the archived runtime."""
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess
import tempfile

HOME = Path.home()
LAUNCHER = HOME / '.local/bin/hermes'
STATE = HOME / '.local/state/hermes-migration/retired-launcher-20261115'
EXPECTED = b'#!/bin/sh\nexec /home/engineer/.hermes/hermes-agent/.hermes/bin/hermes "$@"\n'
RETIRED = b'''#!/bin/sh
printf '%s\n' 'Hermes is retired on this host. Use native OpenClaw tools and the current GitHub issue. Historical boards are read-only at ~/.local/share/openclaw-board-archive; do not restart the legacy dispatcher.' >&2
exit 64
'''


def main():
    if LAUNCHER.is_symlink() or not LAUNCHER.is_file():
        raise SystemExit('Refused: launcher is not an ordinary file')
    before = LAUNCHER.read_bytes()
    if before != EXPECTED:
        raise SystemExit('Refused: launcher differs from the inspected original')
    source = HOME / '.hermes'
    source_identity = source.stat()
    identity = LAUNCHER.stat()
    STATE.mkdir(mode=0o700, parents=True, exist_ok=True)
    with (STATE / 'hermes.original').open('xb') as output:
        output.write(before)
    os.chmod(STATE / 'hermes.original', stat.S_IMODE(identity.st_mode))
    metadata = {
        'launcher': str(LAUNCHER),
        'original_sha256': hashlib.sha256(before).hexdigest(),
        'retired_sha256': hashlib.sha256(RETIRED).hexdigest(),
        'uid': identity.st_uid, 'gid': identity.st_gid,
        'source_device': source_identity.st_dev,
        'source_inode': source_identity.st_ino,
    }
    with (STATE / 'receipt.json').open('x') as output:
        json.dump(metadata, output, indent=2)
        output.write('\n')
    os.chmod(STATE / 'receipt.json', 0o600)
    fd, name = tempfile.mkstemp(prefix='.hermes-retired-', dir=LAUNCHER.parent)
    try:
        with os.fdopen(fd, 'wb') as output:
            output.write(RETIRED)
            output.flush()
            os.fchmod(output.fileno(), stat.S_IMODE(identity.st_mode))
            os.fsync(output.fileno())
        if LAUNCHER.read_bytes() != before or LAUNCHER.stat().st_ino != identity.st_ino:
            raise RuntimeError('Launcher changed during retirement')
        os.replace(name, LAUNCHER)
    finally:
        if os.path.exists(name):
            os.unlink(name)
    unchanged_before_test = source.stat()
    test = subprocess.run([str(LAUNCHER), 'kanban', '--board', 'default', 'list',
                           'inprogress', '--json'], capture_output=True, timeout=5)
    unchanged_after_test = source.stat()
    intact = (unchanged_before_test.st_dev, unchanged_before_test.st_ino,
              unchanged_before_test.st_mtime_ns, unchanged_before_test.st_ctime_ns) == (
                  unchanged_after_test.st_dev, unchanged_after_test.st_ino,
                  unchanged_after_test.st_mtime_ns, unchanged_after_test.st_ctime_ns)
    if test.returncode != 64 or not intact or test.stdout:
        raise RuntimeError('Retired launcher verification failed')
    print('retired_launcher_exit=64 source_unchanged=true secret_stdout_bytes=0')
    print('original_launcher_preserved=' + str(STATE / 'hermes.original'))


if __name__ == '__main__':
    main()
