#!/usr/bin/env python3
"""One-shot relocation; run only after the parent's verified archive and quiescence."""
import argparse
import ctypes
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys

HOME = Path('/home/engineer')
SOURCE = HOME / '.hermes'
STATE = HOME / '.local/state/hermes-migration'
PLAN = STATE / 'workspace-relocation-plan.json'
PLAN_HASH = '7da6ce34644ccc8aa27f24a101c581bef6ddad17a52ffe2a77c24e8874ff9a37'
DEST = HOME / '.local/share/openclaw-migrated-data'
ROOTS = [SOURCE / 'kanban/workspaces', SOURCE / 'kanban/boards/vibebrowser/workspaces', SOURCE / '.worktrees']
ADMIN = SOURCE / '.git'
JOURNAL = STATE / 'workspace-relocation-journal.json'
BACKUPS = STATE / 'workspace-relocation-git-backups'
UID = 1002
ARCHIVE_HOST = 'root@169.58.222.249'
ARCHIVE_PATH = '/var/backups/hermes/dev-1/hermes-20261115.tar.bz2.age'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def identity(path):
    for parent in [path, *path.parents]:
        if parent.is_symlink():
            raise RuntimeError(f'symlink in directory path: {parent}')
        if parent == HOME:
            break
    info = path.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != UID:
        raise RuntimeError(f'not an engineer-owned real directory: {path}')
    return {'dev': info.st_dev, 'ino': info.st_ino, 'uid': info.st_uid}


def atomic_json(path, value):
    temp = path.with_name(path.name + '.tmp')
    fd = os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, 'w') as out:
        json.dump(value, out, indent=2)
        out.write('\n')
        out.flush()
        os.fsync(out.fileno())
    os.replace(temp, path)
    fd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def rename_noreplace(source, target):
    # Linux renameat2 makes destination absence atomic; plain os.rename can overwrite.
    libc = ctypes.CDLL(None, use_errno=True)
    rename = libc.renameat2
    rename.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_char_p, ctypes.c_uint]
    rename.restype = ctypes.c_int
    if rename(-100, os.fsencode(source), -100, os.fsencode(target), 1) != 0:
        code = ctypes.get_errno()
        raise OSError(code, os.strerror(code), str(target))
    for parent in {source.parent, target.parent}:
        fd = os.open(parent, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)


def git(args, cwd=None, allowed=(0,)):
    env = os.environ.copy()
    for name in list(env):
        if name.startswith('GIT_'):
            del env[name]
    env.update({'GIT_OPTIONAL_LOCKS': '0', 'GIT_TERMINAL_PROMPT': '0'})
    cmd = ['git', '-c', 'core.fsmonitor=false', '-c', 'core.hooksPath=/dev/null', *args]
    result = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, timeout=180)
    if result.returncode not in allowed:
        raise RuntimeError(f'git {args[0]} failed at {cwd or "admin"}: {result.stderr.decode(errors="replace")[:500]}')
    return result


def snapshot(path):
    head = git(['rev-parse', '--verify', 'HEAD'], path).stdout.decode().strip()
    ref = git(['symbolic-ref', '-q', 'HEAD'], path, allowed=(0, 1))
    status = git(['status', '--porcelain=v1', '-z', '--untracked-files=all', '--ignore-submodules=none'], path).stdout
    return {'head': head, 'symbolic_ref': ref.stdout.decode().strip() if ref.returncode == 0 else None,
            'status_sha256': sha(status), 'identity': identity(path)}


def mapped(path):
    path = Path(path)
    if path == ADMIN or path.is_relative_to(ADMIN):
        return DEST / 'home-config.git' / path.relative_to(ADMIN)
    for root in ROOTS:
        if path == root or path.is_relative_to(root):
            return DEST / root.relative_to(SOURCE) / path.relative_to(root)
    return path


def nearest_existing(path):
    while not os.path.lexists(path):
        path = path.parent
    # Do not follow an unexpected symlink at a destination ancestor.
    for part in [path, *path.parents]:
        if part.is_symlink():
            raise RuntimeError(f'symlink in destination path: {part}')
    return path


