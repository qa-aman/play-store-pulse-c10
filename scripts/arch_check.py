"""Tell whether the zomato-pm architecture (docs/architecture.md and its Miro frame) is out of date.

Usage:
  arch_check.py            exit 1 and list every tracked file that changed since the last sync
  arch_check.py --stamp    record the current files as synced, after docs/architecture.md and Miro are updated

Tracked: the agents, skills (steps, scripts, references except learned.md), project scripts, the hook and
settings, config/calendar.json, CLAUDE.md, the agents' memory indexes and the monthly scheduled task.
The lock lives in docs/architecture.lock.json.
"""
import hashlib
import json
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOCK = ROOT / "docs" / "architecture.lock.json"
MIRO = "https://miro.com/app/board/uXjVEdFupS4=/?moveToWidget={frame}"
PATTERNS = [
    ".claude/agents/*.md",
    ".claude/skills/*/SKILL.md",
    ".claude/skills/*/scripts/*.py",
    ".claude/skills/*/references/**/*.md",
    ".claude/skills/*/assets/*",
    ".claude/hooks/*",
    ".claude/settings.json",
    ".claude/agent-memory/*/MEMORY.md",
    "scripts/*.py",
    "config/calendar.json",
    "config/email.example.json",
    "CLAUDE.md",
]
EXTRA = [Path.home() / ".claude/scheduled-tasks/play-store-pulse-monthly/SKILL.md"]
SKIP = {"learned.md"}


def files() -> dict[str, str]:
    out = {}
    paths = [p for pat in PATTERNS for p in ROOT.glob(pat)] + [p for p in EXTRA if p.exists()]
    for p in sorted(set(paths)):
        if p.is_file() and p.name not in SKIP and "__pycache__" not in p.parts:
            key = str(p.relative_to(ROOT)) if p.is_relative_to(ROOT) else "~/" + str(p.relative_to(Path.home()))
            out[key] = hashlib.sha256(p.read_bytes()).hexdigest()[:16]
    return out


def main() -> None:
    now = files()
    lock = json.loads(LOCK.read_text()) if LOCK.exists() else {"files": {}}
    if "--stamp" in sys.argv:
        lock.update({"synced": datetime.now().strftime("%d-%m-%Y %H:%M"), "files": now})
        LOCK.parent.mkdir(exist_ok=True)
        LOCK.write_text(json.dumps(lock, indent=1))
        print(f"Stamped {len(now)} files as synced with the architecture ({lock['synced']}).")
        return
    old = lock.get("files", {})
    changed = [f for f in now if f in old and now[f] != old[f]]
    added = [f for f in now if f not in old]
    removed = [f for f in old if f not in now]
    if not (changed or added or removed):
        print(f"Architecture is up to date (last synced {lock.get('synced', 'never')}).")
        return
    print("Architecture is OUT OF DATE. These files changed since the last sync:")
    for label, items in (("changed", changed), ("new", added), ("removed", removed)):
        for f in items:
            print(f"  {label}: {f}")
    print("\nTo fix: update docs/architecture.md, redraw the matching boxes on the Miro frame "
          f"{MIRO.format(frame=lock.get('miro_frame', ''))}, then run: .venv/bin/python scripts/arch_check.py --stamp")
    sys.exit(1)


if __name__ == "__main__":
    main()
