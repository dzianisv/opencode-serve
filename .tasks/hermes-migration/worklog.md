# Work log

## Native board dependency confirmed — preserve newer user work
- New plugin `.openclaw/kanban-wake-src` uses legacy root DB by default; source scanners write WAL/SHM and adjacent wake cursor/delivered state. Supported boardDbPath override exists. Main DB current data differs from the full backup and must be preserved separately.
- Identity-pinned stale help Node70295 retired after confirming its orphan shell was only help/grep pipelines. No business process or source data deleted.
- Preparing minimal plugin service lifecycle/SHM-event fix and fixed board-delta mode in the existing verified archive helper. Before moves, require exact combined source coverage by original full archive plus verified delta. Any other source change remains a blocker.

## Fresh cutover gate stopped on new board state
- Service quiesced, but full source metadata comparison failed. No data moves/deletion were authorized; native gateway restarted with original Hermes path intact.
- Difference diagnosis: root `.openclaw-kanban-wake` added, SQLite WAL/SHM appeared, root kanban.db changed (76,034,048 bytes). Writable source FD scan0 at observation. Treat as potential active user work; exact creator/native path configuration is under read-only investigation.
- All three App identities/installations passed authenticated metadata GET checks with existing installed keys; no installation token mint. Repaired only reviewer key path outside Hermes with an exact private env backup; no further rotation.

## Latest user constraint — no further rotation
- User said `do not rotate tokens`; conservatively stopped all further credential rotation/generation/revocation. No webhook token change or old-key revocation occurred. Existing exposures remain explicitly unresolved.
- Before that instruction, both replacement App keys were generated once, verified against live public key cards, stored/read-back in original Bitwarden items, and installed0600 in native paths. Do not restore exposed values.
- Existing distinct native engineer4995903 key was preserved unchanged in project/devBitwarden and nativeprivatepath; role identities were not swapped. Shared auth helper and13bindings installed; fixtures13pass, productionAppmetadataGETverificationstillpending.

## 2026-11-16 — rotation authorization and verified backup
- User explicitly chose Rotate both. Replacement/revocation scope now authorized for existing engineer/reviewer Apps, Bitwarden and affected consumers. Browser generation and read-only inventory run separately; parent retains all secret transport/storage.
- Full archive helper passed: 456662 entries, 21629594013 regular-data bytes, 6657371905 encrypted bytes, SHA2569b180bc5537edacf90c533d44067298d1c6f926e5bab342b21c25fcf78b1474f.
- Parent independently rehashed remote ciphertext and verified matching ciphertext prefix plus 1MiB compressed plaintext prefix through permanent laptop-key decryption. No plaintext file or key output; full laptop decrypt/download not performed. Archive-verification.json records exact proof.
- Existing compromised App keys captured only into owner-private local files for eventual revocation proof; public fingerprints derived internally. No secret output. Native deployment and provider revocation remain pending.

## GitHub App credential incident — containment required
- Worker transfer incorrectly combined secret stdin with `bash -s`; both App PEMs were interpreted as shell input and exposed in tool errors. No values copied into reports, no native mirrors installed, no source mutation.
- Credential worker stopped. Do not use exposed keys. Owner must obtain scoped replacement/revocation authorization because existing Apps can have cross-project consumers; archive can finish independently, but no relocation/deletion. Cron remains paused.
- Corrected worker report's attribution: rotation was excluded by the parent's unit scope, not explicitly prohibited by the user.

## Native instruction gate
- Bounded cleanup audit passed: 73 files, 80 backup versions, 34 obsolete copied skill directories (226 files) preserved outside active discovery. No new dispatcher or blanket business-skill rewrite.
- Actual GitHub dependency remains: existing reviewer key path points into old source; new helper incorrectly used /user for App installation-token identity. Directed a narrow repair using existing role App metadata/mint helper and native private paths. No new Apps, permissions, business actions or secrets in output.

## Real fallback gate passed
- After cold startup, actual job-list RPC succeeded. Real isolated no-tool/no-delivery Go canary encountered a correlated Go429 and returned its exact nonce through OpenRouter Nemotron; normal GPT/high canary also passed.
- Test job IDs 44c886ca-a8d7-4e35-bab8-eb8cabe1a490 and b4c2e1a9-2e19-4b53-b71e-6f797f746674 removed and verified absent. Sanitized receipt in fallback-verification.json. Go/max inference remains quota-blocked.
- Reniced only the exact owned source-archive helper process to nice10 to favor live gateway work; receiver was already nice10. Source data untouched.

