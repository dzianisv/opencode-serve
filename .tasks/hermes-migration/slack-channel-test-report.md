# Slack real-user diagnostic baseline

> **Update:** The rejection baseline below is historical. All six app manifests have now been narrowly repaired, and 6/6 existing-channel mention tests received exact nonce replies tied to OpenClaw. Fresh post-repair DM tests are running. See `slack-channel-mention-test-report.md`, `slack-channel-mention-openclaw-correlation.json`, and `slack-app-home-repair.json`. The combined report will replace this historical summary when those DM tests finish.

**BLOCKED before bot ingress — not final post-restart proof.**

- Started: 2026-11-15T15:34:04.099033+00:00; completed: 2026-11-15T15:34:45.283641+00:00.
- One fresh nonce/send attempt per bot; maximum two concurrent; **no resends**.
- Six POST attempts; **zero accepted outgoing IDs, zero bot replies**.
- Every exact Slack error: `chat.postMessage:restricted_action_read_only_channel`.
- This does **not** establish an OpenClaw runtime/provider failure: Slack rejected all real-user sends upstream.
- Current task-owned background tab: **`1033244632`**, kept open. Previous task tab was already gone; no user tab was changed.
- Workspace `T0AAEBU7831`; authenticated real user `U0ABQ4MC1NC` (`vibeteaichnologies`).

| Account | DM | Send attempted UTC | Result |
|---|---|---|---|
| corporate-lawyer | `D0BNGB1SSG5` | 2026-11-15T15:34:16.306280+00:00 | `restricted_action_read_only_channel` |
| marketing-manager | `D0ALEHQ92Q0` | 2026-11-15T15:34:15.967694+00:00 | `restricted_action_read_only_channel` |
| product-lead-agentpod | `D0C8FQUH8CA` | 2026-11-15T15:34:26.204037+00:00 | `restricted_action_read_only_channel` |
| product-lead-vibebrowser | `D0AKUT2DJ58` | 2026-11-15T15:34:26.594095+00:00 | `restricted_action_read_only_channel` |
| software-engineer | `D0AKGR7SA3F` | 2026-11-15T15:34:38.864979+00:00 | `restricted_action_read_only_channel` |
| support-engineer | `D0AKJAG75NJ` | 2026-11-15T15:34:38.935287+00:00 | `restricted_action_read_only_channel` |

## Requests and exact failures

Request texts below are preserved from the executed helper template and recorded nonce. They are **attempted payloads**, not a fabricated accepted Slack transcript. `client_msg_id` is the local request UUID, not an outgoing Slack timestamp. No accepted request means no corresponding thread/final bot reply can exist from this run.

### corporate-lawyer

- Real-user source: `U0ABQ4MC1NC`; expected bot: `U0BNKQD1JP4`.
- DM: `D0BNGB1SSG5`; client request UUID: `f698a286-50d4-4f99-a03f-37074c15d200`.
- Accepted outgoing ID/timestamp: **none**. Final bot reply/timestamp: **none**.

Attempted text:

```text
Connectivity check only. Reply exactly with migration-slack-20261115T153408Z-d008c1-corporate-lawyer. Do not use tools, schedule work, change files, or contact anyone.
```

Exact API failure:

```text
chat.postMessage:restricted_action_read_only_channel
```

### marketing-manager

- Real-user source: `U0ABQ4MC1NC`; expected bot: `U0AK4RYDHJT`.
- DM: `D0ALEHQ92Q0`; client request UUID: `9606edc7-aa44-4c6a-bda5-f46f535043e4`.
- Accepted outgoing ID/timestamp: **none**. Final bot reply/timestamp: **none**.

Attempted text:

```text
Connectivity check only. Reply exactly with migration-slack-20261115T153408Z-d008c1-marketing-manager. Do not use tools, schedule work, change files, or contact anyone.
```

Exact API failure:

```text
chat.postMessage:restricted_action_read_only_channel
```

### product-lead-agentpod

- Real-user source: `U0ABQ4MC1NC`; expected bot: `U0C9ABK06JC`.
- DM: `D0C8FQUH8CA`; client request UUID: `e5cccc88-e2a5-4309-947c-12f788cff06b`.
- Accepted outgoing ID/timestamp: **none**. Final bot reply/timestamp: **none**.

Attempted text:

```text
Connectivity check only. Reply exactly with migration-slack-20261115T153408Z-d008c1-product-lead-agentpod. Do not use tools, schedule work, change files, or contact anyone.
```

Exact API failure:

```text
chat.postMessage:restricted_action_read_only_channel
```

### product-lead-vibebrowser

