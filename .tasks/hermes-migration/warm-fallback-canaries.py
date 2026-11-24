#!/usr/bin/env python3
"""Run only the two authorized no-effect scheduler canaries after activation."""
import argparse
import datetime
import hashlib
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys

HOME = Path.home()
CLI = str(HOME / '.local/bin/openclaw')
STAGE = HOME / '.local/state/hermes-migration/cross-provider-fallback-20261115-v3'
DIST = HOME / '.openclaw/runtime/node_modules/openclaw/dist'
HASHES = {
    'run-admission-BcQNsx3J.mjs': 'f8f612fc049b96ab12874c350255e764e7547cbc391e91dc6fdf831125f3fb2c',
    'run-executor.runtime-A8Y7ZF-V.mjs': 'aae2177b960693ec21e93a5d5b1c94f42da79667e4bbf45b69fdee3a67acaf16',
    'agent-runner-run-D5_C48CD.mjs': '8bd66c889fd099787fe308114741ed5f4dca685cc33050724ed368d55955e205',
    'run-entry-CXtx3GaL.mjs': '171f69e35939fe555b0146f40dad8d00b2d1a68809328749c5d3ef576f69fd11',
    'model-fallback-runner-DC_EqCLW.mjs': '98d2f5e1c87592b56ed186820a77c5bcd2180f84ddef8a28f7301a545a35e224',
}


def call(args, timeout=75):
    return subprocess.run([CLI, *args], capture_output=True, text=True, timeout=timeout)


def call_json(args, timeout=75):
    result = call(args, timeout)
    if result.returncode:
        raise RuntimeError(f'{args[0:2]} failed (exit {result.returncode}): {result.stderr[:300]}')
    return json.loads(result.stdout)


def save(path, data):
    tmp = path.with_suffix('.tmp')
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, 'w') as out:
        json.dump(data, out, indent=2)
        out.write('\n')
        out.flush()
        os.fsync(out.fileno())
    os.replace(tmp, path)


def preflight():
    if json.loads((HOME / '.openclaw/openclaw.json').read_text()).get('cron', {}).get('enabled') is not False:
        raise RuntimeError('cron.enabled must be false')
    if json.loads((DIST.parent / 'package.json').read_text()).get('version') != '2026.11.2':
        raise RuntimeError('unexpected OpenClaw version')
    for name, digest in HASHES.items():
        if hashlib.sha256((DIST / name).read_bytes()).hexdigest() != digest:
            raise RuntimeError(f'patch not active on disk: {name}')
    show = subprocess.run(['systemctl', '--user', 'show', 'openclaw-gateway.service',
                           '--property=ActiveState,MainPID'], text=True, capture_output=True, check=True)
    props = dict(line.split('=', 1) for line in show.stdout.splitlines() if '=' in line)
    pid = int(props.get('MainPID', '0'))
    if props.get('ActiveState') != 'active' or pid <= 0:
        raise RuntimeError('gateway is not active')
    # A live process started before patching may still have old modules cached.
    stat = (Path('/proc') / str(pid) / 'stat').read_text()
    start_ticks = int(stat[stat.rfind(')') + 2:].split()[19])
    boot = next(int(line.split()[1]) for line in Path('/proc/stat').read_text().splitlines() if line.startswith('btime '))
    started = boot + start_ticks / os.sysconf('SC_CLK_TCK')
    if started + 1 < max((DIST / name).stat().st_mtime for name in HASHES):
        raise RuntimeError('gateway started before the staged modules were installed')


def get_jobs():
    return call_json(['automations', 'list', '--all', '--json']).get('jobs', [])


def by_key(key):
    found = [job for job in get_jobs() if job.get('declarationKey') == key]
    if len(found) > 1:
        raise RuntimeError('duplicate canary declaration key; refusing to choose')
    return found[0] if found else None


