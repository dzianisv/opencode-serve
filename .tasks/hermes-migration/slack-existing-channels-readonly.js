() => {
  window.__migrationSlackExistingChannels = { state: 'running' };
  (async () => {
    const discovery = window.__migrationSlackReadiness;
    if (discovery?.state !== 'complete') throw new Error('discovery_required');
    const cfg = JSON.parse(localStorage.getItem('localConfig_v2') || '{}');
    const token = cfg.teams?.T0AAEBU7831?.token;
    const api = async (method, args = {}) => {
      if (!['auth.test', 'users.conversations', 'conversations.list', 'conversations.members', 'conversations.info'].includes(method)) throw new Error('read_only_only');
      const response = await fetch('/api/' + method, { method: 'POST', credentials: 'include', body: new URLSearchParams({ token, ...args }) });
      const data = await response.json();
      if (!data.ok) throw new Error(method + ':' + data.error);
      return data;
    };
    const auth = await api('auth.test');
    if (auth.team_id !== 'T0AAEBU7831' || auth.user_id !== 'U0ABQ4MC1NC') throw new Error('wrong_user_or_workspace');
    const listed = await api('conversations.list', { types: 'public_channel', exclude_archived: 'true', limit: '200' });
    const channels = (listed.channels || []).filter(c => c.is_general || ['general', 'agentpod', 'vibebrowser'].includes(c.name));
    const memberships = [];
    for (const channel of channels) {
      let members = [], cursor = '';
      do {
        const page = await api('conversations.members', { channel: channel.id, limit: '200', cursor });
        members.push(...(page.members || []));
        cursor = page.response_metadata?.next_cursor || '';
      } while (cursor);
      const info = await api('conversations.info', { channel: channel.id });
      const c = info.channel || {};
      memberships.push({ id: channel.id, name: channel.name, is_general: channel.is_general,
        real_user_is_member: members.includes(auth.user_id), is_archived: c.is_archived,
        is_read_only: c.is_read_only, is_frozen: c.is_frozen,
        bot_members: discovery.agents.filter(a => members.includes(a.id)).map(a => ({ account_id: a.account_id, bot_user_id: a.id })) });
    }
    const botChannels = [];
    for (const agent of discovery.agents) {
      try {
        const page = await api('users.conversations', { user: agent.id, types: 'public_channel', exclude_archived: 'true', limit: '200' });
        botChannels.push({ account_id: agent.account_id, channels: (page.channels || []).map(c => ({ id: c.id, name: c.name })), list_complete: !page.response_metadata?.next_cursor });
      } catch (error) {
        botChannels.push({ account_id: agent.account_id, error: error.message });
      }
    }
    return { state: 'complete', checked_at: new Date().toISOString(), workspace_id: auth.team_id,
      real_user_id: auth.user_id, candidate_memberships: memberships, bot_public_channels: botChannels,
      channel_list_complete: !listed.response_metadata?.next_cursor, messages_sent: 0 };
  })().then(value => { window.__migrationSlackExistingChannels = value; }).catch(error => {
    window.__migrationSlackExistingChannels = { state: 'failed', error: error.message };
  });
  return { state: 'started' };
}
