#!/usr/bin/env python3
"""Replace specific copied GitHub auth and bootstrap runtime instructions."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re
import stat
import tempfile

BASE = Path('/home/engineer/.openclaw/workspaces')
BACKUP = Path('/home/engineer/.local/state/hermes-migration/native-instruction-followup-20261115')
SIX = ('product-lead-agentpod', 'product-lead-vibebrowser', 'software-engineer',
       'support-engineer', 'corporate-lawyer', 'marketing-manager')
changes = {}
before = {}


def edit(path: Path, fn):
    if not path.is_file() or path.is_symlink() or not path.resolve().is_relative_to(BASE):
        raise RuntimeError(f'unsafe or missing path: {path}')
    old = path.read_bytes()
    new = fn(old.decode()).encode()
    if old == new:
        raise RuntimeError(f'expected change: {path}')
    before[path] = old
    changes[path] = new


for agent in ('software-engineer', 'support-engineer', 'corporate-lawyer', 'marketing-manager'):
    def soul(t):
        old = 'Before calling `kanban_request_review` on any infra/deploy/network change:'
        assert t.count(old) == 1
        return t.replace(old, 'Before requesting independent review on any infra/deploy/network change:')
    edit(BASE / agent / 'SOUL.md', soul)

for agent in ('software-engineer', 'support-engineer', 'corporate-lawyer', 'marketing-manager',
              'product-lead-vibebrowser', 'reviewer', 'swe-architect', 'swe-architect-reviewer'):
    def user(t):
        old = 'Skill paperclip-em-lessons: protocol P1-P11 + ~/.hermes/scripts/{ci-wait,verify-edit}.sh.'
        assert t.count(old) == 1
        return t.replace(old, 'Use the applicable review and verification rules with native tools; do not run retired profile scripts.')
    edit(BASE / agent / 'USER.md', user)

def reviewer_soul(t):
    old = "the card spec (`hermes kanban --board <board> show <id> --json` — the EM's R1..Rn lines, inherited PRD/DESIGN/TDD sections, decision-log entries)"
    new = "the canonical GitHub issue specification (the EM's R1..Rn lines, inherited PRD/DESIGN/TDD sections, decision-log entries; use the read-only archive only for historical context)"
    assert t.count(old) == 1
    t = t.replace(old, new)
    old = '   **Design context is generated, not remembered (Den 2026-10-09):** run `python3 ~/.hermes/profiles/reviewer/scripts/review_context.py <pr> --out <worktree>/../review-context.md` before step 3. It loads the DESIGN page(s) naming this PR/card (only the cited §sections when the PR cites them), the design-index pages for the changed paths, the card brief, and the review rules. If its `CONTEXT GAPS` lists an unreadable page, state that gap in the review; do not review a design you could not read. Notion auth is `NOTION_TOKEN` from `~/.env.d/notion.env`.'
    new = '   **Design context is checked, not remembered (Den 2026-10-09):** read the DESIGN pages and cited sections, design-index pages for changed paths, issue brief, and review rules using the existing authorized Notion API. State any unreadable page as a context gap; do not review a design you could not read.'
    assert t.count(old) == 1
    return t.replace(old, new)
edit(BASE / 'reviewer/SOUL.md', reviewer_soul)

for agent in SIX:
    for name in ('github-code-review', 'github-issues', 'github-pr-workflow', 'github-repo-management'):
        p = BASE / agent / 'skills' / name / 'SKILL.md'
        if not p.is_file():
            continue
        def github(t):
            # The first bash fence is the copied auto-detection code, not task logic.
            head, sep, rest = t.partition('```bash\n')
            assert sep and ('### Setup' in head or '### Quick Auth Detection' in head or '### Setup (for PR interactions)' in head)
            code, end, tail = rest.partition('```')
            assert end and 'HERMES_HOME' in code and 'gh auth status' in code
            safe = ('# Use only an existing, independently verified native GitHub identity.\n'
                    '# Run auth status without printing tokens. If unavailable or wrong for the\n'
                    '# requested action, stop that action and report the exact access blocker.\n'
                    'gh auth status >/dev/null 2>&1 || { printf "%s\\n" "GitHub authentication unavailable" >&2; return 1 2>/dev/null || exit 1; }\n'
                    'AUTH=gh\n')
            # Keep independent repository-detection lines from the original setup.
            if 'REMOTE_URL=$(git remote get-url origin)' in code:
                safe += '\n' + code[code.index('REMOTE_URL=$(git remote get-url origin)'):]
            if '# Get your GitHub username' in code:
                safe += '\nGH_USER=$(gh api user --jq .login)\n'
            return head + '```bash\n' + safe + '```' + tail
        edit(p, github)


def sha(b):
    return hashlib.sha256(b).hexdigest()


if os.environ.get('NATIVE_INSTRUCTION_DRY_RUN') == '1':
    print(json.dumps({'dry_run': True, 'files_planned': len(changes), 'paths': [str(p) for p in changes]}, indent=2))
    raise SystemExit(0)

BACKUP.mkdir(mode=0o700, parents=True, exist_ok=False)
os.chown(BACKUP, 1002, -1)
for p, data in before.items():
    dest = BACKUP / p.relative_to(BASE)
    dest.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    for q in [dest.parent, *dest.parent.parents]:
        if q == BACKUP.parent:
            break
        os.chmod(q, 0o700)
        os.chown(q, 1002, -1)
    fd = os.open(dest, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, 'wb') as f:
        f.write(data)
    os.chown(dest, 1002, -1)
    assert dest.read_bytes() == data
for p, data in before.items():
    if p.is_symlink() or p.read_bytes() != data:
        raise RuntimeError(f'concurrent modification: {p}')
result = []
for p, data in changes.items():
    st = p.stat()
    fd, tmp = tempfile.mkstemp(prefix='.native-instruction-', dir=p.parent)
    try:
        with os.fdopen(fd, 'wb') as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.chmod(tmp, stat.S_IMODE(st.st_mode))
        os.chown(tmp, st.st_uid, st.st_gid)
        if p.is_symlink() or p.read_bytes() != before[p]:
            raise RuntimeError(f'concurrent modification: {p}')
        os.replace(tmp, p)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)
    result.append({'path': str(p), 'backup': str(BACKUP / p.relative_to(BASE)),
                   'before_sha256': sha(before[p]), 'after_sha256': sha(p.read_bytes())})
m = BACKUP / 'manifest.json'
m.write_text(json.dumps(result, indent=2) + '\n')
os.chmod(m, 0o600)
os.chown(m, 1002, -1)
print(json.dumps({'backup': str(BACKUP), 'files_changed': len(result), 'files': result}, indent=2))
