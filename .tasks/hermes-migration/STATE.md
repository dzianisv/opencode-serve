# Hermes → OpenClaw migration

## Current checkpoint (supersedes historical sections below)
- ACTIVE OWNER: main OpenCode session `ses_e328d548bffelK3KLz4z09KIXL`, GPT-6.1 Sol. Issue claim updated with exact session and maintenance guard; no cross-chat messages sent.
- A gateway restart occurred outside the cutover (MainPID308774) after the first board delta, changing SQLite sidecar/root metadata again. No moves occurred. Installed temporary `ConditionPathExists=!<cutover-maintenance.lock>` drop-in; owner must remove marker+own drop-in and daemon-reload before restoring service. Gateway stopped again under this guard; zero source writers/watchers, current SQLite quick_check ok.
- Final board delta now VERIFIED remotely:7entries,76066874data bytes,15599289cipher bytes,SHA256e974063785931fd08f3acc2d7359cf91099aa53d12382d9e2e6b7d4fc737328d; native-board-20261116-final artifact is separate from original/full and earlier delta. Permanent-key full verification + combined source comparison run in sh_1e5872590001IvPyIcH7PSBe92. No data moves or deletion yet.
- Minimal native plugin fix deployed with hash-checked backups: Gateway service lifecycle owns start/stop, CLI registrations do not start scanners, reader SHM events ignored while main/WAL commit events retained. Installed tests11pass including a real fixture WAL commit; typecheckpass. CompiledSHA256bc86a0e948c9b60d9abce0f24f5467f205bd0e2dfde42c915c1ccd448914a2c6. Live verification waits for controlled restart after data move.
- Existing archive helper's board-only mode prepared/tested: exact selected DB/optionalWALSHM/wake state plus root header, original UID/GID/xattrs preserved, same authenticated verifier/disk floors/source stability checks. Original full archive is untouched. Combined source gate has6offline tests including original exact match, board-only replacements, refusal of unrelated changes/missing entries/root identity changes.
- Native board dependency CONFIRMED: newer user code `.openclaw/kanban-wake-src` defaults to `.hermes/kanban.db`; scanner opens WAL/SHM read-write, watches SHM and writes adjacent wake state. Main DB's historical writer remains unknown; preserve the exact current DB, not stale historical snapshot. Supported path override is `plugins.entries.kanban-wake.config.boardDbPath`.
- Exact orphaned help diagnostic PID70295 stopped with pidfd and child/parent-command hashes. Its orphaned shell contained only two read-only help/grep pipelines, so no business task was targeted. Gateway remains running until controlled cutover. Two bounded workers: native plugin Gateway-only lifecycle/SHM feedback fix, and a fixed board-only mode in existing archive helper. Parent owns current-data backup, combined full+delta source match and all moves.
- Cutover safety check stopped the move: fresh source metadata differs from authenticated backup. No workspace moves, rename or deletion ran; gateway was restarted against intact original source. Added root entries include `.openclaw-kanban-wake`, `kanban.db-wal` (0 bytes), `kanban.db-shm` (32768 bytes); root `kanban.db` (76034048 bytes) changed. Root directory mtime/link-count/ctime differ. These may be NEW USER/NATIVE BOARD WORK, not disposable cache. Zero current writable source FDs observed. One read-only worker identifies the exact writer/path override; preserve latest board state and do not relax the archive gate or delete it.
- Attempted a consistent current-board checkpoint outside source, but the preflight 3GiB source-disk floor refused it BEFORE creating the DB file. No extra source-disk data written (only empty private checkpoint directory). Do not lower the floor; any current-board backup must stream to the existing off-host/laptop private target, not duplicate76MB on the nearly-full VM.
- Read-only live App metadata verified all three correct identities/installations, without installation-token mint or credential mutation:4995903/agentpodsoftwareengineer/162888241,4995920/agentpodreviewer/162888493,3012386/vibesoftwareengineer/114152785. Reviewer environment key PATH only repaired to already installed native key; no new credential created or rotated. Proof `github-app-identity-verification.json`.
- LATEST USER CONSTRAINT: `do not rotate tokens`. Stop further credential rotation/generation/revocation conservatively; no webhook token change was made. Two App replacement keys were already generated, saved/read-back in Bitwarden, and installed in native private paths before this instruction; old App keys remain active. Do not revert committed replacements to exposed values. Continue only migration/backup and non-mutating authentication verification; record unresolved exposure honestly.
- Existing separate native engineer App4995903 key preserved in Bitwarden item3431f4e3-4413-4274-bc2d-b50401114b0a and copied unchanged to native0600path; not rotated. Shared App-auth helper and13role-bound shellcopies installed with14privatebackups; remote13fixturespass,16installedfilehasheschecked0errors. LiveAppidentityverification pending.
- 2026-11-16 USER AUTHORIZED `Rotate both (Recommended)`: replace the two exposed existing GitHub App keys, update Bitwarden/affected consumers, then revoke exposed keys. Two bounded workers only: browser generation via the explicitly configured existing VibeBrowser relay (chrome-use proxy is disconnected; do not reset it), and read-only consumer inventory. Parent alone handles secret transport/storage and backup/cutover. No PEM may be passed to a shell's script stdin or printed.
- PRODUCTION BACKUP VERIFIED: 456,662 entries; 21,629,594,013 regular-data bytes; encrypted archive 6,657,371,905 bytes at `root@169.58.222.249:/var/backups/hermes/dev-1/hermes-20261115.tar.bz2.age`; SHA256 `9b180bc5537edacf90c533d44067298d1c6f926e5bab342b21c25fcf78b1474f`. Parent independently rehashed ciphertext and matched a 1 MiB compressed plaintext prefix decrypted with the permanent laptop SSH key. Full remote authentication/content verification plus permanent-key file-key proof passed; full laptop download/decrypt was not performed. Receipt `archive-verification.json`. No data relocation or deletion yet; fresh final source-match check remains before moves.
- SECURITY BLOCKER: credential worker exposed BOTH existing engineer/reviewer GitHub App private keys in managed tool output by piping PEM input into remote `bash -s`. No values repeated here. No native key mirrors were installed; do not use either exposed key. Report: `github-app-auth-migration.md`. Exact Apps/key IDs must be verified before scoped replacement/revocation; candidate App IDs are 3012386 and 4995920. Credential work stopped; owner requests authorization because other workloads may share these Apps. Archive may finish independently, but relocation/deletion remains blocked. Automatic jobs still paused; bots remain on the restarted native gateway.
- Bounded native instruction migration completed: 73 changed files, 80 backup versions, 34 obsolete skill directories/226 archived files verified; zero static audit failures. Existing personalities/product/security requirements retained; no dispatcher rebuilt. Source-specific legacy GitHub credential paths remain a REAL dependency: existing role keys/helpers must be migrated outside Hermes, and installation-token identity must be checked with App metadata rather than the unsupported `/user` endpoint. One worker owns this narrow auth correction; parent owns archive/cutover.
- REAL FALLBACK GATE PASSED after startup warmup. Scheduler job `44c886ca-a8d7-4e35-bab8-eb8cabe1a490`: Go quota429 correlated to the run, then OpenRouter `nvidia/nemotron-3.5-super-vl:free`, status ok, exact nonce, no delivery. GPT/high job `b4c2e1a9-2e19-4b53-b71e-6f797f746674`: OpenAI GPT-6.1-sol, status ok, exact nonce. Both temporary jobs removed and verified absent. Sanitized proof: `fallback-verification.json`; full private evidence `warm-canary-evidence-2d61c1a0c255915b.json`. Go/max successful inference itself remains quota-blocked, not falsely claimed.
- At most two active workers. B finished the staged fallback patch and executable canary; parent owns activation. Former Slack worker now fixes only stale native role instructions; no further browser sends/reconnects.
- Archive retry `sh_1e02c05fc001mT0KupZM3lrWED` FAILED CLOSED: `RuntimeError: directory changed during scan`, before archive creation. No production archive exists. Private evidence on backup host: `run-j5vi4egw/before.jsonl` (149,772,349 bytes). Do not delete source.
- Automatic jobs are temporarily paused: `cron.enabled=false` was committed despite the config CLI timing out. Original effective value was true, recorded privately in `maintenance-cron.json`. Restore before completion.
- Source writer ROOT CAUSE CONFIRMED: OpenClaw software-engineer live sessions invoke `hermes kanban --board default list inprogress --json` under copied Hermes AGENTS/SOUL instructions. The old launcher starts a Hermes Python bootstrap that chmods the source. Kernel + automatic short-lived-process capture pins the ancestor chain to OpenClaw spawn-broker; no secret stdout read. Private metadata/argv checkpoints exist outside Hermes.
- Retired `/home/engineer/.local/bin/hermes` reversibly; exact original preserved at `~/.local/state/hermes-migration/retired-launcher-20261115/hermes.original`. Original command now fails closed with exit 64 and zero stdout; source metadata unchanged. Source runtime/data are untouched. Native role instruction correction is in progress.
- Post-retirement inotify watch on all ten previously mutated directories PASSED: 120 seconds, zero mutation events. Same full archive helper restarted as `sh_1e061660e0017y4418YSbtxoww`; safe log `~/.local/state/hermes-archive/resume-20261115-source-quiet.log`. Full content/source verification and permanent-key proof are still pending.
- Fallback patch reviewed by parent: only configured cross-provider fallback gains ordinary provider auth; same-provider account/route protections remain. Seven focused tests and three activation-helper tests rerun successfully. Parent activation/restart shell `sh_1e05f5f78001E2OE2anIJZI1JQ` in progress; real canary still required.
- First service-stop client timed out at 120 seconds while systemd was still gracefully draining (`TimeoutStopUSec=330s`); patch had NOT executed. Continuation `sh_1e061ddb10019ix59WWTyPhK3l` allows the configured stop budget and activates only after confirmed stop. No forced kill or parallel service start.
- Activation continuation SUCCEEDED: stop=0, guarded activate=0 (all installed hashes verified), start=0. Gateway PID 3743119, `ActiveState=active`, `SubState=running`. Private `activation-receipt.json` saved. Real warm scheduler canaries now running as `sh_1e0648fb8001e2G7gFdXlM6tSm`; do not claim fallback works until these pass.
- First post-restart canary stopped at read-only `automations list`: gateway process was active but TCP listener not ready. No test job was added. Startup process was CPU-active (76.1%, elapsed 1:20). Bounded readiness + the same authorized canary script now runs in `sh_1e065a2de001OuJjUtawsb4sdo`; systemd active alone is not functional proof.
- TCP readiness alone was insufficient during cold startup; a later bounded actual `automations list --timeout 120000` succeeded (31 jobs). The same canary script then passed both real tests. No further service restart or runtime patch change was needed.
- Slack now has 6/6 real-user baseline DM pairs and 6/6 channel pairs. Later Doc request `1794763091.240819` has exact native output but outbound is unverified; do not resend. Post-cutover proof still required.
- Preserve THREE data roots: `.hermes/kanban/workspaces`, `.hermes/kanban/boards/vibebrowser/workspaces`, `.hermes/.worktrees`, plus dependent common `.hermes/.git`. Private relocation plan updated. Fixture proved moved Git admin + `core.bare=true` + `git worktree repair` preserves HEAD, exact file bytes and clean status. No production relocation has run.
- Exact-root relocation helper staged, parent reviewed. Fixed initial local-archive receipt assumption to the actual fixed off-host archive host/path; receipt remains explicitly a parent attestation, not remote verification by the helper. Parent reran Linux fixtures on dev-1: 4/4 passed. macOS invocation is not supported (Linux renameat2 and VM-specific state paths); no production moves or source status reads by preparation worker.
- All seven checked gateway child tools (node/python/bash/git/gh/bun/gws) resolve outside Hermes. All 23 repository roots/admins owned by engineer UID 1002; no recursive chown needed.
- Additional active-runtime audit: zero symlinks into Hermes under `.openclaw/{venvs,workflows,tools}` or `.local/share/openclaw-platform`; finance venv base interpreter is outside Hermes. Workflow source scan found only the historical one-time `patch_platform_jobs.py` migration utility, not an active executor, with legacy patterns.

