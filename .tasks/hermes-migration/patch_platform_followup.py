#!/usr/bin/env python3
import json
import subprocess
from pathlib import Path

CLI = '/home/engineer/.local/bin/openclaw'
backup = Path.home() / '.local/state/hermes-migration/platform-job-backups'
edits = {
    '167ef677-4747-4916-b309-1608ff38d8e9': [('using session tools and the current GitHub issue', 'by naming the responsible agent in the scheduled Slack handoff and linking the current GitHub issue')],
    'aa69c35f-8c09-45eb-9b76-9ef37d41cca1': [('through OpenClaw agent/session tools', 'by naming software-engineer in the Slack handoff')],
    'a248489e-e028-4d7b-b524-217afeee4be7': [('using its session tools', 'by naming it in the Slack handoff')],
    'ab6d5c14-2050-4019-bb94-146847eaeaac': [('and the live CWS owner-only automation 4e2e5ae9-7271-4983-bc92-c175ff2186d8 via `openclaw automations get`. The CWS publishing job must remain disabled: never publish.', 'and `openclaw automations list --all --json` for any enabled CWS publishing job. The prior owner-only job 4e2e5ae9-7271-4983-bc92-c175ff2186d8 is absent; absence is safe, but a re-created enabled publish job must be reported. Never publish.')],
}


def call(*args):
    return json.loads(subprocess.run([CLI, *args], check=True, capture_output=True, text=True, timeout=60).stdout)


for jobid, changes in edits.items():
    old = call('automations', 'get', jobid, '--json')
    p = backup / (jobid + '.followup.json')
    if p.exists():
        raise RuntimeError('refusing to overwrite backup')
    p.write_text(json.dumps(old, indent=2))
    p.chmod(0o600)
    message = old['payload']['message']
    for a, b in changes:
        if message.count(a) != 1:
            raise RuntimeError('expected exact source text once: ' + a)
        message = message.replace(a, b)
    params = {'id': jobid, 'expectedConfigRevision': old['configRevision'], 'patch': {'payload': {'kind': 'agentTurn', 'message': message}}}
    call('gateway', 'call', 'cron.update', '--params', json.dumps(params), '--json')
    assert call('automations', 'get', jobid, '--json')['payload']['message'] == message
    print(jobid, 'updated')
