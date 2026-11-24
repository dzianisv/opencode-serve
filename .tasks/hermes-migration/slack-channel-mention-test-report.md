# Slack real-user diagnostic baseline

**Early baseline only — not final post-restart proof.**

- Started: 2026-11-15T15:45:41.523436+00:00
- Completed: 2026-11-15T15:48:36.891925+00:00
- Pinned task tab kept open: `1033244632`.
- Workspace: `T0AAEBU7831`; real user: `U0ABQ4MC1NC`.
- Confirmed outgoing: 6/6; exact nonce replies: 6/6.
- Maximum two bots in flight; one send invocation per bot; no resends.

| Account | Result | Outgoing timestamp | Final observed reply timestamp |
|---|---|---|---|
| corporate-lawyer | PASS_EXACT_NONCE | 1794757555.115059 | 1794757567.312249 |
| marketing-manager | PASS_EXACT_NONCE | 1794757555.522969 | 1794757568.453789 |
| product-lead-agentpod | PASS_EXACT_NONCE | 1794757601.859089 | 1794757624.758289 |
| product-lead-vibebrowser | PASS_EXACT_NONCE | 1794757603.370819 | 1794757617.693889 |
| software-engineer | PASS_EXACT_NONCE | 1794757657.574879 | 1794757666.201949 |
| support-engineer | PASS_EXACT_NONCE | 1794757670.836879 | 1794757678.253729 |

## corporate-lawyer

- Nonce: `migration-slack-20261115T154544Z-99bdee-corporate-lawyer`
- Route (channel): `C0C81EV5ZJT`; bot user: `U0BNKQD1JP4`.
- Real-user outgoing ID/timestamp: `1794757555.115059`.

Request:

```text
<@U0BNKQD1JP4> Connectivity check only. Reply exactly with migration-slack-20261115T154544Z-99bdee-corporate-lawyer. Do not use tools, schedule work, change files, or contact anyone.
```

Observed at 2026-11-15T15:46:11.603704+00:00:
- Bot timestamp `1794757567.312249`, thread `1794757555.115059`, edited ``, correlation `request-thread`.
```text
migration-slack-20261115T154544Z-99bdee-corporate-lawyer
```

## marketing-manager

- Nonce: `migration-slack-20261115T154544Z-99bdee-marketing-manager`
- Route (channel): `C0C81EV5ZJT`; bot user: `U0AK4RYDHJT`.
- Real-user outgoing ID/timestamp: `1794757555.522969`.

Request:

```text
<@U0AK4RYDHJT> Connectivity check only. Reply exactly with migration-slack-20261115T154544Z-99bdee-marketing-manager. Do not use tools, schedule work, change files, or contact anyone.
```

Observed at 2026-11-15T15:46:12.122087+00:00:
- Bot timestamp `1794757568.453789`, thread `1794757555.522969`, edited ``, correlation `request-thread`.
```text
migration-slack-20261115T154544Z-99bdee-marketing-manager
```

## product-lead-agentpod

- Nonce: `migration-slack-20261115T154544Z-99bdee-product-lead-agentpod`
- Route (channel): `C0C9B7N2GHE`; bot user: `U0C9ABK06JC`.
- Real-user outgoing ID/timestamp: `1794757601.859089`.

Request:

```text
<@U0C9ABK06JC> Connectivity check only. Reply exactly with migration-slack-20261115T154544Z-99bdee-product-lead-agentpod. Do not use tools, schedule work, change files, or contact anyone.
```

Observed at 2026-11-15T15:47:12.852542+00:00:
- Bot timestamp `1794757624.758289`, thread `1794757601.859089`, edited ``, correlation `request-thread`.
```text
migration-slack-20261115T154544Z-99bdee-product-lead-agentpod
```

## product-lead-vibebrowser

- Nonce: `migration-slack-20261115T154544Z-99bdee-product-lead-vibebrowser`
- Route (channel): `C0C81EV5ZJT`; bot user: `U0AKYF1BQF6`.
- Real-user outgoing ID/timestamp: `1794757603.370819`.

Request:

```text
<@U0AKYF1BQF6> Connectivity check only. Reply exactly with migration-slack-20261115T154544Z-99bdee-product-lead-vibebrowser. Do not use tools, schedule work, change files, or contact anyone.
```

Observed at 2026-11-15T15:46:59.444743+00:00:
- Bot timestamp `1794757617.693889`, thread `1794757603.370819`, edited ``, correlation `request-thread`.
```text
migration-slack-20261115T154544Z-99bdee-product-lead-vibebrowser
```

## software-engineer

- Nonce: `migration-slack-20261115T154544Z-99bdee-software-engineer`
- Route (channel): `C0C81EV5ZJT`; bot user: `U0AK4QJ90QP`.
- Real-user outgoing ID/timestamp: `1794757657.574879`.

Request:

```text
<@U0AK4QJ90QP> Connectivity check only. Reply exactly with migration-slack-20261115T154544Z-99bdee-software-engineer. Do not use tools, schedule work, change files, or contact anyone.
```

Observed at 2026-11-15T15:47:53.485704+00:00:
- Bot timestamp `1794757666.201949`, thread `1794757657.574879`, edited ``, correlation `request-thread`.
```text
migration-slack-20261115T154544Z-99bdee-software-engineer
```

## support-engineer

- Nonce: `migration-slack-20261115T154544Z-99bdee-support-engineer`
- Route (channel): `C0C81EV5ZJT`; bot user: `U0AKE0SAWH1`.
- Real-user outgoing ID/timestamp: `1794757670.836879`.

Request:

```text
<@U0AKE0SAWH1> Connectivity check only. Reply exactly with migration-slack-20261115T154544Z-99bdee-support-engineer. Do not use tools, schedule work, change files, or contact anyone.
```

Observed at 2026-11-15T15:48:07.088178+00:00:
- Bot timestamp `1794757678.253729`, thread `1794757670.836879`, edited ``, correlation `request-thread`.
```text
migration-slack-20261115T154544Z-99bdee-support-engineer
```

## Scope

- Only the six authorized nonce requests were attempted; acceptance/delivery is reported separately. API-only text checks; no UI assertions or video.
- Unrelated message bodies were not output: replies must be in the explicit request thread or contain the fresh nonce from the expected bot.
- Session cookies/tokens and relay credential are excluded from this report/JSON.
- Remote OpenClaw correlation is pending a separate read-only metadata pass. No Hermes access, config changes, resets, or deletions.
- A missing/blocked/Working-only reply is not counted as success. Bot reply snapshots are retained to distinguish interim from final text.
