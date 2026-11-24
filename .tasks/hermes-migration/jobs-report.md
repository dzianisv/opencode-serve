# Hermes migration — stream B checkpoint

## Stop checkpoint — latest state

Work stopped on explicit instruction. No owned subprocesses are known to be running; no further verification was performed after the stop request. Earlier sections below are historical and may have stale counts.

- Registered the remaining personal/finance jobs: Agoda `4cf1b1d7-73fd-420b-8e04-04b5128fef65`, Crypto Daily `e26ad9ef-9511-496e-8c3a-8007acac48b4`, and weekly portfolio `6079c2b4-f869-45b3-8fd5-66cb503a03fb`. All 11 personal/finance jobs were enabled on readback; their actual scheduled execution and native handoffs remain unverified. No manual publication or refund outreach was performed.
- Stream E independently registered the three platform guards. Its `platform-report.md` records remaining guard and board gaps; do not delete Hermes.
- Copied the two specified tax CSVs from the local machine to Alfred's private workspace, verified matching SHA-256 hashes and mode 600, and updated T-7's data path.
- Ported selected finance skills, scripts, prior report/crypto continuity, and role context. A finance virtual environment has ccxt; Bun is available. The market skill and worker now share the same alert store. The copied market tests passed: 18/18; finance adapter tests passed: 3/3.
- Updated X-Sense to read the preserved board snapshot and request a native software-engineer handoff. Both archived owner cards were read successfully without changing the snapshot; the ISSUE/UNREACHABLE handoff path was not executed or verified. The snapshot is not a live board and cannot accept comments or dispatch work.
- Google Sheets authentication on dev-1 is absent; portfolio position and size-gate scripts now fail closed. This remains a real blocker, not a completed portfolio workflow. The market alert worker still marks alerts before confirmed delivery. USCIS remains Cloudflare-blocked. Agoda's prior outbound ledger was absent, so its prompt forbids outreach until a real prior outbound time is verified.
- All migrated agent-turn jobs inherited the configured model chain on the last readback; effective provider/thinking and delivery for the new jobs were not tested. Crypto's skeptic gate and `sessions_send` handoffs are configured in prompts but not proven at runtime.

**Status: incomplete. Do not delete `~/.hermes`.** Snapshot: 2026-11-15, America/Los_Angeles. Source: 32 saved jobs, 14 enabled. Eight enabled jobs are registered in OpenClaw; six still need registration. Registered does not mean fully migrated: X-Sense still depends on Hermes Kanban. The source scheduler remains stopped/failed. Starting it while OpenClaw jobs are enabled can duplicate notifications.

## Migrated enabled jobs

Each uses its original cron expression, Los Angeles timezone, owner and Telegram destination. Missed occurrences are not replayed. Source prompts were preserved; the stock review additionally loads the copied skills. Agent-turn jobs inherit the configured model chain.

| Hermes ID | Job | OpenClaw ID | Verification |
|---|---|---|---|
| c97a23972c95 | Estimated tax T-7 | 6cfade55-3768-44fe-ae2d-97e6eaf9c717 | Registered, next occurrence future. Tax input under `/root/myDocuments` is not readable by `engineer`; prompt already says to report missing data. |
| 37e6a50d809e | Estimated tax T-1 | cd0ac657-b70b-4f81-bfd8-e4f9434405c5 | Registered, next occurrence future. |
| a5a913c3cada | N-400 tracker | 7a2c857d-e83f-425a-8fd9-91f079ea8084 | Script and Chromium copied outside Hermes; bounded one-office source check failed on USCIS Cloudflare block. Prompt requires reporting errors rather than inventing times. Agent execution and delivery unverified. |
| 469f77e4b702 | SF citation | 92178298-c906-41d7-96a5-3e09da3a7f1f | Script copied into Alfred's private workspace; `bash -n` passed. Actual portal and delivery not tested. |
| d7337276beb8 | EVA refund | c1744aef-d010-4e88-b5e8-7bd3dcd69d1a | Registered; actual business path and delivery not tested. |
| 9efccbd54211 | Weekly TSLA + ROBO | 4b00eeea-59b8-4799-8cbd-12217f6de889 | Referenced skills copied; actual research and delivery not tested. |
| 818f36264fd5 | X-Sense audit | d390da7d-ed69-408b-82b5-c36143553b2a | Audit script copied and syntax checked, but original prompt still requires the Hermes Kanban board. Remote execution, board replacement and delivery are not verified. |
| 8477068304b0 | Market price alerts | d7ef9dfc-9f0b-4b51-8170-2dbeb2e8adf0 | Script and alert state copied; real-price `--dry-run` exited 0 and state hash was unchanged. Not run with delivery. Script retains source behavior of marking alerts before confirmed delivery; delivery failure can lose an alert. |

Financial advisor's existing Telegram bot token was copied to a private OpenClaw token file; its account was bound to that agent. `channels status --channel telegram --probe --json` reported both default and financial-advisor `configured`, `running`, and `connected` after deferred channel reload. No message was sent to test delivery.

