# Slack real-user diagnostic baseline

**Early baseline only — not final post-restart proof.**

- Started: 2026-11-15T16:51:07.879080+00:00
- Completed: 2026-11-15T16:53:49.198396+00:00
- Pinned task tab kept open: `1033244676`.
- Workspace: `T0AAEBU7831`; real user: `U0ABQ4MC1NC`.
- Confirmed outgoing: 4/4; exact nonce replies: 3/4.
- Maximum two bots in flight; one send invocation per bot; no resends.

| Account | Result | Outgoing timestamp | Final observed reply timestamp |
|---|---|---|---|
| product-lead-agentpod | FAIL_NO_CORRELATED_REPLY | 1794761479.562169 | none |
| product-lead-vibebrowser | PASS_EXACT_NONCE | 1794761479.318169 | 1794761496.197899 |
| software-engineer | PASS_EXACT_NONCE | 1794761537.026709 | 1794761546.785089 |
| support-engineer | PASS_EXACT_NONCE | 1794761583.022739 | 1794761593.719749 |

## product-lead-agentpod

- Nonce: `migration-slack-20261115T165111Z-5d446a-product-lead-agentpod`
- Route (dm): `D0C8FQUH8CA`; bot user: `U0C9ABK06JC`.
- Real-user outgoing ID/timestamp: `1794761479.562169`.

Request:

```text
Connectivity check only. Reply exactly with migration-slack-20261115T165111Z-5d446a-product-lead-agentpod. Do not use tools, schedule work, change files, or contact anyone.
```

## product-lead-vibebrowser

- Nonce: `migration-slack-20261115T165111Z-5d446a-product-lead-vibebrowser`
- Route (dm): `D0AKUT2DJ58`; bot user: `U0AKYF1BQF6`.
- Real-user outgoing ID/timestamp: `1794761479.318169`.

Request:

```text
Connectivity check only. Reply exactly with migration-slack-20261115T165111Z-5d446a-product-lead-vibebrowser. Do not use tools, schedule work, change files, or contact anyone.
```

Observed at 2026-11-15T16:51:45.941793+00:00:
- Bot timestamp `1794761496.197899`, thread `1794761479.318169`, edited ``, correlation `request-thread`.
```text
migration-slack-20261115T165111Z-5d446a-product-lead-vibebrowser
```

## software-engineer

- Nonce: `migration-slack-20261115T165111Z-5d446a-software-engineer`
- Route (dm): `D0AKGR7SA3F`; bot user: `U0AK4QJ90QP`.
- Real-user outgoing ID/timestamp: `1794761537.026709`.

Request:

```text
Connectivity check only. Reply exactly with migration-slack-20261115T165111Z-5d446a-software-engineer. Do not use tools, schedule work, change files, or contact anyone.
```

Observed at 2026-11-15T16:52:34.447677+00:00:
- Bot timestamp `1794761546.785089`, thread `1794761537.026709`, edited ``, correlation `request-thread`.
```text
migration-slack-20261115T165111Z-5d446a-software-engineer
```

## support-engineer

- Nonce: `migration-slack-20261115T165111Z-5d446a-support-engineer`
- Route (dm): `D0AKJAG75NJ`; bot user: `U0AKE0SAWH1`.
- Real-user outgoing ID/timestamp: `1794761583.022739`.

Request:

```text
Connectivity check only. Reply exactly with migration-slack-20261115T165111Z-5d446a-support-engineer. Do not use tools, schedule work, change files, or contact anyone.
```

Observed at 2026-11-15T16:53:19.582179+00:00:
- Bot timestamp `1794761593.719749`, thread `1794761583.022739`, edited ``, correlation `request-thread`.
```text
migration-slack-20261115T165111Z-5d446a-support-engineer
```

## Scope

- Only the selected authorized nonce requests were attempted; acceptance/delivery is reported separately. API-only text checks; no UI assertions or video.
- Unrelated message bodies were not output: replies must be in the explicit request thread or contain the fresh nonce from the expected bot.
- Session cookies/tokens and relay credential are excluded from this report/JSON.
- Remote OpenClaw correlation is pending a separate read-only metadata pass. No Hermes access, config changes, resets, or deletions.
- A missing/blocked/Working-only reply is not counted as success. Bot reply snapshots are retained to distinguish interim from final text.
