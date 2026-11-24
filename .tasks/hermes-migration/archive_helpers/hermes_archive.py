#!/usr/bin/env python3
"""Create, then independently verify, a private age-encrypted Hermes archive.

No source deletion. See archive-helper-report.md before running.
"""
import argparse
import base64
import bz2
import concurrent.futures
import decimal
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import signal
import stat
import subprocess
import sys
import tarfile
import tempfile
import threading

AGE = shutil.which('age') or '/opt/homebrew/bin/age'
HOME = Path.home()
PUB = HOME / '.ssh/id_ed25519.pub'
KEY = HOME / '.ssh/id_ed25519'
STATE = HOME / '.local/state/hermes-archive'
OUTPUT = STATE / 'hermes-20261115.tar.bz2.age'
RESERVE = 3 * 1024**3
CHUNK = 8 * 1024**2
SSH_OPTIONS = ['-o', 'BatchMode=yes', '-o', 'ConnectTimeout=15', '-o', 'ServerAliveInterval=15', '-o', 'ServerAliveCountMax=12']
SOURCE_HOST = 'root@dev-1'
EXTRA_RECIPIENT = None

# Executed on the source host. Names and link targets are byte-preserving base64;
# stdout is private manifest data, never shown on the terminal.
REMOTE = r'''
import base64, hashlib, json, os, stat, sys
root = os.fsencode(sys.argv[1]); hash_content = sys.argv[2] == 'hash'
board = len(sys.argv) > 3 and sys.argv[3] == 'board'
def enc(b): return base64.b64encode(b).decode('ascii')
def meta(s):
    return [s.st_mode, s.st_uid, s.st_gid, s.st_size, s.st_mtime_ns, s.st_dev, s.st_ino, s.st_nlink, s.st_rdev, s.st_ctime_ns]
def visit(path, rel):
    s = os.lstat(path); m = meta(s)
    if not (stat.S_ISREG(s.st_mode) or stat.S_ISDIR(s.st_mode) or stat.S_ISLNK(s.st_mode) or stat.S_ISFIFO(s.st_mode) or stat.S_ISCHR(s.st_mode) or stat.S_ISBLK(s.st_mode)):
        raise RuntimeError('unsupported source file type; path_b64=' + enc(rel))
    record = {'p':enc(rel), 'm':m}
    attrs = {}
    for name in (os.listxattr(path, follow_symlinks=False) if hasattr(os, 'listxattr') else []):
        raw = os.fsencode(name)
        if raw.startswith(b'system.posix_acl_'):
            raise RuntimeError('POSIX ACL verification is not supported')
        attrs[enc(raw)] = hashlib.sha256(os.getxattr(path, name, follow_symlinks=False)).hexdigest()
    record['xattrs'] = attrs
    if stat.S_ISLNK(s.st_mode): record['link'] = enc(os.readlink(path))
    if stat.S_ISREG(s.st_mode) and hash_content:
        h = hashlib.sha256()
        fd = os.open(path, os.O_RDONLY | getattr(os, 'O_NOATIME', 0))
        with os.fdopen(fd, 'rb', buffering=0) as f:
            if meta(os.fstat(f.fileno())) != m: raise RuntimeError('source changed before read')
            while True:
                block = f.read(1024*1024)
                if not block: break
                h.update(block)
            if meta(os.fstat(f.fileno())) != m: raise RuntimeError('source changed during read')
        record['sha256'] = h.hexdigest()
    if meta(os.lstat(path)) != m: raise RuntimeError('source changed during scan')
    print(json.dumps(record, separators=(',',':')), flush=False)
    if stat.S_ISDIR(s.st_mode):
        if hasattr(os, 'O_NOATIME'):
            fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOATIME)
            try:
                with os.scandir(fd) as entries: names = sorted(os.fsencode(entry.name) for entry in entries)
            finally: os.close(fd)
        else:
            with os.scandir(path) as entries: names = sorted(entry.name for entry in entries)
        if board and rel == b'.hermes':
            allowed = (b'kanban.db', b'kanban.db-wal', b'kanban.db-shm', b'.openclaw-kanban-wake')
            if b'kanban.db' not in names or b'.openclaw-kanban-wake' not in names:
                raise RuntimeError('board database or wake state directory missing')
            names = [name for name in names if name in allowed]
            for name in names:
                selected = os.lstat(os.path.join(path, name))
                if not (stat.S_ISDIR(selected.st_mode) if name == b'.openclaw-kanban-wake' else stat.S_ISREG(selected.st_mode)):
                    raise RuntimeError('board selection has unexpected type; path_b64=' + enc(rel+b'/'+name))
        for name in names: visit(os.path.join(path, name), rel+b'/'+name)
        if meta(os.lstat(path)) != m: raise RuntimeError('directory changed during scan')
visit(root, b'.hermes')
'''