## Not registered: six enabled Hermes jobs

| Hermes ID | Job | Remaining work |
|---|---|---|
| 67f28f3299f8 | Agoda escalation | Migrate browser workflow, send semantics, and deduplication state; original has a Hermes bot-chat delivery as well as Telegram. |
| 52abbbcae041 | Crypto Daily | Migrate all skill/script dependencies and bot-chat handoff semantics; publishing is within the original recurring job but must not be triggered as a migration test. |
| 3fef6f8a4782 | Weekly portfolio panel | Migrate remaining dependent skills/scripts and Hermes paths; preserve Notion and delivery behavior. |
| b88e6704c4e0 | Disk floor guard | Analyze and port self-reclaim logic safely; no replacement has been proven. |
| dfeee0422eab | Credential shadow guard | Determine replacement for checks of Hermes profile environment files and active workers; no retirement evidence yet. |
| 7330023db63d | Kanban workspace guard | Migrate board dependency and preserve workspace guard; no retirement evidence yet. |

The 18 disabled source jobs remain preserved in the private source snapshot; none were enabled or replayed. The source jobs and run history have not been imported as OpenClaw-native history.

## Profiles, history and active work

- Added OpenClaw agents `financial-advisor`, `swe-architect`, `swe-architect-reviewer`, and `reviewer`; copied their role context and memory. Selected finance skills were copied, but some still refer to Hermes and are **not migration-complete**. These agents have not passed end-to-end inference tests.
- SQLite online backups of all 13 existing Hermes profile/root state databases, including the two alias/ghost homes, are compressed under `~/.local/state/hermes-migration/history/`. Decompression hashes were calculated. These are archives, not yet searchable OpenClaw conversations. Original databases were left intact. The config and source job snapshot is `~/.local/state/hermes-migration/stream-b-20261115T150925Z/`.
- `t_23515464` remains **blocked**, worker absent, at `ci-recovery`; its parent `t_3d5d45f8` is done. The software-engineer workspace `MEMORY.md` now points to `/home/engineer/.local/state/hermes-migration/stream-c-20261115T151112Z/HANDOFF.txt`. The handoff identifies the task checkpoint, kanban snapshot, worker log, independently backed Git directory, verified bundle, and working/index diffs. Check current ownership, PR 2495 state and Git LFS instructions before resuming; do not auto-complete it.

## Existing OpenClaw automation failures and runtime risks

- Memory Dreaming Promotion's November 14 failure was an incompatible recorded inference account. The November 15 scheduled run succeeded on OpenCode Go; its historical failure remains in `automations runs`. No error history was cleared.
- Four existing OpenClaw automations (`vibebrowser/em`, `vibebrowser/support`, `vibebrowser/devops`, `VibeBrowser triage`) were **auto-disabled** after repeated 429/provider routing errors. They remain disabled and require dependency migration, safe no-delivery validation, model-route repair and deliberate restoration. Their history is retained.
- A no-tool/no-delivery financial-agent canary using OpenCode Go failed with a billing/429 error. A prior attempt to add an Alfred job with the default route failed because no route-compatible OpenAI authentication source was configured. Provider/auth configuration belongs to stream A. The inherited model chain is not proven healthy for these new jobs.
- Model/effort readback: all enabled isolated agent-turn jobs have no explicit model, fallback, thinking or session-key pin. ACP was changed to inherit too. The configured chain is GPT `openai/gpt-6.1-sol` with per-model `high`, then `opencode-go/deepseek-v4.1-flash` with per-model `max`, then OpenRouter Nemotron. This is the intended effective configuration, not proof of actual inference effort: runtime provider requests were not observed. The old successful Dreaming run identifies Go DeepSeek but does not record thinking; the new Go canary returned 429. The heartbeat uses its main session; a bounded search of its recent session-state events found no model/effort override, but this does not prove the effective runtime route.
- The ACP consuming-lane probe now calls the staged `~/.local/bin/openclaw --version` instead of `hermes --version`; the command returned OpenClaw 2026.11.2. It remains enabled and inherits the configured model chain. The next scheduled agent tool-turn remains unverified.
- Existing enabled marketing automation still references Hermes send, kanban and session search. Existing disabled workers reference Hermes scripts. Do not delete the Hermes tree until those paths and the remaining source jobs have replacements and verified ownership/delivery.
- Live gateway Node and channel reload/restart are stream C / parent ownership. No gateway service restart was issued by stream B.

## Evidence

- Sanitized complete job inventory and migration IDs: `jobs-manifest.json` beside this report.
- `openclaw config validate`: `Config valid`.
- `openclaw automations list --all --json`: eight migrated jobs registered with correct owning agents; inspect next-run times after gateway startup.
- `bash -n` on copied citation script: exit 0.
- Market alert `--dry-run`: exit 0, state unchanged, no message delivered.
- N-400 one-office live source check: exit 1, USCIS Cloudflare block; no invented times and no message delivered.
- `openclaw agent` no-tool canary: failed with provider billing/429, not a pass.
