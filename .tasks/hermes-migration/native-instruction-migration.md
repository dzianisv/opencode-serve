# Native instruction migration — bounded unit finished

The 11 configured OpenClaw workspaces have native runtime guards. The specific AgentPod lead and software-engineer instruction paths requested in this unit no longer direct agents to run the retired Hermes board or use its source paths. **Role-specific GitHub write authentication remains blocked**, as detailed below.

## Changes

All workspace paths below are on `dev-1` under `/home/engineer/.openclaw/workspaces/`.

| Scope | Change |
|---|---|
| All 11 configured `*/AGENTS.md` | Native OpenClaw precedence, GitHub issue coordination, native handoffs and read-only historical board guidance. |
| `product-lead-agentpod/{AGENTS.md,SOUL.md}` | Replaced explicit retired board CLI, dispatcher, profile-path and wake instructions with native issue/handoff rules. Retained ownership, evidence, product and security requirements. |
| `software-engineer/skills/{pi-cli,sdlc-review,github-auth}/SKILL.md` | Replaced actionable retired board/auth paths with native issue and review coordination; kept the review lenses, evidence and role-separation checks. |
| `{product-lead-agentpod,product-lead-vibebrowser,software-engineer,support-engineer,corporate-lawyer,marketing-manager}/skills/{github-auth,github}/scripts/gh-env.sh` | Removed legacy source fallback. The existing native sibling credential reader is used only with an expected role identity. The helper returns failure unless the expected `[bot]` login matches the read-only identity check. It does not print tokens. |
| Six copied `skills/hermes-kanban-delegation/SKILL.md` | Replaced retired dispatcher operations with native issue coordination and the read-only board helper. |
| 34 obsolete installation, daemon, desktop and old-board skill directories | Moved outside active workspace discovery to `/home/engineer/.local/share/openclaw-legacy-skills-20261115/`. All 226 archived files are mode 400; archive directories are mode 500. Full content hashes were verified. |
| Prior targeted SWE/team/lead `AGENTS.md`, `SOUL.md`, `USER.md` and copied GitHub skill setup | See `native-instruction-changes.json` and `native-instruction-followup-changes.json` for the exact paths and hashes. |

The historical board reader is `/home/engineer/.local/share/openclaw-platform/bin/platform_board.py`, not `.openclaw/workflows/platform_board.py`. Its `list` and `show` read `/home/engineer/.local/share/openclaw-board-archive` using SQLite `mode=ro`. Archived `running` or `blocked` states are historical, not evidence of a live task or owner.

## GitHub identity — blocked, not fabricated

- Read-only `gh api user` using the existing native `~/.env.d/github.env` returned **`dzianisv`**. That is a personal identity, not proof of the requested engineer or reviewer app. The installation-repositories probe returned exit 1.
- `~/.env.d/gh-app-review.env` exists, but its configured private-key path points into the retired source tree. The repository's existing `scripts/github-app-token` helper likewise defaults to profile paths in that tree. No independent native role key or wrapper was found in the inspected native locations.
- The actual software-engineer `gh-env.sh` was sourced with the existing personal credential: missing expected identity, `dzianisv`, `agentpodreviewer[bot]`, and `vibesoftwareengineer[bot]` each returned **`REJECTED_FAIL_CLOSED`**. The helper's `/user` check cannot verify a GitHub App installation token that does not support that endpoint, so it must remain blocked rather than falsely claim app auth.
- No GitHub token, credential, resource or write was created. No token was printed. **Engineer author and independent reviewer identities remain unverified for writes.**

## Bounded skill triage

- **Obsolete runtime/board operations:** 34 explicitly Hermes installation, daemon, desktop and board-operation skill directories were archived outside active discovery. Their full contents remain privately recoverable; no replacement dispatcher or board was built.
- **Active current SWE paths:** `pi-cli`, `sdlc-review`, `github-auth` and both copies of the GitHub environment helper were corrected and statically audited.
- **Historical or product-specific material:** the old 232-match search mixed historical references, copied upstream documentation and actionable workflows. After the targeted changes, 195 skill entrypoints still match the broad pattern across the six workspaces. This count is **not** 195 confirmed defects or a full review: other role copies and product-specific skills were not rewritten or individually tested. The workspace-level native guard applies, but it is not proof an agent will ignore every conflicting skill body.

## Evidence and backups

- `python3 .tasks/hermes-migration/audit-native-instructions-bounded.py` supplied over SSH stdin on `dev-1`: **73 unique changed files, 80 backup versions, 34 archived directories and 226 archived files verified; zero failures**. AgentPod lead explicit command/path matches: **0**, including unqualified board verbs. Three SWE target skills and 12 helper scripts passed the bounded checks, including `bash -n`.
- Full pre-edit copies and SHA-256 manifests are mode 600 under `/home/engineer/.local/state/hermes-migration/native-instruction-{backup,followup,final,lead-final}-20261115/`; backup directories are mode 700. For files changed more than once, each later backup is the previous version; the earliest backup is the original.
- Exact latest paths and hashes: `native-instruction-final-changes.json` and `native-instruction-lead-final-changes.json`; complete static output and remaining pattern names: `native-instruction-bounded-audit.json` beside this report.
- Static checks do **not** prove live prompt reload or behavioral compliance. Already-running sessions may retain earlier instructions. Parent owns any post-startup verification and the existing coordinated gateway lifecycle.
- Planned worktree relocation and Git metadata repairs remain parent-owned as recorded in `jobs-completion.md`; no unverified source-path substitution was made.

No Slack reads, sends or reconnects; no service restart; no legacy source access; no board mutation; no business action; and no new worker in this unit.