## Immutable-source blocker diagnosis
- Keepalive archive retry failed before output creation: source directory changed while hashing. Private source manifest preserved on backup host; no verified archive and no deletion.
- Maintenance pause committed `cron.enabled=false`; prior effective true recorded privately and must be restored.
- Kernel chmod trace identified short-lived `secret-src-comm` with bash parent. Scoped Python source search replaces unavailable rg; no secret stdout read and no helper executed manually.
- Three actual data roots and dependent root Git admin now pinned in relocation plan. Same-filesystem Git relocation fixture passed; no production move yet.
- Automatic stopped-process capture identified the writer as the old Hermes Python bootstrap launched by OpenClaw's software-engineer agent. Two real Slack sessions still followed copied AGENTS/SOUL instructions requiring `hermes kanban`. Source state was not quiet despite stopped Hermes daemons.
- Reversibly retired only the external `.local/bin/hermes` launcher, keeping an exact private backup. Legacy read command now exits64, stdout0, source metadata unchanged. Native copied role-instruction migration is the remaining dependency repair, not a new dispatcher.
- Slack baseline completed 6/6 DMs and retained 6/6 channel pairs. One separate Doc outbound follow-up remains unverified; no resend. Browser stream stopped.
- Parent reviewed five-module runtime fallback patch and reran seven focused tests plus three activation-helper tests (all passed). Coordinated single activation/restart started, with cron still paused. Actual scheduler canary remains mandatory.
- Ten-directory source inotify watch passed 120 seconds with zero mutations after launcher retirement. Same archive helper restarted with full checks, log resume-20261115-source-quiet.log.
- Gateway stop has a configured 330-second graceful budget. First client timed out before stop completed, without patching; continuation respects the service budget and refuses activation until fully stopped. No force kill or duplicate start.
- Coordinated stop/activation/start completed exit0 at each step; guarded module hashes verified. Gateway PID3743119 active/running. Started the staged real warm scheduler Go→OpenRouter and GPT/high canaries; cron stays paused.
- First test reached only read-only job listing before the new gateway listener was ready; no test job was added. Bounded background readiness check now precedes the same canary script. Process is CPU-active rather than crashed; no extra restart.

## Bounded jobs/dependencies worker — 2026-11-15
- Finished all source reads; parent owns the in-progress archive, same-filesystem relocation and Git repairs. Detailed evidence and 14 current mappings: `jobs-completion.md`.
- Restored existing authorized Sheets credential from Bitwarden without new consent; live bounded sheet read passed. Blank P&L values cause the position parser to fail closed, covered by unit tests.
- Reconciled the two rotated-account automation bindings and the personal agent-turn jobs via supported capture/clear; no model/effort pins remain. Four isolated scheduler canaries passed on GPT; two scheduled Telegram delivery canaries delivered.
- Removed the active quota watch's remaining Hermes wrapper/script dependency; read-only GitHub preflight passed. Ported workspace guard to native configured workspaces plus the parent's exact relocation layout; fixture passed. Restored three guards' original Slack destinations and threads; post-change Slack delivery is unverified.

