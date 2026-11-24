#!/usr/bin/env python3
"""Bounded native instruction and copied legacy-skill migration on dev-1."""
from __future__ import annotations
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import tempfile

BASE = Path('/home/engineer/.openclaw/workspaces')
BACKUP = Path('/home/engineer/.local/state/hermes-migration/native-instruction-final-20261115')
ARCHIVE = Path('/home/engineer/.local/share/openclaw-legacy-skills-20261115')
SIX = ('product-lead-agentpod', 'product-lead-vibebrowser', 'software-engineer',
       'support-engineer', 'corporate-lawyer', 'marketing-manager')
LEGACY_SKILLS = ('hermes-agent', 'hermes-agent-skill-authoring', 'hermes-desktop-plugins',
                 'hermes-cron-delivery', 'hermes-model-provider-config', 'hermes-multi-agent',
                 'inspecting-hermes-desktop-dom', 'hermes-kanban-notifications',
                 'kanban-default-board-lifecycle', 'kanban-wake-event-triage', 'kanban-lead-decisions')
before: dict[Path, bytes] = {}
changes: dict[Path, bytes] = {}


def edit(p, transform):
    if not p.is_file() or p.is_symlink() or not p.resolve().is_relative_to(BASE):
        raise RuntimeError(f'unsafe file: {p}')
    original = p.read_bytes()
    updated = transform(original.decode()).encode()
    if updated == original:
        raise RuntimeError(f'no change: {p}')
    before[p] = original
    changes[p] = updated


def replace_exact(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f'expected one occurrence of {old[:70]!r}: {text.count(old)}')
    return text.replace(old, new, 1)


def replace_line_prefix(text, prefix, replacement):
    lines = text.splitlines(keepends=True)
    idx = [i for i, line in enumerate(lines) if line.startswith(prefix)]
    if len(idx) != 1:
        raise ValueError(f'expected one line prefix {prefix!r}: {len(idx)}')
    lines[idx[0]] = replacement + ('\n' if lines[idx[0]].endswith('\n') else '')
    return ''.join(lines)


def lead_agents(t):
    substitutions = [
      ('Stages: todo → scheduled → ready', 'Track design, design review, implementation, independent review, deployment and done on the canonical GitHub issue. Owners: design = swe-architect, design review = swe-architect-reviewer, implementation = software-engineer, review = reviewer, deployment = you. Done only after live PROOF passes.'),
      ('## Board (`hermes kanban', '## GitHub issue coordination'),
      ('- Auto-splitting is off.', '- Split an issue into linked outcomes only when it truly contains multiple independent outcomes; avoid automatic duplicate work.'),
      ('- Each heartbeat, also run the three owner checks', '- Each heartbeat, check new-user deployments using `/home/engineer/.openclaw/migration/wrappers/product-lead-agentpod--new_user_deploy_check.py.sh` and check main CI; report only actionable problems and coordinate a canonical P0 issue with software-engineer. For unreviewed green PRs, inspect current GitHub PR and review state rather than invoking the retired review-card dispatcher.'),
      ('- THE PROFILE `.env` NOTION KEY', '- For Mallow pages use the authorized `NOTION_TOKEN` from `~/.env.d/notion.env`; never echo a token. A different Notion integration may lack access to the Decision Log; report its 404 rather than claiming the page was read.'),
      ('See `~/.hermes/delegation-matrix.md`', 'Use the configured native agents and the current GitHub issue owner for coordination; do not duplicate active work.'),
      ('- `hermes kanban create`', '- Before creating an issue, search for the canonical existing outcome; read back the resulting issue and owner.'),
      ('- No status comments on cards.', '- Record handoffs, decisions, blockers and evidence on the canonical GitHub issue; read them back. Keep status updates substantive.'),
      ('- `kanban.max_spawn`', '- A CI check with zero steps and no runner is a billing rejection, not evidence of a test failure or a pass. Use real executed checks and local evidence; do not change a runtime or scheduler to manufacture a green result.'),
      ('- `kanban.max_in_progress_per_profile`', '- Inspect native work ownership and execution evidence before assuming a task is stuck; do not restart services or change worker limits to force progress.'),
      ('- A HANDOFF TO A WORKER MUST', '- Record each handoff on the canonical issue and verify the intended owner can see it; include scope, requirements and evidence.'),
      ('    - The reply-gate scans', '    - Inspect the real result of a diagnostic; do not disguise a retired board command to bypass a gate.'),
      ("- The reply-gate's b_kanban_board", '- Do not invoke retired board commands for diagnostics or operations.'),
      ('- A WORKER THAT PRODUCES ZERO WRITES', '- If a worker makes no progress, inspect its actual tool access and execution evidence. Use an authorized native handoff or verified delegate; independently verify the resulting diff and proof instead of trusting a summary.'),
      ('- A DISPATCH THAT SPAWNS NOTHING', '- Check current native worker ownership, host capacity and actual activity before retrying or reclaiming work. Never interrupt a live owner or raise capacity without checking resource risk.'),
      ('- A KILLED REVIEWER RUN', '- A terminated reviewer has not completed a review. Check the exact PR head and review evidence, retain one canonical owner, and request a fresh independent review if missing.'),
      ('- THE THIRD BINDING FAILURE', '- Every implementation or review brief names the absolute checkout, remote owner/repo and branch. Verify the repository, HEAD and branch before editing; resolve an incorrect workspace binding rather than assuming the requested file is absent.'),
      ('- WHEN THE DISPATCHER CANNOT SPAWN', '- Before retrying a native handoff, inspect its actual status and owner. Preserve live work and maintain one canonical GitHub issue for the outcome.'),
      ('- A CARD THAT SITS UNCLAIMED', '- Before treating an issue as stranded, check current native worker ownership and activity; do not reclaim a live worker or duplicate its work.'),
    ]
    for prefix, replacement in substitutions:
        t = replace_line_prefix(t, prefix, replacement)
    return t


