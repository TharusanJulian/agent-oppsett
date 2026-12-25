#!/usr/bin/env python3
"""Følger kvoten mens noe kjører. Ingen LLM, ingen nett.

Bruk:  /usr/bin/python3 -I kvotevakt.py [codex|claude|begge] [--grense 15] [--timer 5]
Sier fra på Mac-en ved 25 % igjen av fem timer, og avslutter når noen er under grensen.
Kjør den i bakgrunnen: at den avslutter, er beskjeden til Claude om å bytte.
"""
import argparse
import datetime as dt
import importlib.util
import subprocess
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("kvote", Path(__file__).resolve().parent / "kvote.py")
kvote = importlib.util.module_from_spec(spec)
spec.loader.exec_module(kvote)

WARN = 25
EVERY = 15
PACE_OVER = 300  # farten regnes over de siste fem minuttene


def pace_text(points, left):
    """points = [(tid, igjen)]. Hvor lenge det holder med farten nå, eller tom tekst når det ikke synes."""
    if len(points) < 2:
        return ""
    minutes = (points[-1][0] - points[0][0]) / 60
    spent = points[0][1] - points[-1][1]
    if minutes < 1 or spent <= 0:
        return ""
    return f", holder i ca. {round(left / (spent / minutes))} min med denne farten"


def step(name, left, points, now, warned, limit):
    """Hva som skal sies nå: (melding eller None, om vakten er ferdig)."""
    if left is None:
        return None, False
    if points and left > points[-1][1]:  # nullstilt: nytt vindu
        points.clear()
        warned.discard(name)
    points.append((now, left))
    while points[0][0] < now - PACE_OVER:
        points.pop(0)
    extra = pace_text(points, left)
    if left <= limit:
        return f"{name} har {left} % igjen av fem timer{extra}. Tid for å bytte.", True
    if left <= WARN and name not in warned:
        warned.add(name)
        return f"{name} har {left} % igjen av fem timer{extra}. Ikke start noe stort.", False
    return None, False


def tell(text):
    print(f"{dt.datetime.now():%H:%M} {text}", flush=True)
    script = 'on run argv\ndisplay notification (item 1 of argv) with title "Kvotevakt"\nend run'
    try:
        subprocess.run(["/usr/bin/osascript", "-e", script, text], capture_output=True, timeout=10)
    except (OSError, subprocess.SubprocessError):
        pass  # meldingen står uansett i utskriften


def read(home):
    now = time.time()
    raw = {"Claude": kvote.read_claude(home / ".claude/state/statusline-last.json"), "Codex": kvote.read_codex(home / ".codex/sessions")}
    five = {name: (kvote.assess(name.lower(), data, now)["fem_timer"] or {}) for name, data in raw.items()}
    return now, {name: w.get("igjen_prosent") for name, w in five.items()}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("hvem", nargs="?", default="begge", choices=["codex", "claude", "begge"])
    ap.add_argument("--grense", type=int, default=15)
    ap.add_argument("--timer", type=float, default=5)
    a = ap.parse_args()
    names = ["Claude", "Codex"] if a.hvem == "begge" else [a.hvem.capitalize()]
    points, warned, end = {n: [] for n in names}, set(), time.time() + a.timer * 3600
    while time.time() < end:
        now, left = read(Path.home())
        for n in names:
            text, done = step(n, left[n], points[n], now, warned, a.grense)
            if text:
                tell(text)
            if done:
                return
        time.sleep(EVERY)


if __name__ == "__main__":
    main()
