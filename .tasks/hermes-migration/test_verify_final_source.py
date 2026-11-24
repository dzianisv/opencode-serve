import base64
import copy
import io
import json
from pathlib import Path
import runpy
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch


HERE = Path(__file__).resolve().parent


def record(name, stamp=1):
    return {'p': base64.b64encode(name.encode()).decode(),
            'm': [16832 if name == '.hermes' else 33152, 1002, 1002, 1, stamp, 2049, 42, 1, 0, stamp],
            'xattrs': {}}


def lines(records):
    return b''.join(json.dumps(r).encode() + b'\n' for r in records)


class FakeProcess:
    def __init__(self, records):
        self.stdout = io.BytesIO(lines(records))

    def wait(self, timeout=None):
        return 0

    def poll(self):
        return 0


class SourceGateTest(unittest.TestCase):
    def run_gate(self, change=None, with_delta=True):
        original = [record('.hermes'), record('.hermes/config'), record('.hermes/kanban.db')]
        root = record('.hermes', 2)
        delta = [root, record('.hermes/.openclaw-kanban-wake'),
                 record('.hermes/.openclaw-kanban-wake/cursor.json'), record('.hermes/kanban.db', 2)]
        current = [copy.deepcopy(delta[0]), copy.deepcopy(delta[1]), copy.deepcopy(delta[2]),
                   copy.deepcopy(original[1]), copy.deepcopy(delta[3])] if with_delta else copy.deepcopy(original)
        if change:
            change(original, delta, current)
        with tempfile.TemporaryDirectory(prefix='source-gate-fixture-') as directory:
            home = Path(directory)
            scripts = home / 'fixture'
            (scripts / 'archive_helpers').mkdir(parents=True)
            (home / '.local/state/hermes-archive').mkdir(parents=True)
            script = scripts / 'verify_final_source.py'
            script.write_text((HERE / script.name).read_text())
            (scripts / 'archive_helpers/hermes_archive.py').write_text("REMOTE = 'pass'\n")
            receipt = {'remote_full_content_authentication_verified': True,
                       'permanent_laptop_key_prefix_verified': True, 'entries': len(original),
                       'sha256': '1' * 64, 'after_manifest': '/var/backups/hermes/dev-1/run-fixture/after.jsonl'}
            (scripts / 'archive-verification.json').write_text(json.dumps(receipt))
            args = [str(script)]
            if with_delta:
                dr = {'remote_full_content_authentication_verified': True,
                      'permanent_laptop_key_full_archive_verified': True, 'entries': len(delta),
                      'sha256': '2' * 64, 'after_manifest': '/var/backups/hermes/dev-1/run-delta/after.jsonl'}
                dp = scripts / 'delta.json'
                dp.write_text(json.dumps(dr))
                args += ['--board-delta-receipt', str(dp)]
            processes = iter([FakeProcess(original), FakeProcess(current)])
            with patch('sys.argv', args), patch('pathlib.Path.home', return_value=home), \
                    patch('subprocess.Popen', side_effect=lambda *a, **k: next(processes)), \
                    patch('subprocess.run', return_value=SimpleNamespace(returncode=0, stdout=lines(delta))), \
                    patch('sys.stdout', io.StringIO()):
                runpy.run_path(str(script), run_name='__main__')
            return json.loads((scripts / 'final-source-match.json').read_text())

    def test_original_snapshot_exact(self):
        self.assertTrue(self.run_gate(with_delta=False)['all_metadata_records_equal'])

    def test_board_delta_only_exact_combined_coverage(self):
        result = self.run_gate()
        self.assertEqual(result['source_entries'], 5)
        self.assertEqual(result['board_delta_sha256'], '2' * 64)

    def test_non_board_change_refused(self):
        def change(old, delta, current):
            current[3]['m'][9] = 99
        with self.assertRaises(SystemExit):
            self.run_gate(change)

    def test_missing_delta_file_refused(self):
        with self.assertRaises(SystemExit):
            self.run_gate(lambda old, delta, current: current.pop(2))

    def test_root_identity_change_refused(self):
        def change(old, delta, current):
            delta[0]['m'][6] = current[0]['m'][6] = 999
        with self.assertRaises(SystemExit):
            self.run_gate(change)

    def test_uncovered_new_file_refused(self):
        with self.assertRaises(SystemExit):
            self.run_gate(lambda old, delta, current: current.insert(3, record('.hermes/extra')))


if __name__ == '__main__':
    unittest.main()
