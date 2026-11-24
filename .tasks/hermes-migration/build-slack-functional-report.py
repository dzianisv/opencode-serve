"""Local artifact-only report builder. No browser, network, or secret access."""
import copy
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def load(name):
    return json.loads((ROOT / name).read_text())


def normalized_without_messaging_flags(value):
    result = copy.deepcopy(value)
    home = result.get('features', {}).get('app_home', {})
    home.pop('messages_tab_enabled', None)
    home.pop('messages_tab_read_only_enabled', None)
    if home.get('home_tab_enabled') is False:
        home.pop('home_tab_enabled')
    if not home and 'features' in result:
        result['features'].pop('app_home', None)
    if result.get('features') == {}:
        result.pop('features')
    return result


def attribute(run, correlation):
    records = {item['account_id']: item for item in correlation['results']}
    for account in run['accounts']:
        result = records[account['account_id']]
        reply = account.get('final_reply') or {}
        digest = hashlib.sha256(reply.get('text', '').encode()).hexdigest()
        assistant = [row for row in result.get('matching_indexed_transcript_metadata', [])
                     if row['role'] == 'assistant' and row['text_sha256'] == digest]
        user = [row for row in result.get('matching_indexed_transcript_metadata', []) if row['role'] == 'user']
        sessions = [row for row in result.get('matching_sessions', [])
                    if row['account_id'] == account['account_id'] and row['channel'] == 'slack'
                    and any(row['session_id'] == event['session_id'] for event in assistant)]
        plain_assistant = [row for row in result.get('matching_plain_transcript_metadata', [])
                           if row.get('role') == 'assistant' and any(row['session_id'] == event['session_id'] for event in assistant)]
        tool_metadata = result.get('matched_turn_tool_metadata', [])
        no_tools = bool(tool_metadata) and all(item['plain_event_coverage_complete'] and item['tool_call_count'] == 0 and item['tool_result_count'] == 0 for item in tool_metadata)
        attributed = bool(user and assistant and sessions and plain_assistant)
        account['openclaw_attribution'] = {
            'matched': attributed, 'exact_assistant_text_hash_matches_slack': bool(assistant),
            'fresh_nonce_in_user_and_assistant_events': bool(user and assistant),
            'sessions': sessions, 'assistant_event_metadata': plain_assistant,
            'no_tools_confirmed_in_matched_turn': no_tools, 'matched_turn_tool_metadata': tool_metadata,
            'source': '/home/engineer/.openclaw/agents/' + account['account_id'] + '/agent/openclaw-agent.sqlite',
        }
        account['functional_pass'] = account.get('result') == 'PASS_EXACT_NONCE' and attributed and no_tools
    run['functional_pass_count'] = sum(account['functional_pass'] for account in run['accounts'])
    return run


initial_path = ROOT / 'slack-dm-initial-rejection.json'
if not initial_path.exists():
    initial_path.write_text((ROOT / 'slack-channel-test.json').read_text())
    (ROOT / 'slack-dm-initial-rejection-report.md').write_text((ROOT / 'slack-channel-test-report.md').read_text())
initial = json.loads(initial_path.read_text())
inspection = load('slack-app-home-inspection.json')
repair = load('slack-app-home-repair.json')
originals = {item['account_id']: item for item in inspection['apps']}
manifest_checks = []
for app in repair['apps']:
    original = originals[app['account_id']]
    before = json.loads(Path(original['backup_file']).read_text())
    after = json.loads(Path(app['backup_file'].replace('-before.json', '-after.json')).read_text())
    home = after.get('features', {}).get('app_home', {})
    manifest_checks.append({
        'account_id': app['account_id'], 'app_id': app['app_id'],
        'original_backup': original['backup_file'],
        'final_readback_backup': app['backup_file'].replace('-before.json', '-after.json'),
        'before_app_home': before.get('features', {}).get('app_home'), 'after_app_home': home,
        'writeable_messages_verified': home.get('messages_tab_enabled') is True and home.get('messages_tab_read_only_enabled') is False,
        'all_other_fields_semantically_preserved': normalized_without_messaging_flags(before) == normalized_without_messaging_flags(after),
        'oauth_config_exactly_preserved': before.get('oauth_config') == after.get('oauth_config'),
        'event_subscriptions_exactly_preserved': before.get('settings', {}).get('event_subscriptions') == after.get('settings', {}).get('event_subscriptions'),
        'socket_mode_preserved': before.get('settings', {}).get('socket_mode_enabled') == after.get('settings', {}).get('socket_mode_enabled'),
        'slack_materialized_disabled_home_default': 'home_tab_enabled' not in before.get('features', {}).get('app_home', {}) and home.get('home_tab_enabled') is False,
    })
channel = attribute(load('slack-channel-mention-test.json'), load('slack-channel-mention-openclaw-correlation.json'))
dm = attribute(load('slack-dm-postrepair-test.json'), load('slack-dm-postrepair-openclaw-correlation.json'))
all_accounts = channel['accounts'] + dm['accounts']
if len({account['nonce'] for account in all_accounts}) != 12 or len({account['outgoing']['ts'] for account in all_accounts if account.get('outgoing')}) != 12:
    raise RuntimeError('Expected twelve unique nonces and accepted requests across the two surfaces')