def private_dir(path):
    path.mkdir(mode=0o700, parents=True, exist_ok=True)
    os.chmod(path, 0o700)


def private_open(path, mode='xb'):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    return os.fdopen(fd, mode)


def b64decode(s):
    return base64.b64decode(s, validate=True)


def remote_python(root, mode, local, selection=None):
    if local:
        return [sys.executable, '-c', REMOTE, str(root), mode, selection or 'full']
    # All command arguments are fixed, not supplied by the remote host.
    encoded = base64.b64encode(REMOTE.encode()).decode()
    code = "import base64;exec(base64.b64decode('%s'))" % encoded
    import shlex
    command = ' '.join(shlex.quote(s) for s in ['python3', '-c', code, str(root), mode, selection or 'full'])
    return ['ssh', *SSH_OPTIONS, SOURCE_HOST, command]


def collect_manifest(root, mode, target, log, local, selection=None):
    with private_open(target) as out, open(log, 'ab', buffering=0) as err:
        proc = subprocess.Popen(remote_python(root, mode, local, selection), stdout=subprocess.PIPE, stderr=err)
        try:
            while True:
                block = proc.stdout.read(1024 * 1024)
                if not block: break
                if shutil.disk_usage(target.parent).free - len(block) < RESERVE:
                    raise RuntimeError('disk reserve reached while writing manifest')
                out.write(block)
            if proc.wait(): raise RuntimeError('source manifest scan failed (unsupported type or source error); inspect private log')
        except BaseException:
            if proc.poll() is None: proc.terminate()
            proc.wait()
            raise


def load_manifest(path):
    entries = {}
    with open(path, 'rb') as f:
        for line in f:
            record = json.loads(line)
            name = b64decode(record['p'])
            check_name(name)
            if name in entries:
                raise RuntimeError('duplicate manifest path')
            entries[name] = record
    if b'.hermes' not in entries:
        raise RuntimeError('manifest missing root')
    return entries


def check_name(name):
    parts = name.split(b'/')
    if not parts or parts[0] != b'.hermes' or any(p in (b'', b'.', b'..') for p in parts):
        raise RuntimeError('unsafe archive or manifest path')


def compare_scans(before, after_path):
    seen = set()
    with open(after_path, 'rb') as f:
        for line in f:
            record = json.loads(line)
            name = b64decode(record['p'])
            if name in seen or name not in before:
                raise RuntimeError('source tree changed after manifest')
            seen.add(name)
            old = before[name]
            if record['m'] != old['m'] or record.get('link') != old.get('link') or record['xattrs'] != old['xattrs']:
                raise RuntimeError('source metadata changed after manifest')
    if len(seen) != len(before):
        raise RuntimeError('source tree changed after manifest')


def check_age():
    if not Path(AGE).is_file() or not PUB.is_file() or not KEY.is_file():
        raise RuntimeError('age or SSH identity/recipient missing')
    public = PUB.read_text().split()[:2]
    derived = subprocess.run(['ssh-keygen', '-y', '-P', '', '-f', str(KEY)], capture_output=True, check=True).stdout.decode().split()[:2]
    if public != derived:
        raise RuntimeError('SSH recipient does not match identity')
    p = subprocess.run([AGE, '-R', str(PUB)], input=b'hermes archive key test\n', capture_output=True, check=True)
    p = subprocess.run([AGE, '-d', '-i', str(KEY)], input=p.stdout, capture_output=True, check=True)
    if p.stdout != b'hermes archive key test\n':
        raise RuntimeError('age key round trip failed')


