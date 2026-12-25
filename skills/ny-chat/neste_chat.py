#!/usr/bin/env python3
"""Tells a new chat which handover file to read after /clear.

    neste_chat.py sett <file>   the ny-chat skill runs this when the handover is written
    neste_chat.py               a SessionStart hook runs this after /clear

It is told once, and only when the handover is fresh. Otherwise it says nothing, so a
/clear for a new subject stays empty. Only the path is passed on, never the contents.
"""
import json
import os
import sys
import time
from pathlib import Path

HOME = Path(os.environ.get("CLAUDE_CONFIG_DIR", "~/.claude")).expanduser()
HANDOVERS = HOME / "handover"
NEXT = HOME / "state" / "neste-chat.json"
FRESH_SECONDS = 30 * 60


def valid(path):
    path = Path(path).expanduser().resolve()
    return path if path.suffix == ".md" and path.is_file() and HANDOVERS.resolve() in path.parents else None


def remember(name):
    path = valid(name)
    if not path:
        print(f"Fant ingen overlevering her: {name}. Den må være en .md-fil i {HANDOVERS}.", file=sys.stderr)
        return 1
    NEXT.parent.mkdir(parents=True, exist_ok=True)
    NEXT.write_text(json.dumps({"file": str(path), "saved": time.time()}), encoding="utf-8")
    print(f"Klar. Skriv /clear, og så: gå videre ({path.name})")
    return 0


def tell():
    """A hook must never get in the way of a new chat, so a missing or broken note is the same as none."""
    try:
        note = json.loads(NEXT.read_text(encoding="utf-8"))
        NEXT.unlink()
        path = valid(note["file"])
        fresh = 0 <= time.time() - float(note["saved"]) <= FRESH_SECONDS
    except (OSError, ValueError, KeyError, TypeError):
        return 0
    if path and fresh:
        print(json.dumps({
            "systemMessage": f"Overlevering klar: {path.name}. Skriv «gå videre» for å fortsette.",
            "hookSpecificOutput": {
                "hookEventName": "SessionStart",
                "additionalContext": (
                    f"The user just moved here from another chat. The handover is in {path}. "
                    "When the user asks to go on, read it first and check it against git status and the code. "
                    "Merge, release, database changes and deletion need an approval that is quoted there and clearly covers them. "
                    "If the user writes about something else, leave the file alone."
                ),
            },
        }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["sett"] and len(sys.argv) == 3:
        sys.exit(remember(sys.argv[2]))
    if len(sys.argv) > 1:
        sys.exit("Bruk: neste_chat.py [sett <fil>]")
    sys.exit(tell())
