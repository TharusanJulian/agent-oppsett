#!/usr/bin/env python3
"""Kvoterådgiver for /team: leser lokale kvotetall og anbefaler modell. Ingen LLM, ingen nett.

Bruk:  /usr/bin/python3 -I kvote.py [--json]
Avslutter alltid med kode 0, ellers ville Claude Code avbrutt hele skillen.
"""
import datetime as dt
import json
import math
import os
import sys
import time
from pathlib import Path

# Rediger modellnavn her.
MODELS = {
    "claude_sterk": "claude-opus-5-6",
    "claude_rimelig": "claude-sonnet-5-6",
    "codex_sterk": "gpt-6.3-astra",
    "codex_rimelig": "gpt-6.2-sol",
}

HOUR = 3600
DAY = 24 * HOUR
WEEK = 7 * DAY
OLD_AFTER = 12 * HOUR
SAME_WINDOW = 600  # klokkeslettet for nullstilling kan variere med noen sekunder
MAX_FILES = 12
CHUNK = 1 << 20
MAX_TAIL = 32 << 20  # les aldri mer enn dette fra slutten av én fil
WEEKDAYS = ("man.", "tir.", "ons.", "tor.", "fre.", "lør.", "søn.")


# ---------- regler (rene funksjoner, klokken sendes inn) ----------

def number(v):
    ok = isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)
    return v if ok else None


def window(raw, now):
    """Normaliser et kvotevindu. None hvis tall mangler: vi gjetter ikke."""
    if not isinstance(raw, dict):
        return None
    used = number(raw.get("used_percentage", raw.get("used_percent")))
    resets = number(raw.get("resets_at"))
    if used is None or resets is None:
        return None
    passed = resets <= now
    return {"used": 0 if passed else min(100, max(0, used)), "resets_at": resets, "reset_passed": passed}


def week_margin(week, now):
    """Prosent igjen minus prosent av uken igjen. Etter nullstilling: ny, full uke (margin 0)."""
    time_left = 100 if week["reset_passed"] else min(100, (week["resets_at"] - now) / WEEK * 100)
    return round(100 - week["used"] - time_left, 6)


def level(five, week, now):
    """Returner (nivå, kjent). Mangler et vindu, gjelder bare det som faktisk er kjent og strengt."""
    known = five is not None and week is not None
    margin = week_margin(week, now) if week else None
    if (five and five["used"] >= 90) or (week and week["used"] >= 97):
        return "stopp", known
    if (five and five["used"] >= 75) or (margin is not None and margin <= -10):
        return "spar", known
    if not known:
        return "normal", False
    ends_soon = not week["reset_passed"] and week["resets_at"] - now < DAY
    if margin >= 15 or (ends_soon and 100 - week["used"] >= 25):
        return "rikelig", True
    return "normal", True


def pick(model, effort=None):
    return {"model": MODELS[model], "effort": effort}


def recommend(tool, lvl):
    """`krevende` = vanskelig/risikabel oppgave, `vanlig` = resten. None = ikke bruk verktøyet."""
    if tool == "claude":
        s, r = MODELS["claude_sterk"], MODELS["claude_rimelig"]
        return {
            "rikelig": {"krevende": pick("claude_sterk", "xhigh"), "vanlig": pick("claude_sterk", "high"),
                        "tekst": f"{s}, xhigh på vanskelige oppgaver, ellers high"},
            "normal": {"krevende": pick("claude_sterk", "high"), "vanlig": pick("claude_rimelig"),
                       "tekst": f"{s} high på ekte funksjoner, {r} på små"},
            "spar": {"krevende": pick("claude_rimelig"), "vanlig": pick("claude_rimelig"),
                     "tekst": f"{r}, {s} bare til planen"},
            "stopp": {"krevende": None, "vanlig": None,
                      "tekst": "la Codex bygge, eller vent til nullstilling"},
        }[lvl]
    s, r = MODELS["codex_sterk"], MODELS["codex_rimelig"]
    return {
        "rikelig": {"krevende": pick("codex_sterk", "high"), "vanlig": pick("codex_sterk", "high"),
                    "tekst": f"{s} high, kan også bygge en uavhengig oppgave nr. 2"},
        "normal": {"krevende": pick("codex_sterk", "high"), "vanlig": pick("codex_rimelig", "medium"),
                   "tekst": f"{s} high på risikable endringer, ellers {r} medium"},
        "spar": {"krevende": pick("codex_rimelig", "medium"), "vanlig": None,
                 "tekst": f"{r} medium, bare på risikable endringer. Kan bygge når linja «Neste byggejobb» sier det"},
        "stopp": {"krevende": None, "vanlig": None,
                  "tekst": "hopp over Codex-review, og si fra om det"},
    }[lvl]


