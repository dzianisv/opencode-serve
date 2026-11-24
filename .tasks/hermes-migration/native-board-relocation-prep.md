# Native board relocation — staged for parent review

**Not executed against production.** Code only is staged on dev-1:

- `/home/engineer/.local/state/hermes-migration/relocate-native-board.py` — SHA-256 `3c74f87028984f604737d125059574b5c908e379e5260d9a6593d94303723908`
- `/home/engineer/.local/state/hermes-migration/test-relocate-native-board.py` — SHA-256 `ce86ee4a1d5cacc839175d42c42652a371fc1a936cf65b408f19f153f8377151`
- Both files are mode `0600`; laptop copies are under `.tasks/hermes-migration/`.
- Dev-1 fixture command: `python3 -B ~/.local/state/hermes-migration/test-relocate-native-board.py` — **12 passed**. The tests use temporary fixture databases and a mocked gateway; production board files were not read or moved.

The helper is longer than the preferred 160 lines: it includes durable per-step journaling, config backup/CAS checks and a Linux Landlock write-denied SQLite probe. No dependencies or framework were added.

## Parent receipt inputs

Provide absolute, engineer-owned, non-symlink JSON files at mode `0600`, outside `.hermes`. They are attestations of the parent's completed checks, not checks that this helper performs against the off-host archive.

1. **Combined source-match receipt:** requires `all_metadata_records_equal: true`, `checked_at`, positive `source_entries`, 64-hex `canonical_metadata_sha256`, `archive_sha256` equal to the supplied full archive SHA, and `board_delta_sha256` equal to the supplied delta SHA. `checked_at` must not predate the board-state snapshot.
2. **Small board-delta receipt:** copy the independently verified facts into the following fields; `board_state_sha256` binds the exact existing private `current-board-state-before-move.json` bytes. Do not set either attestation before the real verification completes.

```json
{
  "archive_location": "root@169.58.222.249:/var/backups/hermes/dev-1/hermes-native-board-20261116-final.tar.bz2.age",
  "sha256": "<verified 64-hex delta archive SHA-256>",
  "remote_full_content_authentication_verified": true,
  "permanent_laptop_key_full_archive_verified": true,
  "board_state_sha256": "<SHA-256 of the private current-board-state-before-move.json>"
}
```

No remote archive is downloaded or locally statted by this helper. It validates these fields and hashes against the parent-supplied expected values; the parent remains responsible for the actual archive verification and fresh combined source comparison.

## Parent command — only after review and verified receipts

```bash
python3 -B /home/engineer/.local/state/hermes-migration/relocate-native-board.py \
  --parent-attests-quiesced-and-verified \
  --source-match-receipt /absolute/private/combined-source-match.json \
  --board-delta-receipt /absolute/private/verified-board-delta.json \
  --expected-full-sha256 "$FULL_ARCHIVE_SHA256" \
  --expected-delta-sha256 "$BOARD_DELTA_SHA256"
```

Before execution, the parent must keep the gateway and all other board/config writers stopped. The helper checks `ActiveState` and `MainPID=0` before each step, but cannot prevent an independent process from starting between checks. Its config compare-and-swap rechecks the old inode and hash immediately before replacement; it is not a kernel-level conditional rename, so concurrent config writers must also remain quiesced.

## Behavior and recovery

- Verifies the board snapshot's main SHA/size, WAL size and wake-file hashes before moving; checks source owners/types, no symlinks, empty private destination and same filesystem.
- Writes `/home/engineer/.local/state/hermes-migration/native-board-openclaw-config.before.json` as a full private `0600` backup and records its hash and old inode.
- Journals intent/done and pre-move identities/hashes in `/home/engineer/.local/state/hermes-migration/native-board-relocation-journal.json`; renames the four specified components only, with `renameat2(RENAME_NOREPLACE)` and directory fsyncs. Optional sidecars remain optional; a nonempty WAL requires an existing SHM.
- Checks all moved identities and hashes, wake-tree hashes, `quick_check`, table counts and max event ID. The SQLite probe runs in a separate process with Landlock filesystem writes denied: zero WAL uses immutable read-only; nonzero WAL uses ordinary read-only and honors WAL. It refuses if Landlock is unavailable or a write would be needed. The Linux fixture exercised a nonempty WAL without changing DB/WAL/SHM hashes.
- Changes only `plugins.entries.kanban-wake.config.boardDbPath` to `/home/engineer/.openclaw/state/kanban/agentpod/kanban.db`, preserving other parsed config values and the original config mode/owner.
- On interruption or error, it does not roll back, overwrite, checkpoint, reset, prune or delete. Stop; inspect the private journal's final intent/done and recorded identities, retain both locations and the config backup, and plan recovery before any retry. Existing journal, backup or journal temp file blocks a retry.

No gateway start, whole-source rename, other workspace moves, Git repair, cron restore, credential operation or production probe was performed in preparation.
