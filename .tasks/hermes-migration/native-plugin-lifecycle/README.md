# kanban-wake

Wakes Tony's idle main session the moment a kanban card on the AgentPod
board blocks or completes. Reactive, event-driven, instant. No polling.

## How it works

1. **Watch.** Node `fs.watch` on the board DB directory
   (`/home/engineer/.hermes/`) — a kernel inotify event, not a timer.
   The process sleeps until the kernel reports a change to `kanban.db`,
   or `kanban.db-wal`. SHM changes from readers are ignored.
2. **Detect.** On a change (debounced 1s to batch a burst of commits),
   the scan helper (`src/scan.py`) reads NEW rows from the append-only
   `task_events` log — kind `blocked` or `completed` — past a persisted
   cursor. The reason/summary rides in the event payload.
3. **Deliver.** Each wake is injected ONLY into Tony's main session
   (`agent:product-lead-agentpod:main`) via the local `openclaw agent`
   CLI. The board is the AgentPod board and Tony is its single
   supervisor session — that is the OpenClaw equivalent of the Hermes
   redirector's "only to the card's origin session, never broadcast"
   rule. No other agent session ever receives a wake.

Message format (Hermes-compatible):

```
KANBAN BLOCKED|DONE <task_id> [<assignee>] <title>
<reason>
```

prefixed with `[kanban-wake — event from the board, not the user.]`.

## Config

In `openclaw.json`, `plugins.entries.kanban-wake.config`:

| Key | Default | Notes |
|---|---|---|
| `boardDbPath` | `/home/engineer/.hermes/kanban.db` | AgentPod board |
| `targetAgent` | `product-lead-agentpod` | |
| `targetSessionKey` | `agent:product-lead-agentpod:main` | only this session gets wakes |
| `debounceSeconds` | `60` | per (event, task), like Hermes |
| `scanDebounceMs` | `1000` | batch a burst of commits |
| `dryRun` | `false` | log only, don't send |
| `cliPath` | `openclaw` | |
| `pythonPath` | `python3` | scan helper |

## Notes

- The DB is opened READ-ONLY by the scan helper. The plugin never
  writes to the board.
- The cursor is persisted after every scan (next to the board, in
  `.openclaw-kanban-wake/cursor.json`), so a gateway restart resumes
  cleanly and never re-emits old events. First start initialises the
  cursor to the current max event id (no catch-up burst).
- If an inotify event is ever missed, the wake is delayed, not lost:
  the next board change triggers a scan that picks up every row past
  the cursor.
- DONE wakes are not goal-gated in v1: OpenClaw has no goal mechanism
  yet (spec only). BLOCKED always passes, as in Hermes.
- Delivery is fire-and-forget with a bounded retry (3 attempts, 30s
  apart). A failed delivery is logged, not re-emitted.
- The gateway owns the watcher via the plugin service lifecycle. CLI
  registration does not start it; service stop closes the watcher,
  cancels timers, and aborts and drains its own scan and delivery calls.
  Scans are serialized by the state-directory lock, the cursor is re-read
  on every scan, and deliveries are de-duplicated by the shared log.

## Build / test / reload

```sh
npm install
npm test          # build + node --test (fixture DB, never the live board)
npm run build
openclaw plugins reload kanban-wake   # gateway replaces the service
```

## Source

Port of the Hermes kanban-wake plugin
(`/home/engineer/.hermes/profiles/product-lead-agentpod/plugins/kanban-wake/`,
hooks `kanban_task_blocked` / `kanban_task_completed` /
`pre_gateway_dispatch`). OpenClaw has no kanban lifecycle hooks and no
webhook route, so the trigger is the board DB's inotify event and the
detection is the `task_events` log; delivery is the `openclaw agent`
CLI instead of the gateway's `_schedule_plugin_message_injection`.
