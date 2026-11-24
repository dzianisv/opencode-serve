# Slack real-user diagnostic baseline

**Early baseline only — not final post-restart proof.**

- Started: 2026-11-15T15:49:02.849917+00:00
- Completed: 2026-11-15T16:07:49.279943+00:00
- Pinned task tab kept open: `1033244676`.
- Workspace: `T0AAEBU7831`; real user: `U0ABQ4MC1NC`.
- Confirmed outgoing: 2/6; exact nonce replies: 0/6.
- Maximum two bots in flight; one send invocation per bot; no resends.

| Account | Result | Outgoing timestamp | Final observed reply timestamp |
|---|---|---|---|
| corporate-lawyer | FAIL_NO_EXACT_FINAL_NONCE | 1794757753.526029 | 1794757767.082339 |
| marketing-manager | FAIL_NO_EXACT_FINAL_NONCE | 1794757753.226869 | 1794757762.621419 |
| product-lead-agentpod | FAIL_SEND_OR_ROUTE | none | none |
| product-lead-vibebrowser | FAIL_SEND_OR_ROUTE | none | none |
| software-engineer | FAIL_SEND_OR_ROUTE | none | none |
| support-engineer | FAIL_SEND_OR_ROUTE | none | none |

## corporate-lawyer

- Nonce: `migration-slack-20261115T154905Z-b40549-corporate-lawyer`
- Route (dm): `D0BNGB1SSG5`; bot user: `U0BNKQD1JP4`.
- Real-user outgoing ID/timestamp: `1794757753.526029`.

Request:

```text
Connectivity check only. Reply exactly with migration-slack-20261115T154905Z-b40549-corporate-lawyer. Do not use tools, schedule work, change files, or contact anyone.
```

Observed at 2026-11-15T15:49:29.830721+00:00:
- Bot timestamp `1794757767.082339`, thread `1794757753.526029`, edited ``, correlation `request-thread`.
```text
migration-slack-20261115T154905Z-b40549-corporate-lawyer
```

Observed at 2026-11-15T16:04:50.863421+00:00:
- Bot timestamp `1794757767.082339`, thread `1794757753.526029`, edited ``, correlation `request-thread`.
```text
migration-slack-20261115T154905Z-b40549-corporate-lawyer
```

Read errors: [{"at": "2026-11-15T16:05:04.074392+00:00", "error": "Not connected to relay"}, {"at": "2026-11-15T16:05:09.080419+00:00", "error": "Not connected to relay"}, {"at": "2026-11-15T16:05:14.086842+00:00", "error": "Not connected to relay"}, {"at": "2026-11-15T16:05:19.093720+00:00", "error": "Not connected to relay"}, {"at": "2026-11-15T16:05:24.100353+00:00", "error": "Not connected to relay"}, {"at": "2026-11-15T16:05:29.105010+00:00", "error": "Not connected to relay"}, {"at": "2026-11-15T16:05:34.112060+00:00", "error": "Not connected to relay"}, {"at": "2026-11-15T16:05:39.118685+00:00", "error": "Not connected to relay"}, {"at": "2026-11-15T16:05:44.124919+00:00", "error": "Not connected to relay"}, {"at": "2026-11-15T16:05:49.126873+00:00", "error": "Not connected to relay"}, {"at": "2026-11-15T16:05:54.132814+00:00", "error": "Not connected to relay"}, {"at": "2026-11-15T16:05:59.139051+00:00", "error": "Not connected to relay"}, {"at": "2026-11-15T16:06:04.145804+00:00", "error": "Not connected to relay"}, {"at": "2026-11-15T16:06:09.151927+00:00", "error": "Not connected to relay"}, {"at": "2026-11-15T16:06:14.155397+00:00", "error": "Not connected to relay"}, {"at": "2026-11-15T16:06:19.161526+00:00", "error": "Not connected to relay"}, {"at": "2026-11-15T16:06:24.167391+00:00", "error": "Not connected to relay"}, {"at": "2026-11-15T16:06:29.172373+00:00", "error": "Not connected to relay"}, {"at": "2026-11-15T16:06:34.179513+00:00", "error": "Not connected to relay"}, {"at": "2026-11-15T16:06:39.187115+00:00", "error": "Not connected to relay"}, {"at": "2026-11-15T16:06:44.192642+00:00", "error": "Not connected to relay"}, {"at": "2026-11-15T16:06:49.199875+00:00", "error": "Not connected to relay"}, {"at": "2026-11-15T16:06:54.203389+00:00", "error": "Not connected to relay"}, {"at": "2026-11-15T16:06:59.209397+00:00", "error": "Not connected to relay"}, {"at": "2026-11-15T16:07:04.215717+00:00", "error": "Not connected to relay"}, {"at": "2026-11-15T16:07:09.220330+00:00", "error": "Not connected to relay"}, {"at": "2026-11-15T16:07:14.223980+00:00", "error": "Not connected to relay"}, {"at": "2026-11-15T16:07:19.231161+00:00", "error": "Not connected to relay"}, {"at": "2026-11-15T16:07:24.240225+00:00", "error": "Not connected to relay"}, {"at": "2026-11-15T16:07:29.248349+00:00", "error": "Not connected to relay"}, {"at": "2026-11-15T16:07:34.255593+00:00", "error": "Not connected to relay"}, {"at": "2026-11-15T16:07:39.263002+00:00", "error": "Not connected to relay"}, {"at": "2026-11-15T16:07:44.270187+00:00", "error": "Not connected to relay"}]

