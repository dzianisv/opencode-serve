# Bounded completion plan — resumed 2026-11-15

## Why the prior attempt failed
Scope expanded into legacy guard/workflow redesign; too many agents returned partial checkpoints without one integrated cutover gate. Reuse finished work, verify concrete gaps, and stop adding workstreams.

## Scope and limits
- Maximum two workers: jobs/dependencies and real Slack verification. Owner handles integration, backup and gated cleanup.
- Preserve original schedules, destinations, enabled/disabled intent, business prompts and data. No new workflow engine or unsafe cleanup implementation.
- All 14 enabled source jobs already have OpenClaw registrations (11 personal/finance + 3 guard replacements). Verify current state instead of importing them again.
- Keep 18 intentionally disabled legacy jobs disabled; preserve histories.
- Distinguish migration defects from pre-existing external failures. Missing migrated auth/paths must be fixed; external site blocks must be reported truthfully, not hidden by disabling jobs or inventing data.
- Do not duplicate 6.3 GiB of legacy workspaces on the nearly full source disk. After verified backup, move needed data on the same filesystem and repair actual Git pointers.

## Ordered gates
1. Reconcile live job IDs, schedules, owners, dependencies and the two inference-account bindings affected by Go key rotation. Restore existing authorized Google credentials needed by the portfolio workflow. No credential dumps or new paid usage.
2. Finish six Slack DMs using existing repaired apps; first reconcile the uncertain AgentPod nonce instead of resending. Six channel-mention checks and two DMs already passed; preserve their evidence.
3. Verify scheduler execution/delivery and real script/data access safely, without duplicate publishing, outreach or financial transactions. Verify fallback order and effort using isolated bounded checks. Preserve historical errors.
4. Stop source writers, run the existing reviewed encrypted backup helper to the existing off-host CI server, verify complete content/metadata, permanent SSH-key access, and ciphertext hash. No new backup architecture.
5. Relocate needed existing workspaces/data without copying, repair paths/Git registrations, rename remaining source with no replacement, restart safely with old path absent, and run fresh channel/job checks.
6. Delete only the identity-pinned retired source after both migration and backup gates pass; verify space, no path recreation, and working OpenClaw. Close issue only with proof.

## Confirmed dependency correction
- Stopped Hermes daemons did not make the source quiet: native OpenClaw agents still followed copied AGENTS/SOUL instructions and ran the old kanban CLI. Its Python bootstrap chmods the old source.
- Retire only the external launcher reversibly; correct native role instructions to use actual OpenClaw tools and read-only historical boards. Preserve role/product/security requirements. Do not resurrect the dispatcher or edit shared global user instructions.
- Complete the reviewed scheduled-fallback runtime patch through a coordinated restart, then require the real Go→OpenRouter nonce and GPT/high regression canary. Unit fixtures alone are not completion evidence.

## New native board data discovered after the full backup
- A newer user/native `kanban-wake-src` plugin defaults to the old root DB and writes adjacent wake state. Preserve this plugin and its current DB/state; do not substitute the older historical snapshot or rebuild a dispatcher.
- Retire only the identity-pinned orphaned read-only `openclaw --help` diagnostic and quiesce the gateway; give the existing plugin a supported native `boardDbPath` plus correct Gateway-only start/stop lifecycle.
- Use the same reviewed encrypted archive helper for a small, fixed board-only delta (root DB/WAL/SHM and wake state). Verify contents and permanent-key access. The original full archive remains unchanged.
- Before any move, compare EVERY current source metadata entry against the combined original archive + verified board delta. Only the explicitly delta-covered records/root metadata may differ from the original. Any other change blocks cutover; never claim a match to the original archive alone.
- Move the exact current DB and wake state together to native storage, preserving cursor/delivery state and identities. Then execute the existing three-root/Git relocation and old-path-absent rehearsal. No new credential operations.

## Current security state
Exposed old Go key was revoked (401); replacement is in Bitwarden and the shared runtime. New key reaches provider quota limit (429), not an auth failure. GPT/high passed 11/11 agents. Two recorded automation bindings need compatibility reconciliation, not another key rotation.

## Artifacts and checkpoint discipline
Update STATE.md, worklog.md and verify.md at every gate. Reuse existing job, channel, auth, archive and recovery reports; mark stale sections rather than using stale counts. No production archive or deletion has run yet.
