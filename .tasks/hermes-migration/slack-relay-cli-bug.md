## Observed

`@vibebrowser/cli` 0.3.6 remote mode could create a background task tab and evaluate it, but later pinned calls failed with:

```text
JavaScript injection failed: Tab <TASK_TAB_ID> not found. Use list_pages to choose a valid tab before retrying.
```

This happened to two separately created task tabs during an API-only Slack verification workflow. The pre-existing user-owned Slack tab remained in `tabs`. Its separate `not authorized for this session` denial was respected; no user-tab adoption, Chrome/profile/proxy restart, raw CDP, or permission bypass was attempted.

## Minimal command shape

Use an existing authorized relay connector through an environment variable; no credential is included here.

```bash
npx -y @vibebrowser/cli --remote "$EXISTING_RELAY_URL" --json status
npx -y @vibebrowser/cli --remote "$EXISTING_RELAY_URL" --json tab new 'https://app.slack.com/client/<TEAM>'
npx -y @vibebrowser/cli --remote "$EXISTING_RELAY_URL" --page-id '<TASK_TAB_ID>' --json evaluate --fn '() => ({origin: location.origin})'
# Continue using that same task-owned page ID in subsequent CLI invocations.
```

The page initially worked, then became absent from `tabs` and pinned evaluations failed. Relay status previously reported connected/responsive; this was not the `Extension not connected` symptom in #2438.

## Expected

Successive remote CLI commands can retain the authorized task session and its stable owned page, or the CLI provides a documented persistent-session mode. Keep per-session tab isolation: do not solve this by authorizing unrelated user tabs.

## Evidence / suspected lifecycle interaction

- In the bundled CLI, each command constructs `BrowserCliContext` and calls `ctx.shutdown()` in `finally`.
- The exact source of tab closure was not independently established; external closure or retention cleanup remains possible.
- Holding one exported **bundled CLI** `BrowserCliContext` open, with `devtools:false`, and creating/evaluating only its own task tab is the current mitigation. It retains the normal extension-session authorization path; it is not raw CDP or another profile.
- macOS; Node 26; CLI 0.3.6. All screenshots/message history/Slack identities, session tokens/cookies, and relay bearer credentials are omitted.

Please investigate ownership/cleanup behavior across one-shot remote CLI invocations and add a regression test for pinned owned tabs across a multi-command workflow. Root cause is not claimed here.