def assess(tool, data, now):
    """data = {"five", "week", "ts"} med rå vinduer, eller None når kilden mangler."""
    data = data or {}
    five, week = window(data.get("five"), now), window(data.get("week"), now)
    lvl, known = level(five, week, now)
    ts = number(data.get("ts"))
    age = max(0, now - ts) if ts is not None else None
    return {
        "nivå": lvl,
        "ukjent": not known,
        "uke": public(week),
        "fem_timer": public(five),
        "margin": round(week_margin(week, now), 1) if week else None,
        "alder_timer": round(age / HOUR, 1) if age is not None else None,
        "gammel": age is not None and age > OLD_AFTER,
        "anbefaling": recommend(tool, lvl),
    }


def public(w):
    if w is None:
        return None
    return {"igjen_prosent": round(100 - w["used"]), "nullstilles": w["resets_at"], "nullstilt": w["reset_passed"]}


# ---------- lesing ----------

def read_claude(path):
    try:
        ts = path.stat().st_mtime
        limits = json.loads(path.read_text(encoding="utf-8", errors="ignore"))["rate_limits"]
        return {"five": limits.get("five_hour"), "week": limits.get("seven_day"), "ts": ts}
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return None


def lines_backwards(path):
    """Linjene i filen, siste først, uten å lese mer enn nødvendig."""
    with path.open("rb") as fh:
        pos = fh.seek(0, os.SEEK_END)
        stop = max(0, pos - MAX_TAIL)
        rest = b""
        while pos > stop:
            size = min(CHUNK, pos - stop)
            pos -= size
            fh.seek(pos)
            parts = (fh.read(size) + rest).split(b"\n")
            rest = parts[0]
            yield from reversed(parts[1:])
        if pos == 0:
            yield rest


def parse_codex_line(line):
    if b'"rate_limits"' not in line:
        return None
    try:
        event = json.loads(line)
        limits = event["payload"]["rate_limits"]
        ts = dt.datetime.fromisoformat(event["timestamp"].replace("Z", "+00:00")).timestamp()
        out = {"five": None, "week": None, "ts": ts}
        for key, default in (("primary", 300), ("secondary", 10080)):
            w = limits.get(key)
            if isinstance(w, dict):
                slot = {300: "five", 10080: "week"}.get(w.get("window_minutes", default))
                if slot:
                    out[slot] = w
        return out if out["five"] or out["week"] else None
    except (ValueError, KeyError, TypeError, AttributeError):
        return None


def highest(best, found):
    """Forbruket kan bare øke i samme vindu. En jobb som har ventet, melder et gammelt og lavere tall."""
    for slot in ("five", "week"):
        now = best[slot] or {}
        for other in found:
            w = other[slot] or {}
            pair = [number(x.get("resets_at")) for x in (now, w)] + [number(x.get("used_percent")) for x in (now, w)]
            if None not in pair and abs(pair[0] - pair[1]) <= SAME_WINDOW and pair[3] > pair[2]:
                now = best[slot] = w
    return best


