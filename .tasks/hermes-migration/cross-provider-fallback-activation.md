# Staged OpenClaw fallback patch

Status: activated by parent and real warm scheduler canaries passed. Go429 fell back to configured OpenRouter Nemotron with exact nonce; normal GPT/high also returned its exact nonce. Both temporary jobs were removed and verified absent. Evidence: `fallback-verification.json`. This is a local runtime patch, not an upstream-supported release. The staged checks and rollback instructions below remain applicable; any package upgrade must re-verify this behavior rather than blindly reapply version-specific patches.

- Server: `dev-1`; OpenClaw `2026.11.2` only.
- Stage: `~/.local/state/hermes-migration/cross-provider-fallback-20261115-v3/`.
- The official `2026.11.3` package still has the provider rejection; updater dry run classified this installation as unmanaged.
- Five installed modules change. The candidate runner records route origin so only `configured-fallback` can use another provider's live auth; same-provider bindings retain identity and route checks. Policy escalation and configured-primary routes do not gain this permission.
- Earlier online state/config backups: `~/.local/state/hermes-migration/cross-provider-fallback-20261115/` (SQLite `quick_check=ok`). These are snapshots, not an automatic restore plan.
- Seven focused tests passed (admission uses a simulated authorization; cross-module checks include source assertions); five modules passed `node --check`. Helper fixture tests passed 3/3. Real fallback is NOT VERIFIED.

## Parent-controlled activation

First coordinate all workers and prevent concurrent service starts. Keep cron explicitly paused. On `dev-1`:

```sh
systemctl --user stop openclaw-gateway.service
python3 ~/.local/state/hermes-migration/cross-provider-fallback-20261115-v3/activate-cross-provider-fallback.py activate
```

Start the gateway only after the helper succeeds. The helper refuses unless the service and independent gateway processes are stopped, `cron.enabled` is false, version is exact, and every staged and installed hash matches. Files are replaced atomically individually; ordinary exceptions roll back already replaced files. A process kill or machine crash during the multi-file operation can leave a mixed set: inspect hashes before restarting. Do not start the gateway concurrently with the helper.

After the parent starts the gateway, run the previously authorized warm scheduler canary: Go primary, configured OpenRouter Nemotron fallback, tools disabled, no delivery, future one-shot manually run, exact nonce. Capture actual provider/model/status and remove only that temporary canary. Leave cron paused. Until that passes, do not claim the fix works.

After the explicit `gateway restarted patch active` confirmation, run on `dev-1`:

```sh
~/.local/state/hermes-migration/cross-provider-fallback-20261115-v3/warm-fallback-canaries.py --gateway-restarted-patch-active
```

The script creates its random marker only after confirmation and preflight, runs Go→OpenRouter then GPT/high, prints a private evidence-file path and the exact job IDs, and removes and rechecks each completed canary. Exit 1 indicates an unsuccessful canary or cleanup; exit 2 means both canaries passed but a Go 429 was not found in correlated evidence. Results and GPT effort are those recorded by the scheduler, not independent proof of the model's internal reasoning effort.

If automatic cleanup fails, inspect the evidence and wait until any run has finished; then remove only its recorded ID (the helper checks both ID and unique declaration key):

```sh
~/.local/state/hermes-migration/cross-provider-fallback-20261115-v3/warm-fallback-canaries.py --cleanup '<EXACT_JOB_ID>' --evidence '<PRINTED_EVIDENCE_PATH>'
```

If a run timed out and has no finished history yet, the helper refuses to remove it. If the ID could not be reconciled, inspect `automations list --all --json` for the exact recorded declaration key before any manual action; never delete a job by name.

## Rollback

With the gateway stopped and cron still paused:

```sh
python3 ~/.local/state/hermes-migration/cross-provider-fallback-20261115-v3/activate-cross-provider-fallback.py rollback
```

Start only after success. Hash checks intentionally refuse mixed or modified installations; investigate rather than overwrite them.
