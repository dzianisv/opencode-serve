# Platform migration — incomplete; do not delete Hermes

## Changed

- Seven non-empty boards were backed up with SQLite online backup and passed `integrity_check`; comments, events, runs, and 25 MB of assets/attachments/specs/receipts are outside Hermes at `/home/engineer/.local/share/openclaw-board-archive`. `platform_board.py` reads the snapshots without Hermes. It is not a live board or dispatcher.
- Marketing and the four previously auto-disabled VibeBrowser automations were patched via Gateway compare-and-swap, with individual backups in `~/.local/state/hermes-migration/platform-job-backups/`. The four were enabled after bounded checks; schedules and Slack destinations were retained. Prior `lastRunStatus=error` is preserved; enabling reset consecutive-error counters. Existing run history was not cleared. Their prompts no longer call Hermes. New ownership is directed through GitHub issues and agent-naming Slack handoffs; the archived board is used only as historical evidence.
- Copied the Chatwoot, CI and Sentry helpers outside Hermes. The Chatwoot monitor no longer starts a port-forward and remains silent on an empty queue. The devops prompt uses native OpenClaw job checks and the copied monitors; see gaps below.
- Registered three enabled OpenClaw command guards with the original intervals and Slack destination. Their dispositions and exact IDs are in `newplatform-manifest.json`. These are **partial replacements**, not proof that the old guard missions can be retired.
- No services restarted; no Hermes files deleted, archived or disabled; no unrelated PR completed. Source job history was not edited.

## Evidence

- `platform_board.py xsense-telegram-worker show t_f46ee073`: blocked; 10 comments, 141 events, 12 runs. Default board `t_23515464`: blocked. The separate software-engineer recovery checkpoint remains intact.
- `python3 .tasks/hermes-migration/test_platform_guards.py -v`: 3 passed (low/healthy disk and missing-workspace branches). Remote Python compilation and shell syntax passed.
- Direct guard probes: disk **2.7 GiB free**, below 6 GiB floor; both current `gh` auth probes succeeded without exposing credentials; workspace check correctly reported an inaccessible `/root` workspace as UNKNOWN.
- Read-only live Chatwoot monitor: 12 queue lines, no support error, no sends. CI probe returned six failing workflows; Sentry returned three active issues. Authentication sample probe was silent. No automatic remediation or publish was run.
- No-delivery, no-tool OpenClaw agent canary returned `PLATFORM_CANARY_OK`; effective provider/model `openai/gpt-6.1-sol`, thinking `high`. This is not a scheduled-job or Slack-delivery test.
- Readback: the five targeted VibeBrowser prompts no longer contain `hermes kanban`, `hermes send`, or `/.hermes/`; all four restored jobs are enabled and inherit model/thinking. Their most recent execution remains the historical error; **new scheduled execution and delivery are not verified**.

## Blocking gaps

1. **Do not remove Hermes.** Across seven snapshots, 76 unfinished records reference Hermes workspaces: 36 directories exist, 14 are missing, and 26 are inaccessible to `engineer`. The default and VibeBrowser source workspace trees total roughly 6.3 GiB, exceeding current free disk. Existing worktrees may reference Git metadata inside Hermes; simple directory copies are not an independent recovery. Preserve each active checkpoint, independent Git metadata, diffs and ownership before deletion. The known `t_23515464` has a separate stream-C handoff.
2. X-Sense job `d390da7d-ed69-408b-82b5-c36143553b2a` still explicitly calls Hermes Kanban. It belongs to stream B, so this stream did not edit that job ID. B must replace its board instructions with read-only `platform_board.py xsense-telegram-worker show <id>`, deduplicate against current GitHub issues, and hand off via native agent ownership; test the ISSUE/UNREACHABLE branch without taking operational actions. Merely pointing to the snapshot does not supply live comments or dispatch.
3. Three guard replacements are not equivalent yet: disk guard only reports and does not safely reclaim; credential guard does not inspect every OpenClaw agent's effective env; workspace guard reads a historical snapshot and does not cover future native work. Their scheduled delivery is unverified. Do not mark the legacy safety mission retired.
4. The original devops CWS email check and auto-repair behavior have not been equivalently ported. Current CWS guard checks the native scheduler and listing, and the prior owner-only job ID is absent. The four restored automation paths still need bounded real scheduled-run validation; monitor for re-disable and distinguish historical errors from new failures.
5. Copying board data does not establish live task ownership or transfer all attachments embedded elsewhere. No claim is made that the system is Hermes-independent.
