#!/usr/bin/env python3
"""PreToolUse på Agent: minner om Codex når den har mest kvote og en Claude-agent er i ferd med å få en byggejobb.

Stopper aldri noe. Ingen nett, ingen LLM. Skriver ingenting når det ikke er noe å si.
"""
import json
import os
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import kvote  # noqa: E402

LESER = {"Explore", "Plan", "claude-code-guide", "statusline-setup", "web-fetch", "codex:codex-rescue"}


def message(event, result):
    kind = (event.get("tool_input") or {}).get("subagent_type") or "general-purpose"
    if event.get("tool_name") != "Agent" or kind in LESER:
        return None
    best = kvote.next_builder(result)
    if not best or best[0] != "codex":
        return None
    return (f"Kvote: Codex har mest å gå på ({best[1]}). Er dette en byggejobb i et repo der Codex er tillatt, "
            "gi den til Codex med `codex_niva.py bygg`, og la Claude gjennomgå. "
            "Velger du Claude likevel, si hvorfor til brukeren i én linje.")


def main():
    home, now = Path.home(), time.time()
    result = {
        "claude": kvote.assess("claude", kvote.read_claude(home / ".claude/state/statusline-last.json"), now),
        "codex": kvote.assess("codex", kvote.read_codex(home / ".codex/sessions"), now),
    }
    text = message(json.load(sys.stdin), result)
    if text:
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "additionalContext": text}}, ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except Exception:  # en påminnelse skal aldri stoppe arbeidet
        os._exit(0)
