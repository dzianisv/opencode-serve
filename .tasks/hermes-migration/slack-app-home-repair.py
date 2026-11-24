"""Inspect/repair only existing apps' two messaging-tab booleans via manifest API.

Full manifests are backed up privately before update, never printed. Bitwarden is
the source of the existing configuration-token pair; refresh is persisted there.
"""
import argparse
import base64
import copy
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import urllib.parse
import urllib.request

parser = argparse.ArgumentParser()
parser.add_argument('--repair', action='store_true')
args = parser.parse_args()
ITEM_ID = '25bf6ed7-f443-4d21-b5c2-b49e00832dda'
APPS = {
    'corporate-lawyer': 'A0BNGAWG5PF', 'marketing-manager': 'A0AK4QBCH39',
    'product-lead-agentpod': 'A0C89NW13GT', 'product-lead-vibebrowser': 'A0ALEFSSFHN',
    'software-engineer': 'A0AKPQJGM44', 'support-engineer': 'A0ALEFNDLNL',
}
ROOT = Path(__file__).resolve().parent


def bw(*parts):
    result = subprocess.run(['bw', *parts, '--session', os.environ['BW_SESSION']], capture_output=True, text=True, timeout=45)
    if result.returncode:
        raise RuntimeError('bitwarden_operation_failed:' + parts[0])
    return result.stdout


def api(method, parameters, access=None):
    if method not in ('apps.manifest.export', 'apps.manifest.validate', 'apps.manifest.update', 'tooling.tokens.rotate'):
        raise ValueError('unsupported_method')
    if method == 'apps.manifest.update' and not args.repair:
        raise ValueError('repair_not_authorized')
    headers = {'Content-Type': 'application/x-www-form-urlencoded'}
    if access:
        headers['Authorization'] = 'Bearer ' + access
    request = urllib.request.Request('https://slack.com/api/' + method,
        data=urllib.parse.urlencode(parameters).encode(), headers=headers, method='POST')
    with urllib.request.urlopen(request, timeout=25) as response:
        return json.load(response)


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def without_toggles(manifest):
    result = copy.deepcopy(manifest)
    home = result.get('features', {}).get('app_home', {})
    home.pop('messages_tab_enabled', None)
    home.pop('messages_tab_read_only_enabled', None)
    # Slack materializes this documented disabled default when an absent
    # app_home object is first created. A true Home tab remains significant.
    if home.get('home_tab_enabled') is False:
        home.pop('home_tab_enabled')
    # Empty intermediate containers are semantically equivalent when both
    # fields were absent before. Never remove other features/home settings.
    if not home and 'features' in result:
        result['features'].pop('app_home', None)
    if result.get('features') == {}:
        result.pop('features')
    return result


item = json.loads(bw('get', 'item', ITEM_ID))
fields = {entry['name']: entry.get('value', '') for entry in item.get('fields', [])}
access = fields.get('SLACK_CONFIG_ACCESS_TOKEN', '')
probe = api('apps.manifest.export', {'app_id': APPS['product-lead-agentpod']}, access)
refresh_metadata = None
if not probe.get('ok') and probe.get('error') in ('invalid_auth', 'token_expired'):
    rotated = api('tooling.tokens.rotate', {'refresh_token': fields.get('SLACK_CONFIG_REFRESH_TOKEN', '')})
    if not rotated.get('ok'):
        print(json.dumps({'configuration_token_ready': False, 'export_error': probe.get('error'), 'refresh_error': rotated.get('error'), 'apps_modified': 0}))
        raise SystemExit(2)
    if rotated.get('team_id') != 'T0AAEBU7831':
        print(json.dumps({'configuration_token_ready': False, 'refresh_team_id': rotated.get('team_id'), 'error': 'wrong_workspace', 'apps_modified': 0}))
        raise SystemExit(2)
    for field in item.get('fields', []):
        if field['name'] == 'SLACK_CONFIG_ACCESS_TOKEN':
            field['value'] = rotated['token']
        elif field['name'] == 'SLACK_CONFIG_REFRESH_TOKEN':
            field['value'] = rotated['refresh_token']
    encoded = base64.b64encode(json.dumps(item).encode()).decode()
    saved = json.loads(bw('edit', 'item', ITEM_ID, encoded))
    if saved.get('id') != ITEM_ID:
        raise RuntimeError('configuration_token_vault_persistence_not_verified')
    access = rotated['token']
    refresh_metadata = {key: rotated.get(key) for key in ('team_id', 'user_id', 'iat', 'exp')}

run = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
backup_dir = Path.home() / '.local/state/slack-migration-manifests' / run
backup_dir.mkdir(parents=True, exist_ok=False, mode=0o700)
backup_dir.chmod(0o700)
evidence = {'configuration_token_ready': True, 'repair_authorized': args.repair,
            'token_refresh_metadata': refresh_metadata, 'backup_directory': str(backup_dir), 'apps': []}
for account, app_id in APPS.items():
    before_response = api('apps.manifest.export', {'app_id': app_id}, access)
    entry = {'account_id': account, 'app_id': app_id, 'export_ok': before_response.get('ok')}
    if not before_response.get('ok'):
        entry['error'] = before_response.get('error')
        evidence['apps'].append(entry)
        continue
    before = before_response['manifest']
    backup = backup_dir / (app_id + '-before.json')
    backup.write_text(json.dumps(before, indent=2) + '\n')
    backup.chmod(0o600)
    entry.update({'before_manifest_sha256': digest(before), 'before_app_home': before.get('features', {}).get('app_home'),
                  'bot_events': before.get('settings', {}).get('event_subscriptions', {}).get('bot_events'),
                  'socket_mode_enabled': before.get('settings', {}).get('socket_mode_enabled'), 'backup_file': str(backup)})
    if args.repair:
        candidate = copy.deepcopy(before)
        home = candidate.setdefault('features', {}).setdefault('app_home', {})
        home['messages_tab_enabled'] = True
        home['messages_tab_read_only_enabled'] = False
        if without_toggles(candidate) != without_toggles(before):
            raise RuntimeError('candidate_changes_unrelated_fields')
        if candidate != before:
            validation = api('apps.manifest.validate', {'app_id': app_id, 'manifest': json.dumps(candidate)}, access)
            entry['validate_ok'] = validation.get('ok')
            if not validation.get('ok'):
                entry['validate_error'] = validation.get('error')
                entry['validate_errors'] = validation.get('errors')
                evidence['apps'].append(entry)
                continue
            updated = api('apps.manifest.update', {'app_id': app_id, 'manifest': json.dumps(candidate)}, access)
            entry.update({'update_ok': updated.get('ok'), 'update_error': updated.get('error'), 'permissions_updated': updated.get('permissions_updated')})
        else:
            entry['update_skipped_already_correct'] = True
        readback = api('apps.manifest.export', {'app_id': app_id}, access)
        after = readback.get('manifest', {})
        entry.update({'readback_ok': readback.get('ok'), 'after_app_home': after.get('features', {}).get('app_home'),
                      'after_manifest_sha256': digest(after), 'all_other_fields_semantically_preserved': without_toggles(after) == without_toggles(before),
                      'oauth_config_exactly_preserved': before.get('oauth_config') == after.get('oauth_config'),
                      'event_subscriptions_exactly_preserved': before.get('settings', {}).get('event_subscriptions') == after.get('settings', {}).get('event_subscriptions'),
                      'home_tab_disabled_default_materialized': 'home_tab_enabled' not in before.get('features', {}).get('app_home', {}) and after.get('features', {}).get('app_home', {}).get('home_tab_enabled') is False})
        after_file = backup_dir / (app_id + '-after.json')
        after_file.write_text(json.dumps(after, indent=2) + '\n')
        after_file.chmod(0o600)
        if not entry['all_other_fields_semantically_preserved']:
            evidence['apps'].append(entry)
            (ROOT / 'slack-app-home-repair.json').write_text(json.dumps(evidence, indent=2) + '\n')
            raise RuntimeError('unexpected_manifest_readback_difference')
    evidence['apps'].append(entry)
    (ROOT / ('slack-app-home-repair.json' if args.repair else 'slack-app-home-inspection.json')).write_text(json.dumps(evidence, indent=2) + '\n')
print(json.dumps(evidence))