## marketing-manager

- Nonce: `migration-slack-20261115T154905Z-b40549-marketing-manager`
- Route (dm): `D0ALEHQ92Q0`; bot user: `U0AK4RYDHJT`.
- Real-user outgoing ID/timestamp: `1794757753.226869`.

Request:

```text
Connectivity check only. Reply exactly with migration-slack-20261115T154905Z-b40549-marketing-manager. Do not use tools, schedule work, change files, or contact anyone.
```

Observed at 2026-11-15T15:49:29.610914+00:00:
- Bot timestamp `1794757762.621419`, thread `1794757753.226869`, edited ``, correlation `request-thread`.
```text
migration-slack-20261115T154905Z-b40549-marketing-manager
```

Observed at 2026-11-15T16:04:50.318135+00:00:
- Bot timestamp `1794757762.621419`, thread `1794757753.226869`, edited ``, correlation `request-thread`.
```text
migration-slack-20261115T154905Z-b40549-marketing-manager
```

Read errors: [{"at": "2026-11-15T15:49:56.831256+00:00", "error": "Error: JavaScript injection failed: Tab 1033244632 not found. Use list_pages to choose a valid tab before retrying."}, {"at": "2026-11-15T15:50:04.727594+00:00", "error": "Error: JavaScript injection failed: Tab 1033244632 not found. Use list_pages to choose a valid tab before retrying."}, {"at": "2026-11-15T15:50:12.096962+00:00", "error": "Error: JavaScript injection failed: Tab 1033244632 not found. Use list_pages to choose a valid tab before retrying."}, {"at": "2026-11-15T15:50:19.550390+00:00", "error": "Error: JavaScript injection failed: Tab 1033244632 not found. Use list_pages to choose a valid tab before retrying."}, {"at": "2026-11-15T15:50:27.214597+00:00", "error": "Error: JavaScript injection failed: Tab 1033244632 not found. Use list_pages to choose a valid tab before retrying."}, {"at": "2026-11-15T15:50:34.749113+00:00", "error": "Error: JavaScript injection failed: Tab 1033244632 not found. Use list_pages to choose a valid tab before retrying."}, {"at": "2026-11-15T15:50:42.254538+00:00", "error": "Error: JavaScript injection failed: Tab 1033244632 not found. Use list_pages to choose a valid tab before retrying."}, {"at": "2026-11-15T15:50:49.697038+00:00", "error": "Error: JavaScript injection failed: Tab 1033244632 not found. Use list_pages to choose a valid tab before retrying."}, {"at": "2026-11-15T15:50:57.259911+00:00", "error": "Error: JavaScript injection failed: Tab 1033244632 not found. Use list_pages to choose a valid tab before retrying."}, {"at": "2026-11-15T15:51:05.115187+00:00", "error": "Error: JavaScript injection failed: Tab 1033244632 not found. Use list_pages to choose a valid tab before retrying."}, {"at": "2026-11-15T15:51:12.605828+00:00", "error": "Error: JavaScript injection failed: Tab 1033244632 not found. Use list_pages to choose a valid tab before retrying."}, {"at": "2026-11-15T15:51:20.149420+00:00", "error": "Error: JavaScript injection failed: Tab 1033244632 not found. Use list_pages to choose a valid tab before retrying."}, {"at": "2026-11-15T15:51:27.551036+00:00", "error": "Error: JavaScript injection failed: Tab 1033244632 not found. Use list_pages to choose a valid tab before retrying."}, {"at": "2026-11-15T15:51:34.956020+00:00", "error": "Error: JavaScript injection failed: Tab 1033244632 not found. Use list_pages to choose a valid tab before retrying."}, {"at": "2026-11-15T15:51:42.540215+00:00", "error": "Error: JavaScript injection failed: Tab 1033244632 not found. Use list_pages to choose a valid tab before retrying."}, {"at": "2026-11-15T15:51:50.165897+00:00", "error": "Error: JavaScript injection failed: Tab 1033244632 not found. Use list_pages to choose a valid tab before retrying."}, {"at": "2026-11-15T15:51:58.253417+00:00", "error": "Error: JavaScript injection failed: Tab 1033244632 not found. Use list_pages to choose a valid tab before retrying."}, {"at": "2026-11-15T15:52:05.850380+00:00", "error": "Error: JavaScript injection failed: Tab 1033244632 not found. Use list_pages to choose a valid tab before retrying."}, {"at": "2026-11-15T15:52:13.911192+00:00", "error": "Error: JavaScript injection failed: Tab 1033244632 not found. Use list_pages to choose a valid tab before retrying."}, {"at": "2026-11-15T16:05:03.805788+00:00", "error": "Relay connection closed (code 1005)"}, {"at": "2026-11-15T16:05:08.812744+00:00", "error": "Not connected to relay"}, {"at": "2026-11-15T16:05:13.819233+00:00", "error": "Not connected to relay"}, {"at": "2026-11-15T16:05:18.826056+00:00", "error": "Not connected to relay"}, {"at": "2026-11-15T16:05:23.832921+00:00", "error": "Not connected to relay"}, {"at": "2026-11-15T16:05:28.839978+00:00", "error": "Not connected to relay"}, {"at": "2026-11-15T16:05:33.846961+00:00", "error": "Not connected to relay"}, {"at": "2026-11-15T16:05:38.853735+00:00", "error": "Not connected to relay"}, {"at": "2026-11-15T16:05:43.861013+00:00", "error": "Not connected to relay"}, {"at": "2026-11-15T16:05:48.867641+00:00", "error": "Not connected to relay"}, {"at": "2026-11-15T16:05:53.872015+00:00", "error": "Not connected to relay"}, {"at": "2026-11-15T16:05:58.878119+00:00", "error": "Not connected to relay"}, {"at": "2026-11-15T16:06:03.885112+00:00", "error": "Not connected to relay"}, {"at": "2026-11-15T16:06:08.893573+00:00", "error": "Not connected to relay"}, {"at": "2026-11-15T16:06:13.897670+00:00", "error": "Not connected to relay"}, {"at": "2026-11-15T16:06:18.899215+00:00", "error": "Not connected to relay"}, {"at": "2026-11-15T16:06:23.903294+00:00", "error": "Not connected to relay"}, {"at": "2026-11-15T16:06:28.909762+00:00", "error": "Not connected to relay"}, {"at": "2026-11-15T16:06:33.917263+00:00", "error": "Not connected to relay"}, {"at": "2026-11-15T16:06:38.925475+00:00", "error": "Not connected to relay"}, {"at": "2026-11-15T16:06:43.932900+00:00", "error": "Not connected to relay"}, {"at": "2026-11-15T16:06:48.940212+00:00", "error": "Not connected to relay"}, {"at": "2026-11-15T16:06:53.947695+00:00", "error": "Not connected to relay"}, {"at": "2026-11-15T16:06:58.951461+00:00", "error": "Not connected to relay"}, {"at": "2026-11-15T16:07:03.955610+00:00", "error": "Not connected to relay"}, {"at": "2026-11-15T16:07:08.959237+00:00", "error": "Not connected to relay"}, {"at": "2026-11-15T16:07:13.967027+00:00", "error": "Not connected to relay"}, {"at": "2026-11-15T16:07:18.974900+00:00", "error": "Not connected to relay"}, {"at": "2026-11-15T16:07:23.982315+00:00", "error": "Not connected to relay"}, {"at": "2026-11-15T16:07:28.986381+00:00", "error": "Not connected to relay"}, {"at": "2026-11-15T16:07:33.996417+00:00", "error": "Not connected to relay"}, {"at": "2026-11-15T16:07:39.009542+00:00", "error": "Not connected to relay"}, {"at": "2026-11-15T16:07:44.017983+00:00", "error": "Not connected to relay"}]

