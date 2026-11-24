# OpenCode Go rotation checkpoint

**Stopped on request. Rotation committed; verification is incomplete.**

- The exposed `hermes-1` key, SHA-256 fingerprint `1f9514f838`, was revoked. A provider inference probe returned **401 `authentication_error`**.
- Replacement `openclaw-shared-rotation-20261115`, fingerprint `b1d0879cd0`, was created in the same workspace. Bitwarden item `ec0f5bbf-4f69-4eb8-914e-b5030106667f` in `dev` was created and read back before runtime changes. Provider probe returned **429 `GoUsageLimitError`**; successful inference is not verified.
- The locked SDK updated shared profile `opencode-go:default`. The matching `OPENCODE_GO_API_KEY` in `/home/engineer/.openclaw/.env` was updated. Shared OpenAI OAuth profile was unchanged in a before/after comparison. The gateway process environment did not contain the old key. No gateway restart or billing change was made.
- Two enabled automation definitions record the Go profile and may reject its changed authorization: `31c07006-1121-4905-8537-c590c91b4bb6` (vibebrowser/marketing) and `34213a6c-8398-4a69-8334-791b3222e00e` (Memory Dreaming Promotion). No automation was rebound or edited. Their effective compatibility is not verified; the parent owns reconciliation.
- Initial active-store and local env checks found the old key only in the remote `.env`, which was updated. A complete post-change active-store, model-cache, CI and runtime verification remains open. `doctor --lint --all --json` timed out after 120 seconds.
- Private 0600 pre-change backups are in `/home/engineer/.openclaw/backups/key-rotation-20261115/`. A private 0600 browser-response copy of the replacement remains at `~/.local/state/opencode-key-rotation/browser-response.json`; do not expose it.
- No known mutation request is in flight. The original task browser tab disappeared after key creation; a replacement task tab was used for revocation. No user tab was intentionally closed.
