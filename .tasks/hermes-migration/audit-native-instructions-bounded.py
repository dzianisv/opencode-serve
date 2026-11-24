#!/usr/bin/env python3
"""Bounded static audit; no agent, board, service, or network calls."""
from pathlib import Path
import hashlib
import json
import os
import re
import stat
import subprocess

BASE = Path('/home/engineer/.openclaw/workspaces')
ROOT = Path('/home/engineer/.local/state/hermes-migration')
BACKUPS = [ROOT/'native-instruction-backup-20261115', ROOT/'native-instruction-followup-20261115',
           ROOT/'native-instruction-final-20261115', ROOT/'native-instruction-lead-final-20261115']
ARCHIVE = Path('/home/engineer/.local/share/openclaw-legacy-skills-20261115')
SIX = ('product-lead-agentpod','product-lead-vibebrowser','software-engineer',
       'support-engineer','corporate-lawyer','marketing-manager')
AGENTS = (*SIX,'alfred','financial-advisor','swe-architect','swe-architect-reviewer','reviewer')
failures=[]
latest={}
all_records=[]
archived=[]
for root in BACKUPS:
    if stat.S_IMODE(root.stat().st_mode)!=0o700:failures.append(f'backup directory mode: {root}')
    item=json.loads((root/'manifest.json').read_text())
    records=item if isinstance(item,list) else item['files']
    if isinstance(item,dict):archived=item['archived_skills']
    for r in records:
        p=Path(r['path']);b=Path(r['backup']);h=hashlib.sha256(b.read_bytes()).hexdigest()
        if h!=r['before_sha256'] or stat.S_IMODE(b.stat().st_mode)!=0o600:failures.append(f'backup: {b}')
        if str(p) in latest and latest[str(p)]!=r['before_sha256']:failures.append(f'backup chain: {p}')
        latest[str(p)]=r['after_sha256'];all_records.append(r)
for p,h in latest.items():
    f=Path(p)
    if f.is_symlink() or not f.is_file() or hashlib.sha256(f.read_bytes()).hexdigest()!=h:failures.append(f'live file: {p}')

archive_files=0
if stat.S_IMODE(ARCHIVE.stat().st_mode)!=0o500:failures.append('legacy archive root mode')
for record in archived:
    src=Path(record['source']);dest=Path(record['destination'])
    if src.exists() or src.is_symlink() or not dest.is_dir() or dest.is_symlink():failures.append(f'archive placement: {src}')
    for root,dirs,files in os.walk(dest,followlinks=False):
        d=Path(root)
        if stat.S_IMODE(d.stat().st_mode)!=0o500:failures.append(f'archive directory mode: {d}')
        for n in dirs+files:
            if (d/n).is_symlink():failures.append(f'archive symlink: {d/n}')
    for f in record['files']:
        p=dest/f['relative'];archive_files+=1
        if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest()!=f['sha256'] or stat.S_IMODE(p.stat().st_mode)!=0o400:
            failures.append(f'archive file: {p}')
for a in AGENTS:
    text=(BASE/a/'AGENTS.md').read_text()
    if not text.startswith('## Native OpenClaw runtime and coordination'):failures.append(f'override missing: {a}')
lead='\n'.join((BASE/'product-lead-agentpod'/f).read_text() for f in ('AGENTS.md','SOUL.md'))
lead_matches=re.findall(r'(?i)hermes\s+kanban|\.hermes/|HERMES_HOME|'
                        r'`(?:kanban(?:\s|_)|unblock(?:\s|`)|promote(?:\s|`)|schedule(?:\s|`)|'
                        r'reclaim(?:\s|`)|reassign(?:\s|`)|reopen(?:\s|`)|decompose(?:\s|`))|'
                        r'hermes_cli/|kanban_audit_tick',lead)
if lead_matches:failures.append('legacy explicit lead commands or paths')
for n in ('pi-cli','sdlc-review','github-auth'):
    text=(BASE/'software-engineer/skills'/n/'SKILL.md').read_text()
    if re.search(r'(?i)hermes\s+kanban|\.hermes/|HERMES_HOME|\bkanban_(?:show|complete|comment|request_changes|block)',text):
        failures.append(f'legacy SWE skill command: {n}')
for a in SIX:
    for n in ('github-auth','github'):
        p=BASE/a/'skills'/n/'scripts/gh-env.sh';t=p.read_text()
        if '.hermes/' in t or 'HERMES_HOME' in t or 'OPENCLAW_GITHUB_EXPECTED_LOGIN' not in t:
            failures.append(f'legacy helper: {p}')
        if subprocess.run(['bash','-n',str(p)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL).returncode:
            failures.append(f'helper syntax: {p}')

patterns=re.compile(r'(?i)\bhermes\s+(?:kanban|send|skills|sessions|auth|update|computer-use|gateway)|\.hermes/|HERMES_HOME|\bkanban_(?:create|claim|complete|comment|list|show|request_review|request_changes|block)')
remaining={}
for agent in SIX:
    sd=BASE/agent/'skills';names=[]
    for s in sd.iterdir():
        p=s/'SKILL.md'
        if p.is_file() and not p.is_symlink() and patterns.search(p.read_text(errors='replace')):names.append(s.name)
    remaining[agent]=sorted(names)
out={'unique_changed_files_verified':len(latest),'backup_versions_verified':len(all_records),
     'archived_skill_directories_verified':len(archived),'archived_files_verified':archive_files,
     'active_lead_command_matches':len(lead_matches),'swe_target_skills_checked':3,'native_helpers_checked':12,
     'remaining_skill_pattern_matches_by_agent':{a:len(v) for a,v in remaining.items()},
     'remaining_skill_names':remaining,'failures':failures,
     'scope':'Static targeted prompt paths and backup/archive integrity; other skills are pattern-triaged, not individually reviewed.',
     'live_prompt_reload_verified':False,'role_app_identity_verified':False}
print(json.dumps(out,indent=2))
if failures:raise SystemExit(1)
