# OpenClaw auth migration — stream A

Status: **shared OpenAI auth repaired and one live gateway canary passed**. Fleet-wide, post-restart and forced failover verification remain with the parent session. No Hermes files were read or modified in this stream; no gateway restart or chat reset was performed. It is safe for the parent to archive Hermes from this stream's perspective.

## Changes on `engineer@dev-1`

- Moved the existing OpenAI OAuth profile from the `product-lead-agentpod` local credential store into the supported shared read-through store using OpenClaw's `updateAuthProfileStoreWithLock` SDK. Removed the identical local OAuth profile after the shared write; verified no local OpenAI profile duplicates in existing agent databases. Shared OpenCode Go credentials remained intact. No extra OAuth token copies were made across agent directories.
- Changed database rows: `~/.openclaw/state/openclaw.sqlite` (`config_machine_state`, `authProfiles.store`) and `~/.openclaw/agents/product-lead-agentpod/agent/openclaw-agent.sqlite` (`auth_profile_store`). OpenClaw may also update database WAL, lease, integrity and snapshot files during these operations. No config file was changed.
- Pre-change auth-cell backups: `~/.openclaw/backups/auth-migration-20261115/{shared-auth-store.json,agentpod-auth-store.json}`. Directory mode 0700, files 0600. These contain secrets; retain securely and do not publish.
- Shared inheritance applies to newly added agents unless they have overriding local provider profiles or routing. Verify their effective routes after stream B lands. OpenRouter key exists in `~/.openclaw/.env`; prior third-fallback success was reported by the parent, not retested here.

## Evidence

- Read installed `docs/concepts/oauth.md` and `docs/auth-credential-semantics.md`: shared state DB is the read-through owner; OpenClaw coordinates OAuth refresh across agents. Copying OAuth refresh credentials per-agent risks invalidation.
- Inspected config after changes: primary `openai/gpt-6.1-sol`, fallbacks `opencode-go/deepseek-v4.1-flash`, `openrouter/nvidia/nemotron-3.5-super-vl:free` in that order; model params OpenAI `thinking: high`, Go `thinking: max`; no per-agent model overrides at inspection time.
- `openclaw agent --local --agent alfred ... --timeout 90 --json` failed twice before making a request: local embedded mode refuses while the gateway owns the state directory. No gateway stop was attempted.
- Live gateway, fresh session, no delivery: `node ~/.openclaw/runtime/node_modules/openclaw/openclaw.mjs agent --agent alfred --session-id <fresh UUID> --message 'Reply exactly AUTH_SHARED_20261115_03. Do not use tools or take other action.' --timeout 90 --json`. Exit 0. `result.payloads[0].text` was exactly `AUTH_SHARED_20261115_03`; `executionTrace.attempts` was OpenAI GPT-6.1-sol success; `fallbackUsed: false`; `requestShaping.thinking: high`; `credentialSource.kind: profile`; successful tool names empty. This demonstrates a previously missing agent's actual inherited primary auth on the running gateway.
- Parent reported real Telegram baseline final reply `MIGRATION_ALFRED_20261115_A` after a transient `Working / blocked` response. That observation was supplied by parent and was not independently reproduced by this stream. No session repair was performed.

## Remaining checks and incidents

- Forced fallback order, Go `thinking: max` on the wire, third fallback after this change, new agents, and post-restart behavior are **not verified** here. Parent previously reported Go HTTP 429 weekly quota exhaustion, reset around 2026-11-15 15:25 PST; this stream did not recheck. Do not buy usage.
- **Security incident:** an early diagnostic accidentally printed the shared OpenCode Go API key in this session's tool output when reading auth-related machine-state rows. It was not written to this report or a tracked file. Treat that key as exposed; restrict access to session logs and rotate through the approved Bitwarden/provider process when authorized. No rotation or new credential was created in this stream.