def validate_receipt(path, plan_hash):
    if not path.is_absolute() or path.resolve(strict=True).is_relative_to(SOURCE):
        raise RuntimeError('receipt must be an absolute path outside the source tree')
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_uid != UID or info.st_mode & 0o077:
        raise RuntimeError('receipt must be an engineer-owned private regular file')
    receipt = json.loads(path.read_text())
    if receipt.get('schema') != 'openclaw-workspace-relocation-v1' or receipt.get('archive_verified') is not True or receipt.get('key_pass_verified') is not True or receipt.get('source_match_verified') is not True:
        raise RuntimeError('receipt lacks required parent archive/key attestations')
    if not isinstance(receipt.get('verified_at'), str) or not receipt['verified_at'].strip() or not isinstance(receipt.get('verification_method'), str) or not receipt['verification_method'].strip():
        raise RuntimeError('receipt must record archive verification time and method')
    if receipt.get('inventory_sha256') != plan_hash:
        raise RuntimeError('receipt inventory hash mismatch')
    expected_paths = {str(p) for p in [*ROOTS, ADMIN]}
    if set(receipt.get('sources', {})) != expected_paths:
        raise RuntimeError('receipt source list is not the exact four paths')
    for path in [*ROOTS, ADMIN]:
        if identity(path) != receipt['sources'][str(path)]:
            raise RuntimeError(f'source identity changed since receipt: {path}')
    archive = receipt.get('archive', {})
    if (not isinstance(archive, dict) or archive.get('location') != 'ssh' or
            archive.get('host') != ARCHIVE_HOST or archive.get('path') != ARCHIVE_PATH or
            not isinstance(archive.get('sha256'), str) or not re.fullmatch(r'[a-f0-9]{64}', archive['sha256'])):
        raise RuntimeError('receipt off-host archive location or SHA-256 invalid')
    remote_identity = archive.get('identity')
    if (not isinstance(remote_identity, dict) or set(remote_identity) != {'dev', 'ino', 'size', 'mtime_ns'} or
            any(type(remote_identity[k]) is not int or remote_identity[k] < (0 if k == 'dev' else 1) for k in remote_identity)):
        raise RuntimeError('receipt remote archive identity invalid')
    # The archive is off-host. This validates the parent's attestation, not the remote file.
    return receipt


