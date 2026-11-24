// Native GitHub App authentication. JWT signing follows AgentPod's
// scripts/github-app-token/installation-token.mjs; no Hermes paths are used.
import crypto from 'node:crypto';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

export const ROLES = Object.freeze({
  'software-engineer': Object.freeze({ id: '4995903', slug: 'agentpodsoftwareengineer', installation: '162888241' }),
  reviewer: Object.freeze({ id: '4995920', slug: 'agentpodreviewer', installation: '162888493' }),
  vibesoftwareengineer: Object.freeze({ id: '3012386', slug: 'vibesoftwareengineer', installation: null }),
});
const OWNER = 'VibeTechnologies';

export function roleConfig(role, home = os.homedir()) {
  if (!Object.hasOwn(ROLES, role)) throw new Error('unknown GitHub App role');
  return { ...ROLES[role], role, keyPath: path.join(home, '.config/openclaw/github-apps', role, 'private-key.pem'),
    cachePath: path.join(home, '.cache/openclaw/github-apps', role, 'installation-token.json') };
}

export function secureRead(file) {
  let fd;
  try {
    fd = fs.openSync(file, fs.constants.O_RDONLY | (fs.constants.O_NOFOLLOW || 0));
    const st = fs.fstatSync(fd);
    if (!st.isFile() || st.uid !== process.getuid() || (st.mode & 0o7777) !== 0o600) throw new Error('insecure file owner or mode');
    return fs.readFileSync(fd, 'utf8');
  } finally { if (fd !== undefined) fs.closeSync(fd); }
}

export function signAppJwt(id, pem, now = Date.now()) {
  const encode = x => Buffer.from(JSON.stringify(x)).toString('base64url');
  const t = Math.floor(now / 1000);
  const content = `${encode({ alg: 'RS256', typ: 'JWT' })}.${encode({ iat: t - 60, exp: t + 540, iss: id })}`;
  return `${content}.${crypto.sign('RSA-SHA256', Buffer.from(content), pem).toString('base64url')}`;
}

export function fingerprint(pem) {
  const publicKey = crypto.createPublicKey(pem).export({ type: 'spki', format: 'der' });
  return `SHA256:${crypto.createHash('sha256').update(publicKey).digest('base64').replace(/=+$/, '')}`;
}

async function request(endpoint, bearer, method = 'GET') {
  const res = await fetch(`https://api.github.com${endpoint}`, {
    method, redirect: 'error', signal: AbortSignal.timeout(15000),
    headers: { Accept: 'application/vnd.github+json', Authorization: `Bearer ${bearer}`,
      'Content-Type': 'application/json', 'User-Agent': 'openclaw-native-github-app', 'X-GitHub-Api-Version': '2022-11-28' },
    ...(method === 'POST' ? { body: '{}' } : {}),
  });
  if (!res.ok) throw new Error(`GitHub ${method} ${endpoint.split('?')[0]} failed (${res.status})`);
  return res.json();
}

function installationMatches(inst, cfg) {
  return String(inst.id) === String(cfg.installation) && String(inst.app_id) === cfg.id &&
    inst.account?.type === 'Organization' && inst.account?.login?.toLowerCase() === OWNER.toLowerCase() && !inst.suspended_at;
}

async function findInstallation(cfg, jwt, api) {
  if (cfg.installation) {
    const inst = await api(`/app/installations/${cfg.installation}`, jwt);
    if (!installationMatches(inst, cfg)) throw new Error('installation identity mismatch');
    return cfg.installation;
  }
  const found = [];
  for (let page = 1; page <= 10; page++) {
    const list = await api(`/app/installations?per_page=100&page=${page}`, jwt);
    if (!Array.isArray(list)) throw new Error('invalid installation response');
    for (const inst of list) {
      if (inst.id && installationMatches(inst, { ...cfg, installation: String(inst.id) })) found.push(String(inst.id));
    }
    if (list.length < 100) break;
    if (page === 10) throw new Error('installation discovery limit exceeded');
  }
  if (found.length !== 1) throw new Error('expected exactly one organization installation');
  const inst = await api(`/app/installations/${found[0]}`, jwt);
  if (!installationMatches(inst, { ...cfg, installation: found[0] })) throw new Error('installation identity mismatch');
  return found[0];
}

