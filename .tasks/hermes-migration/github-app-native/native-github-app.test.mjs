import { test } from 'node:test';
import assert from 'node:assert/strict';
import crypto from 'node:crypto';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { authenticate, roleConfig, secureRead } from './native-github-app.mjs';

// All keys, tokens and API responses below are fixtures. No network calls.
const key = crypto.generateKeyPairSync('rsa', { modulusLength: 2048 }).privateKey.export({ type: 'pkcs8', format: 'pem' });
const now = Date.parse('2026-11-16T00:00:00Z');
const shellSource = process.env.NATIVE_GH_ENV_FIXTURE_SOURCE || fileURLToPath(new URL('./gh-env.sh', import.meta.url));
const app = { id: 4995903, slug: 'agentpodsoftwareengineer' };
const installation = { id: 162888241, app_id: 4995903, account: { type: 'Organization', login: 'VibeTechnologies' }, suspended_at: null };
function fixture({ appData = app, instData = installation, repos = ['VibeTechnologies/AgentPod'], cache = null } = {}) {
  const calls = []; let saved;
  const deps = { home: '/fixture', now, readKey: () => key, loadCache: () => cache, saveCache: (_p, c) => { saved = c; }, api: async (url, _bearer, method) => {
    calls.push([url, method || 'GET']);
    if (url === '/app') return appData;
    if (url === '/app/installations/162888241') return instData;
    if (url === '/app/installations/162888241/access_tokens') return { token: 'fixture-token', expires_at: '2026-11-16T01:00:00Z' };
    if (url.startsWith('/installation/repositories?')) return { repositories: repos.map(full_name => ({ full_name })) };
    throw new Error(`unexpected fixture endpoint ${url}`);
  } };
  return { deps, calls, saved: () => saved };
}