def lead_soul(t):
    substitutions = [
      ('## Board Discipline (Hermes', '## Issue and handoff discipline'),
      ('- Board scope is mandatory:', '- Bind every task to the correct GitHub repository and canonical issue; archived board snapshots are historical only.'),
      ('- One canonical runnable card per outcome;', '- One canonical issue per outcome; search current issues and owners before creating or delegating. Never duplicate existing work.'),
      ('- `hermes kanban create`', '- Verify the intended native handoff was accepted; no archived board subscription can start a worker.'),
      ('- Every handoff needs actual state read-back', '- Every handoff needs current issue and native handoff read-back plus execution evidence (PR or run URL). Comments, PIDs and labels alone are not delivery.'),
      ('- A blocked card is work to resolve', '- A blocked issue is work to resolve: record the standing decision and handoff on the canonical GitHub issue; do not mutate the archived board.'),
      ('- Never inspect a "blocked" verdict', '- Inspect the actual native run and error evidence before trusting a blocked verdict; plumbing errors can masquerade as blockers.'),
      ('  - Parked / not-a-launch-gate work goes', '  - Record parked or non-launch-gate work and its recheck condition on the canonical issue; do not mislabel it as blocked.'),
      ('When you wake, verify the trigger', 'When you wake, verify the trigger and current issue state before acting. A wake is a claim, not evidence.'),
      ('- `kanban-wake` webhook', '- Verify any wake event using current native execution and issue evidence; historical board webhooks do not establish live state.'),
      ('- Heartbeat cron runs every hour.', '- Use configured native heartbeat or automation evidence; do not assume the retired board-audit script is running.'),
      ('- Gateways `ai.hermes.gateway`', '- Service lifecycle is an operator responsibility; do not start, stop or restart a gateway as a board-recovery step.'),
    ]
    for prefix, replacement in substitutions:
        t = replace_line_prefix(t, prefix, replacement)
    return t


edit(BASE/'product-lead-agentpod/AGENTS.md', lead_agents)
edit(BASE/'product-lead-agentpod/SOUL.md', lead_soul)


