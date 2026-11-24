#!/usr/bin/env python3
"""Compare every current source metadata record to the authenticated archive scan."""
import ast
import argparse
import base64
import datetime
import hashlib
import json
from pathlib import Path
import shlex
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
parser = argparse.ArgumentParser()
parser.add_argument('--board-delta-receipt', type=Path)
args = parser.parse_args()
receipt_path = HERE / 'archive-verification.json'
receipt = json.loads(receipt_path.read_text())
if not receipt.get('remote_full_content_authentication_verified') or not receipt.get('permanent_laptop_key_prefix_verified'):
    raise SystemExit('Archive and permanent-key verification are required')
tree = ast.parse((HERE / 'archive_helpers/hermes_archive.py').read_text())
code = next(n.value.value for n in tree.body if isinstance(n, ast.Assign)
            and any(isinstance(t, ast.Name) and t.id == 'REMOTE' for t in n.targets))
options = ['-o', 'BatchMode=yes', '-o', 'StrictHostKeyChecking=yes',
           '-o', 'ConnectTimeout=15', '-o', 'ServerAliveInterval=15', '-o', 'ServerAliveCountMax=12']
manifest = receipt['after_manifest']
if not manifest.startswith('/var/backups/hermes/dev-1/run-') or not manifest.endswith('/after.jsonl'):
    raise SystemExit('Unexpected authenticated source manifest path')
source_command = ' '.join(shlex.quote(x) for x in
                          ['python3', '-I', '-S', '-c', code, '/home/engineer/.hermes', 'metadata'])
delta_receipt = None
delta_records = {}
delta_count = 0


def board_path(name):
    return name in {b'.hermes/kanban.db', b'.hermes/kanban.db-wal', b'.hermes/kanban.db-shm',
                    b'.hermes/.openclaw-kanban-wake'} or name.startswith(b'.hermes/.openclaw-kanban-wake/')


if args.board_delta_receipt:
    delta_receipt = json.loads(args.board_delta_receipt.read_text())
    if (delta_receipt.get('remote_full_content_authentication_verified') is not True or
            delta_receipt.get('permanent_laptop_key_full_archive_verified') is not True):
        raise SystemExit('Board delta must have full authenticated content and permanent-key verification')
    delta_manifest = delta_receipt['after_manifest']
    if not delta_manifest.startswith('/var/backups/hermes/dev-1/run-') or not delta_manifest.endswith('/after.jsonl'):
        raise SystemExit('Unexpected verified delta manifest path')
    result = subprocess.run(['ssh', *options, 'root@169.58.222.249', 'cat ' + shlex.quote(delta_manifest)],
                            capture_output=True, timeout=30)
    if result.returncode:
        raise SystemExit('Cannot read verified delta metadata; output suppressed')
    for line in result.stdout.splitlines():
        record = json.loads(line)
        name = base64.b64decode(record['p'], validate=True)
        if name in delta_records or name != b'.hermes' and not board_path(name):
            raise SystemExit('Delta includes an unexpected or duplicate source path')
        delta_records[name] = record
    delta_count = len(delta_records)
    if (delta_count != delta_receipt['entries'] or b'.hermes' not in delta_records or
            b'.hermes/kanban.db' not in delta_records or b'.hermes/.openclaw-kanban-wake' not in delta_records):
        raise SystemExit('Verified delta metadata is incomplete')

with tempfile.TemporaryFile() as diagnostics:
    before = subprocess.Popen(['ssh', *options, 'root@169.58.222.249', 'cat ' + shlex.quote(manifest)],
                              stdout=subprocess.PIPE, stderr=diagnostics)
    current = subprocess.Popen(['ssh', *options, 'root@dev-1', source_command],
                               stdout=subprocess.PIPE, stderr=diagnostics)
    count = 0
    old_count = 0
    skipped_old_count = 0
    digest = hashlib.sha256()
    mismatch = {'reason': 'stream or source-stability failure'}
    try:
        def old_records():
            global old_count, skipped_old_count
            for old_line in before.stdout:
                old = json.loads(old_line)
                old_count += 1
                name = base64.b64decode(old['p'], validate=True)
                if delta_receipt and name == b'.hermes':
                    newer = delta_records[name]
                    if any(old['m'][i] != newer['m'][i] for i in (0, 1, 2, 5, 6, 8)) or old['xattrs'] != newer['xattrs']:
                        mismatch.update(reason='root identity or security metadata changed', expected=old, actual=newer)
                        raise RuntimeError('Source root identity, ownership, mode or attributes changed')
                    skipped_old_count += 1
                    continue
                if delta_receipt and board_path(name):
                    skipped_old_count += 1
                    continue
                yield old
        old_iterator = old_records()
        # Consume the root before current records, so root identity is checked
        # before its replacement entry is removed from delta_records.
        pending_old = next(old_iterator, None)
        for new_line in current.stdout:
            new = json.loads(new_line)
            name = base64.b64decode(new['p'], validate=True)
            if delta_receipt and (name == b'.hermes' or board_path(name)):
                expected = delta_records.pop(name, None)
            else:
                expected = pending_old
                pending_old = next(old_iterator, None)
            if expected is None or expected != new:
                mismatch.update(reason='record mismatch', record_index=count, expected=expected, actual=new)
                raise RuntimeError('Source metadata changed outside the verified combined snapshot')
            digest.update(json.dumps(new, sort_keys=True, separators=(',', ':')).encode() + b'\n')
            count += 1
        if (pending_old is not None or delta_records or before.wait(timeout=30) or current.wait(timeout=30) or
                old_count != receipt['entries'] or count != old_count - skipped_old_count + delta_count):
            raise RuntimeError('Full source comparison did not complete')
    except BaseException:
        for process in (before, current):
            if process.poll() is None:
                process.terminate()
                process.wait(timeout=30)
        private_state = Path.home() / '.local/state/hermes-archive'
        private_state.mkdir(mode=0o700, parents=True, exist_ok=True)
        difference = private_state / 'last-source-mismatch-20261116.json'
        difference.write_text(json.dumps(mismatch, indent=2) + '\n')
        difference.chmod(0o600)
        diagnostics.seek(0)
        diagnostic_file = private_state / 'last-source-private-stderr-20261116.log'
        diagnostic_file.write_bytes(diagnostics.read())
        diagnostic_file.chmod(0o600)
        raise SystemExit('Final source match FAILED; no move/deletion is authorized; diagnostics suppressed') from None
result = {'checked_at': datetime.datetime.now(datetime.timezone.utc).isoformat(),
          'source_entries': count, 'all_metadata_records_equal': True,
          'canonical_metadata_sha256': digest.hexdigest(),
          'archive_sha256': receipt['sha256'], 'file_content_rehashed_in_this_check': False,
          'board_delta_sha256': delta_receipt['sha256'] if delta_receipt else None,
          'method': 'Every source metadata record matched the authenticated full snapshot, or its explicitly verified board delta replacement; full content was authenticated by the archive verifier.'}
private = Path.home() / '.local/state/hermes-archive/final-source-match-20261116.json'
private.write_text(json.dumps(result, indent=2) + '\n')
private.chmod(0o600)
(HERE / 'final-source-match.json').write_text(json.dumps(result, indent=2) + '\n')
print('final_source_match=true entries=' + str(count) + ' all_metadata_records_equal=true')
