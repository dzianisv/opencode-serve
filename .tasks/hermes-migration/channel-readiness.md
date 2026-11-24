# Real-channel verification readiness — 2026-11-15

## Functional update — app repair and channel proof

- All six existing apps now export `features.app_home.messages_tab_enabled:true` and `messages_tab_read_only_enabled:false` after private backups and supported manifest validation/update/readback. OAuth/scopes, event subscriptions and socket mode were preserved. See `slack-app-home-repair.json`.
- **6/6 existing-channel @mention tests passed exact fresh nonces**, with matching user/assistant transcripts in the intended OpenClaw agent databases, account-specific thread/session keys, `openai/gpt-6.1-sol`, and normal `stop`.
- Fresh tests of all six **repaired DMs are running**, max two bots at a time. No unchanged-DM retries.
- Task tab `1033244632` stays open. This remains diagnostic proof, not the parent's final post-restart migration gate.

## Authorized baseline update — 15:34 UTC

**Slack write route failed validation:** all six single-send attempts returned `chat.postMessage:restricted_action_read_only_channel`; zero accepted outgoing timestamps, zero bot replies, no resends. This is an upstream send rejection, not evidence that an OpenClaw bot processed and failed a request. The underlying Slack/request restriction is not yet determined. See `slack-channel-test-report.md` and sanitized `slack-channel-test.json`.

The old task tab `1033244609` was already gone when the authorized run began. Recreated a task-owned background tab **`1033244632`**, re-ran discovery, and pinned every baseline/diagnostic call to it. Keep this new task tab open; substitute this ID in the historical command examples below.

The current Slack user is the active primary owner/admin, not a guest. All six DMs are unarchived/unfrozen. OpenClaw SQLite exact-nonce metadata searches found no matching ingress/transcript/delivery records. No configurations, services, account settings, or Hermes data were changed.

## Pre-send readiness result (read access only; superseded by baseline)

- **Slack real-user route READY via the existing VibeBrowser relay.** All six existing active bot DMs were resolved and validated, without sending or reading messages.
- Real user: `vibeteaichnologies`, `U0ABQ4MC1NC`, `is_bot:false`.
- Workspace: `vibetechnologies`, `T0AAEBU7831`, `https://vibetechnologieshq.slack.com/`.
- **6/6 deployed bot accounts:** `auth.test` HTTP 200/`ok:true`; bot profiles active; `chat:write`, `im:history`, and `app_mentions:read` present. This proves credential/capability readiness, not actual outgoing delivery or gateway socket health.
- **6/6 real-user DM prepares:** `state:prepared`, matching active bot peer, `messages_sent:0`.
- **No accepted Slack or Telegram messages from this subagent at readiness time.** No channel message bodies inspected/output; conversation metadata responses were projected to selected fields. Parent retains ownership of Telegram baseline/final verification.
- No proxy restart, Chrome approval bypass, new profile/browser/account, provider-auth changes, purchases, remote config/service changes, or `.hermes` writes/reads.

## Exact Slack destinations

Identities were linked from deployed `/home/engineer/.openclaw/openclaw.json` account bindings and existing bot credentials, then independently matched in the user's logged-in Slack session. Do not infer account identity from display names: the older role-named apps are deleted.

| OpenClaw account | Active Slack name | Bot user ID | App ID | Existing real-user DM |
|---|---|---|---|---|
| corporate-lawyer | Harvey / `harvey` | `U0BNKQD1JP4` | `A0BNGAWG5PF` | `D0BNGB1SSG5` |
| marketing-manager | Emily / `openclaw_marketingman` | `U0AK4RYDHJT` | `A0AK4QBCH39` | `D0ALEHQ92Q0` |
| product-lead-agentpod | Doc / `doc` | `U0C9ABK06JC` | `A0C89NW13GT` | `D0C8FQUH8CA` |
| product-lead-vibebrowser | Monica / `openclaw_growthmanage` | `U0AKYF1BQF6` | `A0ALEFSSFHN` | `D0AKUT2DJ58` |
| software-engineer | Gilfoyle / `gilfoyle` | `U0AK4QJ90QP` | `A0AKPQJGM44` | `D0AKGR7SA3F` |
| support-engineer | Jared / `openclaw_supportengin` | `U0AKE0SAWH1` | `A0ALEFNDLNL` | `D0AKJAG75NJ` |

Additional existing public channels: `#agentpod` = `C0C9B7N2GHE`; `#vibebrowser` = `C0C81EV5ZJT`. Real-user membership was verified, but bot membership/reply routing in these channels was not; use the validated DMs for the first proof.

## Pre-send browser and evidence (historical)

