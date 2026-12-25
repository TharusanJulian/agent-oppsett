#!/usr/bin/env python3
"""Starter Codex med modell og nivå som passer jobben og kvoten. Ingen LLM, ingen nett.

  codex_niva.py [jobb] [--vis] [det du ellers skriver til codex]

  jobb:  kontroll  vanlig gjennomgang, små ting, tekst
         bygg      stor bygging, eller rettelser i mange filer
         risiko    innlogging, tilganger, database, kontodata, penger
         full      én stor gjennomgang før en utgivelse, eller en feil som ikke gir seg
         auto      (standard) velger selv ut fra filene som er endret i git

  --vis skriver bare ut valget. Kode 75 betyr at kvoten er brukt opp: vent, eller la den andre modellen ta jobben.
"""
import os
import re
import subprocess
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import kvote  # noqa: E402

JOBBER = ("kontroll", "bygg", "risiko", "full", "auto")
TOMT = 75
MANGE_LINJER = 1500
FULL_FEM, FULL_UKE = 50, 40  # så mye må være igjen før ekstra høyt nivå
# Hele ord i filbanen, så «authors» ikke gir utslag. Heller ett treff for mye enn ett for lite.
RISIKO = re.compile(
    r"(^|[/_.-])(auth|login|signin|session|password|token|secret|permission|polic(y|ies)|rls|acl|role|"
    r"migrations?|account|payments?|billing|checkout|csp|security|crypto)s?([/_.-]|$)|\.sql$", re.I)

# Tekster, dokumenter, bilder og tester styrer ingen tilganger, selv om banen inneholder et av ordene.
UFARLIG = re.compile(r"(^|/)(docs?|i18n|locales?)/|\.(md|css|png|jpe?g|webp|svg)$|\.(test|spec)\.|(^|/)test_[^/]*$", re.I)


def finn_jobb(filer, linjer):
    """Hva slags jobb endringene tilsier."""
    if any(RISIKO.search(f) and not UFARLIG.search(f) for f in filer):
        return "risiko"
    return "bygg" if linjer >= MANGE_LINJER else "kontroll"


def velg(jobb, codex):
    """(modell, nivå, hvorfor), eller None når kvoten er brukt opp. `codex` er svaret fra kvote.assess."""
    sterk, rimelig = kvote.MODELS["codex_sterk"], kvote.MODELS["codex_rimelig"]
    lvl = codex["nivå"]
    if lvl == "stopp":
        return None
    if jobb == "risiko":
        return sterk, "high", "risiko: her spares det aldri"
    if jobb == "full":
        fem, uke = codex["fem_timer"], codex["uke"]
        if fem and uke and fem["igjen_prosent"] >= FULL_FEM and uke["igjen_prosent"] >= FULL_UKE:
            return sterk, "xhigh", "full gjennomgang, og kvoten holder"
        return sterk, "high", "full gjennomgang, men for lite kvote til ekstra høyt nivå"
    if jobb == "bygg":
        return (rimelig, "medium", "stor jobb, men kvoten er lav") if lvl == "spar" else (rimelig, "high", "stor jobb")
    return rimelig, "medium", "vanlig jobb"


def git(*args):
    try:
        ut = subprocess.run(["git", *args], capture_output=True, text=True, errors="ignore", timeout=20)
        return ut.stdout if ut.returncode == 0 else ""
    except (OSError, subprocess.TimeoutExpired):
        return ""


def endringer():
    """Filer og antall linjer: det som er på grenen, det som ikke er lagret i git, og nye filer."""
    base = next((b for b in ("origin/staging", "origin/HEAD", "origin/main", "origin/master") if git("rev-parse", "--verify", "-q", b)), None)
    start = git("merge-base", "HEAD", base).strip() if base else ""
    filer, linjer = [], 0
    for rad in git("diff", "--numstat", "--no-renames", start or "HEAD").splitlines():
        deler = rad.split("\t")
        if len(deler) == 3:
            filer.append(deler[2])
            linjer += sum(int(d) for d in deler[:2] if d.isdigit())
    topp = git("rev-parse", "--show-toplevel").strip()
    for navn in git("ls-files", "--others", "--exclude-standard", "--full-name").splitlines():
        filer.append(navn)
        try:
            with open(Path(topp, navn), "rb") as fh:
                linjer += fh.read(1 << 20).count(b"\n")
        except OSError:
            pass
    return filer, linjer


def kommando(modell, effort, resten):
    """Valgene må stå etter `exec`, ellers gjelder de ikke der."""
    valg = ["-m", modell, "-c", f"model_reasoning_effort={effort}"]
    if resten[:1] == ["exec"]:
        return ["codex", "exec", *valg, *resten[1:]]
    return ["codex", *valg, *resten]


def main(argv, home=None, now=None):
    argv = list(argv)
    if argv[:1] in (["-h"], ["--help"]):
        print(__doc__)
        return 0
    jobb = argv.pop(0) if argv and argv[0] in JOBBER else "auto"
    vis = argv[:1] == ["--vis"]
    if vis:
        argv.pop(0)
    now = time.time() if now is None else now
    codex = kvote.assess("codex", kvote.read_codex(Path(home or Path.home()) / ".codex/sessions"), now)
    fant = ""
    if jobb == "auto":
        filer, linjer = endringer()
        jobb = finn_jobb(filer, linjer)
        fant = f" ({len(filer)} endrede filer, {linjer} linjer)"
    valg = velg(jobb, codex)
    igjen = f"{kvote.describe('5 t', codex['fem_timer'], now)}, {kvote.describe('uke', codex['uke'], now)}"
    if valg is None:
        print(f"Codex er brukt opp: {igjen}", file=sys.stderr)
        return TOMT
    modell, effort, hvorfor = valg
    print(f"Codex: {modell} {effort} – {hvorfor}{fant}. {igjen}", file=sys.stderr)
    if vis:
        return 0
    cmd = kommando(modell, effort, argv)
    try:
        os.execvp(cmd[0], cmd)
    except OSError as e:
        print(f"Fikk ikke startet codex: {e.strerror}", file=sys.stderr)
        return 127


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
