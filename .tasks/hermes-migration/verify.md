# Verification evidence

## Bounded job/dependency gate — 2026-11-15
- Snapshot-to-live comparison: 14/14 enabled mappings match owner, schedule and destination/thread; 18 intentionally disabled source jobs remain in the private snapshot. Complete IDs and qualifications: `jobs-completion.md`.
- Four no-effect scheduler canaries passed using OpenAI GPT-6.1-sol; two scheduler command canaries reported confirmed Telegram delivery, one for each personal bot. No refund outreach, financial transaction, or crypto publication was performed.
- Existing Sheets authorization restored; bounded live read returned three rows. Blank P&L fails closed. Workspace guard fixture 1/1, finance adapter tests 4/4, market tests 18/18. A native internal-handoff test was queued and its exact target nonce later appeared in the target session.
- **Fallback failure:** warm no-effect scheduler canary with Go primary and OpenRouter fallback failed with `Automation candidate is incompatible with its recorded inference account and route`; its own test job was removed. Configured cross-provider fallback is not operational on this installed runtime. Go quota remains 429; no provider keys were altered. See `jobs-completion.md`.

## Encryption key preflight
2026-11-15: age encrypt/decrypt round trip using the existing SSH key passed with exact plaintext equality. This is a key check, NOT archive verification.

## Real Telegram baseline — PASS (backend attribution pending)
Command:
`~/.venv/bin/python3 ~/.config/opencode/skills/telegram/telegram-cli.py ask @AflredHermesBot 'Migration verification. Reply exactly MIGRATION_ALFRED_20261115_A. Do not use tools or take any other action.' --wait 90`

Verbatim transcript:
```text
sent message_id=735282 to @AflredHermesBot
waiting up to 90s for reply...
[2026-11-15 15:17:28] @AflredHermesBot: **Working**
Session Status: blocked
```
The `ask` helper returned an interim status before the final reply. A single scoped `read @AflredHermesBot --limit 4` confirmed the final nonce afterward:
```text
[2026-11-15 15:16:00] you: Migration verification. Reply exactly MIGRATION_ALFRED_20261115_A. Do not use tools or take any other action.
[2026-11-15 15:17:39] @AflredHermesBot: MIGRATION_ALFRED_20261115_A
```
Fresh real-user reply observed. Still require remote OpenClaw attribution and final post-cleanup check. No chat reset required.

## Pending gates
- All active profiles and jobs mapped and exercised.
- Real Telegram and Slack correlated replies after migration.
- No active Hermes writers or runtime dependencies.
- Full encrypted archive integrity and content verification.
- Post-deletion reclaimed space and working OpenClaw.

## Financial Telegram baseline — PASS (backend attribution pending)
Command:
`~/.venv/bin/python3 ~/.config/opencode/skills/telegram/telegram-cli.py ask @MichaelBurryTraderBot 'Migration verification only. Reply exactly MIGRATION_FINANCIAL_20261115_A. Do not use tools, publish, trade, schedule work, or take any external action.' --wait 90`

Verbatim transcript:
```text
sent message_id=735292 to @MichaelBurryTraderBot
waiting up to 90s for reply...
[2026-11-15 15:44:58] @MichaelBurryTraderBot: MIGRATION_FINANCIAL_20261115_A
```

## Runtime relocation — independently observed
Live gateway PID 3594595 resolves to `/home/engineer/.openclaw/tools/node-26.7.0-linux-x64/bin/node`. Relocated CLI reports OpenClaw 2026.11.2 and `config validate` passes. This proves the executable relocation, not all job dependencies.

## Fresh fleet model canaries — PASS, 11/11
Parent called the live gateway with separate fresh UUID sessions, bounded concurrency 2, no tools or delivery, and validated actual payload text against each unique nonce. All 11 configured role IDs returned exact nonce, exit 0, OpenAI GPT-6.1-sol, thinking high; no fallback used in their reported execution attempts. Machine-readable evidence: `fleet-canaries-stage1.json`.

## Financial backend attribution
Remote financial-advisor native database contains the exact real-channel nonce in session `f4f3bb38-7834-4168-9cb8-f268e81a0e3e`, user seq1 and assistant seq6. Together with the probed financial Telegram account identity, this attributes the fresh reply to the migrated dev-1 agent, not an old local gateway.