def read_codex(root):
    files = []
    for f in root.rglob("*.jsonl"):
        try:
            files.append((f.stat().st_mtime, f))
        except OSError:
            continue
    seen = []
    for _, f in sorted(files, reverse=True)[:MAX_FILES]:
        try:
            found = next((x for x in map(parse_codex_line, lines_backwards(f)) if x), None)
        except OSError:
            continue
        if found:
            seen.append(found)
    return highest(dict(max(seen, key=lambda x: x["ts"])), seen) if seen else None


# ---------- utskrift ----------

def when(ts, now):
    t, today = dt.datetime.fromtimestamp(ts), dt.datetime.fromtimestamp(now)
    clock = t.strftime("%H:%M")
    return f"kl. {clock}" if t.date() == today.date() else f"{WEEKDAYS[t.weekday()]} {t.day}.{t.month}. kl. {clock}"


def next_builder(result):
    """Hvem som bør få neste byggejobb: den med mest igjen i sitt trangeste vindu. (verktøy, begrunnelse) eller None."""
    room = {}
    for tool in ("claude", "codex"):
        a = result[tool]
        if a["ukjent"] or a["nivå"] == "stopp" or a["fem_timer"]["igjen_prosent"] < 25:
            continue
        room[tool] = min(a["fem_timer"]["igjen_prosent"], a["uke"]["igjen_prosent"])
    if not room:
        return None
    if len(room) == 2 and abs(room["claude"] - room["codex"]) < 10:
        # Omtrent likt: bruk den som nullstilles først, for den kvoten forsvinner tidligst.
        best = min(room, key=lambda t: result[t]["uke"]["nullstilles"])
        return best, "omtrent likt igjen, og uka nullstilles først"
    best = max(room, key=room.get)
    if len(room) == 1:
        return best, "den andre er nesten tom, eller tallene mangler"
    other = "codex" if best == "claude" else "claude"
    return best, f"{room[best]} % igjen i det trangeste vinduet, mot {room[other]} %"


def describe(label, w, now):
    if w is None:
        return f"{label} ukjent"
    reset = "nullstilt" if w["nullstilt"] else f"nullstilles {when(w['nullstilles'], now)}"
    return f"{label} {w['igjen_prosent']} % igjen ({reset})"


def render(result, now):
    lines = []
    for tool, name, job in (("claude", "Claude", "Bygg"), ("codex", "Codex", "Review")):
        a = result[tool]
        head = a["nivå"] + (" (kvote ukjent)" if a["ukjent"] else "")
        old = f" [gamle tall, {a['alder_timer']:.0f} t]" if a["gammel"] else ""
        lines.append(f"{name}: {head} – {describe('uke', a['uke'], now)}, {describe('5 t', a['fem_timer'], now)}{old}")
        lines.append(f"  {job}: {a['anbefaling']['tekst']}")
    builder = next_builder(result)
    if builder:
        name = {"claude": "Claude", "codex": "Codex"}[builder[0]]
        lines[-1] += f". Neste byggejobb: {name} ({builder[1]}), den andre gjennomgår"
    return "\n".join(lines)


def main(argv, home=None, now=None):
    home = Path(home) if home else Path.home()
    now = time.time() if now is None else now
    result = {
        "claude": assess("claude", read_claude(home / ".claude/state/statusline-last.json"), now),
        "codex": assess("codex", read_codex(home / ".codex/sessions"), now),
    }
    result_json = {**result, "neste_bygger": (next_builder(result) or (None,))[0]}
    print(json.dumps(result_json, ensure_ascii=False, indent=2) if "--json" in argv else render(result, now))


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        main(sys.argv[1:])
    except Exception as e:  # aldri stopp skillen, og aldri skriv ut filinnhold
        print(json.dumps({"feil": type(e).__name__}) if "--json" in sys.argv
              else f"Kvote: ukjent ({type(e).__name__}). Bruk nivå normal.")