COMPRESS = r'''
import bz2, concurrent.futures, os, subprocess, sys
parent, local, workers = sys.argv[1], sys.argv[2] == '1', int(sys.argv[3])
board = len(sys.argv) > 4 and sys.argv[4] == 'board'
args = (['/usr/bin/tar', '--no-xattrs', '--no-acls', '-C', parent, '-cf', '-', '.hermes'] if local and sys.platform == 'darwin' else
        ['tar', '--format=posix', '--numeric-owner', '--atime-preserve=system', '--acls', '--xattrs', '--xattrs-include=*', '--selinux', '-C', parent, '-cf', '-', '.hermes'])
if board:
    if sys.platform == 'darwin': raise RuntimeError('board mode requires GNU tar')
    root = os.path.join(parent, '.hermes')
    names = ['kanban.db', 'kanban.db-wal', 'kanban.db-shm', '.openclaw-kanban-wake']
    paths = [os.path.join('.hermes', name) for name in names if os.path.lexists(os.path.join(root, name))]
    if '.hermes/kanban.db' not in paths or '.hermes/.openclaw-kanban-wake' not in paths:
        raise RuntimeError('board database or wake state directory missing')
    args[-1:] = ['--no-recursion', '.hermes', '--recursion', *paths]
env = os.environ.copy()
env.pop('TAR_OPTIONS', None)
if local: env['COPYFILE_DISABLE'] = '1'
p = subprocess.Popen(args, stdout=subprocess.PIPE, env=env)
try:
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
        pending = []
        while True:
            block = p.stdout.read(8*1024*1024)
            if not block: break
            pending.append(pool.submit(bz2.compress, block, 9))
            if len(pending) >= 2*workers: sys.stdout.buffer.write(pending.pop(0).result())
        for f in pending: sys.stdout.buffer.write(f.result())
    sys.stdout.buffer.flush()
    if p.wait(): sys.exit(1)
except BaseException:
    p.terminate(); p.wait(); raise
'''


def tar_command(root, local, workers, selection=None):
    parent = str(root.parent)
    if local:
        return [sys.executable, '-c', COMPRESS, parent, '1', str(workers), selection or 'full']
    import shlex
    encoded = base64.b64encode(COMPRESS.encode()).decode()
    code = "import base64;exec(base64.b64decode('%s'))" % encoded
    args = ['python3', '-c', code, parent, '0', str(workers), selection or 'full']
    return ['ssh', *SSH_OPTIONS, SOURCE_HOST, ' '.join(shlex.quote(s) for s in args)]


def create_archive(root, output, log, workers, reserve, local, selection=None):
    available = shutil.disk_usage(output.parent).free
    max_output = available - reserve
    if max_output <= 0:
        raise RuntimeError('insufficient free space for reserve')
    # The ceiling and live free-space check both apply; never overwrite an archive.
    with private_open(output) as dest, open(log, 'ab', buffering=0) as err:
        tar = subprocess.Popen(tar_command(root, local, workers, selection), stdout=subprocess.PIPE, stderr=err)
        recipient_args = ['-R', str(PUB)] + (['-r', EXTRA_RECIPIENT] if EXTRA_RECIPIENT else [])
        age = subprocess.Popen([AGE, *recipient_args], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=err)
        errors = []
        written = [0]
        def drain():
            try:
                while True:
                    block = age.stdout.read(1024 * 1024)
                    if not block: break
                    if written[0] + len(block) > max_output or shutil.disk_usage(output.parent).free - len(block) < reserve:
                        raise RuntimeError('disk reserve/output ceiling reached')
                    dest.write(block)
                    written[0] += len(block)
                dest.flush()
                os.fsync(dest.fileno())
            except BaseException as e:
                errors.append(e)
                age.stdout.close()
                age.terminate()
        thread = threading.Thread(target=drain, daemon=True)
        thread.start()
        try:
            while True:
                if errors: raise errors[0]
                block = tar.stdout.read(CHUNK)
                if not block: break
                age.stdin.write(block)
            tar.stdout.close()
            tar_rc = tar.wait()
            age.stdin.close()
            age_rc = age.wait()
            thread.join()
            if errors: raise errors[0]
            if tar_rc or age_rc:
                raise RuntimeError('tar or age failed; inspect private log')
        except BaseException:
            for proc in (tar, age):
                if proc.poll() is None: proc.terminate()
            for proc in (tar, age):
                try: proc.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    proc.kill(); proc.wait()
            thread.join(timeout=10)
            raise
    return written[0]