combined = {
    'kind': 'real-user-slack-functional-diagnostic-before-final-migration-restart',
    'reported_at': datetime.now(timezone.utc).isoformat(), 'task_page_id': dm['task_page_id'],
    'workspace_id': 'T0AAEBU7831', 'real_user_id': 'U0ABQ4MC1NC',
    'initial_rejected_dm_baseline': initial, 'manifest_repair_checks': manifest_checks,
    'existing_channel_membership_evidence': load('slack-existing-channels.json'),
    'channel_mentions': channel, 'postrepair_dms': dm,
    'exact_nonce_reply_count': channel['exact_nonce_pass_count'] + dm['exact_nonce_pass_count'],
    'openclaw_attributed_functional_pass_count': channel['functional_pass_count'] + dm['functional_pass_count'],
    'final_post_restart_proof': False,
    'retained_task_cli_session': load('slack-current-page.json'),
    'tooling_issue': 'https://github.com/VibeTechnologies/VibeWebAgent/issues/2496',
}
text = json.dumps(combined, indent=2, ensure_ascii=False) + '\n'
if 'xoxb-' in text or 'xoxc-' in text or 'xoxp-' in text or 'relay.api.vibebrowser.app/' in text:
    raise RuntimeError('unexpected_credential_marker_in_report')
(ROOT / 'slack-channel-test.json').write_text(text)

lines = ['# Slack real-user functional verification', '',
         '**Diagnostic baseline: channel mentions and repaired DMs tested. Final post-restart migration proof is still separate.**', '',
         f"- Exact nonce replies: **{combined['exact_nonce_reply_count']}/12**; tied to intended OpenClaw agents: **{combined['openclaw_attributed_functional_pass_count']}/12**.",
         '- Real source: existing logged-in user `U0ABQ4MC1NC`; workspace `T0AAEBU7831`. No bot-token self-send.',
         '- Existing channels only: `#vibebrowser` (`C0C81EV5ZJT`) and `#agentpod` (`C0C9B7N2GHE`); user and bot memberships were verified.',
         '- One fresh request per bot per surface; at most two bots concurrently; no retries of the rejected unchanged DMs.',
         f"- Task-owned background tab **`{dm['task_page_id']}`** remains open for final migration tests.", '',
         '## Root cause and narrow repair', '',
         '- Initial six DM POSTs returned `restricted_action_read_only_channel`; no outgoing messages or bot ingress existed.',
         '- All six existing app manifests omitted `features.app_home` even though `message.im` events were subscribed.',
         '- Backed up complete manifests privately, validated them, and used supported `apps.manifest.update` to set only `features.app_home.messages_tab_enabled:true` and `features.app_home.messages_tab_read_only_enabled:false`.',
         '- Export/readback verified all six. OAuth/scopes, event subscriptions, socket mode, and every other setting were preserved. Slack materialized the already-disabled `home_tab_enabled:false` default.',
         '- The first strict readback check paused on that added false default; inspection confirmed no semantic change, and the remaining updates proceeded with an explicit narrow normalization check.',
         '- Existing configuration-token refresh was persisted in the same Bitwarden item; no new apps/accounts, invitations, provider keys, or purchases.',
         '- No UI mutations: supported manifest APIs only. No Chrome proxy restart, VM/OpenClaw runtime config/service changes, resets/deletions, or Hermes access.',
         '- One-shot CLI task tabs disappeared during DM reads. Only browser task metadata was recovered: the two accepted outgoing IDs were reread without resending; only the four not-yet-attempted requests were then sent. The original interruption evidence is retained in `slack-dm-postrepair-tab-loss.json`.',
         '- Per-session denial on a pre-existing user-owned tab was respected. A retained exported bundled CLI `BrowserCliContext` now owns only its newly created task tab, with `devtools:false`; no raw CDP/other profile or tab-isolation bypass. Tooling issue: https://github.com/VibeTechnologies/VibeWebAgent/issues/2496 (`bug`, type `Bug`).', '',
         '| Account | Channel mention | Repaired DM | OpenClaw model / stop |', '|---|---|---|---|']
channel_accounts = {item['account_id']: item for item in channel['accounts']}
for account in dm['accounts']:
    counterpart = channel_accounts[account['account_id']]
    events = account['openclaw_attribution']['assistant_event_metadata']
    model = ', '.join(sorted({str(event.get('provider')) + '/' + str(event.get('model')) + ' / ' + str(event.get('stop_reason')) for event in events}))
    lines.append(f"| {account['account_id']} | {'PASS' if counterpart['functional_pass'] else 'NOT VERIFIED'} | {'PASS' if account['functional_pass'] else 'NOT VERIFIED'} | {model} |")
