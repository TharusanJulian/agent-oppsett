#!/usr/bin/env python3
"""Reminds about a new chat when this one is long. A UserPromptSubmit hook runs it before each message.

The user sees one line when the chat passes 150 000 tokens, and one more for every 100 000 after that.
The agent is told each time, so it can ask before it starts a new, large job. It never stops anything.
It reads only the token counts in Claude Code's own log. No network, no language model.
"""
import json
import os
import sys
import time
from pathlib import Path

HOME = Path(os.environ.get("CLAUDE_CONFIG_DIR", "~/.claude")).expanduser()
STATE = HOME / "state" / "chatvakt.json"
LONG, STEP = 150_000, 100_000
READ_AT_MOST = 64_000_000
KEEP = 50


def size(log):
    """Tokens sent in for the newest answer in the main chat. Reads from the end, since a log can be very large."""
    with open(log, "rb") as file:
        end = file.seek(0, os.SEEK_END)
        part = 1_000_000
        while True:
            start = max(0, end - part)
            file.seek(start)
            lines = file.read(end - start).split(b"\n")
            # The first line is cut off unless the whole log was read.
            for line in reversed(lines if start == 0 else lines[1:]):
                if b'"usage"' not in line:
                    continue
                try:
                    entry = json.loads(line)
                    if entry.get("type") != "assistant" or entry.get("isSidechain"):
                        continue
                    usage = entry["message"]["usage"]
                    total = sum(usage.get(k) or 0 for k in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"))
                except (ValueError, KeyError, TypeError, AttributeError):
                    continue
                if total:
                    return total
            if start == 0 or part >= READ_AT_MOST:
                return 0
            part *= 8


def read_state():
    try:
        state = json.loads(STATE.read_text(encoding="utf-8"))
        return state if isinstance(state, dict) else {}
    except (OSError, ValueError):
        return {}


def remember(state, session, step):
    state[session] = {"step": step, "seen": time.time()}
    newest = sorted(state.items(), key=lambda item: item[1]["seen"], reverse=True)[:KEEP]
    STATE.parent.mkdir(parents=True, exist_ok=True)
    draft = STATE.with_suffix(f".{os.getpid()}.tmp")
    draft.write_text(json.dumps(dict(newest)), encoding="utf-8")
    draft.replace(STATE)


def main():
    event = json.load(sys.stdin)
    if str(event.get("prompt", "")).lstrip().startswith(("/", "<task-notification")):
        return
    tokens, session, state = size(event["transcript_path"]), str(event["session_id"]), read_state()
    told = (state.get(session) or {}).get("step", 0)
    step = 0 if tokens < LONG else 1 + (tokens - LONG) // STEP
    # A chat that was summarised is short again, but it still carries the old job.
    if not max(step, told):
        return
    shown = f"{round(tokens, -3):,}".replace(",", " ")
    answer = {"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": (
        f"Chat length: about {shown} tokens" + ("" if step else ", after a summary of an older, long chat") + ". "
        "If this message asks for a new, large job (an ordinary feature or more), remind the user of ny-chat in one line before "
        "you start, say that the job goes into the handover, and wait for an answer. If the user has already said to go on here, "
        "do not ask again about that job. For questions, small changes, more work on the same job, or while something runs in "
        "the background: say nothing about it.")}}
    if step > told:
        answer["systemMessage"] = f"Chatten er på omtrent {shown} tokens. Ny, stor oppgave? Skriv /ny-chat først."
        remember(state, session, step)
    print(json.dumps(answer, ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except Exception:  # A reminder must never stop the work.
        os._exit(0)
