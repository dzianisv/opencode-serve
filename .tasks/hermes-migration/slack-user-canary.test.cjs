const assert = require('node:assert/strict');
const { readFileSync } = require('node:fs');
const { randomUUID } = require('node:crypto');
const { test } = require('node:test');
const vm = require('node:vm');

const source = readFileSync(__dirname + '/slack-user-canary.js', 'utf8');
const nonce = 'migration-slack-unit-test01';

function fixture(overrides = {}) {
  const calls = [];
  const window = { __migrationSlackReadiness: { state: 'complete',
    agents: [{ account_id: 'software-engineer', id: 'BOT_USER', bot_id: 'BOT_ID', deleted: false }],
    dm_routes: [{ account_id: 'software-engineer', channel_id: 'DM_ID', is_im: true, peer_matches: true, bot_active: true }],
  } };
  const responses = {
    'auth.test': { ok: true, team_id: 'T0AAEBU7831', user_id: 'U0ABQ4MC1NC' },
    'users.info': { ok: true, user: { is_bot: false } },
    'conversations.info': { ok: true, channel: { is_im: true, user: 'BOT_USER' } },
    'chat.postMessage': { ok: true, channel: 'DM_ID', ts: '100.1', message: { user: 'U0ABQ4MC1NC' } },
    'conversations.history': { ok: true, messages: [
      { user: 'OTHER', ts: '101.1', text: 'unrelated-private-message' },
      { user: 'BOT_USER', ts: '102.1', text: nonce },
    ] },
    'conversations.replies': { ok: true, messages: [
      { user: 'BOT_USER', ts: '102.1', text: nonce, thread_ts: '100.1' },
    ] }, ...overrides,
  };
  const context = vm.createContext({ window, location: { origin: 'https://app.slack.com' },
    localStorage: { getItem: () => JSON.stringify({ teams: { T0AAEBU7831: { token: 'xoxc-FAKE-UNIT-TEST-ONLY' } } }) },
    URLSearchParams, Date, Map, crypto: { randomUUID },
    fetch: async (url, options) => {
      const method = url.split('/').at(-1);
      calls.push({ method, body: options.body });
      if (!responses[method]) throw new Error('unexpected_mock_request');
      return { json: async () => responses[method] };
    },
  });
  return { window, calls, run: vm.runInContext('(' + source + ')', context) };
}

async function settle() { await new Promise(setImmediate); }

test('prepare authenticates the real user and DM without any POST message', async () => {
  const f = fixture();
  f.run('prepare', 'software-engineer', nonce);
  await settle();
  assert.equal(f.window.__migrationSlackCanaries[nonce].state, 'prepared');
  assert.deepEqual(f.calls.map(c => c.method), ['auth.test', 'users.info', 'conversations.info']);
});

test('send requires a separately prepared nonce', () => {
  const f = fixture();
  assert.equal(f.run('send-authorized', 'software-engineer', nonce).error, 'prepare_same_nonce_first');
  assert.equal(f.calls.length, 0);
});

test('wrong workspace, bot user, and wrong DM fail before a message request', async () => {
  for (const overrides of [
    { 'auth.test': { ok: true, team_id: 'WRONG', user_id: 'U0ABQ4MC1NC' } },
    { 'users.info': { ok: true, user: { is_bot: true } } },
    { 'conversations.info': { ok: true, channel: { is_im: true, user: 'WRONG' } } },
  ]) {
    const f = fixture(overrides);
    f.run('prepare', 'software-engineer', nonce);
    await settle();
    assert.equal(f.window.__migrationSlackCanaries[nonce].state, 'failed');
    assert.equal(f.calls.some(c => c.method === 'chat.postMessage'), false);
  }
});