- Real-user source: `U0ABQ4MC1NC`; expected bot: `U0AKYF1BQF6`.
- DM: `D0AKUT2DJ58`; client request UUID: `cc513cb2-4289-4178-ac43-1f2bb9b761b2`.
- Accepted outgoing ID/timestamp: **none**. Final bot reply/timestamp: **none**.

Attempted text:

```text
Connectivity check only. Reply exactly with migration-slack-20261115T153408Z-d008c1-product-lead-vibebrowser. Do not use tools, schedule work, change files, or contact anyone.
```

Exact API failure:

```text
chat.postMessage:restricted_action_read_only_channel
```

### software-engineer

- Real-user source: `U0ABQ4MC1NC`; expected bot: `U0AK4QJ90QP`.
- DM: `D0AKGR7SA3F`; client request UUID: `713759b4-35df-4268-938a-fa595aacef83`.
- Accepted outgoing ID/timestamp: **none**. Final bot reply/timestamp: **none**.

Attempted text:

```text
Connectivity check only. Reply exactly with migration-slack-20261115T153408Z-d008c1-software-engineer. Do not use tools, schedule work, change files, or contact anyone.
```

Exact API failure:

```text
chat.postMessage:restricted_action_read_only_channel
```

### support-engineer

- Real-user source: `U0ABQ4MC1NC`; expected bot: `U0AKE0SAWH1`.
- DM: `D0AKJAG75NJ`; client request UUID: `477af4e6-f003-4a67-92d2-7b97f9612efd`.
- Accepted outgoing ID/timestamp: **none**. Final bot reply/timestamp: **none**.

Attempted text:

```text
Connectivity check only. Reply exactly with migration-slack-20261115T153408Z-d008c1-support-engineer. Do not use tools, schedule work, change files, or contact anyone.
```

Exact API failure:

```text
chat.postMessage:restricted_action_read_only_channel
```

## Read-only diagnosis

- The real user is active, a primary owner/admin, `is_bot:false`, `is_restricted:false`, `is_ultra_restricted:false`.
- All six DMs resolve to the expected active bots and are `is_archived:false`, `is_frozen:false`.
- Harvey, Doc and Gilfoyle DMs are open; the other three report `is_open:false`. Both open and closed DMs failed identically, so openness alone does not explain the failure.
- `conversations.info` did not expose an explicit `is_read_only` field. The precise app/workspace policy or request-semantics cause is **NOT DETERMINED**; do not claim an account-permission fix or provider failure from this evidence.
- All six deployed bot tokens had already passed `auth.test` with `chat:write`, `im:history`, `app_mentions:read`. Bot-token self-send was not substituted.
- No retries, channel creation/renaming, app settings/config changes, new authentication, resets, deletions, or provider-auth work were performed.

## Remote OpenClaw correlation

- Read-only SQLite (`mode=ro`, `PRAGMA query_only=ON`) found **no exact-nonce matches for any of the six requests** in ingress payload/metadata, indexed/plain transcripts, or delivery reply text.
- Databases: `/home/engineer/.openclaw/state/openclaw.sqlite` and `/home/engineer/.openclaw/agents/<account>/agent/openclaw-agent.sqlite`.
- Only metadata/empty matches were output; no unrelated transcript bodies. No Hermes access.
- No session/run can be attributed to these rejected requests; no evidence that migrated OpenClaw received them. Absence from indexed/plain tables alone is not a complete transcript audit, but is consistent with the definitive Slack send rejection.

## Files and commands

- `slack-channel-test.json`: sanitized per-account request UUIDs/texts, nonces, timestamps, API failures and correlation metadata.
- `slack-read-only-diagnosis.json`: user-role and DM flags only.
- `slack-openclaw-correlation.json`: exact-nonce metadata searches only.

Executed with the pre-existing relay credential supplied privately through `VIBE_RELAY_URL`:

```bash
python3 .tasks/hermes-migration/run-slack-channel-baseline.py --page-id 1033244632 --deadline 180
node --test .tasks/hermes-migration/slack-user-canary.test.cjs
```

- Safety tests: **7 pass, 0 fail** (offline only). The runner refuses to start a second send run while `slack-channel-test.json` exists.
- Do not remove that evidence or run another send to bypass the guard. Parent must authorize any further user-message attempt after investigating the restriction.
- API-only text tests: no UI assertions/recording. No secrets/cookies/session tokens/relay bearer URL were saved.

## Parent action

Investigate the exact Slack `restricted_action_read_only_channel` rejection on these existing DMs before retrying. Then authorize a new guarded real-user test without substituting a bot self-send. Only after accepted ingress/reply can OpenClaw routing/provider behavior be evaluated. A separate fresh test after the final runtime restart remains mandatory.
