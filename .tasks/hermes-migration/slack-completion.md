# Slack: 6/6 baseline DM pairs verified

**All six have exact real-user DM request/reply pairs tied to their intended OpenClaw agent and model. A later Doc delivery follow-up remains open; this is not final post-cutover proof.**

| Account | Accepted request → exact reply | Native model |
|---|---|---|
| corporate-lawyer | `1794757753.526029` → `1794757767.082339` | openai/gpt-6.1-sol |
| marketing-manager | `1794757753.226869` → `1794757762.621419` | openai/gpt-6.1-sol |
| product-lead-agentpod | `1794762649.735769` → `1794762769.050319` | openai/gpt-6.1-sol |
| product-lead-vibebrowser | `1794761479.318169` → `1794761496.197899` | openai/gpt-6.1-sol |
| software-engineer | `1794761537.026709` → `1794761546.785089` | openai/gpt-6.1-sol |
| support-engineer | `1794761583.022739` → `1794761593.719749` | openai/gpt-6.1-sol |

## Doc findings

- Verified Doc request **`1794762649.735769`**, reply **`1794762769.050319`**; exact nonce, matching thread, channel-origin user event, native assistant text hash and normal `stop`. Latency: **119.315s**. The 120-second poller missed the deadline-edge reply; its final-read/timeout classification is now corrected (4 runner tests + 9 guard tests pass).
- Live Doc and working-app manifests match: writable Messages tab, `message.im` subscribed, `im:history` granted, Socket Mode enabled. The exact company user is allowlisted, with no wildcard or pending Doc pairing. Bot/app identity and binding are correct. No app or policy changes were made.
- Requested only Doc `channels.stop` / `channels.start` after recorded idle checks. Gateway PID stayed **3678028**; the other five Slack account start times did not change. The stop response was `stopped:false`; start returned `started:true` and Doc’s start timestamp changed. Full teardown was not independently confirmed.

## Known follow-up — do not hide or resend

- Separate post-reconnect request **`1794763091.240819`** reached native Doc and produced the exact nonce with `openai/gpt-6.1-sol` / normal `stop`, but no Slack reply was visible at **2026-11-15T17:44:56.097Z**. Its delivery is **not verified**. No resend.
- The last audit snapshot showed three other Doc sessions with started runs and no terminal audit records; no further reconnect was attempted. No full gateway restart, jobs/model edits, permissions widening, or `.hermes` access.
- Existing **6/6 channel proof** is retained. Exact requests/replies, account/session/model provenance, original uncertain-nonce reconciliation, scoped reconnect evidence and the outstanding follow-up are in **`slack-completion.json`**.
- Task tab **1033244676** is left open. Parent owns the coordinated restart and post-cutover verification.

## Final worker checkpoint — stopped by parent

- Local-only checkpoint: **`slack-worker-final-checkpoint.json`**. It preserves pending accepted ID **`1794763091.240819`**, the native run/user/assistant IDs, and both native audit event IDs.
- No new channel stop/start, app changes, nonces, browser sends, or workers. No further outbound waiting. Future sends require parent authorization after restart and confirmation that the old path is absent; no old request is resent.
- **6/6 baseline DMs and 6/6 channel proofs remain retained. Pending Slack delivery and final cutover remain unverified.**