def pi_skill(t):
    t = replace_exact(t, '- A kanban task needs a worker CLI (`--skill pi`).', '- An authorized native handoff needs an independently verified coding worker.')
    start = t.index('## 3. Kanban delegation\n')
    end = t.index('## Pitfalls\n', start)
    t = t[:start] + '''## 3. Native delegation

Coordinate the outcome and owner on the canonical GitHub issue. Use an available native OpenClaw handoff for authorized delegation; record its accepted result and verify the actual diff and evidence. An archived board cannot dispatch work.

''' + t[end:]
    return t
edit(BASE/'software-engineer/skills/pi-cli/SKILL.md', pi_skill)


def sdlc_skill(t):
    t = replace_exact(t, 'description: Review Kanban handoffs and route verified outcomes.', 'description: Independently review GitHub issue and PR handoffs, and report evidence-backed outcomes.')
    t = replace_exact(t, '    requires_toolsets: [kanban]\nenvironments:\n  - kanban\n', '')
    pairs = [
      ('Independently verify work handed from a Kanban implementation run to the review lane, then approve it, request changes, or escalate.', 'Independently verify an implementation handoff on a GitHub issue and PR, then approve it, request changes, or escalate.'),
      ('- the dispatcher spawned you for a task claimed from the `review` lane;', '- the canonical issue or an authorized native handoff assigns you an independent review;'),
      ('- an implementer submitted a `review_requested` handoff;', '- an implementer submitted a PR or review handoff with an exact head;'),
      ('- A Kanban worker context with the current task and run identifiers.', '- The canonical issue, PR, head SHA and current review context.'),
      ('- Native Kanban tools: `kanban_show`, `kanban_comment`, `kanban_complete`, `kanban_request_changes`, and `kanban_block`.', '- Verified native GitHub reviewer identity and permission; if unavailable, report the exact blocker without posting a verdict.'),
      ("- The task's original specification, acceptance criteria, handoff summary, and prior run history must be available through `kanban_show`.", "- Obtain the original specification, acceptance criteria, handoff summary and prior reviews from the canonical GitHub issue and PR."),
      ('This skill is loaded automatically by the review dispatcher. Start with `kanban_show` before inspecting files or choosing a verdict.', 'Start by reading the canonical GitHub issue and PR before inspecting files or choosing a verdict.'),
      ('4. Record concrete evidence in the terminal Kanban transition.', '4. Record concrete evidence in the authorized GitHub review and issue handoff.'),
      ('| Approve | Acceptance criteria and verification pass | `kanban_complete` |', '| Approve | Acceptance criteria and verification pass | Authorized GitHub review with exact head and evidence |'),
      ('| Request changes | Correctable implementation defects remain | `kanban_comment`, then `kanban_request_changes` |', '| Request changes | Correctable implementation defects remain | Actionable GitHub review on the exact head |'),
      ('| Escalate | A human decision or external prerequisite is required | `kanban_block` |', '| Escalate | A human decision or external prerequisite is required | Record the precise blocker on the canonical issue |'),
      ('A requested-changes transition returns the task to its original implementer. When that implementer requests review again without naming a reviewer, the persisted reviewer provenance routes the re-review back to the same reviewer profile.', 'Return requested changes to the canonical implementer; verify the new head independently when review resumes.'),
      ('Determine the current round from the history the task record already gives you: count the `changes_requested` entries in the "Prior attempts on this task" section of your worker context (also visible as prior runs in `kanban_show`).', 'Determine the current round from the actual prior GitHub reviews and issue handoffs.'),
      ('prior `kanban_request_changes` round', 'prior requested-changes round'),
      ('When spawning multiple parallel reviewers via `delegate_task`', 'When authorized to use native OpenClaw handoffs for parallel reviewers'),
      ('Call `kanban_show` and identify:', 'Read the canonical issue and PR and identify:'),
      ('- **Using blockers for ordinary rework:** Correctable defects belong in `kanban_request_changes`; reserve `kanban_block` for genuine external blockers or human decisions.', '- **Using blockers for ordinary rework:** Return correctable defects as requested changes; reserve escalation for genuine external blockers or human decisions.'),
      ('- [ ] `kanban_show` was read for the current task and run.', '- [ ] The canonical issue, PR and exact head were read.'),
    ]
    for old,new in pairs:t = replace_exact(t, old, new)
    start=t.index('### 3. Choose one verdict\n'); end=t.index('### 4. Preserve role separation\n',start)
    t=t[:start]+'''### 3. Choose one verdict

- **Approve** only if the acceptance criteria and evidence pass. Record the exact head and checks in the authorized GitHub review.
- **Request changes** for correctable defects. Give file or artifact, reproduction, violated requirement and the minimum correction. Return the work to the canonical implementer.
- **Escalate** only for a genuine human decision or external prerequisite. Record the precise blocker and smallest information needed on the issue.

If the verified independent reviewer identity is unavailable, report the blocker without posting or impersonating another identity. Never self-approve.

'''+t[end:]
    return t
