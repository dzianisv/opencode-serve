() => {
  const key = '__migrationSlackReadiness';
  if (window[key]?.state === 'running') return { state: 'already-running' };
  window[key] = { state: 'running', messages_read: 0, messages_sent: 0 };
  (async () => {
    const teamId = 'T0AAEBU7831';
    if (location.origin !== 'https://app.slack.com') throw new Error('wrong_origin');
    const cfg = JSON.parse(localStorage.getItem('localConfig_v2') || '{}');
    const team = cfg.teams?.[teamId];
    if (!team?.token || !/^xox[pc]-/.test(team.token)) throw new Error('no_existing_user_token');
    const allowed = new Set(['auth.test', 'users.info', 'users.list', 'conversations.list', 'conversations.info']);
    const api = async (method, args = {}) => {
      if (!allowed.has(method)) throw new Error('read_only_method_required');
      const response = await fetch('/api/' + method, {
        method: 'POST', credentials: 'include',
        body: new URLSearchParams({ token: team.token, ...args }),
      });
      const data = await response.json();
      if (!data.ok) throw new Error(method + ':' + (data.error || 'api_error'));
      return data;
    };
    const auth = await api('auth.test');
    if (auth.team_id !== teamId) throw new Error('wrong_workspace');
    const me = await api('users.info', { user: auth.user_id });
    if (me.user?.is_bot !== false) throw new Error('not_real_user');
    const roles = {
      U0BNKQD1JP4: 'corporate-lawyer',
      U0AK4RYDHJT: 'marketing-manager',
      U0C9ABK06JC: 'product-lead-agentpod',
      U0AKYF1BQF6: 'product-lead-vibebrowser',
      U0AK4QJ90QP: 'software-engineer',
      U0AKE0SAWH1: 'support-engineer',
    };
    const wanted = /agentpod|vibebrowser|corporate.?lawyer|marketing.?manager|product.?lead|software.?engineer|support.?engineer/i;
    const users = [];
    let cursor = '';
    let pages = 0;
    do {
      const data = await api('users.list', { limit: '200', cursor });
      users.push(...(data.members || []).filter(u => roles[u.id]).map(u => ({
        account_id: roles[u.id], id: u.id, name: u.name, real_name: u.real_name,
        display_name: u.profile?.display_name, is_bot: u.is_bot,
        deleted: u.deleted, bot_id: u.profile?.bot_id, api_app_id: u.profile?.api_app_id,
      })));
      cursor = data.response_metadata?.next_cursor || '';
      pages++;
    } while (cursor && pages < 10);
    const result = {
      state: 'users-resolved', checked_at: new Date().toISOString(),
      workspace: { team_id: auth.team_id, team: auth.team, url: auth.url },
      real_user: { id: auth.user_id, name: auth.user, is_bot: me.user.is_bot },
      user_pages: pages, user_list_complete: !cursor, agents: users,
      messages_read: 0, messages_sent: 0,
    };
    window[key] = result;
    const matchedIds = new Set(users.map(u => u.id));
    const conversations = [];
    cursor = '';
    pages = 0;
    try {
      do {
        const data = await api('conversations.list', { types: 'im,public_channel,private_channel', exclude_archived: 'true', limit: '200', cursor });
        conversations.push(...(data.channels || []).filter(c =>
          matchedIds.has(c.user) || (!c.is_im && wanted.test(c.name || ''))
        ).map(c => ({ id: c.id, name: c.name, user: c.user, is_im: c.is_im,
          is_private: c.is_private, is_member: c.is_member })));
        cursor = data.response_metadata?.next_cursor || '';
        pages++;
      } while (cursor && pages < 10);
      result.conversation_pages = pages;
      result.conversation_list_complete = !cursor;
      result.conversations = conversations;
      result.dm_routes = [];
      for (const agent of users) {
        const dm = conversations.find(c => c.is_im && c.user === agent.id);
        if (!dm) {
          result.dm_routes.push({ account_id: agent.account_id, error: 'no_existing_dm' });
          continue;
        }
        const data = await api('conversations.info', { channel: dm.id });
        result.dm_routes.push({ account_id: agent.account_id, channel_id: dm.id,
          bot_user_id: agent.id, is_im: data.channel?.is_im,
          peer_matches: data.channel?.user === agent.id,
          bot_active: agent.deleted === false && agent.is_bot === true });
      }
    } catch (error) {
      result.conversations_error = error.message;
    }
    result.state = 'complete';
    return result;
  })().then(result => { window[key] = result; }).catch(error => {
    window[key] = { state: 'failed', error: error.message, messages_read: 0, messages_sent: 0 };
  });
  return { state: 'started', result_key: key, messages_sent: 0 };
}
