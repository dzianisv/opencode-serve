"""Run via SSH stdin. Read-only Slack credential/identity readiness, never sends."""
import concurrent.futures
import json
import re
import shlex
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path('/home/engineer/.openclaw')
config = json.loads((ROOT / 'openclaw.json').read_text())
env = {}
for line in (ROOT / '.env').read_text().splitlines():
    match = re.match(r'^(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*)$', line.strip())
    if match and 'SLACK' in match.group(1).upper():
        parts = shlex.split(match.group(2))
        env[match.group(1)] = parts[0] if parts else ''


def resolve(value):
    if not isinstance(value, str):
        return ''
    match = re.fullmatch(r'\$\{([A-Za-z_][A-Za-z0-9_]*)\}', value)
    return env.get(match.group(1), '') if match else value


def api(token, method, args=None):
    if method not in ('auth.test', 'users.info'):
        raise ValueError('read_only_method_required')
    request = urllib.request.Request(
        'https://slack.com/api/' + method,
        data=urllib.parse.urlencode(args or {}).encode(),
        headers={'Authorization': 'Bearer ' + token}, method='POST',
    )
    with urllib.request.urlopen(request, timeout=20) as response:
        return json.load(response), response.status, response.headers.get('x-oauth-scopes', '')


def check(pair):
    account_id, account = pair
    token = resolve(account.get('botToken'))
    result = {'account_id': account_id, 'configured_enabled': account.get('enabled', True),
              'bot_token_present': bool(token), 'app_token_present': bool(resolve(account.get('appToken'))),
              'user_token_key_names': [key for key in account if re.search(r'user.*token|token.*user', key, re.I)],
              'messages_sent': 0}
    if not token:
        return result
    try:
        auth, http, scopes = api(token, 'auth.test')
        result.update({'auth_http': http, 'auth_ok': auth.get('ok'), 'auth_error': auth.get('error'),
                       'team_id': auth.get('team_id'), 'team': auth.get('team'),
                       'user_id': auth.get('user_id'), 'bot_id': auth.get('bot_id'),
                       'auth_user': auth.get('user'),
                       'scope_chat_write': 'chat:write' in scopes.split(','),
                       'scope_im_history': 'im:history' in scopes.split(','),
                       'scope_app_mentions_read': 'app_mentions:read' in scopes.split(',')})
        if auth.get('ok'):
            info, _, _ = api(token, 'users.info', {'user': auth['user_id']})
            user = info.get('user', {})
            profile = user.get('profile', {})
            result['bot_profile'] = {'info_ok': info.get('ok'), 'is_bot': user.get('is_bot'),
                                     'deleted': user.get('deleted'), 'name': user.get('name'),
                                     'real_name': profile.get('real_name'), 'api_app_id': profile.get('api_app_id')}
    except Exception as error:
        result['request_error_type'] = type(error).__name__
    return result


with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
    results = list(pool.map(check, config.get('channels', {}).get('slack', {}).get('accounts', {}).items()))
print(json.dumps({'source': 'deployed OpenClaw Slack accounts; read-only auth.test/users.info',
                  'slack_env_key_names_only': list(env), 'accounts': results,
                  'messages_sent': 0, 'channel_message_bodies_read': 0}))
