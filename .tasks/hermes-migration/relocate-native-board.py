#!/usr/bin/env python3
"""Parent-attested, one-shot native board move; never run during preparation."""
import argparse
import ctypes
import datetime
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import stat
import subprocess
import sys

HOME = Path('/home/engineer')
SOURCE = HOME / '.hermes'
DEST = HOME / '.openclaw/state/kanban/agentpod'
STATE = HOME / '.local/state/hermes-migration'
CONFIG = HOME / '.openclaw/openclaw.json'
BOARD_STATE = STATE / 'current-board-state-before-move.json'
JOURNAL = STATE / 'native-board-relocation-journal.json'
BACKUP = STATE / 'native-board-openclaw-config.before.json'
UID = 1002
DELTA_LOCATION = 'root@169.58.222.249:/var/backups/hermes/dev-1/hermes-native-board-20261116-final.tar.bz2.age'
NAMES = ('kanban.db', 'kanban.db-wal', 'kanban.db-shm', '.openclaw-kanban-wake')
TABLES = ('tasks', 'task_comments', 'task_events', 'task_runs', 'task_links', 'task_attachments', 'kanban_notify_subs', 'task_review_records')


def digest(data): return hashlib.sha256(data).hexdigest()


def file_hash(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(1024 * 1024), b''): h.update(block)
    return h.hexdigest()


def no_symlinks(path):
    for p in (path, *path.parents):
        if os.path.lexists(p) and stat.S_ISLNK(p.lstat().st_mode): raise RuntimeError('symlink in path')


def ident(path, directory=False):
    no_symlinks(path)
    s = path.lstat()
    if s.st_uid != UID or not (stat.S_ISDIR(s.st_mode) if directory else stat.S_ISREG(s.st_mode)):
        raise RuntimeError('unexpected source owner or type')
    return {'dev': s.st_dev, 'ino': s.st_ino, 'uid': s.st_uid, 'gid': s.st_gid, 'mode': stat.S_IMODE(s.st_mode), 'size': s.st_size}


def private_json(path):
    if not path.is_absolute() or path.is_relative_to(SOURCE): raise RuntimeError('receipt outside-source path required')
    info = ident(path)
    if info['mode'] != 0o600: raise RuntimeError('receipt must be 0600')
    return json.loads(path.read_bytes())


def verified_receipts(match_path, delta_path, full_sha, delta_sha):
    match, delta = private_json(match_path), private_json(delta_path)
    for value in (full_sha, delta_sha):
        if not re.fullmatch(r'[a-f0-9]{64}', value): raise RuntimeError('invalid expected archive digest')
    board_bytes = BOARD_STATE.read_bytes()
    private_json(BOARD_STATE)
    if (match.get('all_metadata_records_equal') is not True or match.get('archive_sha256') != full_sha or
        match.get('board_delta_sha256') != delta_sha or type(match.get('source_entries')) is not int or match['source_entries'] < 1 or
        not re.fullmatch(r'[a-f0-9]{64}', str(match.get('canonical_metadata_sha256', '')))):
        raise RuntimeError('combined source-match receipt invalid')
    if (delta.get('remote_full_content_authentication_verified') is not True or
        delta.get('permanent_laptop_key_full_archive_verified') is not True or
        delta.get('archive_location') != DELTA_LOCATION or delta.get('sha256') != delta_sha or
        delta.get('board_state_sha256') != digest(board_bytes)):
        raise RuntimeError('board-delta receipt invalid')
    board = json.loads(board_bytes)
    try:
        before = datetime.datetime.fromisoformat(board['at'].replace('Z', '+00:00'))
        checked = datetime.datetime.fromisoformat(match['checked_at'].replace('Z', '+00:00'))
        if before.tzinfo is None or checked.tzinfo is None or checked < before: raise ValueError()
    except (KeyError, ValueError, TypeError): raise RuntimeError('source match is older than board snapshot') from None
    if board.get('quick_check') != 'ok' or set(board.get('row_counts', {})) != set(TABLES):
        raise RuntimeError('board snapshot incomplete')
    return board