class PrefixReader(io.RawIOBase):
    """Hash the first MiB of decrypted compressed bytes as age is fully read."""
    def __init__(self, source):
        self.source = source
        self.count = 0
        self.digest = hashlib.sha256()

    def readable(self):
        return True

    def readinto(self, target):
        data = self.source.read(len(target))
        if not data:
            return 0
        target[:len(data)] = data
        n = min(len(data), 1024 * 1024 - self.count)
        if n:
            self.digest.update(data[:n])
            self.count += n
        return len(data)


def verify_archive(output, entries, log):
    seen = set()
    # A hardlink must resolve to a previously verified regular file with the same inode.
    verified_regular = {}
    inode_anchors = {}
    count_bytes = 0
    with open(log, 'ab', buffering=0) as err:
        age = subprocess.Popen([AGE, '-d', '-i', str(KEY), str(output)], stdout=subprocess.PIPE, stderr=err)
        try:
            prefix = PrefixReader(age.stdout)
            with bz2.BZ2File(io.BufferedReader(prefix), 'rb') as stream:
                with tarfile.open(fileobj=stream, mode='r|', encoding='utf-8', errors='surrogateescape') as archive:
                    for member in archive:
                        name = member.name.encode('utf-8', 'surrogateescape').rstrip(b'/')
                        check_name(name)
                        if name in seen or name not in entries:
                            raise RuntimeError('unexpected or duplicate archive member')
                        seen.add(name)
                        item = entries[name]; m = item['m']; mode = m[0]
                        archived_attrs = {}
                        for key, value in member.pax_headers.items():
                            if key.startswith('SCHILY.xattr.'):
                                attr = key[len('SCHILY.xattr.'):].encode('utf-8', 'surrogateescape')
                                archived_attrs[base64.b64encode(attr).decode('ascii')] = hashlib.sha256(value.encode('utf-8', 'surrogateescape')).hexdigest()
                        if not member.islnk() and archived_attrs != item['xattrs']:
                            raise RuntimeError('archive extended attribute mismatch')
                        if (member.mode & 0o7777) != stat.S_IMODE(mode) or member.uid != m[1] or member.gid != m[2]:
                            raise RuntimeError('archive metadata mismatch')
                        mt = decimal.Decimal(member.pax_headers.get('mtime', str(member.mtime)))
                        # Some local BSD tar versions only emit whole seconds.
                        if int(mt * 1000000000) != m[4]:
                            raise RuntimeError('archive mtime mismatch')
                        if stat.S_ISREG(mode):
                            inode = (m[5], m[6])
                            if member.islnk():
                                target = member.linkname.encode('utf-8', 'surrogateescape').rstrip(b'/')
                                check_name(target)
                                if verified_regular.get(target) != (inode, item['sha256']):
                                    raise RuntimeError('hardlink target mismatch')
                                if item['xattrs'] != entries[target]['xattrs'] or (archived_attrs and archived_attrs != item['xattrs']):
                                    raise RuntimeError('hardlink extended attribute mismatch')
                            elif member.isfile():
                                if inode in inode_anchors:
                                    raise RuntimeError('source hardlink archived as separate file')
                                if member.size != m[3]: raise RuntimeError('file size mismatch')
                                source = archive.extractfile(member); h = hashlib.sha256()
                                while True:
                                    block = source.read(1024 * 1024)
                                    if not block: break
                                    h.update(block); count_bytes += len(block)
                                if h.hexdigest() != item['sha256']: raise RuntimeError('file digest mismatch')
                                inode_anchors[inode] = name
                            else: raise RuntimeError('regular file type mismatch')
                            verified_regular[name] = (inode, item['sha256'])
                        elif stat.S_ISDIR(mode):
                            if not member.isdir(): raise RuntimeError('directory type mismatch')
                        elif stat.S_ISLNK(mode):
                            if not member.issym() or member.linkname.encode('utf-8', 'surrogateescape') != b64decode(item['link']):
                                raise RuntimeError('symlink mismatch')
                        elif stat.S_ISFIFO(mode):
                            if not member.isfifo(): raise RuntimeError('FIFO type mismatch')
                        elif stat.S_ISCHR(mode) or stat.S_ISBLK(mode):
                            if not (member.ischr() if stat.S_ISCHR(mode) else member.isblk()) or (member.devmajor, member.devminor) != (os.major(m[8]), os.minor(m[8])):
                                raise RuntimeError('device mismatch')
                        else: raise RuntimeError('unsupported source file type')
                # tar stops at its end marker; consume all remaining compressed data to
                # validate every bzip2 member and the final age authentication tag.
                while stream.read(1024 * 1024): pass
            age_rc = age.wait()
            if age_rc: raise RuntimeError('age decryption/authentication failed')
        except BaseException:
            if age.poll() is None: age.terminate()
            age.wait()
            raise
    if len(seen) != len(entries): raise RuntimeError('archive missing source entries')
    return len(seen), count_bytes, prefix.count, prefix.digest.hexdigest()