test('role IDs and native paths are separate', () => {
  assert.equal(roleConfig('software-engineer', '/fixture').id, '4995903');
  assert.equal(roleConfig('reviewer', '/fixture').id, '4995920');
  assert.equal(roleConfig('vibesoftwareengineer', '/fixture').id, '3012386');
  assert.equal(roleConfig('reviewer', '/fixture').keyPath, '/fixture/.config/openclaw/github-apps/reviewer/private-key.pem');
  assert.throws(() => roleConfig('__proto__', '/fixture'), /unknown/);
});
test('verify validates app and installation but never mints', async () => {
  const f = fixture(); const result = await authenticate('software-engineer', {}, f.deps);
  assert.equal(result.metadata.login, 'agentpodsoftwareengineer[bot]');
  assert.equal(result.token, undefined);
  assert.deepEqual(f.calls.map(x => x[0]), ['/app', '/app/installations/162888241']);
});
test('wrong App ID or slug fails before installation', async () => {
  for (const appData of [{ ...app, id: 3012386 }, { ...app, slug: 'vibesoftwareengineer' }]) {
    const f = fixture({ appData });
    await assert.rejects(authenticate('software-engineer', { mint: true }, f.deps), /App identity/);
    assert.equal(f.calls.length, 1);
  }
});
test('wrong installation ID, App, owner, or suspended installation fails', async () => {
  for (const instData of [{ ...installation, id: 1 }, { ...installation, app_id: 1 },
    { ...installation, account: { type: 'Organization', login: 'other' } }, { ...installation, suspended_at: '2026-01-01' }]) {
    const f = fixture({ instData });
    await assert.rejects(authenticate('software-engineer', { mint: true }, f.deps), /installation identity/);
    assert.equal(f.calls.length, 2);
  }
});
test('missing key and fingerprint mismatch fail before API', async () => {
  const f = fixture(); f.deps.readKey = () => { throw new Error('missing'); };
  await assert.rejects(authenticate('software-engineer', {}, f.deps), /private key unavailable/);
  assert.equal(f.calls.length, 0);
  const g = fixture(); await assert.rejects(authenticate('software-engineer', { expectedFingerprint: 'SHA256:wrong' }, g.deps), /fingerprint/);
  assert.equal(g.calls.length, 0);
});
test('fixture key file must be owner-owned regular file mode 0600 and not a symlink', () => {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'app-key-fixture-'));
  try {
    const file = path.join(root, 'fixture.pem');
    fs.writeFileSync(file, key, { mode: 0o600 }); assert.equal(secureRead(file), key);
    fs.chmodSync(file, 0o644); assert.throws(() => secureRead(file));
    fs.symlinkSync(file, path.join(root, 'link.pem')); assert.throws(() => secureRead(path.join(root, 'link.pem')));
  } finally { fs.rmSync(root, { recursive: true, force: true }); }
});
test('fixture GitHub rejects a JWT signed by the wrong key', async () => {
  const wrong = crypto.generateKeyPairSync('rsa', { modulusLength: 2048 }).privateKey.export({ type: 'pkcs8', format: 'pem' });
  const f = fixture(); f.deps.readKey = () => wrong;
  f.deps.api = async (_url, jwt) => {
    const parts = jwt.split('.');
    if (!crypto.verify('RSA-SHA256', Buffer.from(`${parts[0]}.${parts[1]}`), crypto.createPublicKey(key), Buffer.from(parts[2], 'base64url'))) throw new Error('fixture HTTP 401');
    return app;
  };
  await assert.rejects(authenticate('software-engineer', { mint: true }, f.deps), /401/);
});
test('3012386 discovers exactly one authenticated organization installation', async () => {
  const f = fixture();
  f.deps.api = async url => {
    if (url === '/app') return { id: 3012386, slug: 'vibesoftwareengineer' };
    const inst = { id: 424242, app_id: 3012386, account: { type: 'Organization', login: 'VibeTechnologies' }, suspended_at: null };
    if (url.startsWith('/app/installations?')) return [inst];
    if (url === '/app/installations/424242') return inst;
    throw new Error('unexpected fixture endpoint');
  };
  const result = await authenticate('vibesoftwareengineer', {}, f.deps);
  assert.equal(result.metadata.installationId, '424242');
});
test('mint checks requested repository and rejects inaccessible repository', async () => {
  const f = fixture();
  const result = await authenticate('software-engineer', { mint: true, repo: 'VibeTechnologies/AgentPod' }, f.deps);
  assert.equal(result.token, 'fixture-token'); assert.equal(f.saved().appId, '4995903');
  assert.ok(f.calls.some(([u, m]) => u.endsWith('/access_tokens') && m === 'POST'));
  const g = fixture({ repos: [] });
  await assert.rejects(authenticate('software-engineer', { mint: true, repo: 'VibeTechnologies/AgentPod' }, g.deps), /does not have access/);
});
test('expired or wrong-fingerprint cache is not reused; fresh bound cache is reused', async () => {
  const seed = fixture(); await authenticate('software-engineer', { mint: true }, seed.deps); const cache = seed.saved();
  for (const bad of [{ ...cache, expiresAt: '2026-11-15T23:59:00Z' }, { ...cache, fingerprint: 'SHA256:wrong' }]) {
    const f = fixture({ cache: bad }); await authenticate('software-engineer', { mint: true }, f.deps);
    assert.ok(f.calls.some(([u]) => u.endsWith('/access_tokens')));
  }
  const f = fixture({ cache }); await authenticate('software-engineer', { mint: true }, f.deps);
  assert.ok(!f.calls.some(([u]) => u.endsWith('/access_tokens')));
  assert.equal(f.calls.length, 2);
});
test('source wrapper does not print token, blocks wrong bot and retains personal reads', () => {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'app-auth-fixture-'));
  try {
    const bin = path.join(root, 'bin'); fs.mkdirSync(bin);
    for (const [name, content] of Object.entries({ node: '#!/bin/sh\nprintf fixture-token', gh: '#!/bin/sh\n[ "$1" = api ] && printf personal-login\nexit 0', git: '#!/bin/sh\nexit 1' })) {
      fs.writeFileSync(path.join(bin, name), content, { mode: 0o755 });
    }
    const wrapper = shellSource;
    const base = { ...process.env, HOME: root, PATH: `${bin}:/usr/bin:/bin`, OPENCLAW_GITHUB_APP_ROLE: 'software-engineer' };
    const run = env => spawnSync('bash', ['-c', 'source "$1" || exit $?; printf "method=%s user=%s token-present=%s\\n" "$GH_AUTH_METHOD" "$GH_USER" "${GH_TOKEN:+yes}"', 'fixture', wrapper], { env, encoding: 'utf8' });
    const ok = run(base); assert.equal(ok.status, 0); assert.match(ok.stdout, /token-present=yes/); assert.doesNotMatch(ok.stdout, /fixture-token/);
    const wrong = run({ ...base, OPENCLAW_GITHUB_EXPECTED_LOGIN: 'vibesoftwareengineer[bot]' }); assert.notEqual(wrong.status, 0); assert.doesNotMatch(wrong.stdout, /fixture-token/);
    const personal = run({ ...base, OPENCLAW_GITHUB_APP_ROLE: '' }); assert.equal(personal.status, 0); assert.match(personal.stdout, /personal-login/);
  } finally { fs.rmSync(root, { recursive: true, force: true }); }
});
test('relative source path binds native software-engineer workspace to its App', () => {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'app-workspace-fixture-'));
  try {
    const bin = path.join(root, 'bin'); fs.mkdirSync(bin);
    for (const [name, content] of Object.entries({ node: '#!/bin/sh\n[ "$2" = software-engineer ] || exit 1\nprintf fixture-token', gh: '#!/bin/sh\nexit 0', git: '#!/bin/sh\nexit 1' })) fs.writeFileSync(path.join(bin, name), content, { mode: 0o755 });
    const workspace = path.join(root, '.openclaw/workspaces/software-engineer');
    const folder = path.join(workspace, 'skills/github/scripts'); fs.mkdirSync(folder, { recursive: true });
    fs.copyFileSync(shellSource, path.join(folder, 'gh-env.sh'));
    const p = spawnSync('bash', ['-c', 'source skills/github/scripts/gh-env.sh || exit $?; [ "$GH_USER" = "agentpodsoftwareengineer[bot]" ]'], {
      cwd: workspace, env: { ...process.env, HOME: root, PATH: `${bin}:/usr/bin:/bin`, OPENCLAW_GITHUB_APP_ROLE: '' }, encoding: 'utf8',
    });
    assert.equal(p.status, 0); assert.doesNotMatch(p.stdout, /fixture-token/);
  } finally { fs.rmSync(root, { recursive: true, force: true }); }
});
test('reviewer workspace binds only to reviewer App and rejects conflicting roles', () => {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'app-reviewer-fixture-'));
  try {
    const bin = path.join(root, 'bin'); fs.mkdirSync(bin);
    for (const [name, content] of Object.entries({ node: '#!/bin/sh\n[ "$2" = reviewer ] || exit 1\nprintf fixture-token', gh: '#!/bin/sh\nexit 0', git: '#!/bin/sh\nexit 1' })) fs.writeFileSync(path.join(bin, name), content, { mode: 0o755 });
    const workspace = path.join(root, '.openclaw/workspaces/reviewer');
    const folder = path.join(workspace, 'skills/github-auth/scripts'); fs.mkdirSync(folder, { recursive: true });
    fs.copyFileSync(shellSource, path.join(folder, 'gh-env.sh'));
    const env = { ...process.env, HOME: root, PATH: `${bin}:/usr/bin:/bin`, OPENCLAW_GITHUB_APP_ROLE: '' };
    const run = vars => spawnSync('bash', ['-c', 'source skills/github-auth/scripts/gh-env.sh || exit $?; [ "$GH_USER" = "agentpodreviewer[bot]" ]'], { cwd: workspace, env: { ...env, ...vars }, encoding: 'utf8' });
    const ok = run({}); assert.equal(ok.status, 0); assert.doesNotMatch(ok.stdout, /fixture-token/);
    const wrong = run({ OPENCLAW_GITHUB_APP_ROLE: 'software-engineer' }); assert.notEqual(wrong.status, 0);
  } finally { fs.rmSync(root, { recursive: true, force: true }); }
});
