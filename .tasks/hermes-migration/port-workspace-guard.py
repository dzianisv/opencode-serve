#!/usr/bin/env python3
"""Port the existing workspace guard without touching historical source data."""
import hashlib
import os
import shutil
from pathlib import Path

home = Path.home()
path = home / ".local/share/openclaw-platform/bin/platform_guards.py"
backup = home / ".local/state/hermes-migration/platform-guards-before-workspace-port.py"
expected = "7205c7b488ef25a17e7875a9dcb625bbafa97af37d3b632f57f7e23aeabf1774"
original = path.read_bytes()
if hashlib.sha256(original).hexdigest() != expected:
    raise SystemExit("guard changed concurrently; refusing overwrite")
if backup.exists():
    raise SystemExit("backup already exists; refusing overwrite")
shutil.copyfile(path, backup)
os.chmod(backup, 0o600)
text = original.decode()
start = text.index("def workspace():\n")
end = text.index("\ndef load_state():", start)
replacement = '''def workspace():
    """Check live agent workspaces plus relocated existing historical worktrees.

    Archived task rows are not live tasks. Missing historical rows are ignored;
    only existing relocated worktrees can be checked for a VibeWebAgent stub.
    """
    findings = {}
    home = Path.home()
    try:
        cfg = json.loads((home / '.openclaw/openclaw.json').read_text())
        entries = cfg.get('agents', {}).get('entries', {})
        for agent, entry in entries.items():
            raw = entry.get('workspace')
            if raw and not Path(raw).expanduser().is_dir():
                findings[f'workspace-native-missing:{agent}'] = f'WORKSPACE MISSING: OpenClaw agent {agent} workspace is unavailable.'
    except (OSError, ValueError, TypeError):
        findings['workspace-native-unknown:config'] = 'WORKSPACE UNKNOWN: cannot inspect OpenClaw agent workspace configuration.'
    old = home / '.hermes/kanban'
    moved = home / '.local/share/openclaw-migrated-data/kanban'
    for db in sorted(ROOT.glob('*/kanban.db')):
        c = sqlite3.connect(f'file:{db}?mode=ro', uri=True)
        try:
            for task, status, raw in c.execute("SELECT id,status,workspace_path FROM tasks WHERE workspace_kind='worktree' AND status IN ('running','ready','scheduled')"):
                if not raw:
                    continue
                path = Path(raw).expanduser()
                try:
                    rel = path.relative_to(old)
                except ValueError:
                    pass
                else:
                    # Never touch source; after cutover the parent moves each
                    # root preserving its path below the kanban directory.
                    path = moved / rel
                try:
                    exists = path.is_dir()
                except OSError:
                    continue  # historical inaccessible, not a live blocker
                if not exists:
                    continue  # historical missing, not a live blocker
                who = f'{db.parent.name}/{task}'
                try:
                    r = subprocess.run(['git', '-C', str(path), 'config', '--get', 'remote.origin.url'], capture_output=True, text=True, timeout=15)
                except (OSError, subprocess.TimeoutExpired):
                    findings[f'workspace-unknown:{task}'] = f'WORKSPACE UNKNOWN: {who}: cannot inspect existing workspace origin.'
                    continue
                if r.returncode:
                    findings[f'workspace-unknown:{task}'] = f'WORKSPACE UNKNOWN: {who}: cannot inspect existing workspace origin.'
                elif 'VibeWebAgent' in r.stdout and not (Path(path, '.git').exists() and Path(path, 'lib/extension/tools').is_dir()):
                    findings[f'workspace-stub:{task}'] = f'WORKSPACE STUB: {who} ({status}) {path}; inspect current ownership before action.'
        finally:
            c.close()
    return findings

'''
text = text[:start] + replacement + text[end:]
old = "    cleared = sorted(k for k in previous if k.startswith(prefix) and k not in current)\n"
new = "    cleared = [] if a.guard == 'workspace' else sorted(k for k in previous if k.startswith(prefix) and k not in current)\n"
if old not in text:
    raise SystemExit("guard state logic changed; refusing overwrite")
text = text.replace(old, new)
temp = path.with_name(path.name + ".migration-new")
temp.write_text(text)
os.chmod(temp, 0o700)
if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
    raise SystemExit("guard changed concurrently; prepared file not applied")
os.replace(temp, path)
print("workspace guard ported; private backup saved")