def run(root, output, state, workers, reserve, local=False, selection=None):
    private_dir(state)
    if output.parent != state: private_dir(output.parent)
    if output.exists(): raise RuntimeError('output already exists; refusing overwrite')
    if not EXTRA_RECIPIENT: check_age()
    run_dir = Path(tempfile.mkdtemp(prefix='run-', dir=state))
    os.chmod(run_dir, 0o700)
    if selection == 'board': print('BOARD_EVIDENCE_DIR=' + str(run_dir), flush=True)
    log = run_dir / 'private.log'
    with private_open(log): pass
    manifest = run_dir / 'before.jsonl'
    after = run_dir / 'after.jsonl'
    print('Scanning source and hashing files...', flush=True)
    collect_manifest(root, 'hash', manifest, log, local, selection)
    entries = load_manifest(manifest)
    print('Creating encrypted archive...', flush=True)
    size = create_archive(root, output, log, workers, reserve, local, selection)
    print('Checking source metadata stability...', flush=True)
    collect_manifest(root, 'metadata', after, log, local, selection)
    compare_scans(entries, after)
    print('Authenticating and verifying archive...', flush=True)
    count, data_bytes, prefix_bytes, prefix_hash = verify_archive(output, entries, log)
    digest = hashlib.sha256()
    with open(output, 'rb') as f:
        for block in iter(lambda: f.read(1024 * 1024), b''): digest.update(block)
    print('VERIFIED entries=%d regular_data_bytes=%d archive_bytes=%d archive_sha256=%s compressed_plaintext_prefix_bytes=%d compressed_plaintext_prefix_sha256=%s' % (count, data_bytes, size, digest.hexdigest(), prefix_bytes, prefix_hash), flush=True)
    return prefix_bytes, prefix_hash