def gateway_stopped():
    result = subprocess.run(['systemctl', '--user', 'show', 'openclaw-gateway.service', '--property=ActiveState,MainPID'], capture_output=True, text=True, timeout=15)
    props = dict(x.split('=', 1) for x in result.stdout.splitlines() if '=' in x)
    if result.returncode or props.get('ActiveState') not in ('inactive', 'failed') or props.get('MainPID') != '0':
        raise RuntimeError('gateway must be stopped and MainPID zero')


def wake_tree(root):
    data = {}
    ident(root, True)
    for base, dirs, files in os.walk(root, followlinks=False):
        for name in sorted(dirs + files):
            p = Path(base) / name
            identity = ident(p, name in dirs)
            data[str(p.relative_to(root))] = {'identity': identity, **({} if name in dirs else {'sha256': file_hash(p)})}
    return data


def write_private(path, data, exclusive=False):
    flags = os.O_WRONLY | os.O_CREAT | (os.O_EXCL if exclusive else os.O_TRUNC)
    fd = os.open(path, flags, 0o600)
    with os.fdopen(fd, 'wb') as f: f.write(data); f.flush(); os.fchmod(f.fileno(), 0o600); os.fsync(f.fileno())


def journal_write(data):
    tmp = JOURNAL.with_name(JOURNAL.name + '.next')
    write_private(tmp, (json.dumps(data, indent=2) + '\n').encode(), True)
    os.replace(tmp, JOURNAL); sync_dir(JOURNAL.parent)


def sync_dir(path):
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY)
    try: os.fsync(fd)
    finally: os.close(fd)


def rename_noreplace(src, dst):
    libc = ctypes.CDLL(None, use_errno=True)
    call = libc.renameat2
    call.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_char_p, ctypes.c_uint]
    if call(-100, os.fsencode(src), -100, os.fsencode(dst), 1):
        code = ctypes.get_errno(); raise OSError(code, os.strerror(code))
    sync_dir(src.parent); sync_dir(dst.parent)


def restrict_writes():
    """Linux Landlock: deny filesystem writes even to SQLite WAL/SHM."""
    if sys.platform != 'linux' or os.uname().machine != 'x86_64': raise RuntimeError('unsupported Landlock architecture')
    libc = ctypes.CDLL(None, use_errno=True)
    abi = libc.syscall(444, 0, 0, 1)
    if abi < 3: raise RuntimeError('Landlock ABI >=3 required for a write-free DB probe')
    write_rights = (1 << 1) | sum(1 << n for n in range(4, 15))
    attr = ctypes.c_uint64(write_rights)
    fd = libc.syscall(444, ctypes.byref(attr), ctypes.sizeof(attr), 0)
    if fd < 0: raise OSError(ctypes.get_errno(), 'landlock_create_ruleset')
    try:
        if libc.prctl(38, 1, 0, 0, 0) or libc.syscall(446, fd, 0): raise OSError(ctypes.get_errno(), 'landlock_restrict_self')
    finally: os.close(fd)