async function assertRepository(repo, token, api) {
  if (!/^[A-Za-z0-9_.-]+\/[A-Za-z0-9_.-]+$/.test(repo) || repo.split('/')[0].toLowerCase() !== OWNER.toLowerCase()) throw new Error('invalid or unauthorized repository');
  for (let page = 1; page <= 10; page++) {
    const data = await api(`/installation/repositories?per_page=100&page=${page}`, token);
    if (!Array.isArray(data.repositories)) throw new Error('invalid repository response');
    if (data.repositories.some(x => x.full_name?.toLowerCase() === repo.toLowerCase())) return;
    if (data.repositories.length < 100) break;
  }
  throw new Error('installation does not have access to repository');
}

function loadCache(file) {
  try { return JSON.parse(secureRead(file)); } catch { return null; }
}

function saveCache(file, value) {
  const dir = path.dirname(file);
  fs.mkdirSync(dir, { recursive: true, mode: 0o700 });
  const st = fs.lstatSync(dir);
  if (!st.isDirectory() || st.uid !== process.getuid() || (st.mode & 0o7777) !== 0o700) throw new Error('insecure cache directory');
  const tmp = path.join(dir, `.${crypto.randomBytes(16).toString('hex')}.tmp`);
  let fd;
  try {
    fd = fs.openSync(tmp, fs.constants.O_WRONLY | fs.constants.O_CREAT | fs.constants.O_EXCL, 0o600);
    fs.writeFileSync(fd, JSON.stringify(value)); fs.closeSync(fd); fd = undefined;
    fs.renameSync(tmp, file);
  } finally { if (fd !== undefined) fs.closeSync(fd); try { fs.unlinkSync(tmp); } catch {} }
}

// Dependency injection is for fixture tests. The CLI never accepts an API URL,
// key path, role identity, or installation ID from the environment.
export async function authenticate(role, options = {}, deps = {}) {
  const cfg = roleConfig(role, deps.home);
  const now = deps.now ?? Date.now();
  const read = deps.readKey ?? secureRead;
  const api = deps.api ?? request;
  let pem;
  try { pem = read(cfg.keyPath); } catch { throw new Error('private key unavailable or owner/mode is not 0600'); }
  let keyFingerprint, jwt;
  try { keyFingerprint = fingerprint(pem); jwt = signAppJwt(cfg.id, pem, now); }
  catch { throw new Error('invalid private key'); }
  if (options.expectedFingerprint && options.expectedFingerprint !== keyFingerprint) throw new Error('public key fingerprint mismatch');
  const app = await api('/app', jwt);
  if (String(app.id) !== cfg.id || app.slug !== cfg.slug) throw new Error('App identity mismatch');
  const installation = await findInstallation(cfg, jwt, api);
  const metadata = { role, appId: cfg.id, slug: cfg.slug, login: `${cfg.slug}[bot]`, installationId: installation, account: OWNER, fingerprint: keyFingerprint };
  if (!options.mint) return { metadata };
  const cached = (deps.loadCache ?? loadCache)(cfg.cachePath);
  let token;
  if (cached?.appId === cfg.id && cached.installationId === installation && cached.fingerprint === keyFingerprint &&
      typeof cached.token === 'string' && cached.token && Date.parse(cached.expiresAt) > now + 300000) token = cached.token;
  else {
    const access = await api(`/app/installations/${installation}/access_tokens`, jwt, 'POST');
    if (typeof access.token !== 'string' || !access.token || !(Date.parse(access.expires_at) > now + 300000)) throw new Error('invalid installation token response');
    token = access.token;
    (deps.saveCache ?? saveCache)(cfg.cachePath, { appId: cfg.id, installationId: installation, fingerprint: keyFingerprint, token, expiresAt: access.expires_at });
  }
  if (options.repo) await assertRepository(options.repo, token, api);
  return { metadata, token };
}

async function main() {
  const args = process.argv.slice(2);
  const role = args.shift();
  const options = {};
  while (args.length) {
    const arg = args.shift();
    if (arg === '--mint') options.mint = true;
    else if (arg === '--repo' && args.length) options.repo = args.shift();
    else if (arg === '--fingerprint' && args.length) options.expectedFingerprint = args.shift();
    else throw new Error('usage: native-github-app.mjs ROLE [--mint] [--repo OWNER/REPO] [--fingerprint SHA256:...]');
  }
  if (options.repo && !options.mint) throw new Error('--repo requires --mint');
  const result = await authenticate(role, options);
  process.stdout.write(options.mint ? `${result.token}\n` : `${JSON.stringify(result.metadata)}\n`);
}
if (process.argv[1] && import.meta.url === pathToFileURL(path.resolve(process.argv[1])).href) {
  main().catch(() => { console.error('GitHub App authentication failed; check role, key mode, identity and installation access'); process.exitCode = 1; });
}