def self_test():
    temp = os.environ.get('TMPDIR')
    if not temp: raise RuntimeError('TMPDIR must point to an approved temporary directory')
    with tempfile.TemporaryDirectory(prefix='hermes-test-', dir=temp) as d:
        base = Path(d); root = base / 'source/.hermes'; root.mkdir(parents=True)
        (root / 'dir').mkdir()
        (root / 'dir/file').write_bytes(b'test bytes\0' * 7000)
        if hasattr(os, 'setxattr'):
            os.setxattr(root / 'dir/file', b'user.hermes_test', b'fixture attribute')
        os.link(root / 'dir/file', root / 'hardlink')
        os.symlink('../outside target', root / 'dir/symlink')
        (root / 'odd\nname').write_bytes(b'')
        # BSD tar emits whole-second timestamps; set the fixture accordingly.
        for p in [root / 'dir/file', root / 'hardlink', root / 'dir/symlink', root / 'odd\nname', root / 'dir', root]:
            os.utime(p, ns=(1700000000000000000, 1700000000000000000), follow_symlinks=False)
        output = base / 'state/test.tar.bz2.age'
        prefix_bytes, prefix_hash = run(root, output, output.parent, 2, 1024 * 1024, local=True)
        decrypted = subprocess.run([AGE, '-d', '-i', str(KEY), str(output)], capture_output=True, check=True).stdout
        if hashlib.sha256(decrypted[:prefix_bytes]).hexdigest() != prefix_hash:
            raise RuntimeError('compressed plaintext prefix receipt mismatch')
        # Test corruption rejection without changing the verified output.
        corrupted = output.parent / 'corrupted.age'
        data = bytearray(output.read_bytes()); data[-1] ^= 1; corrupted.write_bytes(data)
        before = next(output.parent.glob('run-*/before.jsonl'))
        log = next(output.parent.glob('run-*/private.log'))
        try: verify_archive(corrupted, load_manifest(before), log)
        except Exception: pass
        else: raise RuntimeError('corruption was not detected')
        try: check_name(b'.hermes/../escape')
        except RuntimeError: pass
        else: raise RuntimeError('unsafe path was accepted')
        changed_file = root / 'dir/file'
        original = changed_file.stat()
        with changed_file.open('r+b') as f: f.write(b'X')
        os.utime(changed_file, ns=(original.st_atime_ns, original.st_mtime_ns))
        current = changed_file.stat()
        if (current.st_size, current.st_mtime_ns) != (original.st_size, original.st_mtime_ns) or current.st_ctime_ns == original.st_ctime_ns:
            raise RuntimeError('ctime test setup failed')
        changed = output.parent / 'changed.jsonl'
        collect_manifest(root, 'metadata', changed, log, True)
        try: compare_scans(load_manifest(before), changed)
        except RuntimeError: pass
        else: raise RuntimeError('source change was not detected')
        import socket
        sock = socket.socket(socket.AF_UNIX)
        try:
            cwd = os.getcwd()
            try:
                os.chdir(root)
                sock.bind('test.sock')
            finally:
                os.chdir(cwd)
            try: collect_manifest(root, 'hash', output.parent / 'socket.jsonl', log, True)
            except RuntimeError: pass
            else: raise RuntimeError('socket was not rejected by pre-scan')
            if b'path_b64=' + base64.b64encode(b'.hermes/test.sock') not in log.read_bytes():
                raise RuntimeError('unsupported socket path missing from private evidence')
        finally:
            sock.close()
        print('SELF-TEST PASSED: hardlink, symlink, unusual filename, corruption, unsafe path, restored-mtime change, socket pre-scan and prefix receipt' + (', xattr' if hasattr(os, 'setxattr') else ''))