## Latest bounded jobs gate
- `jobs-completion.md` supersedes older job counts below: 14/14 source mappings and original destinations verified; all source access by this worker is finished. Parent owns archive, exact-root moves, Git pointer repair and post-cutover verification.
- Existing authorized Sheets access works; missing sheet P&L fails closed. Two Telegram scheduler delivery canaries and four no-effect GPT scheduler canaries passed. One native internal-handoff target nonce was observed. The Go→OpenRouter scheduler canary failed on OpenClaw's cross-provider recorded-account compatibility check: fallback is **not operational**, not just unverified. Go inference/max is also quota-blocked.
- Preserve the two exact destination layouts in `jobs-completion.md`; the native workspace guard translates archived paths into them and does not treat missing historical cards as new blockers.

- phase: resumed-bounded-cutover
- issue: https://github.com/dzianisv/agents-serve/issues/4 (ownership resumed on explicit user request)
- owner: current OpenCode session, GPT-6.1 Sol
- success-metric: Real Telegram/Slack replies work; all active Hermes profiles/jobs have verified OpenClaw equivalents using the ordered model chain; encrypted archive decrypts and passes bzip2/tar integrity checks; remote .hermes is removed only afterward and OpenClaw still works.
- boundary-promise: Update STATE.md and worklog.md at every phase boundary. No deletion until both migration and archive gates pass.

