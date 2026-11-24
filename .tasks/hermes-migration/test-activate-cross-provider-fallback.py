import hashlib
import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('activation', Path(__file__).with_name('activate-cross-provider-fallback.py'))
activation = importlib.util.module_from_spec(spec)
spec.loader.exec_module(activation)


class ActivationTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / 'root'
        self.stage = Path(self.tmp.name) / 'stage'
        (self.root / 'dist').mkdir(parents=True)
        for directory in ('originals', 'patched'):
            (self.stage / directory).mkdir(parents=True)
        hashes = {}
        for name in ('one.mjs', 'two.mjs', 'three.mjs'):
            original, updated = (name + ':old').encode(), (name + ':new').encode()
            (self.root / 'dist' / name).write_bytes(original)
            (self.stage / 'originals' / name).write_bytes(original)
            (self.stage / 'patched' / name).write_bytes(updated)
            hashes[name] = tuple(hashlib.sha256(x).hexdigest() for x in (original, updated))
        for name, value in (('ROOT', self.root), ('STAGE', self.stage), ('HASHES', hashes)):
            p = patch.object(activation, name, value)
            p.start()
            self.addCleanup(p.stop)
        p = patch.object(activation, 'prerequisites')
        p.start()
        self.addCleanup(p.stop)

    def test_activation_and_rollback(self):
        activation.main('activate')
        self.assertEqual((self.root / 'dist/one.mjs').read_bytes(), b'one.mjs:new')
        activation.main('rollback')
        self.assertEqual((self.root / 'dist/one.mjs').read_bytes(), b'one.mjs:old')

    def test_hash_mismatch_refuses_all_changes(self):
        (self.stage / 'patched/two.mjs').write_bytes(b'tampered')
        with self.assertRaisesRegex(RuntimeError, 'hash mismatch'):
            activation.main('activate')
        self.assertEqual((self.root / 'dist/one.mjs').read_bytes(), b'one.mjs:old')

    def test_partial_failure_restores_written_modules(self):
        original_replace = activation.replace_file
        def fail_second(target, source):
            if target.name == 'two.mjs':
                raise OSError('synthetic write failure')
            original_replace(target, source)
        with patch.object(activation, 'replace_file', side_effect=fail_second):
            with self.assertRaisesRegex(OSError, 'synthetic'):
                activation.main('activate')
        self.assertEqual((self.root / 'dist/one.mjs').read_bytes(), b'one.mjs:old')


if __name__ == '__main__':
    unittest.main(verbosity=2)