- Provided relay: status returned `relayConnected:true`, `extensionConnected:true`, `extensionResponsive:true`, `extensionState:connected-responsive`, 27 tools. Actual `tabs`/`evaluate` calls also worked, so no relay bug was filed.
- Existing user's Slack tab `1033244025` was preserved. Created **one task-owned background tab `1033244609`** at the same workspace. Every subsequent page command was pinned with `--page-id 1033244609`. Leave it available for parent verification; close only this task-owned tab afterward.
- Session token remained inside the page's `localConfig_v2` data and same-session `/api/*` fetches. No cookies/session tokens were printed, exported, or saved. Relay bearer URL is deliberately omitted from files and reports.
- APIs executed: `auth.test`, `users.info`, `users.list`, `conversations.list`, `conversations.info`. No `chat.postMessage`, history, or thread reads were executed in the live browser.
- Async evaluation directly returned `{}` for a Promise. Helpers instead start work synchronously, place **filtered non-secret results** in task-owned page globals, and expose results in a separate evaluation. This pattern was live-verified.

Evidence files beside this report:

| File | Evidence |
|---|---|
| `slack-readiness-evidence.json` | Real-user identity, all six active apps, existing DMs, `is_im/peer_matches/bot_active:true`; discovered at `2026-11-15T15:25:22.110Z` |
| `slack-prepare-evidence.json` | Six real-user preparations at approximately `15:25:42Z`; every result `prepared`, `messages_sent:0` |
| `slack-account-evidence.json` | All six deployed bot credential/identity/scope probes; no sends |

### Historical chrome-use blocker — untouched

The mandatory bundled CLI was tried first, without a socket override:

```bash
CHROME="$HOME/.agents/skills/chrome-use/scripts/chrome-use"
"$CHROME" status
"$CHROME" tab --json
```

Both failed with exit 1:

```text
Error: chrome-use: proxy blocked after a Chrome connection failure. It will not reconnect automatically.
A human must stop the proxy (kill 27442), then run one browser command while ready to click Chrome's Allow dialog.
```

No further chrome-use attempts, kill/restart, raw CDP connection, or approval bypass. PID is historical, not revalidated. The subsequent relay route was explicitly authorized by parent and uses the existing extension session, not CDP/devtools mode.

## Existing credential alternatives checked