## Required model chain
1. openai/gpt-6.1-sol, thinking high
2. opencode-go/deepseek-v4.1-flash, thinking max
3. openrouter/nvidia/nemotron-3.5-super-vl:free (existing final fallback)

## Confirmed starting state
- dev-1 root disk 96G, used 89G, available 7.7G (2026-11-15).
- .hermes reports 22G. OpenClaw gateway active.
- No verified archive; previous archive stream failed from live Hermes writes, partial removed.
- Earlier audit: 13 profile directories, 7 OpenClaw agents, 14 enabled Hermes jobs, 5 enabled OpenClaw jobs.
- Six agents lacked OpenAI route-compatible auth; OpenCode Go weekly quota exhausted; OpenRouter canary worked.
- OpenClaw service Node executable remains under .hermes/tools and must be relocated before cleanup.

## Streams
- A session: ses_e203f7db2ffeNTjcNcBEnOfyWT (GPT-6.1 Terra xhigh)
- B session: ses_e203f1ac1ffej6y5Z5vt4GKZMI (GPT-6.1 Terra xhigh)
- C session: ses_e203ec2aaffeWwqRR5YrER39RG (GPT-6.1 Terra xhigh; staging/research returned, restart not executed)
- D session: ses_e203d2744ffeY12wCb0sZWNhjv (GPT-6.1 Terra xhigh)
- Channel tester: ses_e203a2e6effeYggC47iLf1TBe5 (live relay readied, six real-user Slack baselines authorized)
- Safety reviewer: ses_e20292ce2ffe01ClcVHg43StCy (GPT-6.1 Sol xhigh, read-only)
- Platform completion E: ses_e20205609ffe7Kz91iSbRDnao0 (GPT-6.1 Terra xhigh)
- Exposed Go credential rotation: ses_e201ac58cffe5vlHmFtok7Dj9e (GPT-6.1 Terra xhigh; authorized live relay route, no billing changes)
- A: Provider authentication and model-chain verification.
- B: Active profile/job migration, script dependencies, failing automation recovery.
- C: OpenClaw runtime dependency relocation and safe Hermes retirement.
- Owner: Review, archive, real-channel verification, gated deletion, post-cleanup checks.
- D: Fast parallel-compression encrypted archive helper and integrity verification (preparation only until source is quiet).

