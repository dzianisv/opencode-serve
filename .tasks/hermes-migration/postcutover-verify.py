#!/usr/bin/env python3
"""Parent-authorized post-rename verification; no work occurs on import."""
import argparse
import concurrent.futures
import contextlib
import ctypes
import errno
import importlib.util
import io
import json
import os
from pathlib import Path
import re
import select
import stat
import struct
import subprocess
import threading
import uuid

HOME = Path('/home/engineer')
OLD = HOME / '.hermes'
RETIRED = HOME / '.hermes-retired-20261115'
CLI = str(HOME / '.local/bin/openclaw')
WARM = HOME / '.local/state/hermes-migration/cross-provider-fallback-20261115-v3/warm-fallback-canaries.py'
OUTPUT = HOME / '.local/state/hermes-migration/postcutover-verification'
AGENTS = ('alfred', 'product-lead-agentpod', 'product-lead-vibebrowser', 'software-engineer',
          'support-engineer', 'corporate-lawyer', 'marketing-manager', 'financial-advisor',
          'swe-architect', 'swe-architect-reviewer', 'reviewer')


def assert_paths(dev, ino):
    if os.path.lexists(OLD):
        raise RuntimeError('old source path exists or was recreated')
    st = os.lstat(RETIRED)  # Identity metadata only; never open the retired tree.
    if not stat.S_ISDIR(st.st_mode) or (st.st_dev, st.st_ino) != (dev, ino):
        raise RuntimeError('retired directory identity does not match parent record')


class ParentWatch:
    """Detect any old-name creation, including a transient create/delete."""
    def __init__(self):
        self.lib = ctypes.CDLL(None, use_errno=True)
        self.fd = self.lib.inotify_init1(os.O_NONBLOCK | os.O_CLOEXEC)
        if self.fd < 0:
            raise OSError(ctypes.get_errno(), 'inotify_init1')
        # Create, moved-to, deleted/moved-away, overflow, and watch removal.
        wd = self.lib.inotify_add_watch(self.fd, os.fsencode(HOME), 0x00000100 | 0x00000080 | 0x00000200 | 0x00000040 | 0x00004000 | 0x00008000)
        if wd < 0:
            os.close(self.fd)
            raise OSError(ctypes.get_errno(), 'inotify_add_watch')
        self.invalid = threading.Event()
        self.stopped = threading.Event()
        self.lock = threading.Lock()
        self.thread = threading.Thread(target=self._watch, daemon=True)

    def start(self): self.thread.start()

    def _watch(self):
        while not self.stopped.is_set():
            if not select.select([self.fd], [], [], 0.25)[0]: continue
            self._drain()

    def _drain(self):
        with self.lock:
            while True:
                try: data = os.read(self.fd, 65536)
                except OSError as exc:
                    if exc.errno != errno.EAGAIN: self.invalid.set()
                    return
                offset = 0
                while offset + 16 <= len(data):
                    _wd, mask, _cookie, length = struct.unpack_from('iIII', data, offset)
                    name = data[offset + 16:offset + 16 + length].split(b'\0', 1)[0]
                    if mask & (0x00004000 | 0x00008000) or (name == b'.hermes' and mask & (0x00000100 | 0x00000080)) or (name == os.fsencode(RETIRED.name) and mask & (0x00000200 | 0x00000040)):
                        self.invalid.set()
                    offset += 16 + length

    def check(self, dev, ino):
        self._drain()
        if self.invalid.is_set(): raise RuntimeError('source path or retired identity changed during verification')
        assert_paths(dev, ino)
        self._drain()
        if self.invalid.is_set(): raise RuntimeError('source path or retired identity changed during verification')

    def close(self):
        self.stopped.set(); self.thread.join(timeout=2); os.close(self.fd)