## Explicit resume — bounded completion
- User requested reflection, a completion plan, and resume.
- Plan narrowed to two workers and six ordered cutover gates; reuse all existing registrations, repaired apps, auth and backup helper.
- Known state: all 14 enabled source jobs registered, 11 agent model canaries pass; six real Slack channel mentions and two post-repair DMs passed. Four remaining DM outcomes need reconciliation/verification.
- No new legacy workflow engine or unsafe guard self-reclamation work. Missing auth/path/cutover dependencies remain in scope; external site blocks recorded separately.
- Fixed the confirmed TAR_OPTIONS source-deletion risk by removing it from tar's child environment; hostile --remove-files fixture now preserves source and exact archive payload.
- Fresh disk checks reject original CI destination (3.9G available) and second CI node (2.3G). Existing pinned-SSH openclaw-lxd-3 has 67.2 GB free; same helper retargeted with 20 GiB reserve and nice 10. No production archive/source scan yet.
- Selected-host preflight and fixture integrity suite passed. Root /proc source check found zero writable descriptors.
- Started real full encrypted archive in background (sh_1e0200d0e001dB2rgXO2U5GoAQ), destination root@169.58.222.249:/var/backups/hermes/dev-1/hermes-20261115.tar.bz2.age. This is NOT yet verified. Worker source writes/SQLite opens prohibited while backup runs. Native job fixes and Slack checks continue independently.
- First attempt lost outer SSH during hashing, exit255; no production archive file was created. Confirmed helper exited and no temporary age-key directory remained; partial manifest is private evidence, source untouched.
- Added keepalives to both SSH legs and restarted same helper as sh_1e02c05fc001mT0KupZM3lrWED, log resume-20261115-keepalive.log. No new backup architecture.
- Read-only preserved-board inventory found only two actual workspace data roots to move and 23 Git repositories/worktrees. One root-level common .git admin must also be preserved. No workspace moves or Git repairs yet.

## User stop
- User explicitly stopped the operation and challenged scope/time.
- Sent immediate stop instructions to all still-active streams; direct abort through the separate CLI was not confirmed. Personal/finance and credential-rotation streams acknowledged stop; remaining acknowledgments may arrive asynchronously.
- No archive/deletion started. Migration incomplete. Do not resume on automatic worker notifications.
- Root cause of delay: work expanded into legacy workflow/guard redesign and broad verification instead of a bounded native migration and cutover. Multiple streams returned partial checkpoints and required re-scoping. An avoidable credential-output incident added rotation work.

## 2026-11-15 — ownership resumed
- User explicitly requested completing migration and cleanup, not another partial audit.
- Verified OpenClaw gateway active; root disk 93% used; Hermes 22G.
- Parallel streams planned for auth/model chain, profiles/jobs, runtime dependencies.
- Completion requires real channels, job evidence, verified encrypted archive, then deletion and post-cleanup validation.
- Created operational issue #4 and active ownership claim with three implementation session IDs.
- External backup drive absent; archive stream D preparing fast compressed/encrypted off-host backup with hard free-space floor.
- Real-user Telegram baseline produced exact MIGRATION_ALFRED_20261115_A at 15:17:39 UTC; `ask` returned an interim progress status, scoped `read` confirmed final. No chat reset performed.
- Runtime staged outside Hermes; live gateway restart deliberately pending auth/jobs streams. Legacy worker no longer running; blocked task durable checkpoint and Git recovery registration preserved outside Hermes.
- Remote Alfred DB transcript contains baseline nonce (user seq1, assistant seq18–19, Telegram/default), proving dev-1 handled it.
- Source→laptop transport only ~1 MiB/s. Current Notion Shared Infra inventory located existing CI backup candidate vmi3445496/169.58.52.49; known-key SSH, age and 12G free verified. Backup helper adapting direct off-host encrypted transfer with strict capacity checks.
- B returned 8 registered jobs and four new agents; remaining work split into personal/finance B and platform E rather than stopping at partial registration.
- Slack baseline found read-only DM entrypoints (all six sends rejected, none accepted); channel stream continues actual route repair/mention validation.
- Independent safety review requires archive-contained standalone Git/LFS recovery capsule and reversible old-path-absent rehearsal before final deletion. C implementing capsule; no mount changes or deletion made.
- Parent independently observed live gateway PID 3594595 using Node outside .hermes; prior pending-runtime statement is superseded.
- Real user financial-advisor Telegram request returned exact MIGRATION_FINANCIAL_20261115_A at 15:44:58 UTC; no publishing/trading action requested or performed by test.
- Shared OpenAI auth repair landed; parent independently tested all 11 agents on fresh live gateway sessions: exact replies, GPT-6.1-sol, thinking high, 11/11 pass.
- C completed self-contained archive recovery capsule and standalone Git/LFS restore test.
- Auth worker reported accidental Go key exposure in managed tool output. Rotation delegated explicitly; existing Chrome proxy is not a blocker because the authorized extension relay is live. No secret values in task artifacts. Restricted local managed-log directories to owner-only; history intact.
