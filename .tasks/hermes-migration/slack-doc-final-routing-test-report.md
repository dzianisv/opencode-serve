# Slack real-user diagnostic baseline

**Early baseline only — not final post-restart proof.**

- Started: 2026-11-15T17:10:37.787387+00:00
- Completed: 2026-11-15T17:12:54.222135+00:00
- Pinned task tab kept open: `1033244676`.
- Workspace: `T0AAEBU7831`; real user: `U0ABQ4MC1NC`.
- Confirmed outgoing: 1/1; exact nonce replies: 0/1.
- Maximum two bots in flight; one send invocation per bot; no resends.

| Account | Result | Outgoing timestamp | Final observed reply timestamp |
|---|---|---|---|
| product-lead-agentpod | FAIL_NO_CORRELATED_REPLY | 1794762649.735769 | none |

## product-lead-agentpod

- Nonce: `migration-slack-20261115T171041Z-343255-product-lead-agentpod`
- Route (dm): `D0C8FQUH8CA`; bot user: `U0C9ABK06JC`.
- Real-user outgoing ID/timestamp: `1794762649.735769`.

Request:

```text
Connectivity check only. Reply exactly with migration-slack-20261115T171041Z-343255-product-lead-agentpod. Do not use tools, schedule work, change files, or contact anyone.
```

## Scope

- Only the selected authorized nonce requests were attempted; acceptance/delivery is reported separately. API-only text checks; no UI assertions or video.
- Unrelated message bodies were not output: replies must be in the explicit request thread or contain the fresh nonce from the expected bot.
- Session cookies/tokens and relay credential are excluded from this report/JSON.
- Remote OpenClaw correlation is pending a separate read-only metadata pass. No Hermes access, config changes, resets, or deletions.
- A missing/blocked/Working-only reply is not counted as success. Bot reply snapshots are retained to distinguish interim from final text.