def probe(db, wal_bytes):
    restrict_writes()
    uri = db.as_uri() + ('?mode=ro&immutable=1' if wal_bytes == 0 else '?mode=ro')
    con = sqlite3.connect(uri, uri=True, timeout=15)
    try:
        con.execute('PRAGMA query_only=ON')
        quick = [r[0] for r in con.execute('PRAGMA quick_check')]
        counts = {n: con.execute('SELECT count(*) FROM "' + n + '"').fetchone()[0] for n in TABLES}
        maximum = con.execute('SELECT max(id) FROM task_events').fetchone()[0]
        return {'quick_check': 'ok' if quick == ['ok'] else 'failed', 'row_counts': counts, 'max_event_id': maximum}
    finally: con.close()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--parent-attests-quiesced-and-verified', action='store_true')
    ap.add_argument('--source-match-receipt', type=Path, required=True)
    ap.add_argument('--board-delta-receipt', type=Path, required=True)
    ap.add_argument('--expected-full-sha256', required=True)
    ap.add_argument('--expected-delta-sha256', required=True)
    args = ap.parse_args()
    if not args.parent_attests_quiesced_and_verified or os.getuid() != UID or Path.home() != HOME:
        raise RuntimeError('parent attestation and engineer identity required')
    if ident(STATE, True)['mode'] != 0o700: raise RuntimeError('private state directory must be 0700')
    lock = os.open(STATE / 'native-board-relocation.lock', os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return perform(args)
    finally: os.close(lock)


def perform(args):
    if any(os.path.lexists(p) for p in (JOURNAL, BACKUP, JOURNAL.with_name(JOURNAL.name + '.next'))):
        raise RuntimeError('existing journal or backup requires manual recovery')
    board = verified_receipts(args.source_match_receipt, args.board_delta_receipt, args.expected_full_sha256, args.expected_delta_sha256)
    gateway_stopped()
    ident(SOURCE, True)
    config_id = ident(CONFIG); config_bytes = CONFIG.read_bytes(); config_hash = digest(config_bytes)
    if ident(CONFIG) != config_id: raise RuntimeError('config changed while being read')
    config = json.loads(config_bytes)
    plugin = config['plugins']['entries']['kanban-wake']
    if plugin.get('enabled') is not True or not isinstance(plugin.get('config', {}), dict): raise RuntimeError('plugin configuration is not enabled')
    values = plugin.get('config', {}); oldpath = values.get('boardDbPath')
    if oldpath not in (None, str(SOURCE / 'kanban.db'), '~/.hermes/kanban.db') or ('boardDbPath' in values and oldpath is None):
        raise RuntimeError('unexpected existing boardDbPath')
    sources = {}
    for name in NAMES:
        p = SOURCE / name
        if not os.path.lexists(p):
            if name in ('kanban.db', '.openclaw-kanban-wake'): raise RuntimeError('required board component missing')
            continue
        sources[name] = {'identity': ident(p, name == NAMES[3])}
        if name != NAMES[3]: sources[name]['sha256'] = file_hash(p)
    wake = wake_tree(SOURCE / NAMES[3])
    top_hash = {k: v['sha256'] for k, v in wake.items() if '/' not in k and 'sha256' in v}
    wal_size = sources.get('kanban.db-wal', {}).get('identity', {}).get('size', 0)
    if (sources['kanban.db']['sha256'] != board.get('main_db_sha256') or sources['kanban.db']['identity']['size'] != board.get('main_db_bytes') or
        wal_size != board.get('wal_bytes') or top_hash != board.get('wake_file_sha256') or (wal_size and 'kanban.db-shm' not in sources)):
        raise RuntimeError('source does not match captured board state')
    parent = DEST
    while not os.path.lexists(parent): parent = parent.parent
    parent_id = ident(parent, True)
    if parent_id['dev'] != sources['kanban.db']['identity']['dev'] or any(v['identity']['dev'] != parent_id['dev'] for v in sources.values()):
        raise RuntimeError('source and destination must share a filesystem')
    if os.path.lexists(DEST) and (ident(DEST, True)['mode'] != 0o700 or any(DEST.iterdir())):
        raise RuntimeError('destination must be empty and private')
    if verified_receipts(args.source_match_receipt, args.board_delta_receipt, args.expected_full_sha256, args.expected_delta_sha256) != board:
        raise RuntimeError('attestations changed during preflight')
    gateway_stopped()
    write_private(BACKUP, config_bytes, True); sync_dir(STATE)
    if file_hash(BACKUP) != config_hash: raise RuntimeError('config backup hash mismatch')
    journal = {'version': 1, 'source_match_sha256': file_hash(args.source_match_receipt), 'delta_receipt_sha256': file_hash(args.board_delta_receipt),
               'board_state_sha256': file_hash(BOARD_STATE), 'config_before': {'identity': config_id, 'sha256': config_hash, 'backup': str(BACKUP)},
               'sources': sources, 'wake_tree': wake, 'steps': [], 'complete': False}
    journal_write(journal)
    def step(name, action):
        gateway_stopped(); journal['steps'].append({'action': name, 'state': 'intent'}); journal_write(journal)
        action(); journal['steps'][-1]['state'] = 'done'; journal_write(journal)
    def mkdir_dest():
        for p in (DEST.parent, DEST):
            if not os.path.lexists(p): p.mkdir(mode=0o700); sync_dir(p.parent)
            if ident(p, True)['mode'] != 0o700: raise RuntimeError('destination directory must be 0700')
        if any(DEST.iterdir()): raise RuntimeError('destination no longer empty')
    step('prepare_destination', mkdir_dest)
    for name, entry in sources.items():
        def move(name=name, entry=entry):
            src, dst = SOURCE / name, DEST / name
            if ident(src, name == NAMES[3]) != entry['identity'] or (name != NAMES[3] and file_hash(src) != entry['sha256']):
                raise RuntimeError('source component changed before rename')
            if name == NAMES[3] and wake_tree(src) != wake: raise RuntimeError('wake tree changed before rename')
            rename_noreplace(src, dst)
            if ident(dst, name == NAMES[3]) != entry['identity']: raise RuntimeError('renamed inode changed')
        step('rename:' + name, move)
    def verify_dest():
        if any(os.path.lexists(SOURCE / n) for n in NAMES): raise RuntimeError('source component reappeared')
        if {p.name for p in DEST.iterdir()} != set(sources): raise RuntimeError('unexpected destination component')
        if wake_tree(DEST / NAMES[3]) != wake: raise RuntimeError('wake tree changed')
        for name, entry in sources.items():
            if ident(DEST / name, name == NAMES[3]) != entry['identity'] or (name != NAMES[3] and file_hash(DEST / name) != entry['sha256']):
                raise RuntimeError('destination component changed')
        result = subprocess.run([sys.executable, '-B', __file__, '--internal-probe', str(DEST / 'kanban.db'), str(int(wal_size > 0))], capture_output=True, text=True, timeout=90)
        if result.returncode: raise RuntimeError('write-denied read-only SQLite probe failed')
        observed = json.loads(result.stdout)
        if any(observed.get(k) != board.get(k) for k in ('quick_check', 'row_counts', 'max_event_id')): raise RuntimeError('board state differs from snapshot')
        for name, entry in sources.items():
            if name != NAMES[3] and file_hash(DEST / name) != entry['sha256']: raise RuntimeError('SQLite probe changed a board file')
        if wake_tree(DEST / NAMES[3]) != wake: raise RuntimeError('wake tree changed during verification')
        if {p.name for p in DEST.iterdir()} != set(sources): raise RuntimeError('SQLite probe created a sidecar')
    step('verify_destination', verify_dest)
    def switch_config():
        if any(os.path.lexists(SOURCE / n) for n in NAMES): raise RuntimeError('source component reappeared')
        if ident(CONFIG) != config_id or digest(CONFIG.read_bytes()) != config_hash: raise RuntimeError('config changed since backup')
        if 'config' not in plugin: plugin['config'] = values
        values['boardDbPath'] = str(DEST / 'kanban.db')
        temp = CONFIG.with_name('.openclaw-native-board-config.next')
        raw = (json.dumps(config, indent=2, ensure_ascii=False) + '\n').encode()
        fd = os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        with os.fdopen(fd, 'wb') as f:
            f.write(raw); f.flush(); os.fchmod(f.fileno(), config_id['mode']); os.fchown(f.fileno(), config_id['uid'], config_id['gid']); os.fsync(f.fileno())
        if ident(CONFIG) != config_id or digest(CONFIG.read_bytes()) != config_hash: raise RuntimeError('config changed during compare-and-swap')
        os.replace(temp, CONFIG); sync_dir(CONFIG.parent)
        if digest(CONFIG.read_bytes()) != digest(raw): raise RuntimeError('config readback mismatch')
        journal['config_after_sha256'] = digest(raw)
    step('switch_boardDbPath', switch_config)
    gateway_stopped(); journal['complete'] = True; journal_write(journal)
    print('native_board_relocation=verified journal=' + str(JOURNAL))


if __name__ == '__main__':
    try:
        if len(sys.argv) == 4 and sys.argv[1] == '--internal-probe':
            if Path(sys.argv[2]) != DEST / 'kanban.db' or sys.argv[3] not in ('0', '1'): raise RuntimeError('invalid probe request')
            print(json.dumps(probe(Path(sys.argv[2]), int(sys.argv[3]))))
        else: main()
    except Exception as e:
        print('REFUSED: ' + str(e), file=sys.stderr); sys.exit(1)