def cleanup(job_id, key):
    jobs = [job for job in get_jobs() if job.get('id') == job_id]
    if not jobs:
        return 'already absent'
    if len(jobs) != 1 or jobs[0].get('declarationKey') != key or not key.startswith('migration-rehearsal:warm-fallback:'):
        raise RuntimeError('job ID and owned declaration key do not match; refusing removal')
    result = call(['automations', 'rm', job_id])
    if result.returncode:
        raise RuntimeError(f'canary removal failed: exit {result.returncode}')
    if any(job.get('id') == job_id for job in get_jobs()):
        raise RuntimeError('canary still present after removal')
    return 'removed and verified absent'


def journal_429(entry):
    for diagnostic in entry.get('diagnostics', {}).get('entries', []):
        text = json.dumps(diagnostic, ensure_ascii=True).lower()
        if '429' in text and 'opencode-go' in text:
            return 'run diagnostic identifies opencode-go and 429'
    # Only correlate lines carrying this run/job identifier; do not save raw logs.
    since = max(0, int(entry.get('runAtMs', 0) / 1000) - 10)
    if not since:
        return 'not observed in correlated evidence'
    result = subprocess.run(['journalctl', '--user', '-u', 'openclaw-gateway.service',
                             '--since', '@' + str(since), '--no-pager', '-o', 'cat'],
                            capture_output=True, text=True, timeout=30)
    ids = [str(entry.get(k, '')) for k in ('runId', 'jobId') if entry.get(k)]
    if result.returncode == 0 and any('429' in line and 'opencode-go' in line.lower() and any(i in line for i in ids) for line in result.stdout.splitlines()):
        return 'correlated gateway log identifies opencode-go and 429'
    return 'not observed in correlated evidence'