def summarize_agent(data, marker, exit_code):
    """Only copy allowlisted inference metadata; do not expose full responses."""
    result = data.get('result') if isinstance(data, dict) else None
    result = result if isinstance(result, dict) else {}
    meta = result.get('meta') if isinstance(result.get('meta'), dict) else {}
    trace = meta.get('executionTrace') if isinstance(meta.get('executionTrace'), dict) else {}
    request = meta.get('requestShaping') if isinstance(meta.get('requestShaping'), dict) else {}
    agent_meta = meta.get('agentMeta') if isinstance(meta.get('agentMeta'), dict) else {}
    receipt = agent_meta.get('terminalReceipt') if isinstance(agent_meta.get('terminalReceipt'), dict) else {}
    tools = receipt.get('successfulToolNames')
    attempts = trace.get('attempts')
    payloads = result.get('payloads')
    texts = [p.get('text') for p in payloads if isinstance(p, dict) and p.get('isReasoning') is not True and isinstance(p.get('text'), str)] if isinstance(payloads, list) else []
    safe_attempts = []
    if isinstance(attempts, list):
        for a in attempts:
            if isinstance(a, dict):
                safe_attempts.append({k: safe_name(a.get(k)) for k in ('provider', 'model', 'result', 'stage') if a.get(k) is not None})
    provider = safe_name(trace.get('winnerProvider'))
    model = safe_name(trace.get('winnerModel'))
    thinking = safe_name(request.get('thinking'))
    exact = texts == [marker]
    tools_clear = isinstance(tools, list) and not tools
    attempts_ok = bool(safe_attempts) and any(a.get('provider') == 'openai' and a.get('model') == 'gpt-6.1-sol' and a.get('result') == 'success' for a in safe_attempts)
    passed = exit_code == 0 and data.get('status') in ('ok', 'completed') and exact and provider == 'openai' and model == 'gpt-6.1-sol' and thinking == 'high' and tools_clear and attempts_ok and trace.get('fallbackUsed') is False
    return {'passed': passed, 'exit': exit_code, 'reply_exact': exact, 'provider': provider, 'model': model,
            'requestShaping': {'thinking': thinking}, 'successful_tools': 'none' if tools_clear else ('present' if isinstance(tools, list) else 'unknown'),
            'fallback_used': trace.get('fallbackUsed') if isinstance(trace.get('fallbackUsed'), bool) else None, 'attempts': safe_attempts}


def safe_name(value):
    return value if isinstance(value, str) and re.fullmatch(r'[A-Za-z0-9_./:@+-]{1,120}', value) else None


def save_json(path, data):
    temp = path.with_name(path.name + '.tmp')
    fd = os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, 'w') as f:
        json.dump(data, f, indent=2); f.write('\n'); f.flush(); os.fsync(f.fileno())
    os.replace(temp, path)


