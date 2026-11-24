import { test } from "node:test";
import assert from "node:assert/strict";
import { chmodSync, mkdtempSync, writeFileSync, readFileSync, existsSync, rmSync, statSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { setTimeout as sleep } from "node:timers/promises";
import { DatabaseSync } from "node:sqlite";
import { fileURLToPath } from "node:url";
import plugin from "../dist/index.js";

function fixture(t) {
  const dir = mkdtempSync(join(tmpdir(), "kanban-wake-lifecycle-"));
  t.after(() => rmSync(dir, { recursive: true, force: true }));
  const db = join(dir, "kanban.db");
  const log = join(dir, "scans.log");
  const slow = join(dir, "slow");
  const script = join(dir, "scan.py");
  writeFileSync(db, "fixture");
  writeFileSync(script, `import json, os, sys, time\nwith open(${JSON.stringify(log)}, 'a') as f:\n f.write(json.dumps(sys.argv[1:]) + '\\n'); f.flush()\nif os.path.exists(${JSON.stringify(slow)}): time.sleep(30)\nprint(json.dumps({'lastEventId': 42, 'wakes': []}))\n`);
  const config = { boardDbPath: db, scanScriptPath: script, scanDebounceMs: 30, dryRun: true };
  const lines = () => existsSync(log) ? readFileSync(log, "utf8").trim().split("\n").filter(Boolean).map(JSON.parse) : [];
  return { dir, db, log, slow, config, lines, state: join(dir, ".openclaw-kanban-wake") };
}

function register(config, logs = []) {
  const services = [];
  plugin.register({ pluginConfig: config, registerService: (service) => services.push(service), logger: { info: (message) => logs.push(message) } });
  assert.equal(services.length, 1);
  assert.equal(services[0].id, "kanban-wake");
  return services[0];
}

async function until(fn, message) {
  for (let i = 0; i < 200; i++) {
    if (fn()) return;
    await sleep(10);
  }
  assert.fail(message);
}

const context = (config) => ({ config: { plugins: { entries: { "kanban-wake": { config } } } } });

test("CLI/discovery registration does not watch, scan, or create state", async (t) => {
  const f = fixture(t);
  register(f.config);
  await sleep(150);
  writeFileSync(f.db, "changed");
  await sleep(150);
  assert.deepEqual(f.lines(), []);
  assert.equal(existsSync(f.state), false);
});

test("gateway start, duplicate start, stop, and replacement start own one watcher", async (t) => {
  const f = fixture(t);
  const first = register(f.config);
  first.start(context(f.config));
  first.start(context(f.config));
  await until(() => f.lines().length === 1, "initial scan missing");
  await until(() => existsSync(join(f.state, "cursor.json")) && !existsSync(join(f.state, "scan.lock")), "initial scan did not settle");
  assert.deepEqual(f.lines()[0], [f.db, "-1"]);
  writeFileSync(f.db, "first update");
  await until(() => f.lines().length === 2, "first change was not scanned");
  await until(() => !existsSync(join(f.state, "scan.lock")), "scan did not settle");
  await sleep(100);
  assert.equal(f.lines().length, 2, "duplicate start created duplicate scans");
  await first.stop(context(f.config));
  writeFileSync(f.db, "while stopped");
  await sleep(150);
  assert.equal(f.lines().length, 2, "stopped service scanned");

  const replacement = register(f.config);
  replacement.start(context(f.config));
  await until(() => f.lines().length === 3, "replacement initial scan missing");
  await until(() => !existsSync(join(f.state, "scan.lock")), "replacement scan did not settle");
  assert.deepEqual(f.lines()[2], [f.db, "42"]);
  writeFileSync(f.db, "replacement update");
  await until(() => f.lines().length === 4, "replacement change not scanned");
  await until(() => !existsSync(join(f.state, "scan.lock")), "replacement scan did not settle");
  await sleep(100);
  assert.equal(f.lines().length, 4, "old watcher survived reload");
  await replacement.stop(context(f.config));
});

test("stop aborts and waits for an outstanding scan before releasing its lock", async (t) => {
  const f = fixture(t);
  writeFileSync(f.slow, "yes");
  const service = register(f.config);
  service.start(context(f.config));
  await until(() => f.lines().length === 1, "slow scan did not start");
  assert.equal(existsSync(join(f.state, "scan.lock")), true);
  const before = Date.now();
  await service.stop(context(f.config));
  assert.ok(Date.now() - before < 3000, "scan was not aborted");
  assert.equal(existsSync(join(f.state, "scan.lock")), false);
  assert.equal(existsSync(join(f.state, "cursor.json")), false);
  writeFileSync(f.db, "after stop");
  await sleep(150);
  assert.equal(f.lines().length, 1);
});

test("main and WAL changes scan; SHM reader metadata does not", async (t) => {
  const f = fixture(t);
  const service = register(f.config);
  service.start(context(f.config));
  await until(() => f.lines().length === 1, "initial scan missing");
  await until(() => existsSync(join(f.state, "cursor.json")) && !existsSync(join(f.state, "scan.lock")), "initial scan did not settle");
  writeFileSync(f.db, "main commit");
  await until(() => f.lines().length === 2, "main DB change did not scan");
  await until(() => !existsSync(join(f.state, "scan.lock")), "main scan did not settle");
  await sleep(100);
  assert.equal(f.lines().length, 2, "main change scanned more than once");
  writeFileSync(f.db + "-wal", "WAL commit");
  await until(() => f.lines().length === 3, "WAL change did not scan");
  await until(() => !existsSync(join(f.state, "scan.lock")), "WAL scan did not settle");
  await sleep(100);
  assert.equal(f.lines().length, 3, "WAL change scanned more than once");
  writeFileSync(f.db + "-shm", "reader metadata");
  await sleep(200);
  assert.equal(f.lines().length, 3, "SHM reader metadata triggered a scan");
  await service.stop(context(f.config));
});

test("service start uses the current supported boardDbPath override", async (t) => {
  const first = fixture(t);
  const second = fixture(t);
  const service = register(first.config);
  service.start(context(second.config));
  await until(() => second.lines().length === 1, "override scan missing");
  await until(() => existsSync(join(second.state, "cursor.json")), "override cursor missing");
  assert.deepEqual(second.lines()[0], [second.db, "-1"]);
  assert.deepEqual(first.lines(), []);
  assert.equal(existsSync(first.state), false);
  await service.stop(context(second.config));
});

test("stop cancels queued delivery retry without changing the cursor behavior", async (t) => {
  const f = fixture(t);
  const script = join(f.dir, "wake.py");
  const cli = join(f.dir, "fake-cli");
  const calls = join(f.dir, "deliveries.log");
  writeFileSync(script, `import json,sys\nc=int(sys.argv[2])\nw=[] if c < 0 else [{'event':'blocked','task_id':'t_fixture','title':'fixture','assignee':'','reason':'reason'}]\nprint(json.dumps({'lastEventId':42,'wakes':w}))\n`);
  writeFileSync(cli, `#!/bin/sh\nprintf 'attempt\\n' >> '${calls}'\nexit 1\n`);
  chmodSync(cli, 0o700);
  const config = { ...f.config, scanScriptPath: script, dryRun: false, cliPath: cli };
  const service = register(config);
  service.start(context(config));
  await until(() => existsSync(join(f.state, "cursor.json")) && !existsSync(join(f.state, "scan.lock")), "initial scan did not settle");
  writeFileSync(f.db, "blocked event");
  await until(() => existsSync(calls), "delivery was not attempted");
  await until(() => !existsSync(join(f.state, "scan.lock")), "event scan did not settle");
  assert.equal(JSON.parse(readFileSync(join(f.state, "cursor.json"), "utf8")).lastEventId, 42);
  const start = Date.now();
  await service.stop(context(config));
  assert.ok(Date.now() - start < 3000, "retry timer held service open");
  await sleep(150);
  assert.equal(readFileSync(calls, "utf8"), "attempt\n");
});

test("real SQLite WAL commit produces one dry-run wake without SHM scan loop", async (t) => {
  const f = fixture(t);
  rmSync(f.db);
  const db = new DatabaseSync(f.db);
  t.after(() => db.close());
  db.exec(`PRAGMA journal_mode=WAL;
    PRAGMA wal_autocheckpoint=0;
    CREATE TABLE tasks (id TEXT PRIMARY KEY, title TEXT, assignee TEXT, block_kind TEXT, result TEXT);
    CREATE TABLE task_events (id INTEGER PRIMARY KEY, task_id TEXT, kind TEXT, payload TEXT, created_at INTEGER);
    CREATE TABLE task_comments (id INTEGER PRIMARY KEY, task_id TEXT, author TEXT, body TEXT, created_at INTEGER);
    INSERT INTO tasks VALUES ('t_fixture','Fixture','worker','needs_input',NULL);
    INSERT INTO task_events VALUES (1,'t_fixture','created','{}',100);`);
  const config = { ...f.config, scanScriptPath: fileURLToPath(new URL("../dist/scan.py", import.meta.url)) };
  const logs = [];
  const service = register(config, logs);
  service.start(context(config));
  const cursor = join(f.state, "cursor.json");
  await until(() => existsSync(cursor) && !existsSync(join(f.state, "scan.lock")), "real initial scan did not settle");
  assert.equal(JSON.parse(readFileSync(cursor, "utf8")).lastEventId, 1);
  db.exec(`INSERT INTO task_events VALUES (2,'t_fixture','blocked','{"reason":"fixture"}',101);`);
  await until(() => logs.some((l) => l.includes("DRY RUN")), "real WAL event did not produce wake");
  await until(() => !existsSync(join(f.state, "scan.lock")), "real event scan did not settle");
  assert.equal(JSON.parse(readFileSync(cursor, "utf8")).lastEventId, 2);
  const mtime = statSync(cursor).mtimeMs;
  await sleep(400);
  assert.equal(statSync(cursor).mtimeMs, mtime, "SHM activity caused repeated cursor writes");
  assert.equal(logs.filter((l) => l.includes("DRY RUN")).length, 1);
  await service.stop(context(config));
});