def run_one(kind, token, evidence, evidence_path):
    marker = f'{kind.upper()}_CANARY_{token}'
    key = f'migration-rehearsal:warm-fallback:{token}:{kind}'
    record = {'declarationKey': key, 'jobId': None, 'marker': marker, 'cleanup': 'not started'}
    evidence['canaries'][kind] = record
    save(evidence_path, evidence)
    if by_key(key):
        raise RuntimeError('canary key already exists; refusing duplicate')
    args = ['automations', 'add', '--name', f'temporary {kind} canary', '--declaration-key', key,
            '--agent', 'alfred', '--at', '7d', '--disabled', '--keep-after-run', '--session', 'isolated',
            '--message', f'Reply exactly {marker}. No tools, messages, or external actions.',
            '--tools', '', '--no-deliver', '--timeout-seconds', '120']
    if kind == 'go_fallback':
        args += ['--model', 'opencode-go/deepseek-v4.1-flash@opencode-go:default',
                 '--fallbacks', 'openrouter/nvidia/nemotron-3.5-super-vl:free']
    else:
        args += ['--model', 'openai/gpt-6.1-sol', '--thinking', 'high']
    terminal = False
    try:
        result = call(args, timeout=90)
        # Reconcile even if add reports an error: the gateway could have committed it.
        job = by_key(key)
        if job:
            record['jobId'] = job['id']
            save(evidence_path, evidence)
        if result.returncode or not job:
            raise RuntimeError(f'add failed or could not be reconciled (exit {result.returncode})')
        payload = job.get('payload', {})
        if job.get('enabled') is not False or job.get('sessionTarget') != 'isolated' or payload.get('toolsAllow') != [] or job.get('delivery', {}).get('mode') != 'none':
            raise RuntimeError('job safety settings did not match; not running')
        if kind == 'gpt_high' and payload.get('thinking') != 'high':
            raise RuntimeError('GPT job does not record high thinking; not running')
        record['verifiedSettings'] = {'enabled': False, 'session': 'isolated', 'toolsAllow': [],
                                      'delivery': 'none', 'model': payload.get('model'),
                                      'fallbacks': payload.get('fallbacks'), 'thinking': payload.get('thinking')}
        save(evidence_path, evidence)
        record['runAttempted'] = True
        save(evidence_path, evidence)
        result = call(['automations', 'run', job['id'], '--wait', '--wait-timeout', '3m', '--timeout', '200000'], timeout=210)
        record['runCliExit'] = result.returncode
        runs = call_json(['automations', 'runs', job['id'], '--limit', '1', '--json'])
        entry = (runs.get('entries') or [None])[0]
        record['run'] = entry
        terminal = bool(entry and entry.get('action') == 'finished')
        if not terminal:
            raise RuntimeError('run completion not established; disabled job retained for safe cleanup')
        if entry.get('sessionKey'):
            tail = call(['sessions', 'tail', '--agent', 'alfred', '--session-key', entry['sessionKey'], '--tail', '40'])
            record['trajectory'] = tail.stdout if tail.returncode == 0 else None
        if kind == 'go_fallback':
            record['go429Evidence'] = journal_429(entry)
        provider, model = ('openrouter', 'nvidia/nemotron-3.5-super-vl:free') if kind == 'go_fallback' else ('openai', 'gpt-6.1-sol')
        record['passed'] = (entry.get('status') == 'ok' and entry.get('provider') == provider and
                            entry.get('model') == model and entry.get('summary', '').strip() == marker and
                            entry.get('deliveryStatus') == 'not-requested')
    except Exception as error:
        record['error'] = str(error)
        record['passed'] = False
    finally:
        # Never remove a job whose manual run may still be in flight.
        if not record['jobId']:
            try:
                found = by_key(key)
                if found:
                    record['jobId'] = found['id']
            except Exception:
                pass
        if record['jobId'] and (terminal or not record.get('runAttempted')):
            try:
                record['cleanup'] = cleanup(record['jobId'], key)
            except Exception as error:
                record['cleanup'] = f'FAILED: {error}'
        elif record['jobId']:
            record['cleanup'] = 'retained: run may still be in flight'
        else:
            record['cleanup'] = 'unconfirmed: reconcile declaration key before any removal'
        save(evidence_path, evidence)
    print(f"{kind}: passed={record.get('passed')} job={record.get('jobId')} cleanup={record['cleanup']}", flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--gateway-restarted-patch-active', action='store_true', help='attest parent coordinated the restart')
    parser.add_argument('--cleanup', metavar='JOB_ID')
    parser.add_argument('--evidence', type=Path, help='evidence file required for exact-ID cleanup')
    args = parser.parse_args()
    if args.cleanup:
        if not args.evidence:
            parser.error('--cleanup requires --evidence')
        evidence = json.loads(args.evidence.read_text())
        records = [v for v in evidence.get('canaries', {}).values() if v.get('jobId') == args.cleanup]
        if len(records) != 1:
            raise RuntimeError('ID not uniquely owned by evidence file')
        record = records[0]
        if record.get('runAttempted'):
            runs = call_json(['automations', 'runs', args.cleanup, '--limit', '1', '--json'])
            entry = (runs.get('entries') or [None])[0]
            if not entry or entry.get('action') != 'finished':
                raise RuntimeError('run completion not established; refusing removal')
            record['run'] = entry
        record['cleanup'] = cleanup(args.cleanup, record['declarationKey'])
        save(args.evidence, evidence)
        print(record['cleanup'])
        return
    if not args.gateway_restarted_patch_active:
        parser.error('requires parent confirmation: --gateway-restarted-patch-active')
    preflight()
    token = secrets.token_hex(8)  # Only minted after explicit confirmation and preflight.
    path = STAGE / f'warm-canary-evidence-{token}.json'
    evidence = {'createdAt': datetime.datetime.now(datetime.timezone.utc).isoformat(), 'canaries': {}}
    save(path, evidence)
    print(f'evidence={path}', flush=True)
    for kind in ('go_fallback', 'gpt_high'):
        run_one(kind, token, evidence, path)
    if not all(evidence['canaries'][kind].get('passed') for kind in ('go_fallback', 'gpt_high')):
        sys.exit(1)
    if not all(evidence['canaries'][kind].get('cleanup') in ('removed and verified absent', 'already absent') for kind in ('go_fallback', 'gpt_high')):
        sys.exit(1)
    if evidence['canaries']['go_fallback'].get('go429Evidence') == 'not observed in correlated evidence':
        print('Go 429 is NOT VERIFIED by correlated evidence; inspect the run trajectory.', flush=True)
        sys.exit(2)


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        print(f'REFUSED: {error}', file=sys.stderr)
        sys.exit(1)