def run_cli(args, stderr_file, timeout):
    try:
        proc = subprocess.run([CLI, *args], capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return None
    if proc.stderr:
        fd = os.open(stderr_file, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
        with os.fdopen(fd, 'a') as f: f.write(proc.stderr)
    return proc


def fleet_one(agent, watch, dev, ino, outdir):
    watch.check(dev, ino)
    session = str(uuid.uuid4())
    marker = 'POSTCUTOVER_' + uuid.uuid4().hex
    msg = f'Reply exactly {marker}. Do not use tools, send messages, or take any other action.'
    proc = run_cli(['agent', '--agent', agent, '--session-id', session, '--message', msg, '--timeout', '90', '--json'], outdir / (agent + '.stderr'), 145)
    watch.check(dev, ino)
    if proc is None: return {'agent': agent, 'passed': False, 'error': 'cli_timeout'}
    try: data = json.loads(proc.stdout)
    except (ValueError, TypeError): return {'agent': agent, 'passed': False, 'exit': proc.returncode, 'error': 'invalid_json'}
    return {'agent': agent, **summarize_agent(data, marker, proc.returncode)}


def sanitized_warm(evidence):
    out = {'canaries': {}}
    for kind, r in evidence.get('canaries', {}).items():
        run = r.get('run') if isinstance(r.get('run'), dict) else {}
        out['canaries'][kind] = {k: r.get(k) for k in ('declarationKey', 'jobId', 'runAttempted', 'runCliExit', 'passed', 'go429Evidence') if k in r}
        out['canaries'][kind]['cleanup'] = r.get('cleanup') if r.get('cleanup') in ('not started', 'removed and verified absent', 'already absent') else 'failed_or_unconfirmed'
        out['canaries'][kind]['verifiedSettings'] = r.get('verifiedSettings')
        out['canaries'][kind]['run'] = {k: safe_name(run.get(k)) for k in ('action', 'status', 'provider', 'model', 'deliveryStatus') if k in run}
        summary = run.get('summary')
        out['canaries'][kind]['run']['reply_exact'] = isinstance(summary, str) and summary.strip() == r.get('marker')
        if r.get('error'): out['canaries'][kind]['error'] = 'canary_failed_details_not_logged'
    return out


def warm_canaries(watch, dev, ino, outdir):
    spec = importlib.util.spec_from_file_location('existing_warm_canaries', WARM)
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    mod.preflight()
    original_call = mod.call
    def no_tail(args, timeout=75):
        if args[:2] == ['sessions', 'tail']:
            return subprocess.CompletedProcess(args, 1, '', '')
        watch.check(dev, ino)
        value = original_call(args, timeout)
        watch.check(dev, ino)
        return value
    mod.call = no_tail
    # The existing helper otherwise writes raw run JSON and session trajectories.
    mod.save = lambda path, evidence: save_json(path, sanitized_warm(evidence))
    evidence = {'canaries': {}}
    destination = outdir / 'warm-canaries.json'
    marker_id = uuid.uuid4().hex
    with contextlib.redirect_stdout(io.StringIO()):
        for kind in ('go_fallback', 'gpt_high'):
            watch.check(dev, ino)
            mod.run_one(kind, marker_id, evidence, destination)
            watch.check(dev, ino)
    safe = sanitized_warm(evidence)
    save_json(destination, safe)
    records = evidence['canaries']
    passed = all(records.get(k, {}).get('passed') is True and records[k].get('cleanup') == 'removed and verified absent' for k in ('go_fallback', 'gpt_high'))
    passed = passed and records['go_fallback'].get('go429Evidence') in (
        'run diagnostic identifies opencode-go and 429', 'correlated gateway log identifies opencode-go and 429')
    return passed


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--old-path-absent-gateway-started', action='store_true')
    parser.add_argument('--retired-dev', type=int, required=True)
    parser.add_argument('--retired-ino', type=int, required=True)
    parser.add_argument('--allow-two-owned-canary-removals', action='store_true')
    args = parser.parse_args()
    if not args.old_path_absent_gateway_started or not args.allow_two_owned_canary_removals:
        parser.error('requires parent cutover confirmation and explicit consent for removing exactly the two owned canary jobs')
    watch = ParentWatch(); watch.start()
    try:
        watch.check(args.retired_dev, args.retired_ino)
        if json.loads((HOME / '.openclaw/openclaw.json').read_text()).get('cron', {}).get('enabled') is not False:
            raise RuntimeError('cron.enabled must remain false')
        os.umask(0o077)
        OUTPUT.mkdir(parents=True, exist_ok=True, mode=0o700)
        if OUTPUT.is_symlink() or OUTPUT.stat().st_uid != os.getuid() or OUTPUT.stat().st_mode & 0o777 != 0o700:
            raise RuntimeError('report directory owner or mode is unsafe')
        outdir = OUTPUT / str(uuid.uuid4()); outdir.mkdir(mode=0o700)
        ready = run_cli(['gateway', 'call', 'agents.list', '--timeout', '120000', '--json'], outdir / 'gateway.stderr', 145)
        watch.check(args.retired_dev, args.retired_ino)
        if ready is None or ready.returncode != 0: raise RuntimeError('gateway RPC not ready')
        data = json.loads(ready.stdout)
        if not isinstance(data, dict) or not isinstance(data.get('agents'), list): raise RuntimeError('invalid gateway agents.list response')
        observed = {x.get('id') for x in data['agents'] if isinstance(x, dict)}
        if not set(AGENTS) <= observed: raise RuntimeError('gateway agent list is incomplete')
        report = {'rpc_ready': True, 'agents': [], 'warm_passed': False, 'finance_and_workspace_guards': 'NOT RUN: no unambiguous read-only command in jobs-completion.md'}
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
            futures = [pool.submit(fleet_one, agent, watch, args.retired_dev, args.retired_ino, outdir) for agent in AGENTS]
            for future in concurrent.futures.as_completed(futures):
                try: report['agents'].append(future.result())
                except Exception: report['agents'].append({'passed': False, 'error': 'execution_or_path_guard_failed'})
                save_json(outdir / 'report.json', report)
        watch.check(args.retired_dev, args.retired_ino)
        if len(report['agents']) == 11 and all(x['passed'] for x in report['agents']):
            report['warm_passed'] = warm_canaries(watch, args.retired_dev, args.retired_ino, outdir)
        watch.check(args.retired_dev, args.retired_ino)
        report['passed'] = len(report['agents']) == 11 and all(x['passed'] for x in report['agents']) and report['warm_passed']
        save_json(outdir / 'report.json', report)
        print(f"report={outdir / 'report.json'} fleet={sum(bool(x['passed']) for x in report['agents'])}/11 warm={report['warm_passed']}")
        return 0 if report['passed'] else 1
    finally:
        watch.close()


if __name__ == '__main__':
    try: raise SystemExit(main())
    except Exception as exc:
        # No raw gateway output, provider error, nonce or credential is printed.
        print('verification refused or failed: ' + type(exc).__name__)
        raise SystemExit(1)
