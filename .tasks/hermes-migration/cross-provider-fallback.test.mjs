import test from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { homedir } from 'node:os';
import { join } from 'node:path';

const stage = join(homedir(), '.local/state/hermes-migration/cross-provider-fallback-20261115-v3/patched');
const admissionPath = join(stage, 'run-admission-BcQNsx3J.mjs');
let source = await readFile(admissionPath, 'utf8');
source = source.replace('import { t as AgentHarnessPreflightError } from "./errors-BAipjK5G.mjs";', 'class AgentHarnessPreflightError extends Error {}');
source = source.replace('import { n as resolvePreparedSandboxRuntimeStatus } from "./runtime-status-Cdg7npfe.mjs";', 'function resolvePreparedSandboxRuntimeStatus() { return {}; }');
source = source.replace('await import("./inference-binding.runtime.js")', '({ acquireCronInferenceAuthorization: globalThis.__migrationAcquire })');
const moduleUrl = `data:text/javascript;base64,${Buffer.from(source).toString('base64')}`;
const { i: prepare } = await import(moduleUrl);

function fixture() {
  let revoked = false;
  let disposed = false;
  const auth = {
    assertCurrent() { if (revoked) throw new Error('original authorization replaced'); },
    async revalidate() { this.assertCurrent(); },
    dispose() { disposed = true; },
  };
  globalThis.__migrationAcquire = async () => auth;
  return {
    binding: { provider: 'opencode-go', profileId: 'opencode-go:default', authRequirement: 'api_key', source: 'user' },
    revoke() { revoked = true; },
    get disposed() { return disposed; },
  };
}

test('same provider retains bound account, route and identity', async () => {
  const f = fixture(); const owner = await prepare({ binding: f.binding });
  owner.assertCandidate('opencode-go', false, false);
  const selected = owner.forCandidate('opencode-go', false);
  assert.equal(selected.authProfileId, 'opencode-go:default');
  assert.equal(selected.authProfileBinding.authRequirement, 'api_key');
  assert.equal(selected.allowAuthProfileFallback, false);
  selected.onSuccessfulAuthProfile('opencode-go:default');
  assert.throws(() => selected.onSuccessfulAuthProfile('opencode-go:other'), /account changed/);
  assert.equal(await owner.resolveCliAuthProfile(async selected => selected.authProfileId, 'opencode-go', false), 'opencode-go:default');
  await assert.rejects(owner.resolveCliAuthProfile(async () => 'opencode-go:other', 'opencode-go', false), /incompatible/);
  owner.dispose(); assert.equal(f.disposed, true);
});

test('replaced same-provider authorization remains refused, including a same-provider fallback', async () => {
  const f = fixture(); const owner = await prepare({ binding: f.binding }); f.revoke();
  assert.throws(() => owner.assertCandidate('opencode-go', false, false), /replaced/);
  assert.throws(() => owner.assertCandidate('opencode-go', false, true), /replaced/);
  assert.throws(() => owner.forCandidate('opencode-go', true).authProfileBinding.assertCurrent(), /replaced/);
});

test('validated cross-provider fallback uses normal live auth without bound-profile bleed', async () => {
  const f = fixture(); const owner = await prepare({ binding: f.binding });
  owner.assertCandidate('openrouter', false, true);
  const base = { authProfileId: 'opencode-go:default', authProfileBinding: { stale: true }, allowAuthProfileFallback: false, authProfileIdSource: 'user' };
  const selected = { ...base, ...owner.forCandidate('openrouter', true) };
  for (const key of ['authProfileId', 'authProfileBinding', 'allowAuthProfileFallback', 'authProfileIdSource', 'onSuccessfulAuthProfile']) assert.equal(selected[key], undefined, key);
  const observed = [];
  assert.equal(await owner.resolveCliAuthProfile(async arg => { observed.push(arg); return 'openrouter:ordinary'; }, 'openrouter', true), 'openrouter:ordinary');
  assert.deepEqual(observed, [undefined]);
});

test('Go quota failure advances only to configured OpenRouter candidate', async () => {
  const f = fixture(); const owner = await prepare({ binding: f.binding });
  const candidates = [
    { provider: 'opencode-go', fallback: false },
    { provider: 'openrouter', fallback: true },
  ];
  const attempts = [];
  let answer;
  for (const candidate of candidates) {
    owner.assertCandidate(candidate.provider, false, candidate.fallback);
    const auth = owner.forCandidate(candidate.provider, candidate.fallback);
    attempts.push(candidate.provider);
    if (candidate.provider === 'opencode-go') {
      assert.equal(auth.authProfileId, 'opencode-go:default');
      continue; // Simulated quota 429, never a live provider call.
    }
    assert.equal(auth.authProfileId, undefined);
    answer = 'GO_FALLBACK_CANARY_OK';
  }
  assert.deepEqual(attempts, ['opencode-go', 'openrouter']);
  assert.equal(answer, 'GO_FALLBACK_CANARY_OK');
});

test('different-provider primary is refused instead of bypassing ownership', async () => {
  const f = fixture(); const owner = await prepare({ binding: f.binding });
  assert.throws(() => owner.assertCandidate('openrouter', false, false), /incompatible/);
  assert.throws(() => owner.forCandidate('openrouter', false), /incompatible/);
  assert.throws(() => owner.forCandidate('openrouter', 'true'), /incompatible/);
  await assert.rejects(owner.resolveCliAuthProfile(async () => 'x', 'openrouter', false), /incompatible/);
});

test('both cron execution paths pass fallback provenance and isolate provider binding', async () => {
  const isolated = await readFile(join(stage, 'run-executor.runtime-A8Y7ZF-V.mjs'), 'utf8');
  const session = await readFile(join(stage, 'agent-runner-run-D5_C48CD.mjs'), 'utf8');
  assert.match(isolated, /assertCandidate\(providerOverride, cliExecution, runOptions\.isConfiguredFallback\)/);
  assert.match(isolated, /const candidateBinding = binding\?\.provider === providerOverride \? binding : void 0/);
  assert.match(isolated, /authProfileId: binding \? candidateBinding\?\.profileId : params\.liveSelection\.authProfileId/);
  assert.match(session, /\.\.\.candidateInferenceParams/);
  assert.match(session, /forCandidate\(provider, isConfiguredFallback\)\.authProfileId/);
  assert.match(session, /assertCandidate\(provider, runtime\.useCliExecution, runOptions\.isConfiguredFallback\)/);
});

test('only configured-fallback origin, not configured primary or cyber escalation, grants retry', async () => {
  const runner = await readFile(join(stage, 'model-fallback-runner-DC_EqCLW.mjs'), 'utf8');
  const entry = await readFile(join(stage, 'run-entry-CXtx3GaL.mjs'), 'utf8');
  assert.match(runner, /routeOrigin: candidate\.routeOrigin/);
  assert.match(entry, /isConfiguredFallback: runOptions\.forceFallbackRetry !== true && options\.modelRoutingProvenance\.routeOrigin === "configured-fallback"/);
  const eligible = (forceFallbackRetry, routeOrigin) => forceFallbackRetry !== true && routeOrigin === 'configured-fallback';
  assert.equal(eligible(false, 'configured-fallback'), true);
  assert.equal(eligible(false, 'configured-primary'), false);
  assert.equal(eligible(false, 'requested'), false);
  assert.equal(eligible(true, 'configured-fallback'), false);
});