test('mock-only explicit send uses a real-user result and cannot resend', async () => {
  const f = fixture();
  f.run('prepare', 'software-engineer', nonce);
  await settle();
  f.run('send-authorized', 'software-engineer', nonce);
  await settle();
  assert.equal(f.window.__migrationSlackCanaries[nonce].state, 'waiting-for-reply');
  assert.equal(f.run('send-authorized', 'software-engineer', nonce).state, 'already-sent-no-repeat');
  assert.equal(f.calls.filter(c => c.method === 'chat.postMessage').length, 1);
});

test('uncertain mock send blocks resend, including after prepare', async () => {
  const f = fixture({ 'chat.postMessage': { ok: false, error: 'mock_failure' } });
  f.run('prepare', 'software-engineer', nonce);
  await settle();
  f.run('send-authorized', 'software-engineer', nonce);
  await settle();
  assert.equal(f.run('prepare', 'software-engineer', nonce).error, 'prior_send_uncertain_do_not_resend');
  assert.equal(f.run('send-authorized', 'software-engineer', nonce).error, 'prior_send_uncertain_do_not_resend');
});

test('read returns only fresh nonce-bearing replies from the expected bot', async () => {
  const f = fixture();
  f.run('prepare', 'software-engineer', nonce);
  await settle();
  f.run('send-authorized', 'software-engineer', nonce);
  await settle();
  f.run('read', 'software-engineer', nonce);
  await settle();
  const state = f.window.__migrationSlackCanaries[nonce];
  assert.equal(state.state, 'correlated-reply-received');
  assert.equal(state.replies.length, 1);
  assert.equal(JSON.stringify(state).includes('unrelated-private-message'), false);
});

test('request-thread failures without nonce are retained, unrelated history is not', async () => {
  const f = fixture({
    'conversations.history': { ok: true, messages: [{ user: 'BOT_USER', ts: '101.1', text: 'unrelated-private-message' }] },
    'conversations.replies': { ok: true, messages: [{ user: 'BOT_USER', ts: '102.1', thread_ts: '100.1', text: 'Working…' }] },
  });
  f.run('prepare', 'software-engineer', nonce);
  await settle();
  f.run('send-authorized', 'software-engineer', nonce);
  await settle();
  f.run('read', 'software-engineer', nonce);
  await settle();
  const state = f.window.__migrationSlackCanaries[nonce];
  assert.equal(state.state, 'thread-reply-without-nonce');
  assert.equal(state.replies[0].text, 'Working…');
  assert.equal(state.replies[0].contains_nonce, false);
  assert.equal(JSON.stringify(state).includes('unrelated-private-message'), false);
});

test('channel sends require already-verified real-user and bot membership', () => {
  const f = fixture();
  assert.equal(f.run('prepare', 'software-engineer', nonce, 'CHANNEL_ID').error, 'no_verified_existing_channel_membership');
  assert.equal(f.calls.length, 0);
});

test('mock channel path rechecks membership and mentions only the intended bot', async () => {
  const f = fixture({
    'conversations.info': { ok: true, channel: { is_im: false, is_archived: false } },
    'conversations.members': { ok: true, members: ['BOT_USER', 'U0ABQ4MC1NC'] },
  });
  f.window.__migrationSlackExistingChannels = { candidate_memberships: [{ id: 'CHANNEL_ID',
    real_user_is_member: true, bot_members: [{ account_id: 'software-engineer', bot_user_id: 'BOT_USER' }] }] };
  f.run('prepare', 'software-engineer', nonce, 'CHANNEL_ID');
  await settle();
  assert.equal(f.window.__migrationSlackCanaries[nonce].state, 'prepared');
  f.run('send-authorized', 'software-engineer', nonce, 'CHANNEL_ID');
  await settle();
  const post = f.calls.find(call => call.method === 'chat.postMessage');
  assert.equal(post.body.get('channel'), 'CHANNEL_ID');
  assert.equal(post.body.get('text').startsWith('<@BOT_USER> Connectivity check only.'), true);
  assert.equal(post.body.get('text').includes('@channel'), false);
  assert.equal(f.run('prepare', 'software-engineer', nonce).error, 'nonce_reused_for_different_route');
});
