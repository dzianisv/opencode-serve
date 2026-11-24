#!/usr/bin/env python3
"""Tiny local fixtures only: no real board, gateway or credential access."""
import importlib.util
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('board_relocate', Path(__file__).with_name('relocate-native-board.py'))
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)


class BoardFixtures(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='board-relocation-fixture-')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve(); os.chmod(self.root, 0o700)
        self.home = self.root / 'home'; self.home.mkdir(mode=0o700)
        self.src = self.home / '.hermes'; self.src.mkdir(mode=0o700)
        self.state = self.home / '.local/state/hermes-migration'; self.state.mkdir(parents=True, mode=0o700)
        self.config = self.home / '.openclaw/openclaw.json'; self.config.parent.mkdir(parents=True, mode=0o700)
        (self.home / '.openclaw/state').mkdir(mode=0o700)
        self.dest = self.home / '.openclaw/state/kanban/agentpod'
        self.board = self.state / 'current-board-state-before-move.json'
        self.journal = self.state / 'native-board-relocation-journal.json'
        self.backup = self.state / 'native-board-openclaw-config.before.json'
        self.patches = [patch.object(m, k, v) for k, v in {'HOME': self.home, 'SOURCE': self.src, 'DEST': self.dest,
            'STATE': self.state, 'CONFIG': self.config, 'BOARD_STATE': self.board, 'JOURNAL': self.journal,
            'BACKUP': self.backup, 'UID': os.getuid()}.items()]
        for p in self.patches: p.start(); self.addCleanup(p.stop)
        self.db = self.src / 'kanban.db'
        con = sqlite3.connect(self.db)
        for name in m.TABLES: con.execute('CREATE TABLE "' + name + '" (id INTEGER PRIMARY KEY)')
        con.execute('INSERT INTO task_events VALUES (9)'); con.commit(); con.close()
        self.wake = self.src / '.openclaw-kanban-wake'; self.wake.mkdir(mode=0o700)
        (self.wake / 'cursor.json').write_text('{"cursor":9}')
        (self.wake / 'delivered.json').write_text('{"fixture":true}')
        self.cfg = {'plugins': {'entries': {'kanban-wake': {'enabled': True, 'config': {'other': 'preserve'}}}}, 'other': {'preserve': 123}}
        self.config.write_text(json.dumps(self.cfg)); os.chmod(self.config, 0o600)
        snapshot = {'at': '2026-11-16T00:00:00+00:00', 'quick_check': 'ok', 'main_db_bytes': self.db.stat().st_size,
                    'main_db_sha256': m.file_hash(self.db), 'wal_bytes': 0,
                    'row_counts': {n: 1 if n == 'task_events' else 0 for n in m.TABLES}, 'max_event_id': 9,
                    'wake_file_sha256': {x.name: m.file_hash(x) for x in self.wake.iterdir()}}
        self.board.write_text(json.dumps(snapshot)); os.chmod(self.board, 0o600)
        self.full = 'a' * 64; self.delta = 'b' * 64
        self.match = self.state / 'fixture-match.json'; self.delta_receipt = self.state / 'fixture-delta.json'
        self.match_data = {'checked_at': '2026-11-16T01:00:00+00:00', 'all_metadata_records_equal': True,
            'archive_sha256': self.full, 'board_delta_sha256': self.delta, 'source_entries': 5, 'canonical_metadata_sha256': 'c' * 64}
        self.delta_data = {'archive_location': m.DELTA_LOCATION, 'sha256': self.delta,
            'remote_full_content_authentication_verified': True, 'permanent_laptop_key_full_archive_verified': True,
            'board_state_sha256': m.file_hash(self.board)}
        self.write_receipts()

    def write_receipts(self):
        for p, value in [(self.match, self.match_data), (self.delta_receipt, self.delta_data)]:
            p.write_text(json.dumps(value)); os.chmod(p, 0o600)

    def test_receipt_attestations_hashes_and_permissions(self):
        m.verified_receipts(self.match, self.delta_receipt, self.full, self.delta)
        for key in ('remote_full_content_authentication_verified', 'permanent_laptop_key_full_archive_verified'):
            original = self.delta_data[key]; self.delta_data[key] = False; self.write_receipts()
            with self.assertRaises(RuntimeError): m.verified_receipts(self.match, self.delta_receipt, self.full, self.delta)
            self.delta_data[key] = original
        self.delta_data['archive_location'] = 'wrong'; self.write_receipts()
        with self.assertRaises(RuntimeError): m.verified_receipts(self.match, self.delta_receipt, self.full, self.delta)
        self.delta_data['archive_location'] = m.DELTA_LOCATION; self.write_receipts(); os.chmod(self.match, 0o644)
        with self.assertRaises(RuntimeError): m.verified_receipts(self.match, self.delta_receipt, self.full, self.delta)

    def test_missing_or_mismatched_combined_evidence_refused(self):
        self.match_data['all_metadata_records_equal'] = False; self.write_receipts()
        with self.assertRaises(RuntimeError): m.verified_receipts(self.match, self.delta_receipt, self.full, self.delta)
        self.match_data['all_metadata_records_equal'] = True; self.match_data['board_delta_sha256'] = 'e' * 64; self.write_receipts()
        with self.assertRaises(RuntimeError): m.verified_receipts(self.match, self.delta_receipt, self.full, self.delta)

    def test_gateway_must_be_stopped_and_pid_zero(self):
        with patch.object(m.subprocess, 'run', return_value=subprocess.CompletedProcess([], 0, 'ActiveState=inactive\nMainPID=0\n', '')): m.gateway_stopped()
        for output in ('ActiveState=active\nMainPID=0\n', 'ActiveState=failed\nMainPID=123\n'):
            with patch.object(m.subprocess, 'run', return_value=subprocess.CompletedProcess([], 0, output, '')):
                with self.assertRaises(RuntimeError): m.gateway_stopped()

    def test_symlink_in_wake_refused(self):
        (self.wake / 'link').symlink_to(self.wake / 'cursor.json')
        with self.assertRaises(RuntimeError): m.wake_tree(self.wake)

    @unittest.skipUnless(sys.platform == 'linux', 'Linux renameat2 and Landlock required')
    def test_rename_noreplace_preserves_existing_destination(self):
        s = self.root / 'source'; d = self.root / 'destination'; s.write_text('source'); d.write_text('destination')
        with self.assertRaises(FileExistsError): m.rename_noreplace(s, d)
        self.assertEqual(s.read_text(), 'source'); self.assertEqual(d.read_text(), 'destination')

    def arguments(self):
        return ['fixture', '--parent-attests-quiesced-and-verified', '--source-match-receipt', str(self.match),
                '--board-delta-receipt', str(self.delta_receipt), '--expected-full-sha256', self.full,
                '--expected-delta-sha256', self.delta]

    @unittest.skipUnless(sys.platform == 'linux', 'Linux renameat2 required')
    def test_full_fixture_move_preserves_inodes_and_only_changes_one_config_field(self):
        for n in ('kanban.db-wal', 'kanban.db-shm'): (self.src / n).write_bytes(b'')
        before = {n: (self.src / n).stat().st_ino for n in m.NAMES}
        result = {'quick_check': 'ok', 'row_counts': json.loads(self.board.read_text())['row_counts'], 'max_event_id': 9}
        fake = subprocess.CompletedProcess([], 0, json.dumps(result), '')
        with patch.object(sys, 'argv', self.arguments()), patch.object(m.Path, 'home', return_value=self.home), \
             patch.object(m, 'gateway_stopped'), patch.object(m.subprocess, 'run', return_value=fake):
            m.main()
        self.assertEqual({n: (self.dest / n).stat().st_ino for n in m.NAMES}, before)
        current = json.loads(self.config.read_text()); current['plugins']['entries']['kanban-wake']['config'].pop('boardDbPath')
        self.assertEqual(current, self.cfg)
        self.assertEqual(json.loads(self.backup.read_text()), self.cfg)
        self.assertEqual(self.backup.stat().st_mode & 0o777, 0o600)
        self.assertTrue(json.loads(self.journal.read_text())['complete'])

    @unittest.skipUnless(sys.platform == 'linux', 'Linux renameat2 required')
    def test_missing_plugin_config_is_created_with_only_board_path(self):
        del self.cfg['plugins']['entries']['kanban-wake']['config']; self.config.write_text(json.dumps(self.cfg))
        result = {'quick_check': 'ok', 'row_counts': json.loads(self.board.read_text())['row_counts'], 'max_event_id': 9}
        with patch.object(sys, 'argv', self.arguments()), patch.object(m.Path, 'home', return_value=self.home), \
             patch.object(m, 'gateway_stopped'), patch.object(m.subprocess, 'run', return_value=subprocess.CompletedProcess([], 0, json.dumps(result), '')):
            m.main()
        self.assertEqual(json.loads(self.config.read_text())['plugins']['entries']['kanban-wake']['config'], {'boardDbPath': str(self.dest / 'kanban.db')})

    @unittest.skipUnless(sys.platform == 'linux', 'Linux renameat2 required')
    def test_partial_failure_leaves_originals_and_journal_for_manual_recovery(self):
        (self.src / 'kanban.db-wal').write_bytes(b'')
        real_rename = m.rename_noreplace
        def fail_second(src, dst):
            if src.name == 'kanban.db-wal': raise OSError('fixture interruption')
            return real_rename(src, dst)
        with patch.object(sys, 'argv', self.arguments()), patch.object(m.Path, 'home', return_value=self.home), \
             patch.object(m, 'gateway_stopped'), patch.object(m, 'rename_noreplace', side_effect=fail_second):
            with self.assertRaises(OSError): m.main()
        self.assertTrue((self.dest / 'kanban.db').is_file()); self.assertTrue((self.src / 'kanban.db-wal').is_file())
        j = json.loads(self.journal.read_text()); self.assertFalse(j['complete']); self.assertEqual(j['steps'][-1]['state'], 'intent')
        self.assertEqual(json.loads(self.config.read_text()), self.cfg)

    @unittest.skipUnless(sys.platform == 'linux', 'Linux renameat2 required')
    def test_config_compare_and_swap_refuses_concurrent_edit(self):
        result = {'quick_check': 'ok', 'row_counts': json.loads(self.board.read_text())['row_counts'], 'max_event_id': 9}
        def concurrent_edit(*_args, **_kwargs):
            self.config.write_text('{"newer":"must remain"}')
            return subprocess.CompletedProcess([], 0, json.dumps(result), '')
        with patch.object(sys, 'argv', self.arguments()), patch.object(m.Path, 'home', return_value=self.home), \
             patch.object(m, 'gateway_stopped'), patch.object(m.subprocess, 'run', side_effect=concurrent_edit):
            with self.assertRaisesRegex(RuntimeError, 'config changed'): m.main()
        self.assertEqual(json.loads(self.config.read_text()), {'newer': 'must remain'})
        self.assertEqual(json.loads(self.backup.read_text()), self.cfg)
        j = json.loads(self.journal.read_text()); self.assertEqual(j['steps'][-1]['action'], 'switch_boardDbPath'); self.assertFalse(j['complete'])

    def test_custom_config_and_unrelated_destination_are_refused_before_moves(self):
        bad = json.loads(json.dumps(self.cfg)); bad['plugins']['entries']['kanban-wake']['config']['boardDbPath'] = '/other/user/path'
        self.config.write_text(json.dumps(bad))
        with patch.object(sys, 'argv', self.arguments()), patch.object(m.Path, 'home', return_value=self.home), patch.object(m, 'gateway_stopped'):
            with self.assertRaisesRegex(RuntimeError, 'unexpected existing boardDbPath'): m.main()
        self.assertTrue(self.db.exists()); self.assertFalse(self.journal.exists())
        self.config.write_text(json.dumps(self.cfg)); self.dest.mkdir(parents=True, mode=0o700); (self.dest / 'unrelated').write_text('preserve')
        with patch.object(sys, 'argv', self.arguments()), patch.object(m.Path, 'home', return_value=self.home), patch.object(m, 'gateway_stopped'):
            with self.assertRaisesRegex(RuntimeError, 'destination must be empty'): m.main()
        self.assertTrue(self.db.exists()); self.assertEqual((self.dest / 'unrelated').read_text(), 'preserve')

    @unittest.skipUnless(sys.platform == 'linux' and os.uname().machine == 'x86_64', 'Linux x86_64 Landlock required')
    def test_write_denied_readonly_sqlite_probe(self):
        script = ('import importlib.util,json,sys; from pathlib import Path; '
                  's=importlib.util.spec_from_file_location("m",sys.argv[1]);m=importlib.util.module_from_spec(s);s.loader.exec_module(m); '
                  'print(json.dumps(m.probe(Path(sys.argv[2]),0)))')
        result = subprocess.run([sys.executable, '-B', '-c', script, m.__file__, str(self.db)], capture_output=True, text=True, timeout=15)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)['max_event_id'], 9)
        self.assertEqual(m.file_hash(self.db), json.loads(self.board.read_text())['main_db_sha256'])

    @unittest.skipUnless(sys.platform == 'linux' and os.uname().machine == 'x86_64', 'Linux x86_64 Landlock required')
    def test_wal_readonly_probe_reads_wal_without_changing_db_or_sidecars(self):
        writer = sqlite3.connect(self.db)
        try:
            self.assertEqual(writer.execute('PRAGMA journal_mode=WAL').fetchone()[0], 'wal')
            writer.execute('PRAGMA wal_autocheckpoint=0')
            writer.execute('INSERT INTO task_events VALUES (10)'); writer.commit()
            paths = [self.db, self.src / 'kanban.db-wal', self.src / 'kanban.db-shm']
            self.assertGreater(paths[1].stat().st_size, 0)
            before = [m.file_hash(p) for p in paths]
            script = ('import importlib.util,json,sys; from pathlib import Path; '
                      's=importlib.util.spec_from_file_location("m",sys.argv[1]);m=importlib.util.module_from_spec(s);s.loader.exec_module(m); '
                      'print(json.dumps(m.probe(Path(sys.argv[2]),1)))')
            result = subprocess.run([sys.executable, '-B', '-c', script, m.__file__, str(self.db)], capture_output=True, text=True, timeout=15)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(result.stdout)['max_event_id'], 10)
            self.assertEqual([m.file_hash(p) for p in paths], before)
        finally: writer.close()


if __name__ == '__main__': unittest.main(verbosity=2)