edit(BASE/'software-engineer/skills/sdlc-review/SKILL.md', sdlc_skill)


def github_auth(t):
    start=t.index('### Extracting the Token from Git Credentials\n')
    end=t.index('## Troubleshooting\n',start)
    return t[:start]+'''### Native identity detection

Use the copied native helper `~/.openclaw/workspaces/software-engineer/skills/github-auth/scripts/gh-env.sh` with `OPENCLAW_GITHUB_EXPECTED_LOGIN` set to the independently verified required bot identity ending in `[bot]`. The helper fails closed when the login is absent, mismatched, or cannot be verified. Do not print, copy or create tokens. An installation token that cannot prove its identity through `gh api user` is unverified; report the blocker instead of using a personal or other role's identity.

---

'''+t[end:]
edit(BASE/'software-engineer/skills/github-auth/SKILL.md', github_auth)


def gh_helper(t):
    start=t.index('elif _hermes_env=')
    end=t.index('\nfi\n\n# Resolve username',start)
    t=t[:start]+'''elif [ -n "${OPENCLAW_GITHUB_EXPECTED_LOGIN:-}" ] && [ -f "$HOME/.git-credentials" ]; then
    _native_gh_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
    GITHUB_TOKEN=$(python3 "$_native_gh_dir/git-credential-token.py" 2>/dev/null)
    unset _native_gh_dir
    if [ -n "$GITHUB_TOKEN" ]; then
        GH_AUTH_METHOD="curl"
    fi''' +t[end:]
    marker='# --- Repo detection (if inside a git repo with a GitHub remote) ---'
    guard='''# Require the caller's independently verified role identity. A missing /user
# identity (including an installation token unsupported by this check) fails closed.
case "${OPENCLAW_GITHUB_EXPECTED_LOGIN:-}" in
    *'[bot]') _native_expected_bot=1 ;;
    *) _native_expected_bot=0 ;;
esac
if [ "$_native_expected_bot" != 1 ] || [ -z "$GH_USER" ] || [ "$GH_USER" != "$OPENCLAW_GITHUB_EXPECTED_LOGIN" ]; then
    GH_AUTH_METHOD="none"
    GITHUB_TOKEN=""
    GH_USER=""
fi
unset _native_expected_bot

'''
    t=replace_exact(t,marker,guard+marker)
    return replace_exact(t, 'export GH_AUTH_METHOD GITHUB_TOKEN GH_USER GH_OWNER GH_REPO GH_OWNER_REPO\n',
                         'export GH_AUTH_METHOD GITHUB_TOKEN GH_USER GH_OWNER GH_REPO GH_OWNER_REPO\n'
                         '[ "$GH_AUTH_METHOD" != "none" ] || { return 1 2>/dev/null || exit 1; }\n')


for agent in SIX:
    for skill in ('github-auth','github'):
        p=BASE/agent/'skills'/skill/'scripts/gh-env.sh'
        if p.is_file() and not p.is_symlink():edit(p,gh_helper)


def sha(data):return hashlib.sha256(data).hexdigest()