def board_self_test():
    if sys.platform != 'linux': raise RuntimeError('board fixture requires Linux GNU tar')
    with tempfile.TemporaryDirectory(prefix='hermes-board-test-', dir='/run') as d:
        base = Path(d); root = base / 'source/.hermes'; root.mkdir(parents=True)
        wake = root / '.openclaw-kanban-wake'; (wake / 'nested').mkdir(parents=True)
        db = root / 'kanban.db'; db.write_bytes(b'board-db-fixture')
        (root / 'kanban.db-wal').write_bytes(b'wal-fixture')
        (root / 'kanban.db-shm').write_bytes(b'shm-fixture')
        (wake / 'nested/cursor').write_bytes(b'cursor-delivery-fixture')
        (root / 'neighbor').write_bytes(b'must-not-be-archived')
        (root / 'neighbor-dir').mkdir(); (root / 'neighbor-dir/secret').write_bytes(b'not-selected')
        for p in (root, db, wake, wake / 'nested', wake / 'nested/cursor'):
            os.chown(p, 1002, 1002)
        os.chmod(db, 0o640)
        os.setxattr(db, b'user.fixture', b'xattr-fixture')
        os.setxattr(root, b'user.fixture', b'root-xattr-fixture')
        previous = os.environ.get('TAR_OPTIONS')
        os.environ['TAR_OPTIONS'] = '--remove-files'
        try:
            state = base / 'state'
            output = state / 'board.age'
            run(root, output, state, 2, 1024 * 1024, local=True, selection='board')
            before = next(state.glob('run-*/before.jsonl'))
            log = next(state.glob('run-*/private.log'))
            entries = load_manifest(before)
            expected = {b'.hermes', b'.hermes/kanban.db', b'.hermes/kanban.db-wal', b'.hermes/kanban.db-shm', b'.hermes/.openclaw-kanban-wake', b'.hermes/.openclaw-kanban-wake/nested', b'.hermes/.openclaw-kanban-wake/nested/cursor'}
            if set(entries) != expected: raise RuntimeError('board manifest scope mismatch')
            plain = subprocess.run([AGE, '-d', '-i', str(KEY), str(output)], capture_output=True, check=True).stdout
            with tarfile.open(fileobj=io.BytesIO(bz2.decompress(plain)), mode='r:') as archive:
                members = {m.name.rstrip('/'): m for m in archive}
                if set(os.fsencode(n) for n in members) != expected: raise RuntimeError('board tar scope mismatch')
                if members['.hermes'].uid != 1002 or members['.hermes/kanban.db'].uid != 1002 or members['.hermes/kanban.db'].gid != 1002 or members['.hermes/kanban.db'].mode != 0o640:
                    raise RuntimeError('board ownership or mode not preserved')
                if archive.extractfile(members['.hermes/.openclaw-kanban-wake/nested/cursor']).read() != b'cursor-delivery-fixture':
                    raise RuntimeError('board wake content mismatch')
            if not all(p.exists() for p in (db, root / 'neighbor', root / 'neighbor-dir/secret', wake / 'nested/cursor')):
                raise RuntimeError('hostile TAR_OPTIONS removed fixture data')
            corrupted = state / 'corrupted.age'
            data = bytearray(output.read_bytes()); data[-1] ^= 1; corrupted.write_bytes(data)
            try: verify_archive(corrupted, entries, log)
            except Exception: pass
            else: raise RuntimeError('board corruption not rejected')
            db.write_bytes(b'changed-db-fixture')
            after = state / 'changed.jsonl'
            collect_manifest(root, 'metadata', after, log, True, 'board')
            try: compare_scans(entries, after)
            except RuntimeError: pass
            else: raise RuntimeError('board source change not rejected')
            (root / 'kanban.db-wal').unlink(); (root / 'kanban.db-shm').unlink()
            state2 = base / 'state-no-wal'
            run(root, state2 / 'board.age', state2, 2, 1024 * 1024, local=True, selection='board')
            entries2 = load_manifest(next(state2.glob('run-*/before.jsonl')))
            if set(entries2) != expected - {b'.hermes/kanban.db-wal', b'.hermes/kanban.db-shm'}:
                raise RuntimeError('optional WAL/SHM scope mismatch')
            db.unlink()
            missing_db = base / 'missing-db-state'
            try: run(root, missing_db / 'board.age', missing_db, 2, 1024 * 1024, local=True, selection='board')
            except RuntimeError: pass
            else: raise RuntimeError('missing database not rejected')
            if (missing_db / 'board.age').exists(): raise RuntimeError('archive started despite missing database')
            db.write_bytes(b'db-again')
            wake.rename(root / 'wake-away')
            missing_wake = base / 'missing-wake-state'
            try: run(root, missing_wake / 'board.age', missing_wake, 2, 1024 * 1024, local=True, selection='board')
            except RuntimeError: pass
            else: raise RuntimeError('missing wake directory not rejected')
            if (missing_wake / 'board.age').exists(): raise RuntimeError('archive started despite missing wake directory')
            print('BOARD SELF-TEST PASSED: exact scope, GNU tar recursion, uid/gid 1002, mode/xattr, wake content, optional WAL/SHM, required paths, corruption, source change, hostile TAR_OPTIONS', flush=True)
        finally:
            if previous is None: os.environ.pop('TAR_OPTIONS', None)
            else: os.environ['TAR_OPTIONS'] = previous


