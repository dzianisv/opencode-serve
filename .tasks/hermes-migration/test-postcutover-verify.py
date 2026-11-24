#!/usr/bin/env python3
"""Offline structural fixtures only; no gateway, nonce or credential access."""
import importlib.util
from pathlib import Path
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('postcutover_verify', Path(__file__).with_name('postcutover-verify.py'))
driver = importlib.util.module_from_spec(spec)
spec.loader.exec_module(driver)


def sample():
    return {'status': 'ok', 'result': {'payloads': [{'text': 'FIXTURE_REPLY'}], 'meta': {
        'requestShaping': {'thinking': 'high'},
        'agentMeta': {'terminalReceipt': {'successfulToolNames': []}},
        'executionTrace': {'winnerProvider': 'openai', 'winnerModel': 'gpt-6.1-sol', 'fallbackUsed': False,
                           'attempts': [{'provider': 'openai', 'model': 'gpt-6.1-sol', 'result': 'success', 'stage': 'assistant'}]}}}}


class DriverTests(unittest.TestCase):
    def test_exact_actual_metadata_and_no_tools_required(self):
        self.assertTrue(driver.summarize_agent(sample(), 'FIXTURE_REPLY', 0)['passed'])
        d = sample(); d['result']['meta']['agentMeta']['terminalReceipt']['successfulToolNames'] = ['tool']
        self.assertFalse(driver.summarize_agent(d, 'FIXTURE_REPLY', 0)['passed'])
        d = sample(); del d['result']['meta']['agentMeta']['terminalReceipt']['successfulToolNames']
        self.assertEqual(driver.summarize_agent(d, 'FIXTURE_REPLY', 0)['successful_tools'], 'unknown')
        d = sample(); d['result']['meta']['requestShaping']['thinking'] = 'low'
        self.assertFalse(driver.summarize_agent(d, 'FIXTURE_REPLY', 0)['passed'])
        d = sample(); d['result']['meta']['executionTrace']['winnerProvider'] = 'other'
        self.assertFalse(driver.summarize_agent(d, 'FIXTURE_REPLY', 0)['passed'])
        self.assertFalse(driver.summarize_agent(sample(), 'OTHER', 0)['passed'])

    def test_no_full_response_or_errors_in_summary(self):
        d = sample(); d['result']['private'] = 'PRIVATE_FIXTURE_CONTENT'
        d['result']['meta']['executionTrace']['attempts'][0]['error'] = 'PRIVATE_FIXTURE_CONTENT'
        self.assertNotIn('PRIVATE_FIXTURE_CONTENT', str(driver.summarize_agent(d, 'FIXTURE_REPLY', 0)))
        warm = {'canaries': {'gpt_high': {'marker': 'FIXTURE_REPLY', 'cleanup': 'FAILED: PRIVATE_FIXTURE_CONTENT',
                                         'error': 'PRIVATE_FIXTURE_CONTENT', 'trajectory': 'PRIVATE_FIXTURE_CONTENT',
                                         'run': {'summary': 'FIXTURE_REPLY', 'secret': 'PRIVATE_FIXTURE_CONTENT'}}}}
        safe = driver.sanitized_warm(warm)
        self.assertNotIn('PRIVATE_FIXTURE_CONTENT', str(safe))
        self.assertTrue(safe['canaries']['gpt_high']['run']['reply_exact'])

    def test_prior_eleven_agent_list_and_concurrency(self):
        self.assertEqual(len(driver.AGENTS), 11)
        self.assertEqual(len(set(driver.AGENTS)), 11)
        self.assertIn('reviewer', driver.AGENTS)
        with open(Path(driver.__file__)) as f: self.assertIn('ThreadPoolExecutor(max_workers=2)', f.read())

    def test_guard_refuses_recreated_old_path_before_retired_stat(self):
        with patch.object(driver.os.path, 'lexists', return_value=True), patch.object(driver.os, 'lstat') as lstat:
            with self.assertRaises(RuntimeError): driver.assert_paths(1, 2)
            lstat.assert_not_called()

    def test_guard_requires_recorded_device_inode_and_directory(self):
        class Stat: st_mode = 0o040700; st_dev = 4; st_ino = 5
        with patch.object(driver.os.path, 'lexists', return_value=False), patch.object(driver.os, 'lstat', return_value=Stat()):
            driver.assert_paths(4, 5)
            with self.assertRaises(RuntimeError): driver.assert_paths(4, 6)


if __name__ == '__main__': unittest.main()