archive_dirs=[]
for agent in SIX:
    for name in LEGACY_SKILLS:
        src=BASE/agent/'skills'/name
        if not src.exists():continue
        if src.is_symlink() or not src.is_dir() or not src.resolve().is_relative_to(BASE):
            raise RuntimeError(f'unsafe archive source {src}')
        entries=[]
        for root,dirs,files in os.walk(src,followlinks=False):
            d=Path(root)
            for n in dirs+files:
                p=d/n
                if p.is_symlink():raise RuntimeError(f'archive contains symlink: {p}')
                if p.is_file():entries.append({'relative':str(p.relative_to(src)),'sha256':sha(p.read_bytes()),'mode':oct(stat.S_IMODE(p.stat().st_mode))})
        archive_dirs.append({'source':str(src),'destination':str(ARCHIVE/agent/name),'files':entries})

if os.environ.get('NATIVE_INSTRUCTION_DRY_RUN')=='1':
    print(json.dumps({'dry_run':True,'files_to_edit':[str(p) for p in changes],
                      'skill_dirs_to_archive':[x['source'] for x in archive_dirs]},indent=2))
    raise SystemExit(0)

BACKUP.mkdir(mode=0o700,parents=True,exist_ok=False)
ARCHIVE.mkdir(mode=0o700,parents=True,exist_ok=False)
os.chown(BACKUP,1002,-1);os.chown(ARCHIVE,1002,-1)
if BASE.stat().st_dev != ARCHIVE.stat().st_dev:raise RuntimeError('archive must be same filesystem')
for p,data in before.items():
    dest=BACKUP/p.relative_to(BASE);dest.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    for q in [dest.parent,*dest.parent.parents]:
        if q==BACKUP.parent:break
        os.chmod(q,0o700);os.chown(q,1002,-1)
    fd=os.open(dest,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,'wb') as f:f.write(data)
    os.chown(dest,1002,-1)
    if dest.read_bytes()!=data:raise RuntimeError(f'backup mismatch: {p}')
for p,data in before.items():
    if p.is_symlink() or p.read_bytes()!=data:raise RuntimeError(f'concurrent modification: {p}')
for item in archive_dirs:
    src=Path(item['source'])
    for r in item['files']:
        p=src/r['relative']
        if p.is_symlink() or not p.is_file() or sha(p.read_bytes())!=r['sha256']:
            raise RuntimeError(f'concurrent skill change: {p}')
results=[]
for p,data in changes.items():
    st=p.stat();fd,tmp=tempfile.mkstemp(prefix='.native-instruction-',dir=p.parent)
    try:
        with os.fdopen(fd,'wb') as f:f.write(data);f.flush();os.fsync(f.fileno())
        os.chmod(tmp,stat.S_IMODE(st.st_mode));os.chown(tmp,st.st_uid,st.st_gid)
        if p.is_symlink() or p.read_bytes()!=before[p]:raise RuntimeError(f'concurrent modification: {p}')
        os.replace(tmp,p)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)
    results.append({'path':str(p),'backup':str(BACKUP/p.relative_to(BASE)),
                    'before_sha256':sha(before[p]),'after_sha256':sha(p.read_bytes())})
for item in archive_dirs:
    src=Path(item['source']);dest=Path(item['destination'])
    dest.parent.mkdir(mode=0o700,parents=True,exist_ok=True);os.chown(dest.parent,1002,-1)
    if dest.exists():raise RuntimeError(f'archive exists: {dest}')
    os.rename(src,dest)
    for root,dirs,files in os.walk(dest,topdown=False,followlinks=False):
        for n in files:os.chmod(Path(root)/n,0o400)
        for n in dirs:os.chmod(Path(root)/n,0o500)
        os.chmod(root,0o500)
    for r in item['files']:
        p=dest/r['relative']
        if sha(p.read_bytes())!=r['sha256']:raise RuntimeError(f'archive mismatch: {p}')
for d in ARCHIVE.iterdir():
    if d.is_dir():os.chmod(d,0o500)
os.chmod(ARCHIVE,0o500)
manifest=BACKUP/'manifest.json'
manifest.write_text(json.dumps({'files':results,'archived_skills':archive_dirs},indent=2)+'\n')
os.chmod(manifest,0o600);os.chown(manifest,1002,-1)
print(json.dumps({'backup':str(BACKUP),'archive':str(ARCHIVE),'files':results,
                  'archived_skills':[{'source':x['source'],'destination':x['destination'],'file_count':len(x['files'])} for x in archive_dirs]},indent=2))
