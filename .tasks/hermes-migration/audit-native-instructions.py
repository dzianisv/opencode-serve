#!/usr/bin/env python3
"""Read-only prompt-path audit; never runs agents, credentials, boards, or services."""
from pathlib import Path
import hashlib
import json
import re
import stat

BASE = Path('/home/engineer/.openclaw/workspaces')
BACKUPS = [Path('/home/engineer/.local/state/hermes-migration/native-instruction-backup-20261115'),
           Path('/home/engineer/.local/state/hermes-migration/native-instruction-followup-20261115')]
AGENTS = ('product-lead-agentpod', 'product-lead-vibebrowser', 'software-engineer',
          'support-engineer', 'corporate-lawyer', 'marketing-manager', 'alfred',
          'financial-advisor', 'swe-architect', 'swe-architect-reviewer', 'reviewer')
SIX = AGENTS[:6]
PATTERN = re.compile(r'(?i)\bhermes\s+(?:kanban|send|skills|sessions|auth|update|computer-use|gateway)|'
                     r'\.hermes/|HERMES_HOME|\bkanban_(?:create|claim|complete|comment|list|show|request_review|request_changes|block)')
failures = []
latest = {}
for root in BACKUPS:
    if stat.S_IMODE(root.stat().st_mode) != 0o700:
        failures.append(f'backup directory mode: {root}')
    records = json.loads((root / 'manifest.json').read_text())
    for r in records:
        p, b = Path(r['path']), Path(r['backup'])
        digest = hashlib.sha256(b.read_bytes()).hexdigest()
        if digest != r['before_sha256'] or stat.S_IMODE(b.stat().st_mode) != 0o600:
            failures.append(f'backup invalid: {b}')
        if str(p) in latest and latest[str(p)] != r['before_sha256']:
            failures.append(f'backup chain mismatch: {p}')
        latest[str(p)] = r['after_sha256']
for name, expected in latest.items():
    p = Path(name)
    if p.is_symlink() or hashlib.sha256(p.read_bytes()).hexdigest() != expected:
        failures.append(f'live instruction changed after edit: {p}')

agents = []
for agent in AGENTS:
    w = BASE / agent
    text = (w / 'AGENTS.md').read_text()
    if not text.startswith('## Native OpenClaw runtime and coordination'):
        failures.append(f'native precedence missing: {agent}')
    checks = ['Do not run the retired Hermes CLI', 'native OpenClaw tools', 'GitHub issues',
              'snapshot is read-only', 'If no suitable identity is available']
    if any(s not in text for s in checks):
        failures.append(f'incomplete native guard: {agent}')
    residual = []
    for name in ('AGENTS.md', 'SOUL.md', 'TOOLS.md', 'USER.md', 'IDENTITY.md'):
        p = w / name
        if p.is_file() and not p.is_symlink():
            hits = [i for i, line in enumerate(p.read_text(errors='replace').splitlines(), 1) if PATTERN.search(line)]
            if hits:
                residual.append({'file': name, 'lines': hits})
    skills = []
    sd = w / 'skills'
    if sd.is_dir() and not sd.is_symlink():
        for entry in sd.iterdir():
            p = entry / 'SKILL.md'
            if p.is_file() and not p.is_symlink() and PATTERN.search(p.read_text(errors='replace')):
                skills.append(entry.name)
    agents.append({'agent': agent, 'bootstrap_residual': residual,
                   'skill_entrypoints_with_legacy_patterns': sorted(skills)})

for agent in SIX:
    p = BASE / agent / 'skills/hermes-kanban-delegation/SKILL.md'
    t = p.read_text()
    if 'platform_board.py' not in t or re.search(r'\bhermes\s+kanban\b', t, re.I):
        failures.append(f'legacy delegation skill: {p}')
    for name in ('github-code-review', 'github-issues', 'github-pr-workflow', 'github-repo-management'):
        p = BASE / agent / 'skills' / name / 'SKILL.md'
        t = p.read_text()
        setup = t.split('```bash\n', 1)[1].split('```', 1)[0]
        if 'gh auth status' not in setup or 'HERMES_HOME' in setup or '.hermes/' in setup:
            failures.append(f'legacy GitHub setup: {p}')

result = {'files_verified': len(latest), 'backup_versions_verified': sum(len(json.loads((p/'manifest.json').read_text())) for p in BACKUPS),
          'failures': failures, 'agents': agents, 'test_type': 'static instruction and backup audit only',
          'agent_behavior_tested': False, 'existing_session_reload_verified': False}
print(json.dumps(result, indent=2))
if failures:
    raise SystemExit(1)
