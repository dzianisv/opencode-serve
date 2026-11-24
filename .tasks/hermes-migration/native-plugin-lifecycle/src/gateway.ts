/**
 * Gateway transport for kanban-wake.
 *
 * The public plugin SDK (openclaw 2026.11.2) exposes no in-process
 * "send a message to a session" call, so this plugin talks to its own
 * gateway the same way an operator would: through the local `openclaw`
 * CLI, which authenticates from the gateway's local config and needs no
 * extra secret. The call used here is the one the hourly wake job uses
 * to verify Tony (verified live):
 *
 *   openclaw agent --agent product-lead-agentpod \
 *     --session-key agent:product-lead-agentpod:main \
 *     --message "<wake>" --timeout 300
 *     -> runs a turn in that session and returns the agent's reply
 *
 * The CLI runs on the same host as the gateway (plugins run in-process),
 * so `openclaw` must be on PATH, or `cliPath` must point at the binary.
 * Delivery is fire-and-forget from the watcher: the turn can run
 * minutes, so the caller never awaits it inline (see index.ts).
 */

import { execFile } from "node:child_process";

export interface DeliverOptions {
  cliPath: string;
  timeoutMs: number;
  cliTimeoutSeconds: number;
  signal?: AbortSignal;
}

function runCli(
  cliPath: string,
  args: string[],
  timeoutMs: number,
  signal?: AbortSignal,
): Promise<{ stdout: string; stderr: string }> {
  return new Promise((resolve, reject) => {
    execFile(cliPath, args, { timeout: timeoutMs, maxBuffer: 16 * 1024 * 1024, signal }, (err, stdout, stderr) => {
      if (err) {
        reject(new Error(`openclaw CLI failed: ${err.message}. stderr: ${String(stderr).slice(0, 500)}`));
        return;
      }
      resolve({ stdout: String(stdout), stderr: String(stderr) });
    });
  });
}

/**
 * Inject a wake message into one session and run its turn.
 * Returns the agent's reply (truncated by the caller for logging).
 * The wake goes ONLY to the given session key — never broadcast.
 */
export async function deliverWake(
  agentId: string,
  sessionKey: string,
  message: string,
  opts: DeliverOptions,
): Promise<string> {
  const { stdout } = await runCli(
    opts.cliPath,
    [
      "agent",
      "--agent",
      agentId,
      "--session-key",
      sessionKey,
      "--message",
      message,
      "--timeout",
      String(opts.cliTimeoutSeconds),
    ],
    opts.timeoutMs,
    opts.signal,
  );
  return stdout;
}
