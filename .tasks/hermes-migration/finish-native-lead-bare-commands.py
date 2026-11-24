#!/usr/bin/env python3
"""Remove additional unqualified retired board commands in the active lead prompt."""
from pathlib import Path
import hashlib
import json
import os
import stat
import tempfile

p=Path('/home/engineer/.openclaw/workspaces/product-lead-agentpod/AGENTS.md')
backup=Path('/home/engineer/.local/state/hermes-migration/native-instruction-lead-final-20261115')
if p.is_symlink() or not p.is_file():raise RuntimeError('unsafe lead file')
original=p.read_bytes();lines=original.decode().splitlines(keepends=True)
replacements=[
('Triage (your call, no dispatcher guard', 'Triage each current issue and decide whether it needs design before implementation.'),
('- Dispatcher limits: 12 running cards', '- Lead one outcome at a time. Record design, review, implementation and deployment stages on the same issue, with one current owner per stage.'),
('- `blocked` needs a real blocker', '- A blocked issue needs a real blocker in the latest comment: `BLOCKER:HUMAN <decision>`, `BLOCKER:EXTERNAL <party+link>`, or `BLOCKER:DEP <issue>`. Record parked work and its recheck condition without using the retired board.'),
('- Hourly heartbeat runs `scripts/kanban_audit_tick.py`', '- A heartbeat or wake is not evidence; check current configured native automation and issue state.'),
('- Gateways `ai.hermes.gateway`', '- Service lifecycle is an operator responsibility; do not use a retired gateway restart as a board-recovery step.'),
('- Burst of "pid N not alive"', '- A burst of worker failures may indicate shared runtime trouble rather than independent task defects. Stop repeated retries and inspect current native execution evidence.'),
('- Kanban: `scheduled`', '- A design is not an implemented outcome: hand the canonical issue from architect to software-engineer, then independent review and live proof.'),
('- Dispatcher is FIFO, not by priority:', '- Keep priority-zero work on the critical path without interrupting an active owner or manipulating a retired queue.'),
("- The reply-gate's f_duplicate_card", '- When a duplicate warning fires, inspect current GitHub issues before acting; do not change valid work merely to satisfy a false positive.'),
("- A CARD'S PARENT LINKS ARE NOT IN ITS JSON:", '- Verify dependencies from the canonical issue and their actual outcomes before declaring work runnable.'),
('- A BOARD READ EMBEDDED IN A NESTED QUOTED STRING', '- Never disguise or construct a retired board command to bypass a gate; use only the read-only archive helper for historical context.'),
('- A CAP QUOTED BY A SCRIPT IS NOT A CAP ANYBODY SET:', '- Measure current native runtime capacity and execution before blaming a limit. A historical script constant is not proof of a live limit.'),
('A WORKER THAT COMPRESSES ITS WAY TO DEATH', '- Repeated compaction without progress requires checking the actual native session and evidence. Do not kill a live worker or duplicate its work; hand off a verified checkpoint using supported native tools.'),
('- A QUEUE THAT SPAWNS NOTHING IS USUALLY', '- If a native handoff is not accepted, inspect actual ownership, activity and capacity before retrying. Do not interrupt live work.'),
('- A READY CARD THAT IS NOT CLAIMED', '- For unclaimed work, verify current native ownership, worker activity and resource pressure before retrying; do not raise capacity on a memory-starved host.'),
('- PARKING A CARD THAT STILL HAS A LIVE WORKER', '- Relabeling an issue does not stop a live worker. Confirm the actual owner and handoff before changing status; do not kill the worker.'),
('- THE DISPATCHER REFILLS FREED WIP SLOTS', '- Prioritize the release path based on verified current owners and active work; do not manipulate the retired queue or assume relabeling changed execution.'),
]
for prefix,new in replacements:
    indices=[i for i,line in enumerate(lines) if line.startswith(prefix)]
    if len(indices)!=1:raise RuntimeError(f'expected one line for {prefix!r}: {len(indices)}')
    i=indices[0];lines[i]=new+('\n' if lines[i].endswith('\n') else '')
updated=''.join(lines).encode()
if os.environ.get('NATIVE_INSTRUCTION_DRY_RUN')=='1':
    print(json.dumps({'dry_run':True,'replacements':len(replacements),'path':str(p)}));raise SystemExit(0)
backup.mkdir(mode=0o700,parents=True,exist_ok=False);os.chown(backup,1002,-1)
dest=backup/'AGENTS.md';fd=os.open(dest,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
with os.fdopen(fd,'wb') as f:f.write(original)
os.chown(dest,1002,-1)
if dest.read_bytes()!=original or p.read_bytes()!=original:raise RuntimeError('backup/concurrency mismatch')
st=p.stat();fd,tmp=tempfile.mkstemp(prefix='.native-instruction-',dir=p.parent)
try:
    with os.fdopen(fd,'wb') as f:f.write(updated);f.flush();os.fsync(f.fileno())
    os.chmod(tmp,stat.S_IMODE(st.st_mode));os.chown(tmp,st.st_uid,st.st_gid)
    if p.is_symlink() or p.read_bytes()!=original:raise RuntimeError('concurrent lead edit')
    os.replace(tmp,p)
finally:
    if os.path.exists(tmp):os.unlink(tmp)
result={'path':str(p),'backup':str(dest),'before_sha256':hashlib.sha256(original).hexdigest(),
        'after_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'replacements':len(replacements)}
m=backup/'manifest.json';m.write_text(json.dumps([result],indent=2)+'\n');os.chmod(m,0o600);os.chown(m,1002,-1)
print(json.dumps(result,indent=2))
