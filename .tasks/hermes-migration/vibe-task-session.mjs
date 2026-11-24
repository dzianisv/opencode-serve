// Keep the bundled CLI's normal extension session alive for its own task tab.
// No raw CDP, new browser/profile, user-tab adoption, or permission bypass.
import { readFileSync, writeFileSync, mkdirSync, chmodSync, existsSync, unlinkSync } from 'node:fs';
import { createServer } from 'node:net';
import { homedir } from 'node:os';
import { dirname, join } from 'node:path';
import { pathToFileURL, fileURLToPath } from 'node:url';

const relay = process.env.VIBE_RELAY_URL;
const fatal = error => {
  let message = String(error?.message || error);
  if (relay) message = message.replaceAll(relay, '<REDACTED_RELAY>').replaceAll(relay.split('/').at(-1), '<REDACTED_CONNECTOR>');
  console.error(JSON.stringify({ task_cli_error: message.replace(/xox[bpcsa]-[A-Za-z0-9-]{12,}/g, '<REDACTED_CREDENTIAL>') }));
  process.exit(1);
};
process.on('uncaughtException', fatal);
process.on('unhandledRejection', fatal);
if (!relay) throw new Error('Existing VIBE_RELAY_URL is required');
const modulePath = process.env.VIBE_BROWSER_CLI_MODULE;
if (!modulePath) throw new Error('VIBE_BROWSER_CLI_MODULE must point to the installed CLI browser-cli.js');
const { BrowserCliContext } = await import(pathToFileURL(modulePath).href);
const root = dirname(fileURLToPath(import.meta.url));
const stateDir = join(homedir(), '.local/state/slack-channel-verification');
mkdirSync(stateDir, { recursive: true, mode: 0o700 });
chmodSync(stateDir, 0o700);
const socketPath = join(stateDir, 'vibe-cli.sock');
const statePath = join(stateDir, 'vibe-cli-state.json');
if (existsSync(socketPath)) throw new Error('Existing task socket found; refusing to replace it');
const cli = new BrowserCliContext({ port: 19888, debug: false, devtools: false,
  remoteUuid: relay, profile: 'user', json: true, timeoutMs: 30000 });
await cli.connect();
await cli.ensureExtensionConnected();
const opened = await cli.open('https://app.slack.com/client/T0AAEBU7831');
const text = (opened.raw?.content || []).filter(x => x.type === 'text').map(x => x.text).join('\n');
const pageId = /new background page \(ID:\s*(\d+)\)/i.exec(text)?.[1];
if (!pageId) throw new Error('Task-owned page creation not confirmed');
cli.pageId = Number(pageId);

const redact = value => JSON.parse(JSON.stringify(value)
  .replaceAll(relay, '<REDACTED_RELAY>')
  .replaceAll(relay.split('/').at(-1), '<REDACTED_CONNECTOR>')
  .replace(/xox[bpcsa]-[A-Za-z0-9-]{12,}/g, '<REDACTED_SLACK_CREDENTIAL>'));
const extract = output => {
  if (!output.ok) throw new Error(output.error || 'CLI evaluation failed');
  for (const item of output.raw?.content || []) {
    if (item.type === 'text') {
      const data = JSON.parse(item.text);
      if (data.success === false) throw new Error(data.error || 'Page evaluation failed');
      return data.result;
    }
  }
  throw new Error('No CLI evaluation result');
};
let queue = Promise.resolve();
let stopping = false;
const server = createServer(socket => {
  let buffer = '';
  socket.on('data', chunk => {
    buffer += chunk.toString();
    const newline = buffer.indexOf('\n');
    if (newline < 0) return;
    const line = buffer.slice(0, newline);
    buffer = '';
    queue = queue.then(async () => {
      try {
        const request = JSON.parse(line);
        if (String(request.page_id) !== pageId) throw new Error('Pinned task page mismatch');
        if (request.action === 'shutdown') {
          socket.end(JSON.stringify({ ok: true, task_session_stopping: true }) + '\n');
          await stop();
          return;
        }
        if (request.action !== 'evaluate' || typeof request.fn !== 'string') throw new Error('Only explicit task-page evaluation is supported');
        const result = extract(await cli.evaluate({ fn: request.fn }));
        socket.end(JSON.stringify(redact({ ok: true, result })) + '\n');
      } catch (error) {
        socket.end(JSON.stringify(redact({ ok: false, error: error.message })) + '\n');
      }
    });
  });
});
const metadata = { page_id: pageId, page_kind: 'task-owned tab in retained bundled CLI extension session',
  pid: process.pid, socket_path: socketPath, cli_module: modulePath,
  devtools: false, user_owned_tab_scripted: false, state: 'ready' };
server.listen(socketPath, () => {
  chmodSync(socketPath, 0o600);
  writeFileSync(statePath, JSON.stringify(metadata, null, 2) + '\n', { mode: 0o600 });
  writeFileSync(join(root, 'slack-current-page.json'), JSON.stringify(metadata, null, 2) + '\n');
  console.log(JSON.stringify({ task_cli_ready: true, ...metadata }));
});
async function stop() {
  if (stopping) return;
  stopping = true;
  await cli.shutdown();
  server.close();
  if (existsSync(socketPath)) unlinkSync(socketPath);
  writeFileSync(statePath, JSON.stringify({ ...metadata, state: 'stopped' }, null, 2) + '\n', { mode: 0o600 });
  process.exit(0);
}
process.on('SIGTERM', stop);
process.on('SIGINT', stop);
