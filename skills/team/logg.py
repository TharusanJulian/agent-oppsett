#!/usr/bin/env python3
"""Arbeidslogg: hva jobbene kostet, hva gjennomgangen fant, og hva som slapp gjennom. Ingen LLM, ingen nett.

  logg.py start <jobb>                          noterer kvoten ved start
  logg.py ferdig <jobb> bygg=Codex sjekk=Claude funn=7 ekte=5 [notat="..."]
  logg.py slapp <jobb> "feilen som ble funnet etter merge"
  logg.py                                       viser tabellen og det som bør bli en fast sjekk
"""
import datetime as dt
import importlib.util
import json
import os
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
FIL = Path(os.environ.get("ARBEIDSLOGG", Path.home() / ".claude/handover/arbeidslogg.jsonl"))
FELT = {"bygg", "sjekk", "funn", "ekte", "notat"}


def uke():
    """Prosent igjen av uka og når den nullstilles, eller tomt når måleren ikke kan leses."""
    try:
        spec = importlib.util.spec_from_file_location("kvote", Path(__file__).resolve().parent / "kvote.py")
        kvote = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(kvote)
        home, now = Path.home(), time.time()
        kilder = {"claude": kvote.read_claude(home / ".claude/state/statusline-last.json"), "codex": kvote.read_codex(home / ".codex/sessions")}
        svar = {navn: kvote.assess(navn, data, now)["uke"] for navn, data in kilder.items()}
        svar = {navn: {"igjen": u["igjen_prosent"], "nullstilles": u["nullstilles"]} for navn, u in svar.items() if u}
        return svar
    except Exception:
        return {}


def les(fil=FIL):
    if not fil.exists():
        return []
    rader = []
    for linje in fil.read_text(encoding="utf8").splitlines():
        try:
            rader.append(json.loads(linje))
        except ValueError:
            pass
    return rader


def skriv(rad, fil=FIL):
    fil.parent.mkdir(parents=True, exist_ok=True)
    with fil.open("a", encoding="utf8") as f:
        f.write(json.dumps({"tid": dt.datetime.now().isoformat(timespec="minutes"), **rad}, ensure_ascii=False) + "\n")


def samle(rader):
    """Én rad per jobb. Flere runder med gjennomgang legges sammen."""
    jobber = {}
    for r in rader:
        j = jobber.setdefault(r["jobb"], {"bygg": "", "sjekk": "", "funn": 0, "ekte": 0, "slapp": [], "notat": "", "runder": 0})
        if r["slag"] == "ferdig":
            j["runder"] += 1
            for k in ("bygg", "sjekk", "notat"):
                j[k] = r.get(k) or j[k]
            for k in ("funn", "ekte"):
                j[k] += r.get(k, 0)
        elif r["slag"] == "slapp":
            j["slapp"].append(r["tekst"])
    return jobber


def vis(rader):
    jobber = samle(rader)
    if not jobber:
        return "Loggen er tom."
    ut = [f"{'Jobb':<24}{'Bygget':<9}{'Sjekket':<9}{'Funn':>5}{'Ekte':>6}{'Slapp':>7}"]
    for navn, j in jobber.items():
        ut.append(f"{navn[:23]:<24}{j['bygg']:<9}{j['sjekk']:<9}{j['funn']:>5}{j['ekte']:>6}{len(j['slapp']):>7}")
    funn, ekte = sum(j["funn"] for j in jobber.values()), sum(j["ekte"] for j in jobber.values())
    if funn:
        ut.append(f"\n{ekte} av {funn} funn var ekte ({round(100 * ekte / funn)} %).")
    slapp = [(n, t) for n, j in jobber.items() for t in j["slapp"]]
    if slapp:
        ut.append("Slapp gjennom. Skjer det to ganger, lag en fast sjekk:")
        ut += [f"  {n}: {t}" for n, t in slapp]
    return "\n".join(ut)


def main(a):
    if not a:
        return print(vis(les()))
    slag, jobb = a[0], a[1] if len(a) > 1 else ""
    if slag not in ("start", "ferdig", "slapp") or not jobb:
        sys.exit(__doc__)
    if slag == "start":
        return skriv({"slag": slag, "jobb": jobb, "kvote": uke()})
    if slag == "slapp":
        if len(a) < 3:
            sys.exit("Skriv hva som slapp gjennom.")
        return skriv({"slag": slag, "jobb": jobb, "tekst": a[2]})
    par = dict(x.split("=", 1) for x in a[2:] if "=" in x)
    if set(par) - FELT:
        sys.exit("Ukjent felt: " + ", ".join(sorted(set(par) - FELT)))
    try:
        tall = {k: int(par[k]) for k in ("funn", "ekte") if k in par}
    except ValueError:
        sys.exit("funn og ekte må være hele tall.")
    if tall.get("ekte", 0) > tall.get("funn", 0) or min(tall.values(), default=0) < 0:
        sys.exit("ekte kan ikke være flere enn funn.")
    skriv({"slag": slag, "jobb": jobb, **par, **tall, "kvote": uke()})


if __name__ == "__main__":
    main(sys.argv[1:])
