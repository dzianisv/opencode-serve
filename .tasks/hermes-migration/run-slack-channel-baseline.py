"""Authorized diagnostic only: one real-user nonce per validated DM, max two bots.

Never retries a message POST. Credentials stay in browser/existing relay environment.
"""
import argparse
import concurrent.futures
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import threading
import time
import uuid

ROOT = Path(__file__).resolve().parent
parser = argparse.ArgumentParser()
parser.add_argument('--page-id', required=True)
parser.add_argument('--deadline', type=int, default=180)
parser.add_argument('--route', choices=['dm', 'channel'], default='dm')
parser.add_argument('--output-prefix', default='slack-channel-test')
parser.add_argument('--resume-existing', action='store_true', help='Read known outgoing messages; send only records with no prior send dispatch.')
parser.add_argument('--cli-socket', help='Retained bundled CLI task session; avoids cross-session tab ownership loss.')
parser.add_argument('--accounts', default='', help='Comma-separated validated accounts to test; omitted means all six.')
args = parser.parse_args()
if not re.fullmatch(r'[a-z0-9-]+', args.output_prefix):
    raise SystemExit('Unsafe output prefix.')
relay = os.environ.get('VIBE_RELAY_URL', '')
if not relay and not args.cli_socket:
    raise SystemExit('Existing relay URL or retained task CLI socket required.')
output = ROOT / (args.output_prefix + '.json')
report = ROOT / (args.output_prefix + '-report.md')
if output.exists() and not args.resume_existing:
    raise SystemExit('Existing baseline evidence found; refusing a new send run.')
if args.resume_existing and not output.exists():
    raise SystemExit('No existing evidence to resume.')
helper = (ROOT / 'slack-user-canary.js').read_text()
lock = threading.Lock()


def now():
    return datetime.now(timezone.utc).isoformat()


def sanitize(value):
    raw = json.dumps(value, ensure_ascii=False)
    if relay:
        raw = raw.replace(relay, '<REDACTED_RELAY>')
    raw = re.sub(r'xox[bpcsa]-[A-Za-z0-9-]{12,}', '<REDACTED_SLACK_CREDENTIAL>', raw)
    return json.loads(raw)


evidence = {'kind': 'early-diagnostic-baseline-not-final-post-restart-proof', 'started_at': now(),
            'task_page_id': args.page_id, 'workspace_id': 'T0AAEBU7831',
            'real_user_id': 'U0ABQ4MC1NC', 'max_concurrent_bots': 2,
            'route_kind': args.route, 'authorized_one_send_per_account': True, 'accounts': []}
if args.resume_existing:
    evidence = json.loads(output.read_text())
    if evidence.get('route_kind') != args.route or evidence.get('workspace_id') != 'T0AAEBU7831' or evidence.get('real_user_id') != 'U0ABQ4MC1NC':
        raise SystemExit('Resume identity/route mismatch; no sends.')
    evidence.setdefault('resume_history', []).append({'at': now(), 'previous_page_id': evidence['task_page_id'], 'new_page_id': args.page_id})
    evidence['task_page_id'] = args.page_id


def save():
    with lock:
        output.write_text(json.dumps(sanitize(evidence), indent=2, ensure_ascii=False) + '\n')


