# Native board source dependency — cause confirmed

Read-only diagnosis on `dev-1`, 2026-11-16. No CLI business commands, services, credentials, source mutations, or other agents were touched. Only this report was written.

## Exact active cause

OpenClaw loads **`/home/engineer/.openclaw/kanban-wake-src`**, new native plugin code dated this morning, not the retired Hermes launcher or the historical archive reader.

| Evidence | Observed result |
|---|---|
| `.openclaw/openclaw.json` | `plugins.load.paths` includes `kanban-wake-src`; `plugins.entries.kanban-wake.enabled=true`; its config contains only `dryRun`, **no `boardDbPath` override**. Startup logs report `dryRun=false`. |
| `src/index.ts:84,192–195` | Missing override selects `/home/engineer/.hermes/kanban.db`. |
| `src/index.ts:220–223` | State is always beside that DB: `.openclaw-kanban-wake/{cursor.json,delivered.json,scan.lock}`. |
| `writeCursor():241–248`, `acquireLock():253–270`, `writeDelivered():299–308` | These functions create/write the new directory and state files. `doScan():336–412` rewrites the cursor after **every** successful scan, including scans with zero wakes. |
| `startWatch():423–451` | Watches the DB directory and schedules a scan for **all `kanban.db*` changes, including SHM**. |
| `runScan():133–170`; `src/scan.py:37` | Spawns Python with the source DB and cursor; SQLite uses `mode=ro`, **not immutable**. This prevents main-DB writes but does not prevent WAL/SHM writes. |

**Live kernel/process proof:**

- Gateway PID **282314**, in `openclaw-gateway.service`, has an inotify watch on source directory inode **1314043**. Its startup journal explicitly reports the source DB and watcher. Several registrations occur within that PID.
- Independent PID **70295** also watches that exact inode. It runs as root, with `HOME=/home/engineer`, outside the gateway unit (`session-104344.scope`), started **10:55:41 UTC**. Its parent, `sudo` PID **70292**, was invoked with `/home/engineer/.local/bin/openclaw --help`; ancestor shell PID **70276** is orphaned under PID 1. **Stopping the gateway alone does not stop this scanner.** Parent must establish ownership before taking action on it; none was taken here.
- A four-second `/proc` sample caught `scan.py` child **290183 → 70295**, and **290185/290187/290189 → 282314**, all selecting `/home/engineer/.hermes/kanban.db`, cursor `224093`.
- A separate five-second sample caught child **290584 → 282314** with these actual FDs:

  | File | Octal open flags | Access mode |
  |---|---:|---|
  | `kanban.db` | `02500000` | read-only |
  | `kanban.db-wal` | `02500002` | **read/write** |
  | `kanban.db-shm` | `02500002` | **read/write** |

Thus a zero-writable-FD snapshot misses the short-lived Python children. The scanner itself can update SQLite sidecars; watching SHM feeds subsequent scans, and each scan rewrites cursor/lock metadata. At 17:07 UTC the wake directory and cursor were changing, SHM was 32,768 bytes, and WAL was zero bytes. This is an active OpenClaw dependency, **not disposable legacy cache**.

The plugin has no disposal hook; its own README `62–69` warns that reload can leave old instances alive. Its persistent `fs.watch` also explains why a plugin-loading CLI process can remain alive independently of the service.

## Preserve the exact current DB

The main DB also differs from the fully verified archive. **The read-only scanner does not explain that historical main-file write. Its author/process is NOT VERIFIED.** Do not attribute it to the retired launcher or discard it.

| Main DB | Fully verified archive manifest | Current source |
|---|---:|---:|
| Size | 76,029,952 | **76,034,048** |
| Modification time UTC | 2026-11-15 18:00:09.930613738 | **2026-11-16 09:21:02.734581** |
| SHA-256 | `74605bd5c2d3f3811f61008abfc6c49ebf20ba4c76d67223b046a937d8519b68` | `52d2e5cbf78eb51469cb5faf48f4f20c206a61d7dcc2aef60e38ab4f3cb2559b` |

