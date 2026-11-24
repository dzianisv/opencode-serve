import importlib.util
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('relocate', Path(__file__).with_name('relocate-workspaces.py'))
relocate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(relocate)


class SmallFixtureTest(unittest.TestCase):
    def setUp(self):
        base = Path.home() / '.local/state/hermes-migration'
        self.tmp = tempfile.TemporaryDirectory(prefix='relocation-helper-test-', dir=base)
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def test_noreplace_keeps_existing_destination_and_inode(self):
        source = self.root / 'source'
        dest = self.root / 'dest'
        source.mkdir()
        dest.mkdir()
        (dest / 'keep').write_text('original')
        inode = source.stat().st_ino
        with self.assertRaises(FileExistsError):
            relocate.rename_noreplace(source, dest)
        self.assertEqual((dest / 'keep').read_text(), 'original')
        target = self.root / 'new'
        relocate.rename_noreplace(source, target)
        self.assertEqual(target.stat().st_ino, inode)

    def test_atomic_journal_is_private(self):
        path = self.root / 'journal.json'
        relocate.atomic_json(path, {'steps': ['intent']})
        relocate.atomic_json(path, {'steps': ['done']})
        self.assertEqual(json.loads(path.read_text()), {'steps': ['done']})
        self.assertEqual(path.stat().st_mode & 0o777, 0o600)

    def test_moved_standalone_repo_can_repair_without_worktrees(self):
        old = self.root / 'old'
        new = self.root / 'new'
        subprocess.run(['git', 'init', '-q', str(old)], check=True, capture_output=True)
        (old / 'tracked').write_text('tracked')
        subprocess.run(['git', '-C', str(old), 'add', 'tracked'], check=True, capture_output=True)
        subprocess.run(['git', '-C', str(old), '-c', 'core.hooksPath=/dev/null', '-c', 'commit.gpgsign=false', '-c', 'user.name=test',
                        '-c', 'user.email=test@example.invalid', 'commit', '-qm', 'fixture'], check=True, capture_output=True)
        (old / 'untracked').write_text('preserve')
        before = relocate.snapshot(old)
        relocate.rename_noreplace(old, new)
        relocate.git(['--git-dir=' + str(new / '.git'), 'worktree', 'repair', str(new)])
        self.assertEqual(before, relocate.snapshot(new))
        self.assertEqual((new / 'untracked').read_text(), 'preserve')

    def test_receipt_checks_offhost_archive_and_source_identity(self):
        source = self.root / 'source'
        roots = [source / 'one', source / 'two', source / 'three']
        admin = source / '.git'
        for path in [*roots, admin]:
            path.mkdir(parents=True)
        receipt = {'schema': 'openclaw-workspace-relocation-v1', 'archive_verified': True, 'source_match_verified': True,
                   'key_pass_verified': True, 'verified_at': 'test', 'verification_method': 'fixture',
                   'inventory_sha256': 'a' * 64, 'sources': {str(p): {'dev': p.stat().st_dev, 'ino': p.stat().st_ino, 'uid': os.getuid()} for p in [*roots, admin]},
                   'archive': {'location': 'ssh', 'host': relocate.ARCHIVE_HOST, 'path': relocate.ARCHIVE_PATH,
                               'sha256': 'b' * 64, 'identity': {'dev': 9, 'ino': 123, 'size': 1234, 'mtime_ns': 123456789}}}
        path = self.root / 'receipt.json'
        path.write_text(json.dumps(receipt))
        path.chmod(0o600)
        with patch.object(relocate, 'SOURCE', source), patch.object(relocate, 'ROOTS', roots), patch.object(relocate, 'ADMIN', admin), patch.object(relocate, 'UID', os.getuid()):
            relocate.validate_receipt(path, 'a' * 64)
            for field, value in [('host', 'root@wrong-host'), ('path', '/wrong/path'), ('location', 'local'), ('sha256', 'invalid')]:
                with self.subTest(field=field):
                    original = receipt['archive'][field]
                    receipt['archive'][field] = value
                    path.write_text(json.dumps(receipt))
                    with self.assertRaisesRegex(RuntimeError, 'off-host archive'):
                        relocate.validate_receipt(path, 'a' * 64)
                    receipt['archive'][field] = original
            original_identity = receipt['archive']['identity']
            for invalid in (None, {}, {'dev': 9, 'ino': 123, 'size': 1234},
                            {'dev': 9, 'ino': True, 'size': 1234, 'mtime_ns': 123456789}):
                with self.subTest(identity=invalid):
                    receipt['archive']['identity'] = invalid
                    path.write_text(json.dumps(receipt))
                    with self.assertRaisesRegex(RuntimeError, 'remote archive identity'):
                        relocate.validate_receipt(path, 'a' * 64)
            receipt['archive']['identity'] = original_identity
            for field in ('archive_verified', 'source_match_verified', 'key_pass_verified'):
                with self.subTest(attestation=field):
                    receipt[field] = False
                    path.write_text(json.dumps(receipt))
                    with self.assertRaisesRegex(RuntimeError, 'attestations'):
                        relocate.validate_receipt(path, 'a' * 64)
                    receipt[field] = True
            path.write_text(json.dumps(receipt))
            with self.assertRaisesRegex(RuntimeError, 'inventory hash mismatch'):
                relocate.validate_receipt(path, 'c' * 64)
            receipt['sources'][str(roots[0])]['ino'] += 1
            path.write_text(json.dumps(receipt))
            with self.assertRaisesRegex(RuntimeError, 'source identity changed'):
                relocate.validate_receipt(path, 'a' * 64)


if __name__ == '__main__':
    unittest.main(verbosity=2)