def evaluate(fn):
    if args.cli_socket:
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as connection:
            connection.settimeout(65)
            connection.connect(args.cli_socket)
            connection.sendall((json.dumps({'action': 'evaluate', 'page_id': args.page_id, 'fn': fn}) + '\n').encode())
            received = b''
            while b'\n' not in received:
                chunk = connection.recv(65536)
                if not chunk:
                    raise RuntimeError('task_cli_session_closed')
                received += chunk
        result = json.loads(received.split(b'\n', 1)[0])
        if not result.get('ok'):
            raise RuntimeError(result.get('error', 'task_cli_failed'))
        return result.get('result')
    command = ['npx', '-y', '@vibebrowser/cli', '--remote', relay, '--page-id', args.page_id,
               '--json', '--timeout', '30000', 'evaluate', '--fn', fn]
    process = subprocess.run(command, capture_output=True, text=True, timeout=65)
    try:
        data = json.loads(process.stdout)
    except ValueError:
        raise RuntimeError('relay_cli_non_json_exit_' + str(process.returncode))
    if process.returncode or not data.get('ok'):
        raise RuntimeError(str(sanitize(data.get('error', 'relay_cli_failed'))))
    for entry in data.get('raw', {}).get('content', []):
        if entry.get('type') == 'text':
            result = json.loads(entry['text'])
            if result.get('success') is False:
                raise RuntimeError('page_evaluation_failed')
            return result.get('result')
    raise RuntimeError('missing_filtered_evaluation_result')


def dispatch(action, account, nonce, channel=''):
    return evaluate('() => (' + helper + ')(' + ','.join(map(json.dumps, [action, account, nonce, channel])) + ')')


def state(nonce):
    return evaluate('() => window.__migrationSlackCanaries?.[' + json.dumps(nonce) + '] || {}')


def await_action(nonce, timeout=45):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        result = state(nonce)
        if result.get('state') not in ('running', 'send-attempted'):
            return result
        time.sleep(1)
    raise RuntimeError('page_action_still_running_no_resend')


def run_one(record):
    account, nonce = record['account_id'], record['nonce']
    channel = record['validated_route']['channel_id'] if args.route == 'channel' else ''
    try:
        if args.resume_existing:
            record.setdefault('prior_outcomes', []).append({'at': now(), 'result': record.get('result'), 'error': record.pop('error', None)})
        if not record.get('outgoing') and record.get('send_dispatched_at'):
            raise RuntimeError('prior_send_dispatched_without_confirmed_outgoing_no_resend')
        prepared = dispatch('prepare', account, nonce, channel)
        if prepared.get('error'):
            raise RuntimeError(prepared['error'])
        prepared = await_action(nonce)
        record['prepare'] = prepared
        if prepared.get('state') not in ('prepared', 'waiting-for-reply'):
            raise RuntimeError('prepare_failed:' + str(prepared.get('error', prepared.get('state'))))
        if not record.get('outgoing'):
            record['send_dispatched_at'] = now()
            save()
            # Exactly one send-authorized invocation, regardless of command outcome.
            sent = dispatch('send-authorized', account, nonce, channel)
            record['send_dispatch'] = sent
            sent = await_action(nonce)
            record['after_send'] = sent
            record['attempted_request'] = sent.get('attempted_request')
            record['outgoing'] = sent.get('outgoing')
            save()
            if not record['outgoing']:
                raise RuntimeError('no_confirmed_outgoing_do_not_resend:' + str(sent.get('error', sent.get('state'))))
        deadline = time.monotonic() + args.deadline
        last_signature, stable_since = None, None
        while time.monotonic() < deadline:
            try:
                dispatch('read', account, nonce, channel)
                current = await_action(nonce)
                record['latest_state'] = current
                replies = current.get('replies', [])
                signature = json.dumps(replies, sort_keys=True)
                if signature != last_signature:
                    record.setdefault('observations', []).append({'observed_at': now(), 'state': current.get('state'), 'replies': replies})
                    stable_since = time.monotonic()
                    last_signature = signature
                if current.get('error'):
                    record.setdefault('read_errors', []).append({'at': now(), 'error': current['error']})
                save()
                if replies:
                    latest = max(replies, key=lambda reply: float(reply['ts']))
                    exact = latest.get('text', '').strip() == nonce
                    if exact and stable_since is not None and time.monotonic() - stable_since >= 20:
                        record['result'] = 'PASS_EXACT_NONCE'
                        record['final_reply'] = latest
                        record['settled_seconds'] = round(time.monotonic() - stable_since, 1)
                        break
            except Exception as error:
                record.setdefault('read_errors', []).append({'at': now(), 'error': str(error)})
                save()
            time.sleep(5)
        else:
            # Close the polling blind spot: a reply can arrive between the last
            # read and the deadline. This is a read only, never a message retry.
            try:
                dispatch('read', account, nonce, channel)
                final_read = await_action(nonce)
                record['latest_state'] = final_read
                record.setdefault('observations', []).append({'observed_at': now(), 'state': final_read.get('state'),
                    'replies': final_read.get('replies', []), 'final_read_after_window': True})
            except Exception as error:
                record.setdefault('read_errors', []).append({'at': now(), 'error': str(error)})
            replies = record.get('latest_state', {}).get('replies', [])
            record['final_reply'] = max(replies, key=lambda reply: float(reply['ts'])) if replies else None
            if record['final_reply'] and record['final_reply'].get('text', '').strip() == nonce:
                record['result'] = 'EXACT_NONCE_OBSERVED_NOT_SETTLED'
            else:
                record['result'] = 'FAIL_NO_EXACT_FINAL_NONCE' if replies else 'NO_CORRELATED_REPLY_WITHIN_WINDOW'
            record['observation_deadline_seconds'] = args.deadline
        record['completed_at'] = now()
        save()
        print(json.dumps({'account_id': account, 'result': record['result'], 'outgoing_ts': record['outgoing']['ts'],
                          'final_reply': record.get('final_reply')}, ensure_ascii=False), flush=True)
    except Exception as error:
        record.update({'result': 'FAIL_SEND_OR_ROUTE', 'error': str(error), 'completed_at': now(),
                       'no_resend_attempted': True})
        save()
        print(json.dumps(sanitize({'account_id': account, 'result': record['result'], 'error': str(error)})), flush=True)


