/**
 * kanban-wake — wake Tony's idle main session the moment a kanban card on
 * the AgentPod board blocks or completes. Reactive, event-driven, instant.
 * No polling.
 *
 * Two halves, one plugin (mirrors the Hermes kanban-wake it replaces):
 *
 * 1. Watcher (this plugin, in-process in the OpenClaw gateway): Node
 *    `fs.watch` on the board DB directory — a kernel inotify event, not a
 *    timer. The process sleeps until the kernel reports a change to
 *    kanban.db / kanban.db-wal. On a change, it runs the
 *    scan helper, which reads NEW rows from the append-only `task_events`
 *    log (kind 'blocked' or 'completed') since a persisted cursor. The
 *    reason/summary rides in the event payload, so no comment chasing.
 *
 * 2. Delivery: each wake is injected ONLY into Tony's main session
 *    (agent:product-lead-agentpod:main) via the local `openclaw agent`
 *    CLI — the same call the hourly wake job uses to verify Tony. The
 *    board is the AgentPod board, and Tony is its single supervisor
 *    session; that is the OpenClaw equivalent of the Hermes redirector's
 *    "only to the card's origin session, never broadcast" rule. No other
 *    agent session ever receives a wake.
 *
 * Message format (Hermes-compatible):
 *   KANBAN BLOCKED|DONE <task_id> [<assignee>] <title>\n<reason>
 * prefixed with "[kanban-wake — event from the board, not the user.]"
 * so Tony knows it is a board event, not a user message.
 *
 * Config (openclaw.plugin.json / plugins.entries.kanban-wake.config):
 *   boardDbPath:     /home/engineer/.hermes/kanban.db (the AgentPod board)
 *   targetAgent:     product-lead-agentpod
 *   targetSessionKey: agent:product-lead-agentpod:main
 *   debounceSeconds: 60 (per event:task, like Hermes)
 *   scanDebounceMs:  1000 (batch a burst of commits into one scan)
 *   dryRun:          false (log what would be sent, don't send)
 *   cliPath:         openclaw
 *   pythonPath:      python3
 *   scanScriptPath:  /home/engineer/.openclaw/kanban-wake-src/src/scan.py
 *     (absolute: the gateway copies the plugin into a temp capture dir
 *     at load time, so a path relative to the plugin entry is unreliable)
 *
 * Safety:
 *   - The DB is opened READ-ONLY by the scan helper (mode=ro URI).
 *     The plugin never writes to the board.
 *   - The cursor is persisted after every scan, so a gateway restart
 *     resumes cleanly and never re-emits old events. First start
 *     initialises the cursor to the current max event id (no catch-up
 *     burst for history).
 *   - If an inotify event is ever missed, the wake is delayed, not lost:
 *     the next board change triggers a scan that picks up every row past
 *     the cursor.
 *   - DONE wakes are not goal-gated in v1: OpenClaw has no goal
 *     mechanism yet (spec only). BLOCKED always passes, as in Hermes.
 *   - Handlers never throw: a plugin error must never break an agent run.
 *     Delivery is fire-and-forget with a bounded retry (3 attempts).
 *   - Gateway service lifecycle owns the watcher and scan subprocesses.
 *     Scans are also serialised
 *     by a mkdir lock in the state dir, the cursor is re-read from the
 *     shared file at the start of every scan, and deliveries are
 *     de-duplicated by a shared delivered-log — so two live instances
 *     still produce exactly one wake per board event. The lock is held
 *     only for the scan + decision, never for the delivery (a turn can
 *     run minutes).
 */

import { definePluginEntry } from "openclaw/plugin-sdk/plugin-entry";
import { watch, type FSWatcher } from "node:fs";
import { execFile } from "node:child_process";
import {
  existsSync,
  mkdirSync,
  readFileSync,
  renameSync,
  rmdirSync,
  rmSync,
  statSync,
  writeFileSync,
} from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { setTimeout as delay } from "node:timers/promises";
import { deliverWake } from "./gateway.js";