## Runtime staging boundary
- Node 26.7.0 copied and checksum-verified at /home/engineer/.openclaw/tools/node-26.7.0-linux-x64; service and wrappers updated, systemd reloaded.
- Live gateway now uses relocated executable: parent observed PID 3594595 at /home/engineer/.openclaw/tools/node-26.7.0-linux-x64/bin/node. Additional restart for old-path-absent rehearsal remains required. Do not archive or delete yet.
- Hermes gateway/dashboard autostart disabled; prior paused cron entries remain untouched.
- Blocked legacy task t_23515464 checkpointed outside .hermes, including verified Git bundle, diffs, SQLite snapshot and independent recovery Git directory. No false claim task is running or done.
- Baseline Telegram nonce attributed to remote OpenClaw Alfred transcript, not just bot identity.
- No mutations in six selected directories during 65-second watch; historical writer not identified, so final recursive source-manifest stability gate remains mandatory.

## Profile/job implementation boundary
- B added financial-advisor, swe-architect, swe-architect-reviewer and reviewer; archived 13 legacy state DBs outside Hermes. Total configured agents now expected 11; fleet verification pending.
- B registered 8/14 enabled source jobs with future schedules and no global effort override. Registration is NOT job verification.
- B continues three missing personal/finance flows (Agoda, Crypto Daily, portfolio) and registered-job dependencies.
- E owns three source infrastructure guards, existing marketing dependencies and restoration of four provider-auto-disabled OpenClaw jobs. B/E job IDs explicitly disjoint.
- Memory Dreaming Promotion's newer scheduled run succeeded; old failure history preserved.
- Financial Telegram real-user test passed: @MichaelBurryTraderBot returned MIGRATION_FINANCIAL_20261115_A at 15:44:58 UTC. Backend attribution and final post-cleanup test pending.
- Real market-alert dry-run passed without state change. USCIS live source blocked by Cloudflare; no fabricated processing times.

