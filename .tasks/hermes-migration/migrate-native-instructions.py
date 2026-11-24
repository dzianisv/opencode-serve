#!/usr/bin/env python3
"""Apply bounded native workspace instruction corrections; never access legacy source."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re
import stat
import tempfile

BASE = Path('/home/engineer/.openclaw/workspaces')
BACKUP = Path('/home/engineer/.local/state/hermes-migration/native-instruction-backup-20261115')
AGENTS = ('product-lead-agentpod', 'product-lead-vibebrowser', 'software-engineer',
          'support-engineer', 'corporate-lawyer', 'marketing-manager', 'alfred',
          'financial-advisor', 'swe-architect', 'swe-architect-reviewer', 'reviewer')
BOARD = '/home/engineer/.local/share/openclaw-platform/bin/platform_board.py'
OVERRIDE = '''## Native OpenClaw runtime and coordination (takes precedence over copied legacy mechanics)

This workspace runs on OpenClaw. Do not run the retired Hermes CLI, its dispatcher, profile wrappers, or commands targeting the legacy `.hermes` tree, even when an older role instruction or skill says to do so. Do not mutate the archived board or interpret its old status as a live worker. Use native OpenClaw tools for allowed agent handoffs and GitHub issues for current ownership, blockers, evidence, and coordination. Before starting, check for an existing issue and active owner; avoid duplicate work. Record the current owner and release it on handoff or completion.

For historical context only, read a named archived board record with `python3 /home/engineer/.local/share/openclaw-platform/bin/platform_board.py <board> show <id>` or list it with `python3 /home/engineer/.local/share/openclaw-platform/bin/platform_board.py <board> list`. The snapshot is read-only and may be stale; old running/blocked states do not prove current execution. It cannot dispatch, assign, comment, or change state.

Use only independently verified native GitHub authentication for the intended author. If no suitable identity is available, report the precise blocker; do not use a retired profile wrapper or invent a credential. Preserve project, personality, evidence and safety rules below; legacy execution, auth, and board commands in copied material are historical and do not override this section.
'''
SKILL = '''---
name: hermes-kanban-delegation
description: Find historical board context or coordinate current work using GitHub issues and native OpenClaw handoffs. Use for legacy kanban, task ownership, or delegation questions.
---

# Historical board and native handoff

The board is an archived snapshot, not a live dispatcher. For historical context only:

```bash
python3 /home/engineer/.local/share/openclaw-platform/bin/platform_board.py <board> list
python3 /home/engineer/.local/share/openclaw-platform/bin/platform_board.py <board> show <id>
```

Use GitHub issues for current work. Search for an existing issue and owner before creating or claiming work. Record the scope, owner, acceptance criteria, evidence, blocker, and handoff on the issue. Use available native OpenClaw agent tools for authorized handoffs; verify actual acceptance and result rather than assuming a worker started. An archived running or blocked status is historical, not proof of a live task. Never mutate the archive or use the retired dispatcher. If native identity, access or handoff is unavailable, report the exact blocker.
'''


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def replace_once(text: str, old: str, new: str) -> str:
    if text.count(old) != 1:
        raise ValueError(f'expected exactly one matching section, found {text.count(old)}')
    return text.replace(old, new, 1)


def main() -> None:
    assert Path(BOARD).is_file()
    assert Path('/home/engineer/.local/share/openclaw-board-archive').is_dir()
    changes: dict[Path, bytes] = {}
    before: dict[Path, bytes] = {}
    for agent in AGENTS:
        p = BASE / agent / 'AGENTS.md'
        if p.is_symlink() or not p.is_file() or not p.resolve().is_relative_to(BASE):
            raise RuntimeError(f'unsafe workspace file: {p}')
        data = p.read_bytes()
        text = data.decode('utf-8')
        if OVERRIDE in text:
            raise RuntimeError(f'override already present: {p}')
        changes[p] = (OVERRIDE + '\n' + text).encode()
        before[p] = data

    for agent in AGENTS:
        p = BASE / agent / 'skills/hermes-kanban-delegation/SKILL.md'
        if not p.exists():
            continue
        if p.is_symlink() or not p.resolve().is_relative_to(BASE):
            raise RuntimeError(f'unsafe skill: {p}')
        before[p] = p.read_bytes()
        changes[p] = SKILL.encode()

    # Remove the exact common legacy read-back block instead of just overriding it.
    for agent in ('software-engineer', 'support-engineer', 'corporate-lawyer', 'marketing-manager'):
        p = BASE / agent / 'AGENTS.md'
        text = changes[p].decode()
        old = '''## Read-back commands

Replace `<board>` with the board slug resolved for the dispatched card.

```bash
hermes kanban --board <board> list
hermes kanban --board <board> show <id> --json
hermes kanban --board <board> log <id>
hermes kanban --board <board> notify-list <id>
```
'''
        new = '''## Current coordination and historical read-back

Use the native coordination instructions above. Archived records are historical only; they cannot show current execution or accept handoffs.
'''
        text = replace_once(text, old, new)
        text = text.replace('See `~/.hermes/delegation-matrix.md` for profile ownership, message ownership, and the coordination protocol so no two agents work the same task simultaneously.',
                            'Use the team routing below and current GitHub issue ownership to prevent duplicate work.')
        text = text.replace('Generated by `python3 /home/engineer/.hermes/scripts/sync-vibebrowser-team.py`; do not hand-edit.',
                            'Native OpenClaw workspace instructions; the retired profile generator is not an update path.')
        text = text.replace('# Local Hermes team', '# Local OpenClaw team')
        text = text.replace('Resolve the project from the dispatched card\'s board and workspace, not from the current working directory. Always use an explicit board flag; another Hermes board may be current globally.',
                            'Resolve the project from the assigned issue and verified workspace, not from the current working directory alone.')
        text = text.replace('child cards created with `hermes kanban --board default create ... --assignee software-engineer` and linked with `link <parent> <child>`',
                            'linked GitHub issues with software-engineer as the named owner')
        if agent == 'software-engineer':
            text = text.replace('- Use the profile wrapper: `PATH=$HOME/.hermes/profiles/software-engineer/bin:$PATH git push origin HEAD:refs/heads/<branch>` then the same wrapper\'s `gh pr create`. It mints the engineer App token itself; an ambient reviewer GH_TOKEN is irrelevant — unset it.',
                                '- Push and open the PR only with independently verified native credentials for the engineer identity. Do not use reviewer credentials for authored changes; if the correct identity is unavailable, report the blocker.')
            text = text.replace('- Only a failing push after using the wrapper is a blocker; paste its exact error.',
                                '- Report the exact push or authentication error without exposing credentials.')
            text = text.replace('- Engineer: when the PR is ready, move YOUR card to review with `kanban_request_review(summary=<PR + head SHA>, reviewer="reviewer")` (CLI: `hermes kanban --board default request-review <id>`). Never create a review card. Reviewer: approve or `kanban_request_changes` on that same card.',
                                '- Engineer: when the PR is ready, record its URL and head SHA on the canonical GitHub issue and request independent review. Reviewer: record the actual review outcome on the PR; do not self-approve.')
            text = text.replace('- EM note: a reopened card re-dispatches its done children; the EM runs `hermes kanban --board default unlink <parent> <child>` first. If you are respawned on an already-finished review, exit with one line and do not re-review.',
                                '- Before restarting work, inspect the current issue and existing exact-head review; do not duplicate an already-finished review.')
        changes[p] = text.encode()

    p = BASE / 'product-lead-vibebrowser' / 'AGENTS.md'
    text = changes[p].decode()
    old = '''## Board commands

```bash
hermes kanban --board vibebrowser list
hermes kanban --board vibebrowser show <id> --json
hermes kanban --board vibebrowser log <id>
hermes kanban --board vibebrowser create "<title>" --assignee software-engineer \\
  --workspace "dir:/home/engineer/workspace/vibebrowser/vibe" --skill pi-cli --priority 1 --body "<spec>"
hermes kanban --board vibebrowser request-review <id> --reviewer reviewer
hermes kanban --board vibebrowser notify-list <id>
```
'''
    text = replace_once(text, old, '''## Current coordination and historical board

Use GitHub issue ownership and native OpenClaw handoffs as described above. The historical `vibebrowser` snapshot can be read but cannot dispatch, receive comments or establish live state.
''')
    text = text.replace('See `~/.hermes/delegation-matrix.md` for profile ownership, message ownership, and the coordination protocol so no two agents work the same task simultaneously.',
                        'Check current GitHub issue ownership and native agent availability before delegating, so no two agents work the same task simultaneously.')
    text = text.replace('GENERATED FILE — run `python3 /home/engineer/.hermes/scripts/build-vibebrowser-lead-profile.py`; do not hand-edit.',
                        'Native OpenClaw workspace instructions; the retired profile generator is not an update path.')
    changes[p] = text.encode()

    common_old = '''## Working on the kanban board

You are a worker on the shared Hermes kanban board, not a chat bot.
- Do the work in your assigned workspace; delegate implementation to `pi --print` rather than hand-editing when the task is a coding task.
- A green exit code and your own summary are NOT evidence. Verify the premise of the ticket with a live measurement before doing any work — if the premise is false, say so and close it rather than inventing work.
- When your part is done, call `hermes kanban request-review <id> --summary "..." --reviewer reviewer`. Never self-close a task that changes code.
'''
    common_new = '''## Working on assigned issues

You are an OpenClaw worker. Work in the verified assigned workspace and use native OpenClaw tools for any authorized delegation. Coordinate through the canonical GitHub issue and request independent review with the PR and exact head SHA; never self-approve.
- A green exit code and your own summary are NOT evidence. Verify the premise of the ticket with a live measurement before doing any work — if the premise is false, say so and close it rather than inventing work.
- Never self-close a task that changes code before the required independent review.
'''
    for agent in ('software-engineer', 'support-engineer', 'corporate-lawyer', 'marketing-manager'):
        p = BASE / agent / 'SOUL.md'
        before[p] = p.read_bytes()
        changes[p] = replace_once(before[p].decode(), common_old, common_new).encode()

    p = BASE / 'product-lead-vibebrowser' / 'SOUL.md'
    before[p] = p.read_bytes()
    text = before[p].decode()
    text = text.replace('## Board discipline (Hermes kanban board `vibebrowser`)', '## Work coordination')
    text = text.replace('- One canonical runnable card per outcome. Before creating or dispatching, inspect `hermes kanban --board vibebrowser list` and matching existing cards.',
                        '- One canonical issue per outcome. Before creating or delegating, inspect matching GitHub issues and current ownership.')
    text = text.replace('- Read back every transition with `hermes kanban --board vibebrowser show <id> --json`. A comment, PID or status label is not execution evidence.',
                        '- Read back the issue and the actual handoff result. A comment, PID or status label is not execution evidence.')
    changes[p] = text.encode()

    for agent in ('reviewer', 'swe-architect', 'swe-architect-reviewer'):
        p = BASE / agent / 'SOUL.md'
        before[p] = p.read_bytes()
        text = before[p].decode()
        text = text.replace('You are a local Hermes worker, not a public-facing bot.', 'You are a native OpenClaw worker, not a public-facing bot.')
        text = text.replace('Product implementation work is Kanban-owned: delegate implementation through `pi` (skill `pi-cli`) in the card-assigned workspace and record the `pi` run on the card. Do not hand-edit product code. Request independent review from profile `reviewer`; never self-approve.',
                            'Product implementation work has a canonical GitHub issue and owner: use native OpenClaw tools for authorized delegation in the assigned workspace and record the handoff on the issue. Do not hand-edit product code. Request independent review from `reviewer`; never self-approve.')
        text = text.replace('Posting a GitHub review (APPROVE / REQUEST_CHANGES / comment) through this profile\'s own `gh` wrapper (agentpodreviewer[bot]) is your job, pre-authorized by the owner (Den 2026-09-30), and is never a "credential use" that needs approval; never verdict BLOCK for it.',
                            'Posting a GitHub review (APPROVE / REQUEST_CHANGES / comment) under the independent reviewer identity is pre-authorized by the owner (Den 2026-09-30). Use only a verified native reviewer credential; if none is available, report the exact blocker.')
        changes[p] = text.encode()

    # Original files are backed up before any target is modified. Refuse reuse.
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
        if digest(dest.read_bytes()) != digest(data):
            raise RuntimeError(f'backup mismatch: {p}')

    # Refuse a stale plan before modifying any file.
    for p, data in before.items():
        if p.is_symlink() or p.read_bytes() != data:
            raise RuntimeError(f'concurrent change: {p}')

    results = []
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
                raise RuntimeError(f'concurrent change before replace: {p}')
            os.replace(tmp, p)
        finally:
            if os.path.exists(tmp):
                os.unlink(tmp)
        results.append({'path': str(p), 'backup': str(BACKUP / p.relative_to(BASE)),
                        'before_sha256': digest(before[p]), 'after_sha256': digest(p.read_bytes())})
    manifest = BACKUP / 'manifest.json'
    manifest.write_text(json.dumps(results, indent=2) + '\n')
    os.chmod(manifest, 0o600)
    os.chown(manifest, 1002, -1)
    print(json.dumps({'backup': str(BACKUP), 'files_changed': len(results), 'files': results}, indent=2))


if __name__ == '__main__':
    main()
