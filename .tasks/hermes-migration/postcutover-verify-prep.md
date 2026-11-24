# Post-cutover verification — prepared, not run

- dev-1 driver: `/home/engineer/.local/state/hermes-migration/postcutover-verify.py` (mode `0600`, SHA-256 `b78950c072c8bb9d3a21169fefc68bb1e4053ea8b3b9a7a77154f2c3d03e241d`).
- Local copy: `.tasks/hermes-migration/postcutover-verify.py`.
- Offline fixture tests: 5/5 passed locally and on dev-1; Linux parent-directory inotify watch initialized successfully. No nonce, gateway RPC, credential operation, delivery, or canary job was run.

The driver refuses without both parent confirmation and a recorded retired-directory device/inode. It expects the fixed retired path `/home/engineer/.hermes-retired-20261115`, checks the old name with `lexists`, compares only retired-directory identity metadata, and watches `/home/engineer` for transient old-name recreation or retired-name removal. A watch overflow fails closed. It detects recreation; it cannot prevent another process from creating the old path or guarantee absence after the driver stops.

After the parent explicitly confirms **old path absent, gateway started**, supplies the recorded decimal device and inode, and resolves the canary-removal scope below, start the driver **in the background**, for example through the harness background command facility:

```bash
python3 -B /home/engineer/.local/state/hermes-migration/postcutover-verify.py \
  --old-path-absent-gateway-started \
  --retired-dev '<RECORDED_DEVICE>' --retired-ino '<RECORDED_INODE>' \
  --allow-two-owned-canary-removals
```

Do not execute this command during preparation. `-B` avoids Python bytecode cache writes. The driver leaves `cron.enabled` false and first requires a successful real `openclaw gateway call agents.list --timeout 120000 --json`; a process or listening socket alone is not readiness.

It then runs the 11 agents from `fleet-canaries-stage1.json` via the specified CLI in fresh sessions, maximum two concurrent. The prompt instructs each agent not to use tools; this CLI invocation does not itself disable tools. For each result it compares the actual reply with its marker and extracts `result.meta.executionTrace`, `requestShaping.thinking`, and `agentMeta.terminalReceipt.successfulToolNames`. Missing tool, attempt, model, thinking or fallback evidence fails closed, but detecting a successful tool afterward cannot undo it. Reports are sanitized; CLI stderr is private mode `0600`. Parent receives a report path and pass count, not raw JSON or replies.

Once 11/11 pass, it reuses the existing staged `warm-fallback-canaries.py` module. It suppresses session-tail reads and overrides evidence writes to retain only sanitized fields. The script verifies disabled isolated no-delivery `toolsAllow=[]` jobs, runs Go→OpenRouter Nemotron and GPT/high sequentially, and removes only the two exact owned test job IDs after finished runs. Go 429 must be explicitly correlated. The scheduler records actual provider/model and configured GPT thinking; its run history does **not** independently establish actual request thinking. Fleet `requestShaping.thinking` is separate actual evidence.

**Removal-scope conflict:** the request says both “temporary 2 jobs removed exactly” and “no cleanup/delete.” The driver requires the separate `--allow-two-owned-canary-removals` flag so the parent can confirm that this narrow test-job removal is an intended exception. It performs no archive/source cleanup or deletion. If deletion is prohibited without exception, do not run the warm tests: the existing helper necessarily removes those jobs. In-flight or unconfirmed jobs are retained rather than deleted.

The driver makes no direct credential or cache changes. The gateway and scheduler may themselves write session/runtime state when executing these expressly requested tests; zero incidental runtime-cache writes cannot be guaranteed. The existing `jobs-completion.md` does not give an unambiguous real workspace-guard or finance dry-run command, so those are explicitly marked **NOT RUN** instead of executing a business workflow. Cron restoration remains the parent's separate step.