def run_ci(preflight=False, fixture=False, board=False):
    global PUB, KEY, EXTRA_RECIPIENT, SSH_OPTIONS, SOURCE_HOST, RESERVE
    if not os.environ.get('SSH_AUTH_SOCK'):
        raise RuntimeError('dedicated forwarded SSH agent missing')
    public = base64.b64decode(os.environ['HERMES_RECIPIENT_B64'], validate=True)
    hosts = base64.b64decode(os.environ['HERMES_HOSTS_B64'], validate=True)
    with tempfile.TemporaryDirectory(prefix='hermes-archive-', dir='/run') as directory:
        os.chmod(directory, 0o700)
        d = Path(directory)
        PUB = d / 'recipient.pub'
        with private_open(PUB) as f: f.write(public)
        known_hosts = d / 'known_hosts'
        with private_open(known_hosts) as f: f.write(hosts)
        KEY = d / 'ephemeral-age-key'
        proc = subprocess.run(['age-keygen', '-o', str(KEY)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if proc.returncode: raise RuntimeError('ephemeral age key generation failed')
        os.chmod(KEY, 0o600)
        EXTRA_RECIPIENT = subprocess.run(['age-keygen', '-y', str(KEY)], check=True, capture_output=True, text=True).stdout.strip()
        SSH_OPTIONS = ['-o', 'BatchMode=yes', '-o', 'ConnectTimeout=15', '-o', 'ServerAliveInterval=15', '-o', 'ServerAliveCountMax=12', '-o', 'ForwardAgent=no', '-o', 'StrictHostKeyChecking=yes', '-o', 'UserKnownHostsFile=' + str(known_hosts), '-o', 'GlobalKnownHostsFile=/dev/null']
        SOURCE_HOST = 'root@109.123.252.30'
        # Test both recipient formats and decryption without exposing key material.
        probe = subprocess.run([AGE, '-R', str(PUB), '-r', EXTRA_RECIPIENT], input=b'hermes-age-probe', capture_output=True, check=True)
        plain = subprocess.run([AGE, '-d', '-i', str(KEY)], input=probe.stdout, capture_output=True, check=True)
        if plain.stdout != b'hermes-age-probe': raise RuntimeError('age recipient test failed')
        if preflight:
            p = subprocess.run(['ssh', *SSH_OPTIONS, SOURCE_HOST, 'python3 --version && tar --version | head -1'], capture_output=True, text=True)
            if p.returncode: raise RuntimeError('CI-to-source SSH preflight failed: ' + p.stderr.strip())
            print('PREFLIGHT PASSED: forwarded SSH, pinned source host key, source Python/GNU tar, dual-recipient age round trip', flush=True)
            return
        if fixture:
            os.environ['TMPDIR'] = '/run'
            RESERVE = 1024 * 1024
            self_test()
            board_self_test()
            return
        RESERVE = 20 * 1024**3
        name = 'hermes-native-board-20261116-final.tar.bz2.age' if board else 'hermes-20261115.tar.bz2.age'
        run(Path('/home/engineer/.hermes'), Path('/var/backups/hermes/dev-1') / name, Path('/var/backups/hermes/dev-1'), 2, 20 * 1024**3, selection='board' if board else None)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--self-test', action='store_true')
    parser.add_argument('--ci', action='store_true', help='run on the designated CI host, via run-on-ci.sh')
    parser.add_argument('--ci-preflight', action='store_true')
    parser.add_argument('--ci-self-test', action='store_true')
    parser.add_argument('--ci-board-delta', action='store_true')
    parser.add_argument('--workers', type=int, default=min(4, os.cpu_count() or 1))
    args = parser.parse_args()
    if not 1 <= args.workers <= 16: parser.error('workers must be 1..16')
    os.umask(0o077)
    # Convert SIGTERM to an exception so child processes are cleaned up.
    def stop(signum, frame): raise KeyboardInterrupt()
    signal.signal(signal.SIGTERM, stop)
    try:
        if args.self_test: self_test()
        elif args.ci or args.ci_preflight or args.ci_self_test or args.ci_board_delta: run_ci(args.ci_preflight, args.ci_self_test, args.ci_board_delta)
        else: run(Path('/home/engineer/.hermes'), OUTPUT, STATE, args.workers, RESERVE)
    except BaseException as exc:
        print('NOT VERIFIED: %s; partial archive and private evidence are retained' % (str(exc) or type(exc).__name__), file=sys.stderr, flush=True)
        return 1
    return 0


if __name__ == '__main__': sys.exit(main())