## Slack integration boundary
- Existing relay is live; exact six bots and real-user DMs verified, no Chrome proxy reset.
- All six DM sends were rejected by Slack with restricted_action_read_only_channel; no send accepted and no false reply evidence.
- Channel stream now repairs/discovers actual writable app entrypoints and existing channel mentions, preserving app identities and settings.

## Safety review boundary
- Root mount propagation is shared across eight namespaces, so read-only self-bind is not approved blindly.
- Preferred post-backup rehearsal: rename exact source directory to fixed retired path, test while old path is absent, rollback rename on failure; pin inode and delete only after tests pass.
- C preparing small archive-contained recovery capsule so the Git bundle, binary/staged/LFS recovery instructions survive independently of external Git object stores.

## Auth/fleet verification boundary
- Shared OpenAI OAuth ownership repaired with supported locked auth-store SDK; duplicate agent-local profile removed only after shared write, no per-agent OAuth refresh-token copies.
- Parent fresh gateway canaries: 11/11 exact nonce replies; every result provider=openai, model=gpt-6.1-sol, thinking=high. Evidence fleet-canaries-stage1.json.
- Source capsule complete: standalone Git fetch/fsck and reconstruction of all 26 LFS files plus saved Git status passed. External untracked apps/chat4 symlink target is not included in Hermes-only archive.
- Credential incident: auth worker exposed a Go key in managed tool output. No key value appears in artifacts. Treat old key as compromised until provider revocation is proven; dedicated rotation stream owns same-workspace replacement, Bitwarden-first storage, runtime update, old-key revocation. This remains a completion gate.
- Managed local OpenCode data, tool-output and shell directories restricted to current-user-only (0700); SQLite DB/WAL/SHM already 0600. No log history erased.