def backup_file(path, backup_dir, manifest):
    if path.is_symlink() or not path.is_file():
        raise RuntimeError(f'missing or symlinked Git metadata: {path}')
    data = path.read_bytes()
    name = f'{len(manifest):03d}.bin'
    out = backup_dir / name
    fd = os.open(out, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, 'wb') as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    dfd = os.open(backup_dir, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(dfd)
    finally:
        os.close(dfd)
    manifest.append({'original': str(path), 'backup': str(out), 'sha256': sha(data), 'mode': stat.S_IMODE(path.stat().st_mode)})


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--archive-verified', action='store_true')
    parser.add_argument('--source-writers-quiesced', action='store_true')
    parser.add_argument('--receipt', type=Path, required=True)
    args = parser.parse_args()
    if not args.archive_verified or not args.source_writers_quiesced:
        raise RuntimeError('requires --archive-verified and --source-writers-quiesced')
    if os.getuid() != UID or Path.home() != HOME:
        raise RuntimeError('run only as engineer UID 1002 on the planned host')
    state_lock = os.open(STATE / 'workspace-relocation.lock', os.O_CREAT | os.O_RDWR, 0o600)
    fcntl.flock(state_lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    if os.path.lexists(JOURNAL) or os.path.lexists(BACKUPS):
        raise RuntimeError('existing journal or backups: inspect recovery before retry')
    raw = PLAN.read_bytes()
    if sha(raw) != PLAN_HASH:
        raise RuntimeError('inventory hash mismatch')
    plan = json.loads(raw)
    if plan.get('roots') != [str(p) for p in ROOTS] or plan.get('home_git_common_dir') != str(ADMIN):
        raise RuntimeError('inventory roots/admin do not match the exact plan')
    repos = plan.get('repos', [])
    if len(repos) != 23 or len({r['path'] for r in repos}) != 23 or any(r.get('git_query_exit') != 0 or not any(Path(r['path']).is_relative_to(root) for root in ROOTS) for r in repos):
        raise RuntimeError('inventory does not contain the exact 23 eligible repos')
    groups = {}
    for repo in repos:
        groups.setdefault(repo['common_dir'], []).append(repo['path'])
    if len(groups) != 6:
        raise RuntimeError('inventory does not contain the expected six Git admins')
    receipt = validate_receipt(args.receipt, sha(raw))
    source_identities = {str(p): identity(p) for p in [*ROOTS, ADMIN]}
    moves = [(p, mapped(p)) for p in [*ROOTS, ADMIN]]
    for src, dest in moves:
        if os.path.lexists(dest):
            raise RuntimeError(f'destination already exists: {dest}')
        if src.stat().st_dev != nearest_existing(dest.parent).stat().st_dev:
            raise RuntimeError(f'different filesystem: {src} -> {dest}')
    if git(['--git-dir=' + str(ADMIN), 'config', '--local', '--get', 'core.worktree'], allowed=(0, 1)).returncode == 0:
        raise RuntimeError('home Git admin has core.worktree set; manual review required')
    worktree_config = git(['--git-dir=' + str(ADMIN), 'config', '--local', '--bool', '--get', 'extensions.worktreeConfig'], allowed=(0, 1))
    if worktree_config.returncode == 0 and worktree_config.stdout.strip() != b'false':
        raise RuntimeError('worktree-specific Git config requires manual review')
    snapshots = {}
    for repo in repos:
        path = Path(repo['path'])
        absolute_git = git(['rev-parse', '--absolute-git-dir'], path).stdout.decode().strip()
        common = git(['rev-parse', '--git-common-dir'], path).stdout.decode().strip()
        common = str((path / common).resolve()) if not os.path.isabs(common) else str(Path(common).resolve())
        if absolute_git != repo['git_dir'] or common != repo['common_dir']:
            raise RuntimeError(f'Git admin changed since inventory: {path}')
        snapshots[str(path)] = snapshot(path)
    # No source modification has occurred above. Save all metadata that repair can touch.
    BACKUPS.mkdir(mode=0o700)
    backups = []
    backup_file(ADMIN / 'config', BACKUPS, backups)
    for repo in repos:
        path, gd, common = Path(repo['path']), Path(repo['git_dir']), Path(repo['common_dir'])
        if gd != common:  # linked worktree: two reciprocal pointer files
            backup_file(path / '.git', BACKUPS, backups)
            backup_file(gd / 'gitdir', BACKUPS, backups)
    journal = {'version': 1, 'receipt': str(args.receipt), 'inventory_sha256': PLAN_HASH,
               'archive_attestation': receipt['archive'], 'source_identities': source_identities,
               'snapshots': snapshots, 'moves': [{'source': str(s), 'destination': str(d)} for s, d in moves],
               'git_groups': groups, 'backups': backups, 'steps': [], 'complete': False}
    atomic_json(JOURNAL, journal)

    def step(action, fn):
        journal['steps'].append({'action': action, 'state': 'intent'})
        atomic_json(JOURNAL, journal)
        result = fn()
        if result is not None:
            journal['steps'][-1]['result'] = result
        journal['steps'][-1]['state'] = 'done'
        atomic_json(JOURNAL, journal)

    # Recheck source identities and receipt structure immediately before the first change.
    validate_receipt(args.receipt, PLAN_HASH)
    for backup in backups:
        if sha(Path(backup['original']).read_bytes()) != backup['sha256']:
            raise RuntimeError(f'Git metadata changed since snapshot: {backup["original"]}')
    for src, dest in moves:
        def move(src=src, dest=dest):
            if identity(src) != source_identities[str(src)]:
                raise RuntimeError(f'source inode changed: {src}')
            dest.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
            if src.stat().st_dev != dest.parent.stat().st_dev:
                raise RuntimeError('destination filesystem changed')
            rename_noreplace(src, dest)
            if identity(dest) != source_identities[str(src)]:
                raise RuntimeError(f'moved inode mismatch: {dest}')
        step({'rename': [str(src), str(dest)]}, move)
    config_backup = backups[0]['sha256']
    new_admin = mapped(ADMIN)
    def mark_bare():
        if sha((new_admin / 'config').read_bytes()) != config_backup:
            raise RuntimeError('home Git config changed since backup')
        git(['--git-dir=' + str(new_admin), 'config', '--local', 'core.bare', 'true'])
        return {'config_sha256': sha((new_admin / 'config').read_bytes())}
    step({'set_bare': str(new_admin)}, mark_bare)
    for common, worktrees in groups.items():
        actual_admin = mapped(common)
        actual_worktrees = [str(mapped(p)) for p in worktrees]
        def repair(a=actual_admin, w=actual_worktrees, c=common):
            related = {str(Path(repo['path']) / '.git') for repo in repos if repo['common_dir'] == c and repo['git_dir'] != c}
            related |= {str(Path(repo['git_dir']) / 'gitdir') for repo in repos if repo['common_dir'] == c and repo['git_dir'] != c}
            for backup in backups:
                if backup['original'] in related and sha(mapped(backup['original']).read_bytes()) != backup['sha256']:
                    raise RuntimeError(f'Git pointer changed before repair: {backup["original"]}')
            git(['--git-dir=' + str(a), 'worktree', 'repair', *w])
            return {'pointer_sha256': {str(mapped(p)): sha(mapped(p).read_bytes()) for p in sorted(related)}}
        step({'repair_admin': str(actual_admin), 'worktrees': actual_worktrees}, repair)
    for repo in repos:
        old = repo['path']
        new = mapped(old)
        def verify(old=old, new=new, repo=repo):
            if snapshot(new) != snapshots[old]:
                raise RuntimeError(f'HEAD/ref/status/inode mismatch: {new}')
            actual_git = git(['rev-parse', '--absolute-git-dir'], new).stdout.decode().strip()
            common = git(['rev-parse', '--git-common-dir'], new).stdout.decode().strip()
            actual_common = str((new / common).resolve()) if not os.path.isabs(common) else str(Path(common).resolve())
            if actual_git != str(mapped(repo['git_dir'])) or actual_common != str(mapped(repo['common_dir'])):
                raise RuntimeError(f'Git admin mismatch after repair: {new}')
        step({'verify': str(new)}, verify)
    journal['complete'] = True
    atomic_json(JOURNAL, journal)
    print(f'All 23 repo snapshots match; journal: {JOURNAL}')


if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        print(f'STOPPED: {exc}; inspect {JOURNAL} before retry or recovery', file=sys.stderr)
        sys.exit(1)
