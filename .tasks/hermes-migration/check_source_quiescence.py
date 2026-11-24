#!/usr/bin/env python3
"""Inspect only process metadata; never stop a process or print its arguments."""
import json
import os
from pathlib import Path
import re

root = '/home/engineer/.hermes'
inode = Path(root).stat().st_ino
writers = set()
watchers = set()
for process in Path('/proc').iterdir():
    if not process.name.isdigit():
        continue
    try:
        descriptors = list((process / 'fd').iterdir())
    except OSError:
        continue
    for descriptor in descriptors:
        try:
            target = os.readlink(descriptor)
            info = (process / 'fdinfo' / descriptor.name).read_text()
            if target.startswith(root + '/'):
                flag = next(line for line in info.splitlines() if line.startswith('flags:'))
                if int(flag.split()[1], 8) & 3 in (1, 2):
                    writers.add(int(process.name))
            if 'inotify' in target and target.startswith('anon_inode:'):
                if any(int(value, 16) == inode for value in re.findall(r'(?:^|\s)ino:([0-9a-f]+)', info)):
                    watchers.add(int(process.name))
        except (OSError, StopIteration):
            continue
print(json.dumps({'writable_source_pids': sorted(writers),
                  'source_directory_watcher_pids': sorted(watchers)}))
if writers or watchers:
    raise SystemExit(1)