- Loaded `bitwarden-cli`; sourced `~/.env.d/bitwarden.env` before each `bw` command. Vault status was `unlocked`; metadata-only Slack search succeeded.
- Existing item **OpenClawBot - Slack CI driver user token (T1 #3945)**, ID `a24df77e-1ab8-4ed4-90a0-b4a6007cd7aa`, contains custom field `SLACK_CI_USER_TOKEN`. Captured that one field privately and ran `auth.test`, never printed the token.
- Result: HTTP 200, `ok:true`, real user `U0BR1BBEMBJ`, **workspace `OpenClaw CI` / `T0BPRKEQCDV`**, not the migration workspace. Scope includes `chat:write` and history/read scopes, but this token **must not be used for these six agents**.
- `~/.env.d/opencode-slack.env` key names: `SLACK_BOT_TOKEN`, `SLACK_APP_TOKEN`, `SLACK_APP_ID`, `SLACK_TEAM_ID`, `SLACK_WORKSPACE`, `OPENCODE_URL`, `OPENCODE_DIRECTORY`, `OPENCODE_MODEL`, `SLACK_AUTO_APPROVE`, `SLACK_ALLOWED_USERS`. No user-token key; values were not printed or used.
- Remote OpenClaw account objects have no user-token keys. Relevant `.env` keys are the `SLACK_{AGENTPOD,VIBEBROWSER,SOFTWARE,SUPPORT,LAWYER,MARKETING}_{BOT,APP}_TOKEN` pairs; values stayed on the server. Bot tokens were used only for read-only credential/identity checks, never inbound canaries.

## Exact supported commands

Run from any shell after supplying `VIBE_RELAY_URL` from the **already authorized connector in the parent prompt**. Never echo it, save it in tracked files, enable debug logging, or use `--devtools`.

```bash
TASK=/Users/engineer/workspace/agents-serve/.tasks/hermes-migration
: "${VIBE_RELAY_URL:?Use the existing authorized relay connector}"
VIBE=(npx -y @vibebrowser/cli --remote "$VIBE_RELAY_URL" --page-id 1033244609 --json --timeout 30000)
```

Reset these shell variables in fresh tool invocations. Page ID is stable for this task tab, not an active-tab pointer.

### Repeat discovery, read-only

```bash
"${VIBE[@]}" evaluate --fn "$(cat "$TASK/slack-discover-readonly.js")"
"${VIBE[@]}" evaluate --fn '() => window.__migrationSlackReadiness || {}'
```

The first returns `started`; the second must eventually return `state:complete`. It may return `running`/`users-resolved` while API requests finish. This helper has an explicit read-only method allowlist.

### Prepare a fresh per-agent nonce, no send

```bash
ACCOUNT=software-engineer
NONCE="migration-slack-$(date -u +%Y%m%dT%H%M%SZ)-$ACCOUNT"
ARGS=$(jq -nc --arg a "$ACCOUNT" --arg n "$NONCE" '["prepare",$a,$n]')
"${VIBE[@]}" evaluate --fn "$(cat "$TASK/slack-user-canary.js")" --args "$ARGS"
"${VIBE[@]}" evaluate --fn '() => window.__migrationSlackCanaries || {}'
```

Require that nonce's `state:prepared`, expected `real_user_id`, `channel_id`, and bot identity. `prepare` was live-executed for all six accounts with separate `migration-slack-readiness-20261115-<account>` nonces. Do not confuse those unsent readiness nonces with proof of a reply.

### Parent-authorized real send — NOT EXECUTED

Only after parent authorizes and runtime is settled. Preserve `ACCOUNT` and `NONCE` from prepare; send once:

```bash
ARGS=$(jq -nc --arg a "$ACCOUNT" --arg n "$NONCE" '["send-authorized",$a,$n]')
"${VIBE[@]}" evaluate --fn "$(cat "$TASK/slack-user-canary.js")" --args "$ARGS"
"${VIBE[@]}" evaluate --fn '() => window.__migrationSlackCanaries || {}'
```

Expected state: `waiting-for-reply`, with outgoing real-user ID, exact generated text, channel and timestamp. The helper rejects bot identity/wrong workspace/wrong DM, requires prepare for the same nonce, does not automatically retry sends, and prevents same-nonce resends/uncertain-send retries. Do not reload/close the task page or regenerate the nonce after an uncertain send.

### Parent reply capture — NOT EXECUTED

After allowing bot processing time, invoke read for the **same nonce**; repeat reads, not sends, if necessary:

```bash
ARGS=$(jq -nc --arg a "$ACCOUNT" --arg n "$NONCE" '["read",$a,$n]')
"${VIBE[@]}" evaluate --fn "$(cat "$TASK/slack-user-canary.js")" --args "$ARGS"
"${VIBE[@]}" evaluate --fn '() => window.__migrationSlackCanaries || {}'
```

Checks both DM history after outgoing timestamp and its thread. Only fresh expected-bot replies containing the nonce are retained in output; unrelated bodies are not exposed. `correlated-reply-received` is a text-channel result, not backend attribution. If text is still streaming, repeat read to confirm it settled. `read_more_available:true`, API errors, or an empty result are not definitive proof of no reply.

### Repeat deployed account probes, read-only

```bash
ssh -o BatchMode=yes -o ConnectTimeout=10 -i ~/.ssh/id_ed25519 dev-1 \
  python3 - < "$TASK/slack-account-readiness.py"
```

This reads only OpenClaw Slack account config and relevant env, calls only `auth.test/users.info`, and emits credential-presence flags/metadata/scopes. No channel config changes, socket opens, messages, or `.hermes` access.

### Helper safety tests

```bash
node --test /Users/engineer/workspace/agents-serve/.tasks/hermes-migration/slack-user-canary.test.cjs
```

Observed: **6 tests, 6 pass, 0 fail**. Offline mocked HTTP only: prepare never sends, unprepared send rejected, wrong workspace/bot user/wrong DM rejected, duplicate/uncertain sends blocked, reply output excludes unrelated messages. This is not a live-send test; only discovery and prepare were live-tested.

## Telegram readiness retained; parent baseline in progress

Existing authenticated Telethon session was verified as a real user. Target `@AflredHermesBot` resolved to bot ID `8809824125`, display name `Alfred @ macBook`. No message bodies read and no messages sent by this subagent. Existing CLI supports:

```bash
~/.venv/bin/python3 ~/.config/opencode/skills/telegram/telegram-cli.py ask \
  @AflredHermesBot "<parent-authorized fresh nonce request>" --wait 120
~/.venv/bin/python3 ~/.config/opencode/skills/telegram/telegram-cli.py read \
  @AflredHermesBot --limit 4
```

Use tool timeout at least 180000 ms. `ask` accepts any target response and registers handlers after sending: require the exact fresh nonce, and use scoped read if an apparent timeout needs transcript verification. Do not duplicate the parent's ongoing baseline or run `login`/new sessions.

## Remaining gate

Parent authorization and settled runtime are still required before any send. For every agent, preserve exact fresh real-user request and corresponding bot reply, IDs/timestamps, and OpenClaw routing evidence tying that same delivery to the migrated runtime rather than legacy Hermes. Neither successful bot auth nor a real-channel reply alone proves backend ownership.

API-only text checks need exact transcripts, not UI video. No UI test, clicks, typing, screenshots, or visual assertions were performed. If switching to a visual test, use shared `github.com/dzianisv/a-test` primitives and record every step.
