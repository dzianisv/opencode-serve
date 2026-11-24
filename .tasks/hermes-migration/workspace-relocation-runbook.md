# Workspace relocation — parent-controlled only

Do not run while archive hashing or any source writer is active. The parent must verify the archive and permanent-key restore/decryption, quiesce source writers, and verify the archive matches that final source state. This helper does not prove archive validity or source-content equivalence; unchanged directory inodes do not prove unchanged contents.

The helper is `~/.local/state/hermes-migration/relocate-workspaces.py`. It is pinned to the existing inventory SHA-256 and exactly 23 repos, six Git admins, three source roots, and `.hermes/.git`. It moves `.git` to `~/.local/share/openclaw-migrated-data/home-config.git`, sets `core.bare=true`, repairs the six admins, and compares all 23 HEADs, symbolic refs, status hashes and directory inodes. It does not delete, prune, chown, clone, reset, stash, or rename the `.hermes` root.

## Parent receipt, only after verification and quiescence

The archive is exactly `root@169.58.222.249:/var/backups/hermes/dev-1/hermes-20261115.tar.bz2.age`. From the parent's laptop, independently verify its SHA-256, contents, permanent-key restore/decryption, and match with the final quiesced source. Immediately before the move, the parent also fetches the remote file's identity from the laptop, for example:

```sh
ssh root@169.58.222.249 'python3 -c '\''import json,os; s=os.stat("/var/backups/hermes/dev-1/hermes-20261115.tar.bz2.age"); print(json.dumps({"dev":s.st_dev,"ino":s.st_ino,"size":s.st_size,"mtime_ns":s.st_mtime_ns}))'\'''
```

On `dev-1`, use the identity JSON from that result and the **already verified** SHA-256 and verification method to create the private receipt. This records the parent's attestations; it does not itself contact the backup host or verify the archive or key. Do not run until all checks actually passed.

```sh
ARCHIVE_SHA256='<already-verified-64-hex-sha256>' \
REMOTE_IDENTITY_JSON='<remote-stat-json-from-parent-laptop>' \
VERIFICATION_METHOD='<actual-archive-source-and-permanent-key-check>' \
python3 - <<'PY'
import datetime, hashlib, json, os
from pathlib import Path
h = Path.home()
state = h / '.local/state/hermes-migration'
source = h / '.hermes'
sources = [source/'kanban/workspaces', source/'kanban/boards/vibebrowser/workspaces', source/'.worktrees', source/'.git']
digest = os.environ['ARCHIVE_SHA256'].lower()
assert len(digest) == 64 and all(c in '0123456789abcdef' for c in digest)
method = os.environ['VERIFICATION_METHOD'].strip()
assert method and '<' not in method
remote = json.loads(os.environ['REMOTE_IDENTITY_JSON'])
assert set(remote) == {'dev', 'ino', 'size', 'mtime_ns'}
assert all(type(remote[k]) is int and remote[k] >= (0 if k == 'dev' else 1) for k in remote)
def source_id(p):
    assert not p.is_symlink() and p.is_dir()
    s = p.stat()
    return {'dev': s.st_dev, 'ino': s.st_ino, 'uid': s.st_uid}
receipt = {'schema': 'openclaw-workspace-relocation-v1', 'archive_verified': True, 'key_pass_verified': True,
           'verified_at': datetime.datetime.now(datetime.timezone.utc).isoformat(), 'verification_method': method,
           'source_match_verified': True, 'inventory_sha256': hashlib.sha256((state/'workspace-relocation-plan.json').read_bytes()).hexdigest(),
           'sources': {str(p): source_id(p) for p in sources},
           'archive': {'location': 'ssh', 'host': 'root@169.58.222.249',
                       'path': '/var/backups/hermes/dev-1/hermes-20261115.tar.bz2.age',
                       'sha256': digest, 'identity': remote}}
path = state/'workspace-relocation-verified-receipt.json'
fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
with os.fdopen(fd, 'w') as out:
    json.dump(receipt, out, indent=2)
    out.write('\n')
    out.flush()
    os.fsync(out.fileno())
print(path)
PY
```

The helper compares the receipt's **source** identities with current source directories and validates the off-host archive attestation's structure and exact location. It cannot check the remote archive's current inode, size, mtime, hash, contents, or key proof. The parent must check those independently and create the receipt immediately before the move. If an identity changes, re-verify before creating a new receipt.

## Execute once

```sh
~/.local/state/hermes-migration/relocate-workspaces.py \
  --archive-verified --source-writers-quiesced \
  --receipt ~/.local/state/hermes-migration/workspace-relocation-verified-receipt.json
```

It refuses existing targets, cross-filesystem moves, changed inventory/source identities, unexpected Git admins, existing journal/backups, or unverified receipt. Each directory rename uses `renameat2(RENAME_NOREPLACE)` and records intent/done outside the source. The four renames and Git repairs are **not** one atomic operation.

## If interrupted or stopped

Do not rerun or start writers. Inspect the durable journal and backup list first:

```sh
python3 -m json.tool ~/.local/state/hermes-migration/workspace-relocation-journal.json
ls -l ~/.local/state/hermes-migration/workspace-relocation-git-backups/
```

For an `intent` step, inspect both paths and compare device/inode with `source_identities`: the operation might have happened before the `done` record. The journal contains original and destination paths, pre-move snapshots, Git metadata backup hashes, and post-repair pointer/config hashes when a repair step completed. Restore paths only after confirming exactly one original inode exists; restore `.git/config` and linked `.git`/`gitdir` files only after checking the backup hashes and whether their current contents still match recorded post-repair hashes. A failure *inside* a Git repair may leave pointer edits without post-repair hashes; use the verified archive and inspect manually. After restoring paths and metadata, run `GIT_OPTIONAL_LOCKS=0 GIT_TERMINAL_PROMPT=0 git -c core.fsmonitor=false -c core.hooksPath=/dev/null --git-dir='<original-common-dir>' worktree repair '<original-worktree>'` for the exact affected entries in `git_groups`, then compare all recorded snapshots. Do not remove the journal or retry automatically.
