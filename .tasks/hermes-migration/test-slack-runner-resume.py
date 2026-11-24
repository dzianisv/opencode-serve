"""Offline safety tests: no network/browser access, no real messages."""
import ast
import contextlib
import io
import json
from pathlib import Path
from types import SimpleNamespace
import unittest

module = ast.parse((Path(__file__).parent / 'run-slack-channel-baseline.py').read_text())
function = next(node for node in module.body if isinstance(node, ast.FunctionDef) and node.name == 'run_one')


class Clock:
    def __init__(self): self.value = 0
    def monotonic(self): self.value += 1; return self.value
    def sleep(self, seconds): self.value += seconds


def fixture(record, deadline=180):
    actions, current = [], {}
    nonce = record['nonce']

    def dispatch(action, *_):
        actions.append(action)
        current['action'] = action
        return {'state': 'started'}

    def await_action(_):
        if current['action'] == 'prepare':
            return {'state': 'waiting-for-reply' if record.get('outgoing') else 'prepared'}
        if current['action'] == 'send-authorized':
            return {'state': 'waiting-for-reply', 'outgoing': {'ts': '100.1'}}
        return {'state': 'correlated-reply-received', 'replies': [{'ts': '101.1', 'text': nonce}]}

    namespace = {'args': SimpleNamespace(route='dm', resume_existing=True, deadline=deadline),
                 'dispatch': dispatch, 'await_action': await_action, 'time': Clock(),
                 'save': lambda: None, 'now': lambda: 'test-time', 'json': json, 'sanitize': lambda value: value}
    exec(compile(ast.Module(body=[function], type_ignores=[]), '<isolated-runner>', 'exec'), namespace)
    with contextlib.redirect_stdout(io.StringIO()):
        namespace['run_one'](record)
    return actions


class ResumeSafety(unittest.TestCase):
    def record(self):
        return {'account_id': 'test-agent', 'nonce': 'test-nonce', 'validated_route': {'channel_id': 'TEST_DM'}}

    def test_known_outgoing_is_read_without_resend(self):
        record = self.record()
        record.update(outgoing={'ts': '100.1'}, send_dispatched_at='earlier')
        actions = fixture(record)
        self.assertNotIn('send-authorized', actions)
        self.assertEqual(record['result'], 'PASS_EXACT_NONCE')

    def test_unknown_prior_send_is_never_retried(self):
        record = self.record()
        record['send_dispatched_at'] = 'earlier'
        actions = fixture(record)
        self.assertEqual(actions, [])
        self.assertEqual(record['result'], 'FAIL_SEND_OR_ROUTE')

    def test_never_attempted_record_gets_one_send(self):
        record = self.record()
        actions = fixture(record)
        self.assertEqual(actions.count('send-authorized'), 1)
        self.assertEqual(record['result'], 'PASS_EXACT_NONCE')

    def test_deadline_gets_final_read_without_resend_or_false_failure(self):
        record = self.record()
        record.update(outgoing={'ts': '100.1'}, send_dispatched_at='earlier')
        actions = fixture(record, deadline=1)
        self.assertNotIn('send-authorized', actions)
        self.assertEqual(actions.count('read'), 1)
        self.assertEqual(record['final_reply']['text'], record['nonce'])
        self.assertEqual(record['result'], 'EXACT_NONCE_OBSERVED_NOT_SETTLED')


if __name__ == '__main__':
    unittest.main()
