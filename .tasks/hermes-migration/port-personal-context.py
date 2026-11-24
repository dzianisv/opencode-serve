#!/usr/bin/env python3
"""Port selected personal-agent context after saving private originals."""
import os
import shutil
import tarfile
from pathlib import Path

home = Path.home()
alfred = home / ".openclaw/workspaces/alfred"
finance = home / ".openclaw/workspaces/financial-advisor"
backup = home / ".local/state/hermes-migration/personal-role-context-before.tar.gz"
if backup.exists():
    raise SystemExit("backup exists; refusing to overwrite")
with tarfile.open(backup, "w:gz") as archive:
    for path in [alfred / "AGENTS.md", finance / "SOUL.md", finance / "MEMORY.md", finance / "HERMES-LEGACY-INSTRUCTIONS.md"]:
        archive.add(path, arcname=f"{path.parent.name}/{path.name}")
os.chmod(backup, 0o600)

plans = finance / "plans"
plans.mkdir(mode=0o700, exist_ok=True)
for path in (home / ".hermes/profiles/financial-advisor/plans").glob("agentic-trading-*.md"):
    dest = plans / path.name
    if not dest.exists():
        shutil.copyfile(path, dest)
        os.chmod(dest, 0o600)

def update(path: Path, replacements: list[tuple[str, str]]) -> None:
    text = path.read_text()
    for before, after in replacements:
        if before not in text:
            raise SystemExit(f"Expected text missing in {path.name}: {before[:60]}")
        text = text.replace(before, after)
    path.write_text(text)
    os.chmod(path, 0o600)

update(finance / "SOUL.md", [
    ("## Hermes runtime mapping (this cluster was authored for opencode)", "## OpenClaw runtime mapping"),
    ("- **Subagents** = `delegate_task`. Panel seats are parallel `tasks:[…]`.", "- **Subagents**: use OpenClaw `sessions_spawn` with `collect: true`; gather results with `agents_wait` before making decisions."),
    ("- **`web_fetch` / `WebFetch`** = `web_extract`; **`WebSearch`** = `web_search`.", "- Use the OpenClaw web search and fetch tools available in the current session."),
    ("  (`tool_describe` then `tool_call`). Requires TradingView Desktop running.", "  when actually available. Requires TradingView Desktop running."),
])

memory = finance / "MEMORY.md"
text = memory.read_text().replace("~/.hermes/profiles/financial-advisor/plans/", "~/.openclaw/workspaces/financial-advisor/plans/")
lines = text.splitlines()
for i, line in enumerate(lines):
    if line.startswith("Portfolio sheet "):
        idx = line.find("Script-only crons must be")
        if idx >= 0:
            line = line[:idx] + "OpenClaw automations own schedules."
        line = line.replace('`gws sheets +read --spreadsheet ID --range "Robinhood!A1:J200"` (`gws sheets get` doesn\'t exist)', '`~/.local/bin/gws-cli sheets read ID Robinhood!A1:J200`')
        lines[i] = line
memory.write_text("\n".join(lines) + "\n")
os.chmod(memory, 0o600)

update(finance / "HERMES-LEGACY-INSTRUCTIONS.md", [
    ("~/.hermes/profiles/financial-advisor/skills/finance/", "~/.openclaw/workspaces/financial-advisor/skills/"),
    ("`delegate_task`", "OpenClaw `sessions_spawn` with collected results"),
    ("See `~/.hermes/delegation-matrix.md` for profile ownership, message ownership, and the coordination protocol so no two agents work the same task simultaneously.", "Use OpenClaw agent ownership and check existing work before assigning a duplicate."),
])
update(alfred / "AGENTS.md", [
    ("The agentic team's state lives on the VM (OpenClaw gateway, Hermes kanban) — check it live, never trust a snapshot.", "Check live OpenClaw and GitHub for current work; preserved board snapshots are historical evidence only."),
    ("Never touch Hermes kanban (boards, cards, dispatcher) — that is the Hermes harness's domain, not yours. If Den asks about a card or the backlog, read it and report; do not create, move, or dispatch cards.", "Read archived board records only for historical evidence. Do not create, move, or dispatch cards from an archive."),
])
print("Personal role contexts ported; private backup retained.")