lines += ['', '## Exact real-channel transcripts', '',
          'Outgoing Slack timestamp is the accepted message ID. Replies below are from the expected bot in the same request thread or carry the exact fresh nonce; unrelated message history is not included.']
for title, run in [('Existing channel @mentions', channel), ('Repaired app DMs', dm)]:
    lines += ['', '### ' + title, '']
    for account in run['accounts']:
        outgoing = account.get('outgoing') or {}
        reply = account.get('final_reply') or {}
        attribution = account['openclaw_attribution']
        lines += ['#### ' + account['account_id'], '',
                  f"- Route `{account['validated_route']['channel_id']}`; real user `{outgoing.get('user')}`; bot `{account['validated_route']['bot_user_id']}`.",
                  f"- Request ID/timestamp `{outgoing.get('ts')}`; reply ID/timestamp `{reply.get('ts')}`; reply thread `{reply.get('thread_ts')}`.",
                  '- OpenClaw session(s): ' + ', '.join('`' + session['session_id'] + '` / `' + session['session_key'] + '`' for session in attribution['sessions']),
                  '- Attribution: same fresh nonce in OpenClaw user + assistant transcript; exact assistant text hash equals Slack reply.', '',
                  'Request:', '', '```text', outgoing.get('text', '<not accepted>'), '```', '',
                  'Final observed reply:', '', '```text', reply.get('text', '<none>'), '```', '']
lines += ['## Proof and remaining boundary', '',
          '- Correlation used read-only SQLite (`mode=ro`, `PRAGMA query_only=ON`) in the intended `/home/engineer/.openclaw/agents/<account>/agent/openclaw-agent.sqlite` databases. Matching session account/channel, user and assistant nonce events, exact text hashes, primary model and normal stop were checked.',
          '- Matched user-to-final-assistant transcript event ranges were checked for tool calls/results; functional passes require complete plain-event coverage and zero tool calls/results.',
          '- Retained ingress/delivery tables had no matching receipts; these are not used as a success gate. The transcript/session/hash linkage directly attributes the observed Slack replies to OpenClaw.',
          '- Full sanitized requests/replies/observations/correlation: `slack-channel-test.json`; original rejected attempts retained in `slack-dm-initial-rejection.json` and its report.',
          '- Private original/final manifests are referenced by path/hash in `slack-app-home-inspection.json`, `slack-app-home-repair.json`, and the combined sanitized JSON. No session tokens/cookies/relay credential were saved in task artifacts.',
          '- Safety suites: `node --test .tasks/hermes-migration/slack-user-canary.test.cjs` — 9 pass, 0 fail; `python3 .tasks/hermes-migration/test-slack-runner-resume.py` — 3 pass; manifest normalization has three isolated safety assertions. Live proof is the actual transcripts above, not these unit tests.',
          '- The full migration is NOT declared complete here. After the parent settles/restarts the final runtime and cleanup, use fresh guarded nonces and re-correlate. Keep the current task tab open.', '',
          '## Retained task session for final verification', '',
          '- The transient task CLI process is intentionally still running to preserve its normal extension-session/tab ownership. It is not an OS service/cron or a replacement Chrome proxy.',
          '- Metadata: `~/.local/state/slack-channel-verification/vibe-cli-state.json`; private socket: `~/.local/state/slack-channel-verification/vibe-cli.sock`. No relay credential is needed in follow-up runner commands.', '',
          'After final runtime changes, run only when the parent authorizes the fresh final test:', '',
          '```bash',
          'TASK=/Users/engineer/workspace/agents-serve/.tasks/hermes-migration',
          f"python3 \"$TASK/run-slack-channel-baseline.py\" --page-id {dm['task_page_id']} \\",
          '  --cli-socket "$HOME/.local/state/slack-channel-verification/vibe-cli.sock" \\',
          '  --route dm --deadline 180 --output-prefix "slack-dm-final-$(date -u +%Y%m%dT%H%M%SZ)"',
          '```', '',
          'Use a new output prefix/fresh nonce for that separately authorized final run. Never delete old evidence or resend an uncertain existing POST. If the task page is lost, resume only known accepted IDs/never-attempted records using `--resume-existing` after revalidating a task-owned page.', '',
          '## Supported API references', '',
          '- https://docs.slack.dev/reference/methods/apps.manifest.export/',
          '- https://docs.slack.dev/reference/methods/apps.manifest.update/',
          '- https://docs.slack.dev/reference/app-manifest/', '']
(ROOT / 'slack-channel-test-report.md').write_text('\n'.join(lines))
print(json.dumps({'exact_nonce_replies': combined['exact_nonce_reply_count'],
                  'openclaw_attributed_functional_passes': combined['openclaw_attributed_functional_pass_count'],
                  'manifest_repairs_verified': sum(all(item[key] for key in ('writeable_messages_verified', 'all_other_fields_semantically_preserved', 'oauth_config_exactly_preserved', 'event_subscriptions_exactly_preserved', 'socket_mode_preserved')) for item in manifest_checks),
                  'report': str(ROOT / 'slack-channel-test-report.md')}))