const DEFAULT_BOARD_DB = "/home/engineer/.hermes/kanban.db";
const DEFAULT_TARGET_AGENT = "product-lead-agentpod";
const DEFAULT_TARGET_SESSION = "agent:product-lead-agentpod:main";
const DEFAULT_DEBOUNCE_S = 60;
const DEFAULT_SCAN_DEBOUNCE_MS = 1000;
const DEFAULT_SCAN_SCRIPT = "/home/engineer/.openclaw/kanban-wake-src/src/scan.py";
const DEFAULT_CLI_PATH = "openclaw";
const DEFAULT_PYTHON_PATH = "python3";
const SCAN_TIMEOUT_MS = 30_000;
const DELIVER_TIMEOUT_MS = 660_000; // agent turn can run minutes; 11 min bound
const DELIVER_CLI_TIMEOUT_S = 600; // --timeout passed to `openclaw agent` (gateway default)
const MAX_DELIVER_ATTEMPTS = 3;
const DELIVER_RETRY_DELAY_MS = 30_000;
const WATCH_RETRY_DELAY_MS = 5_000;
const LOCK_STALE_MS = 300_000; // a scan never holds the lock this long

interface PluginConfig {
  boardDbPath?: string;
  targetAgent?: string;
  targetSessionKey?: string;
  debounceSeconds?: number;
  scanDebounceMs?: number;
  dryRun?: boolean;
  cliPath?: string;
  pythonPath?: string;
  scanScriptPath?: string;
}

interface WakeEvent {
  event: "blocked" | "completed";
  task_id: string;
  title: string;
  assignee: string;
  reason: string;
}

interface ScanResult {
  lastEventId: number;
  wakes: WakeEvent[];
}

/** Hermes-compatible wake text. Exported for tests. */
export function formatWake(w: WakeEvent): string {
  const head = w.event === "blocked" ? "BLOCKED" : "DONE";
  const assignee = w.assignee ? `[${w.assignee}] ` : "";
  const reason = (w.reason || "").slice(0, 1500);
  return `KANBAN ${head} ${w.task_id} ${assignee}${w.title}\n${reason}`;
}

function runScan(
  pythonPath: string,
  scriptPath: string,
  boardDbPath: string,
  cursor: number,
  signal: AbortSignal,
): Promise<ScanResult> {
  return new Promise((resolve, reject) => {
    execFile(
      pythonPath,
      [scriptPath, boardDbPath, String(cursor)],
      { timeout: SCAN_TIMEOUT_MS, maxBuffer: 4 * 1024 * 1024, signal },
      (err, stdout, stderr) => {
        if (err) {
          reject(
            new Error(
              `scan helper failed: ${err.message}. stderr: ${String(stderr).slice(0, 500)}`,
            ),
          );
          return;
        }
        try {
          const parsed: unknown = JSON.parse(String(stdout));
          if (
            typeof parsed !== "object" ||
            parsed === null ||
            typeof (parsed as { lastEventId?: unknown }).lastEventId !== "number" ||
            !Array.isArray((parsed as { wakes?: unknown }).wakes)
          ) {
            reject(new Error("scan helper returned an unexpected shape"));
            return;
          }
          resolve(parsed as ScanResult);
        } catch (e) {
          reject(new Error(`scan helper output is not JSON: ${e instanceof Error ? e.message : String(e)}`));
        }
      },
    );
  });
}

