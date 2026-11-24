import contextlib
import importlib.util
import io
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('guards', Path(__file__).with_name('platform_guards.py'))
guards = importlib.util.module_from_spec(spec)
spec.loader.exec_module(guards)


class Tests(unittest.TestCase):
    def test_disk_below_floor(self):
        out = io.StringIO()
        with patch.object(guards.shutil, 'disk_usage', return_value=type('D', (), {'free': 2 * 1024**3})()), contextlib.redirect_stdout(out):
            guards.disk()
        self.assertIn('DISK LOW: 2.0 GiB', out.getvalue())

    def test_disk_healthy_silent(self):
        out = io.StringIO()
        with patch.object(guards.shutil, 'disk_usage', return_value=type('D', (), {'free': 7 * 1024**3})()), contextlib.redirect_stdout(out):
            guards.disk()
        self.assertEqual('', out.getvalue())

    def test_workspace_missing_is_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            board = root / 'board'
            board.mkdir()
            with sqlite3.connect(board / 'kanban.db') as c:
                c.execute('create table tasks(id text, status text, workspace_path text, workspace_kind text)')
                c.execute('insert into tasks values (?, ?, ?, ?)', ('t_example', 'ready', '/not/a/real/workspace', 'worktree'))
            out = io.StringIO()
            with patch.object(guards, 'ROOT', root), contextlib.redirect_stdout(out):
                guards.workspace()
            self.assertIn('WORKSPACE MISSING: board/t_example', out.getvalue())


if __name__ == '__main__':
    unittest.main()