## product-lead-agentpod

- Nonce: `migration-slack-20261115T154905Z-b40549-product-lead-agentpod`
- Route (dm): `D0C8FQUH8CA`; bot user: `U0C9ABK06JC`.

Failure: prior_send_dispatched_without_confirmed_outgoing_no_resend

## product-lead-vibebrowser

- Nonce: `migration-slack-20261115T154905Z-b40549-product-lead-vibebrowser`
- Route (dm): `D0AKUT2DJ58`; bot user: `U0AKYF1BQF6`.

Failure: Not connected to relay

## software-engineer

- Nonce: `migration-slack-20261115T154905Z-b40549-software-engineer`
- Route (dm): `D0AKGR7SA3F`; bot user: `U0AK4QJ90QP`.

Failure: Not connected to relay

## support-engineer

- Nonce: `migration-slack-20261115T154905Z-b40549-support-engineer`
- Route (dm): `D0AKJAG75NJ`; bot user: `U0AKE0SAWH1`.

Failure: Not connected to relay

## Scope

- Only the six authorized nonce requests were attempted; acceptance/delivery is reported separately. API-only text checks; no UI assertions or video.
- Unrelated message bodies were not output: replies must be in the explicit request thread or contain the fresh nonce from the expected bot.
- Session cookies/tokens and relay credential are excluded from this report/JSON.
- Remote OpenClaw correlation is pending a separate read-only metadata pass. No Hermes access, config changes, resets, or deletions.
- A missing/blocked/Working-only reply is not counted as success. Bot reply snapshots are retained to distinguish interim from final text.
