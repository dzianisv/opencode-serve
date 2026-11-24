(action = 'prepare', accountId = '', nonce = '', channelId = '') => {
  if (!['prepare', 'send-authorized', 'read'].includes(action)) return { error: 'unsupported_action' };
  if (!/^migration-slack-[A-Za-z0-9_-]{6,100}$/.test(nonce)) return { error: 'invalid_nonce' };
  const discovery = window.__migrationSlackReadiness;
  if (discovery?.state !== 'complete') return { error: 'run_readonly_discovery_first' };
  const agent = discovery.agents.find(a => a.account_id === accountId);
  let route = discovery.dm_routes?.find(r => r.account_id === accountId);
  if (channelId) {
    const candidate = window.__migrationSlackExistingChannels?.candidate_memberships?.find(c => c.id === channelId);
    if (!candidate?.real_user_is_member || candidate.is_archived || candidate.is_read_only || candidate.is_frozen
      || !candidate.bot_members?.some(b => b.account_id === accountId && b.bot_user_id === agent?.id)) return { error: 'no_verified_existing_channel_membership' };
    route = { channel_id: channelId, kind: 'channel', bot_active: agent?.deleted === false };
  }
  if (!agent || !route?.bot_active || (!channelId && (!route.is_im || !route.peer_matches))) return { error: 'no_verified_active_route' };
  const checks = window.__migrationSlackCanaries ||= {};
  const previous = checks[nonce];
  if (previous && previous.account_id !== accountId) return { error: 'nonce_reused_for_different_agent' };
  if (previous && previous.channel_id !== route.channel_id) return { error: 'nonce_reused_for_different_route' };
  if (previous?.do_not_resend && !previous.outgoing) return { error: 'prior_send_uncertain_do_not_resend', nonce };
  if (previous?.state === 'running') return { state: 'already-running', nonce };
  if (action === 'send-authorized' && previous?.outgoing) return { state: 'already-sent-no-repeat', nonce, outgoing: previous.outgoing };
  if (action === 'send-authorized' && previous?.state !== 'prepared') return { error: 'prepare_same_nonce_first' };
  if (action === 'read' && !previous?.outgoing) return { error: 'no_recorded_real_user_message' };
  const state = checks[nonce] = { ...previous, state: 'running', action, account_id: accountId, nonce,
    channel_id: route.channel_id, bot_user_id: agent.id, bot_id: agent.bot_id };
  (async () => {
    if (location.origin !== 'https://app.slack.com') throw new Error('wrong_origin');
    const cfg = JSON.parse(localStorage.getItem('localConfig_v2') || '{}');
    const token = cfg.teams?.T0AAEBU7831?.token;
    if (!token || !/^xox[pc]-/.test(token)) throw new Error('existing_user_token_required');
    const api = async (method, args = {}) => {
      const allowed = ['auth.test', 'users.info', 'conversations.info', 'conversations.members', 'conversations.history', 'conversations.replies'];
      if (method === 'chat.postMessage' && action !== 'send-authorized') throw new Error('send_not_authorized');
      if (method !== 'chat.postMessage' && !allowed.includes(method)) throw new Error('method_not_allowed');
      const response = await fetch('/api/' + method, { method: 'POST', credentials: 'include',
        body: new URLSearchParams({ token, ...args }) });
      const data = await response.json();
      if (!data.ok) {
        state.api_failure = { method, http_status: response.status, slack_error: data.error };
        throw new Error(method + ':' + (data.error || 'api_error'));
      }
      return data;
    };
    const auth = await api('auth.test');
    if (auth.team_id !== 'T0AAEBU7831' || auth.user_id !== 'U0ABQ4MC1NC' || auth.bot_id) throw new Error('wrong_real_user_or_workspace');
    const user = await api('users.info', { user: auth.user_id });
    if (user.user?.is_bot !== false) throw new Error('not_real_user');
    const info = await api('conversations.info', { channel: route.channel_id });
    if (channelId) {
      if (info.channel?.is_im || info.channel?.is_archived || info.channel?.is_read_only || info.channel?.is_frozen) throw new Error('channel_not_writable');
      const members = await api('conversations.members', { channel: channelId, limit: '200' });
      if (!members.members?.includes(auth.user_id) || !members.members?.includes(agent.id)) throw new Error('existing_channel_membership_required');
    } else if (!info.channel?.is_im || info.channel.user !== agent.id) throw new Error('wrong_dm_peer');
    state.real_user_id = auth.user_id;
    state.checked_at = new Date().toISOString();
    if (action === 'prepare') {
      state.state = state.outgoing ? 'waiting-for-reply' : 'prepared';
      state.messages_sent = state.outgoing ? 1 : 0;
      return;
    }
    if (action === 'send-authorized') {
      const text = `${channelId ? `<@${agent.id}> ` : ''}Connectivity check only. Reply exactly with ${nonce}. Do not use tools, schedule work, change files, or contact anyone.`;
      // A failed/unknown POST is never retried automatically: it may already exist.
      state.state = 'send-attempted';
      state.client_msg_id = crypto.randomUUID();
      state.attempted_request = { user: auth.user_id, channel_id: route.channel_id,
        client_msg_id: state.client_msg_id, text, unfurl_links: false, unfurl_media: false };
      const sent = await api('chat.postMessage', { channel: route.channel_id, text,
        client_msg_id: state.client_msg_id, unfurl_links: 'false', unfurl_media: 'false' });
      state.outgoing = { user: sent.message?.user, ts: sent.ts, text, channel_id: sent.channel };
      state.messages_sent = 1;
      if (sent.message?.user !== auth.user_id || sent.message?.bot_id) throw new Error('outbound_not_real_user');
      state.state = 'waiting-for-reply';
      return;
    }
    const history = await api('conversations.history', { channel: route.channel_id,
      oldest: state.outgoing.ts, inclusive: 'false', limit: '100' });
    const thread = await api('conversations.replies', { channel: route.channel_id,
      ts: state.outgoing.ts, limit: '100' });
    const fromExpectedBot = m => (m.user === agent.id || m.bot_id === agent.bot_id)
      && Number(m.ts) > Number(state.outgoing.ts) && typeof m.text === 'string';
    const historyReplies = (history.messages || []).filter(m => fromExpectedBot(m)
      && (m.text.includes(nonce) || m.thread_ts === state.outgoing.ts));
    // The explicit request thread is correlated even when a failure/Working reply
    // omits the nonce. Never expose unrelated top-level history bodies.
    const threadReplies = (thread.messages || []).filter(fromExpectedBot);
    const replies = [...historyReplies, ...threadReplies];
    state.replies = [...new Map(replies.map(m => [m.ts, { user: m.user, bot_id: m.bot_id,
      ts: m.ts, thread_ts: m.thread_ts, edited_ts: m.edited?.ts, text: m.text,
      contains_nonce: m.text.includes(nonce), correlation: m.thread_ts === state.outgoing.ts
        || threadReplies.some(t => t.ts === m.ts) ? 'request-thread' : 'fresh-nonce' }])).values()];
    state.read_more_available = Boolean(history.has_more || thread.has_more);
    state.state = state.replies.some(m => m.contains_nonce)
      ? 'correlated-reply-received' : state.replies.length ? 'thread-reply-without-nonce' : 'waiting-for-reply';
  })().catch(error => { state.state = 'failed'; state.error = error.message;
    state.do_not_resend = action === 'send-authorized'; });
  return { state: 'started', action, account_id: accountId, nonce,
    result_expression: `window.__migrationSlackCanaries[${JSON.stringify(nonce)}]` };
}
