#!/usr/bin/env python3
"""Back up and compare-and-swap only the owned automation payloads."""
import json
import subprocess
from pathlib import Path

CLI = '/home/engineer/.local/bin/openclaw'
BACKUP = Path.home() / '.local/state/hermes-migration/platform-job-backups'
BOARD = 'python3 /home/engineer/.local/share/openclaw-platform/bin/platform_board.py'
SEND = 'openclaw message send --channel telegram --account default --target 1916982742 --thread-id 643838 --message'


def call(*args):
    r = subprocess.run([CLI, *args], capture_output=True, text=True, check=True, timeout=60)
    return json.loads(r.stdout)


def replace_once(s, before, after):
    if s.count(before) != 1:
        raise ValueError(f'expected one instance: {before!r}, got {s.count(before)}')
    return s.replace(before, after)


def patch(jobid, transform, clear_model=False):
    old = call('automations', 'get', jobid, '--json')
    BACKUP.mkdir(parents=True, mode=0o700, exist_ok=True)
    backup = BACKUP / f'{jobid}.json'
    if backup.exists():
        raise RuntimeError(f'backup already exists; refusing overwrite: {backup}')
    backup.write_text(json.dumps(old, indent=2))
    backup.chmod(0o600)
    payload = {'kind': 'agentTurn', 'message': transform(old['payload']['message'])}
    if clear_model:
        payload.update(model=None, fallbacks=None, thinking=None)
    params = {'id': jobid, 'expectedConfigRevision': old['configRevision'], 'patch': {'payload': payload}}
    result = call('gateway', 'call', 'cron.update', '--params', json.dumps(params), '--json')
    latest = call('automations', 'get', jobid, '--json')
    assert latest['payload']['message'] == payload['message']
    print(jobid, 'updated', latest['enabled'], latest['configRevision'])


def marketing(s):
    s = replace_once(s, 'hermes kanban --board vibebrowser list (done cards); recent Hermes session history (session_search, last 7d) across profiles', f'{BOARD} vibebrowser list --status done (preserved historical cards, check timestamps); recent OpenClaw sessions via `openclaw sessions --all-agents --active 10080 --json` and session tools')
    s = replace_once(s, 'via hermes send as an approval request', f'via `{SEND} "<titles and links>"` as an approval request')
    return s.replace('hermes send -t telegram:1916982742:643838', SEND)


def support(s):
    s = s.replace('/home/engineer/.hermes/profiles/product-lead-vibebrowser/scripts/', '/home/engineer/.local/share/openclaw-platform/vibebrowser/scripts/')
    s = replace_once(s, "reuse or create ONE kanban card (assignee software-engineer, --workspace dir:/home/engineer/workspace/vibebrowser/vibe, the customer's exact text, the conversation id, acceptance + evidence)", "check the preserved board with `" + BOARD + " vibebrowser list` and GitHub issues for an existing owner; reuse or create ONE GitHub issue with the customer's exact text, conversation id, acceptance and evidence, then hand it to software-engineer through OpenClaw agent/session tools")
    s = s.replace('card id via `chatwoot_reply.py note', 'issue URL via `chatwoot_reply.py note')
    return s.replace('hermes send -t telegram:1916982742:643838', SEND)


def triage(s):
    return replace_once(s, 'record it on the VibeBrowser board as one canonical card. Check existing cards first; comment on the existing card instead of creating a duplicate. If the board tool is unavailable, skip the board step and use the Slack post below as the handoff.', f'check the preserved VibeBrowser board using `{BOARD} vibebrowser list` and current GitHub issues. Reuse an existing owner or create one canonical GitHub issue. Assign the owning OpenClaw agent using its session tools; include the issue URL in the Slack handoff. Never change archived card status or resume a blocked task without checking its blocker and current owner.')


def em(_):
    return f'''You are vibebrowser/em for the product lead. Work is bounded: read `{BOARD} vibebrowser list` and current GitHub issues. Identify at most two blocked, ready, todo or review items that still need action; compare against current GitHub and OpenClaw session ownership before acting. The board is a preserved snapshot, not a live dispatcher: never silently change its status or assume its state is current. Respect "lead executing", "DO NOT UNBLOCK", external waits, and the owner-only CWS publishing restriction. Hand actionable work to the owning OpenClaw agent using session tools and the current GitHub issue; create an issue only if no canonical one exists. For reviewed PRs merge only with exact approved SHA and no pending or failed checks, never admin. At most 8 tool calls; no repo-wide scans. Output at most three imperative Slack lines naming the responsible agent, or exactly NO_REPLY if nothing needs action. Notify the owner via `{SEND} "..."` only for money, data deletion, credentials, or physical actions.'''


def devops(_):
    root = '/home/engineer/.local/share/openclaw-platform/vibebrowser/scripts'
    return f'''You are vibebrowser/devops for the product lead. Work is bounded. Check CI and Sentry using `python3 {root}/vibebrowser_main_ci_watch.py` and `python3 {root}/vibebrowser_sentry_watch.py`; inspect OpenClaw automations with `openclaw automations list --all --json` for new delivery failures; run `bash {root}/auth-token-sample-watch.sh`; and check the CWS listing version using the repository's `scripts/cws-release-check-version.ts` and the live CWS owner-only automation 4e2e5ae9-7271-4983-bc92-c175ff2186d8 via `openclaw automations get`. The CWS publishing job must remain disabled: never publish. Treat a failed or missing check as UNKNOWN and report it. Verify each new finding once; handle at most two. Check `{BOARD} vibebrowser list` and existing GitHub issues to avoid duplicates. Reuse an existing owner or create one software-engineer issue with evidence and acceptance, then hand it to the owning OpenClaw agent through an agent-naming Slack mention. Archived board data is a snapshot, not a dispatcher. Never merge, deploy, rerun CI or scan repositories broadly. Eight tool calls maximum. Output at most three actionable lines naming the responsible agent, or exactly NO_REPLY. Notify the owner via `{SEND} "..."` only for money, deletion, credentials, or physical action.'''


if __name__ == '__main__':
    patch('ab6d5c14-2050-4019-bb94-146847eaeaac', devops, True)