## Backup destination update
- External disk /Volumes/Dzianis-3 is disconnected; diskutil reports no external physical disks.
- Prepare encrypted off-VM backup in ~/.local/state/hermes-archive/ on laptop, with a 3 GiB free-space floor. Do not delete source if output cannot fit or verify.
- Laptop download measured ~1 MiB/s. Original CI target 169.58.52.49 now has only 3.9G free and is rejected. Existing host openclaw-lxd-3 at 169.58.222.249 has 67,235,672,064 free bytes, age and Python present, pinned SSH accepted. Reuse the same helper there with a 20 GiB reserve and lower process priority; no new resources or services.
- First production attempt sh_1e0200d0e001dB2rgXO2U5GoAQ lost its outer SSH connection during initial hashing, before any archive output existed. Private partial manifest preserved; helper subsequently exited and temporary key directory was removed normally. No source changes.
- ACTIVE retry shell sh_1e02c05fc001mT0KupZM3lrWED, same helper/destination, with ServerAliveInterval=15 and ServerAliveCountMax=12 on both SSH legs. Safe log ~/.local/state/hermes-archive/resume-20261115-keepalive.log. Destination /var/backups/hermes/dev-1/hermes-20261115.tar.bz2.age on root@169.58.222.249. No deletion until VERIFIED receipt and permanent-key proof.
- Source gate: current root /proc scan found zero writable file descriptors under .hermes; source is a real directory, not a symlink. Job worker instructed not to write source or open source SQLite while archive runs; use existing private snapshots.
- Latest helper preflight and tiny integrity suite passed on the selected target, including source preservation with hostile TAR_OPTIONS, corruption rejection, source changes, links/xattrs, socket prescan rejection and prefix receipt.

## Safety
- User explicitly resumed: "reflect, put a plan how to complete task, resume". Previous stop is superseded only by the bounded completion plan in plan.md. Maximum two active workers. Do not rebuild legacy frameworks or add unrelated repairs.
- No full Hermes archive was created or verified; remote .hermes remains intact. Do not delete it.
- Latest confirmed model result: 11/11 agents returned exact nonce on GPT-6.1-sol/high. Two real Telegram bot baselines succeeded.
- Job/platform migration and Slack real-channel verification remain incomplete. Some platform jobs were restored and safety guards added; preserve their exact checkpoints rather than claiming full equivalence.
- Rotation stream reports old exposed Go key revoked (401), replacement stored in Bitwarden and shared runtime; new-key probe reached provider quota limit (429). Two automation inference bindings may still need reconciliation. No claim of complete migration.
- Do not expose secrets. Back up before changes.
- Do not erase job history or disable jobs to hide failures.
- Preserve existing in-flight work. Capture state and retire legacy workers only when handoff is durable.
- No recurring OS jobs, no paid extra usage, no new worktrees.

## Relocation inventory (read-only preparation)
- Private plan: /home/engineer/.local/state/hermes-migration/workspace-relocation-plan.json.
- Preserve two existing data roots after verified backup: .hermes/kanban/workspaces and .hermes/kanban/boards/vibebrowser/workspaces. Same-filesystem moves avoid copying ~6.3 GiB.
- Found 23 Git worktrees/repositories, six common Git directories. Most common repositories already live outside Hermes; two ordinary repositories live inside the moved roots.
- One linked configuration worktree t_0a85043e/.hermes depends on original .hermes/.git. Preserve that common Git admin separately and repair its registration; do not delete it with engine/cache data.
- Historical home/engine-only cwd references are preserved in the encrypted archive and legacy snapshots, not treated as a request to rebuild the retired scheduler.