discovery = evaluate('() => window.__migrationSlackReadiness || {}')
if discovery.get('state') != 'complete' or discovery.get('real_user', {}).get('id') != evidence['real_user_id']:
    raise SystemExit('Read-only discovery not ready in pinned task page; no sends.')
accounts = ['corporate-lawyer', 'marketing-manager', 'product-lead-agentpod',
            'product-lead-vibebrowser', 'software-engineer', 'support-engineer']
if args.accounts:
    selected = args.accounts.split(',')
    if len(set(selected)) != len(selected) or any(account not in accounts for account in selected):
        raise SystemExit('Invalid or duplicate account selection; no sends.')
    accounts = selected
run_id = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ') + '-' + uuid.uuid4().hex[:6]
channel_discovery = evaluate('() => window.__migrationSlackExistingChannels || {}') if args.route == 'channel' else {}
for account in accounts:
    if args.route == 'channel':
        desired = 'C0C9B7N2GHE' if account == 'product-lead-agentpod' else 'C0C81EV5ZJT'
        candidate = next((item for item in channel_discovery.get('candidate_memberships', []) if item.get('id') == desired), None)
        member = next((item for item in (candidate or {}).get('bot_members', []) if item.get('account_id') == account), None)
        if not member or not candidate.get('real_user_is_member') or candidate.get('is_archived') or candidate.get('is_read_only'):
            raise SystemExit('Unverified existing channel route for ' + account + '; no sends.')
        route = {'account_id': account, 'channel_id': desired, 'channel_name': candidate['name'], 'bot_user_id': member['bot_user_id'], 'kind': 'channel'}
    else:
        route = next((item for item in discovery.get('dm_routes', []) if item.get('account_id') == account), None)
        if not route or not all(route.get(key) for key in ('is_im', 'peer_matches', 'bot_active')):
            raise SystemExit('Unverified DM route for ' + account + '; no sends.')
    if args.resume_existing:
        old = next(record for record in evidence['accounts'] if record['account_id'] == account)
        if old['validated_route']['channel_id'] != route['channel_id']:
            raise SystemExit('Resume changed an existing route; no sends.')
    else:
        evidence['accounts'].append({'account_id': account, 'nonce': 'migration-slack-' + run_id + '-' + account,
                                     'validated_route': route})