Archive evidence is the exact `kanban.db` entry from `run-tr7gmndn/{before,after}.jsonl` on the already-approved backup host. No archive was altered or decrypted here.

With WAL observed empty, an **immutable** source read returned:

| Table | Rows |
|---|---:|
| tasks | 2,365 |
| task_comments | 13,363 |
| task_events | 223,608 (max ID 224,093) |
| task_runs | 8,484 |
| task_links | 1,356 |
| task_attachments | 97 |
| kanban_notify_subs | 162 |
| task_review_records | 0 |

Source task status counts: archived 1,049; done 1,295; blocked 15; scheduled 3; todo 3. Latest task/comment/event creation timestamps are no later than **2026-11-15 18:00:09 UTC**; this does **not** prove absence of later edits to existing records. Main/WAL size and mtime were unchanged across this diagnostic read.

The earlier local archive-reader snapshot at `.local/share/openclaw-board-archive/default/kanban.db` is **not an equivalent replacement**: 2,364 tasks, 13,358 comments, 223,601 events. It is behind the current source by one task, five comments and seven events. Those differences are relative to that earlier snapshot, **not asserted to be newer than the full encrypted archive**. Both databases have the same SQLite schema objects.

## Minimal migration correction — parent-owned

1. Preserve the new plugin and current DB/state. Before relocation, account for **both** the gateway instances and the independent root CLI watcher. Do not stop unrelated work or use broad process kills. Config reload alone cannot establish quiescence.
2. Take and verify a **consistent current SQLite backup/delta**, including all tables, and preserve the current wake cursor/delivery state. Do not substitute the stale historical snapshot, copy only a potentially uncheckpointed main file, reset the cursor, or run a source WAL checkpoint merely to make the comparison pass.
3. Use the existing supported setting:

   ```text
   plugins.entries.kanban-wake.config.boardDbPath
     = /home/engineer/.openclaw/state/kanban/agentpod/kanban.db
   ```

   This is supported by `openclaw.plugin.json`'s `configSchema`, `README.md:34–45`, and `src/index.ts:195`. The destination above is a proposed native location, not an existing migration or an executed change. **Keep basename `kanban.db`**: the watch filter is hard-coded to that prefix. The state directory follows the DB automatically; there is no separate state-directory override. Preserve and co-relocate the existing `.openclaw-kanban-wake` cursor/delivery state so pending events are not silently skipped or replayed. Retain other plugin settings.
4. Parent applies the narrow config/data relocation, retires only its confirmed stale diagnostic process as authorized, and establishes a clean plugin lifecycle. Verify that all remaining watcher/scanner processes select the new path and no old-path watch or writable sidecar activity remains. Then rerun the archive/source preservation gate with this delta explicitly accounted for. Do not falsify a match to the original archive.

No replacement dispatcher/framework is needed. The existing plugin reads board transitions and injects native OpenClaw wakes; relocation of its dependency is the narrow fix. **No separate live native Kanban business-writer CLI was identified in the bounded roots**, and none was executed. The prior main-file writer remains unattributed.

## Search boundary / user work

- Read-only code/config search covered actual CLI wrappers/targets, `.agents/skills`, `.config/systemd/user`, `.openclaw/{extensions,kanban-wake-src,runtime/node_modules/openclaw/dist,workspaces}`, `.local/share/openclaw-platform`, `workspace/skills`, and `claw3d`. The board archive helper still selects the archive root only.
- `kanban-wake-src` is **not inside a Git checkout**. Its source/build files are UID/GID 1002, with source mtimes 08:25–08:53 UTC and compiled entry mtime 08:53:57 UTC on Nov 16. Preserve this newer user/agent work. No owner identity is inferred from filesystem ownership alone.
- Source entry SHA-256: `c3d5cdac77d358766aac1e0160c174410d4f72a74ae03edc03451a3d1fff79f8`; loaded package entry is `dist/index.js`, SHA-256 `9ee47090717469dff1cc607d15a4aef36e70ae914f583bad5885f593f8a27622`.
- No credentials, private task/conversation bodies, or raw secret configuration were output. No fix, backup, relocation, runtime tests or post-cutover verification was performed by this diagnosis worker.