export default definePluginEntry({
  id: "kanban-wake",
  name: "Kanban Wake",
  description:
    "Wakes Tony's idle main session the moment a kanban card on the AgentPod board blocks or completes.",
  register(api) {
    let stopCurrent: (() => Promise<void>) | undefined;
    api.registerService({
      id: "kanban-wake",
      start(ctx) {
    if (stopCurrent) return;
    const controller = new AbortController();
    const { signal } = controller;
    const log = (message: string): void => {
      const logger = (api as unknown as { logger?: { info?: (msg: string) => void } }).logger;
      if (logger?.info) {
        try {
          logger.info(`[kanban-wake] ${message}`);
        } catch {
          console.log(`[kanban-wake] ${message}`);
        }
      } else {
        console.log(`[kanban-wake] ${message}`);
      }
    };

    const rawConfig = ctx.config.plugins?.entries?.["kanban-wake"]?.config ??
      (api as unknown as { pluginConfig?: unknown }).pluginConfig ?? {};
    const cfg = rawConfig as PluginConfig;

    const boardDbPath = cfg.boardDbPath?.trim() || DEFAULT_BOARD_DB;
    const targetAgent = cfg.targetAgent?.trim() || DEFAULT_TARGET_AGENT;
    const targetSessionKey = cfg.targetSessionKey?.trim() || DEFAULT_TARGET_SESSION;
    const debounceMs =
      (typeof cfg.debounceSeconds === "number" && cfg.debounceSeconds >= 0
        ? cfg.debounceSeconds
        : DEFAULT_DEBOUNCE_S) * 1000;
    const scanDebounceMs =
      typeof cfg.scanDebounceMs === "number" && cfg.scanDebounceMs >= 0
        ? cfg.scanDebounceMs
        : DEFAULT_SCAN_DEBOUNCE_MS;
    const dryRun = cfg.dryRun === true;
    const cliPath = cfg.cliPath?.trim() || DEFAULT_CLI_PATH;
    const pythonPath = cfg.pythonPath?.trim() || DEFAULT_PYTHON_PATH;

    // The scan helper MUST be resolved to a stable absolute path, not
    // relative to import.meta.url: the gateway copies the plugin into a
    // temp capture dir at load time, and the capture's dist/ may not
    // contain scan.py (the copy step is outside this plugin's control).
    // The source dir is stable and never moved by the gateway.
    // Fall back to the dist-relative copy when the configured path is absent.
    const here = dirname(fileURLToPath(import.meta.url));
    const distScript = join(here, "scan.py");
    const configuredScript = cfg.scanScriptPath?.trim() || DEFAULT_SCAN_SCRIPT;
    const scriptPath = existsSync(configuredScript) ? configuredScript : distScript;
    const stateDir = join(dirname(boardDbPath), ".openclaw-kanban-wake");
    const cursorPath = join(stateDir, "cursor.json");
    const lockDir = join(stateDir, "scan.lock");
    const deliveredPath = join(stateDir, "delivered.json");

    let scanTimer: ReturnType<typeof setTimeout> | null = null;
    let scanInFlight = false;
    let scanQueued = false;
    let watcher: FSWatcher | null = null;
    let watchRetryTimer: ReturnType<typeof setTimeout> | null = null;
    let activeScan: Promise<void> | null = null;
    const deliveries = new Set<Promise<void>>();

    const readCursor = (): number | null => {
      try {
        if (!existsSync(cursorPath)) return null;
        const raw: unknown = JSON.parse(readFileSync(cursorPath, "utf8"));
        const v = (raw as { lastEventId?: unknown }).lastEventId;
        return typeof v === "number" && v >= 0 ? v : null;
      } catch {
        return null;
      }
    };

    const writeCursor = (id: number): void => {
      try {
        mkdirSync(stateDir, { recursive: true });
        writeFileSync(cursorPath, JSON.stringify({ lastEventId: id }), "utf8");
      } catch {
        // Cursor persistence is best-effort; a lost cursor re-initialises
        // to the current max on next start (no re-emit, may miss downtime).
      }
    };

    // mkdir is atomic on POSIX: exactly one live instance wins the lock.
    // A lock older than LOCK_STALE_MS is a crashed holder; break it.
    const acquireLock = (): boolean => {
      try {
        mkdirSync(stateDir, { recursive: true });
        mkdirSync(lockDir);
        return true;
      } catch {
        try {
          const age = Date.now() - statSync(lockDir).mtimeMs;
          if (age > LOCK_STALE_MS) {
            rmSync(lockDir, { recursive: true, force: true });
            mkdirSync(lockDir);
            return true;
          }
        } catch {
          // The lock vanished under us; a retry will sort it out.
        }
        return false;
      }
    };

    const releaseLock = (): void => {
      try {
        rmdirSync(lockDir);
      } catch {
        // Best-effort; a stale lock is broken by age on the next attempt.
      }
    };

    // Shared delivered-log: "event:task" -> timestamp ms. Read and written
    // only while holding the scan lock, so the check+record is atomic
    // across live instances. Written atomically (temp + rename).
    const readDelivered = (): Record<string, number> => {
      try {
        if (!existsSync(deliveredPath)) return {};
        const raw: unknown = JSON.parse(readFileSync(deliveredPath, "utf8"));
        if (typeof raw !== "object" || raw === null) return {};
        const out: Record<string, number> = {};
        for (const [k, v] of Object.entries(raw as Record<string, unknown>)) {
          if (typeof v === "number") out[k] = v;
        }
        return out;
      } catch {
        return {};
      }
    };

    const writeDelivered = (delivered: Record<string, number>): void => {
      try {
        mkdirSync(stateDir, { recursive: true });
        const tmp = `${deliveredPath}.tmp-${process.pid}`;
        writeFileSync(tmp, JSON.stringify(delivered), "utf8");
        renameSync(tmp, deliveredPath);
      } catch {
        // Best-effort; the cursor still prevents a re-scan of this event.
      }
    };

    const deliverWithRetry = (text: string, wakeKey: string): void => {
      // Fire-and-forget: the agent turn can run minutes; never block the
      // watcher on it. Retry a failed delivery a bounded number of times.
      const delivery = (async () => {
        for (let attempt = 1; attempt <= MAX_DELIVER_ATTEMPTS; attempt++) {
          if (signal.aborted) return;
          try {
            const reply = await deliverWake(targetAgent, targetSessionKey, text, {
              cliPath,
              timeoutMs: DELIVER_TIMEOUT_MS,
              cliTimeoutSeconds: DELIVER_CLI_TIMEOUT_S,
              signal,
            });
            log(`delivered ${wakeKey} -> ${targetSessionKey} (attempt ${attempt}): ${reply.slice(0, 200)}`);
            return;
          } catch (err) {
            if (signal.aborted) return;
            const message = err instanceof Error ? err.message : String(err);
            if (attempt < MAX_DELIVER_ATTEMPTS) {
              log(`delivery ${wakeKey} attempt ${attempt}/${MAX_DELIVER_ATTEMPTS} failed (${message}); retry in 30s`);
              try {
                await delay(DELIVER_RETRY_DELAY_MS, undefined, { signal });
              } catch {
                if (signal.aborted) return;
                throw err;
              }
            } else {
              log(`delivery ${wakeKey} FAILED after ${MAX_DELIVER_ATTEMPTS} attempts (${message})`);
            }
          }
        }
      })();
      deliveries.add(delivery);
      void delivery.then(() => deliveries.delete(delivery), () => deliveries.delete(delivery));
    };

    const doScan = async (): Promise<void> => {
      if (signal.aborted) return;
      if (scanInFlight) {
        scanQueued = true;
        return;
      }
      scanInFlight = true;
      // Serialise scans across live instances: exactly one instance
      // reads the cursor, scans, and advances it. A loser skips — the
      // winner handles the events. The lock is held only for the scan +
      // decision, never for the delivery (a turn can run minutes).
      if (!acquireLock()) {
        scanInFlight = false;
        return;
      }
      try {
        // Re-read the shared cursor every scan, not just at startup:
        // another live instance may have advanced it since we last looked.
        let cursor = readCursor();
        if (cursor === null) {
          // First scan: initialise the cursor to the current max event id
          // so history is never re-emitted. The helper returns maxId with
          // an empty wakes list when the cursor is -1.
          const init = await runScan(pythonPath, scriptPath, boardDbPath, -1, signal);
          if (signal.aborted) return;
          cursor = init.lastEventId;
          writeCursor(cursor);
          log(`started (board=${boardDbPath}, target=${targetSessionKey}, cursor=${cursor}, dryRun=${dryRun})`);
          return;
        }
        const result = await runScan(pythonPath, scriptPath, boardDbPath, cursor, signal);
        if (signal.aborted) return;
        // Advance the cursor past everything scanned, even when a wake is
        // debounced or delivery fails — the event was seen; a retry would
        // duplicate it. A missed delivery is logged, not re-emitted.
        writeCursor(result.lastEventId);
        if (result.wakes.length === 0) return;
        const now = Date.now();
        const delivered = readDelivered();
        // Prune entries older than the debounce window so the log stays small.
        for (const k of Object.keys(delivered)) {
          if (now - delivered[k] > debounceMs) delete delivered[k];
        }
        let deliveredChanged = false;
        for (const w of result.wakes) {
          try {
            const key = `${w.event}:${w.task_id}`;
            if (now - (delivered[key] ?? 0) < debounceMs) {
              log(`debounced ${key} (already delivered by a live instance within ${debounceMs / 1000}s)`);
              continue;
            }
            const text =
              `[kanban-wake — event from the board, not the user.]\n${formatWake(w)}`;
            if (dryRun) {
              log(`DRY RUN — would deliver ${key} -> ${targetSessionKey}: ${text.split("\n")[0]}`);
              delivered[key] = now;
              deliveredChanged = true;
              continue;
            }
            // Record BEFORE delivering: the record is the cross-instance
            // dedup. A failed delivery is retried (3 attempts) and logged.
            delivered[key] = now;
            deliveredChanged = true;
            log(`wake ${key} -> ${targetSessionKey}`);
            deliverWithRetry(text, key);
          } catch {
            // One bad wake must never break the scan.
          }
        }
        if (deliveredChanged) writeDelivered(delivered);
      } catch (err) {
        if (!signal.aborted) log(`scan failed: ${err instanceof Error ? err.message : String(err)}`);
      } finally {
        releaseLock();
        scanInFlight = false;
        if (scanQueued && !signal.aborted) {
          scanQueued = false;
          scheduleScan();
        }
      }
    };

    const launchScan = (): void => {
      if (signal.aborted) return;
      if (activeScan) {
        scanQueued = true;
        return;
      }
      const scan = doScan();
      activeScan = scan;
      void scan.finally(() => {
        if (activeScan === scan) activeScan = null;
      });
    };

    const scheduleScan = (): void => {
      if (signal.aborted) return;
      if (scanTimer) clearTimeout(scanTimer);
      scanTimer = setTimeout(() => {
        scanTimer = null;
        launchScan();
      }, scanDebounceMs);
    };

    const startWatch = (): void => {
      if (signal.aborted) return;
      const boardDir = dirname(boardDbPath);
      try {
        watcher = watch(boardDir, { persistent: true }, (_eventType, filename) => {
          try {
            const name = typeof filename === "string" ? filename : "";
            // WAL mode: commits land in kanban.db-wal; checkpoints touch
            // kanban.db. SHM changes also occur on reads and are not commits.
            if (name !== "kanban.db" && name !== "kanban.db-wal") return;
            scheduleScan();
          } catch {
            // A bad watch callback must never break the gateway.
          }
        });
        watcher.on("error", (err) => {
          log(`watch error (${err instanceof Error ? err.message : String(err)}); re-establishing in 5s`);
          try {
            watcher?.close();
          } catch {
            // Ignore close errors.
          }
          watcher = null;
          if (!signal.aborted) watchRetryTimer = setTimeout(startWatch, WATCH_RETRY_DELAY_MS);
        });
        log(`watching ${boardDir} for kanban.db and kanban.db-wal changes`);
      } catch (err) {
        log(`watch failed to start (${err instanceof Error ? err.message : String(err)}); retry in 5s`);
        if (!signal.aborted) watchRetryTimer = setTimeout(startWatch, WATCH_RETRY_DELAY_MS);
      }
    };

    // Log the persisted cursor at startup when one exists; otherwise the
    // first scan initialises it (and logs "started" then).
    const startupCursor = readCursor();
    if (startupCursor !== null) {
      log(`started (board=${boardDbPath}, target=${targetSessionKey}, cursor=${startupCursor}, dryRun=${dryRun})`);
    }
    startWatch();
    // Initial scan: initialises the cursor on first start, or picks up
    // events that landed while the gateway was down.
    stopCurrent = async () => {
      controller.abort();
      if (scanTimer) clearTimeout(scanTimer);
      if (watchRetryTimer) clearTimeout(watchRetryTimer);
      watcher?.close();
      await activeScan;
      await Promise.allSettled([...deliveries]);
    };
    launchScan();
      },
      async stop() {
        const stop = stopCurrent;
        stopCurrent = undefined;
        await stop?.();
      },
    });
  },
});