if args.resume_existing:
    restored = {}
    for record in evidence['accounts']:
        if record.get('outgoing'):
            restored[record['nonce']] = {**record['after_send'], 'state': 'waiting-for-reply', 'outgoing': record['outgoing']}
    evaluate('() => { window.__migrationSlackCanaries ||= {}; Object.assign(window.__migrationSlackCanaries, '
             + json.dumps(restored) + '); return {restored_known_outgoing_count:' + str(len(restored)) + ',messages_sent:0}; }')
save()
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
    list(pool.map(run_one, evidence['accounts']))
evidence['completed_at'] = now()
evidence['exact_nonce_pass_count'] = sum(item.get('result') == 'PASS_EXACT_NONCE' for item in evidence['accounts'])
evidence['confirmed_outgoing_count'] = sum(bool(item.get('outgoing')) for item in evidence['accounts'])
save()

lines = ['# Slack real-user diagnostic baseline', '',
         '**Early baseline only — not final post-restart proof.**', '',
         f"- Started: {evidence['started_at']}", f"- Completed: {evidence['completed_at']}",
         f"- Pinned task tab kept open: `{args.page_id}`.",
         '- Workspace: `T0AAEBU7831`; real user: `U0ABQ4MC1NC`.',
         f"- Confirmed outgoing: {evidence['confirmed_outgoing_count']}/{len(evidence['accounts'])}; exact nonce replies: {evidence['exact_nonce_pass_count']}/{len(evidence['accounts'])}.",
         '- Maximum two bots in flight; one send invocation per bot; no resends.', '',
         '| Account | Result | Outgoing timestamp | Final observed reply timestamp |', '|---|---|---|---|']
for record in evidence['accounts']:
    lines.append(f"| {record['account_id']} | {record.get('result')} | {record.get('outgoing', {}).get('ts', 'none') if record.get('outgoing') else 'none'} | {(record.get('final_reply') or {}).get('ts', 'none')} |")
for record in evidence['accounts']:
    lines += ['', '## ' + record['account_id'], '', f"- Nonce: `{record['nonce']}`", f"- Route ({args.route}): `{record['validated_route']['channel_id']}`; bot user: `{record['validated_route']['bot_user_id']}`."]
    if record.get('outgoing'):
        outgoing = record['outgoing']
        lines += [f"- Real-user outgoing ID/timestamp: `{outgoing['ts']}`.", '', 'Request:', '', '```text', outgoing['text'], '```']
    for observation in record.get('observations', []):
        if observation['replies']:
            lines += ['', 'Observed at ' + observation['observed_at'] + ':']
            for reply in observation['replies']:
                lines += [f"- Bot timestamp `{reply['ts']}`, thread `{reply.get('thread_ts', '')}`, edited `{reply.get('edited_ts', '')}`, correlation `{reply.get('correlation')}`.", '```text', reply['text'], '```']
    if record.get('error'):
        lines += ['', 'Failure: ' + record['error']]
    if record.get('read_errors'):
        lines += ['', 'Read errors: ' + json.dumps(record['read_errors'])]
lines += ['', '## Scope', '',
          '- Only the selected authorized nonce requests were attempted; acceptance/delivery is reported separately. API-only text checks; no UI assertions or video.',
          '- Unrelated message bodies were not output: replies must be in the explicit request thread or contain the fresh nonce from the expected bot.',
          '- Session cookies/tokens and relay credential are excluded from this report/JSON.',
          '- Remote OpenClaw correlation is pending a separate read-only metadata pass. No Hermes access, config changes, resets, or deletions.',
          '- A missing/blocked/Working-only reply is not counted as success. Bot reply snapshots are retained to distinguish interim from final text.', '']
report.write_text('\n'.join(sanitize(lines)))
print(json.dumps({'baseline_complete': True, 'exact_nonce_pass_count': evidence['exact_nonce_pass_count'],
                  'confirmed_outgoing_count': evidence['confirmed_outgoing_count'], 'report': str(report)}), flush=True)
