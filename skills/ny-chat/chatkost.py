#!/usr/bin/env python3
"""Hva lange chatter koster. Leser Claude Codes egne logger på maskinen. Ingen nett, og bare tall skrives ut.

  chatkost.py [mappe]      standard er ~/.claude/projects

Alt som ligger i chatten, sendes inn på nytt for hvert svar. Kostnaden regnes i «vanlige inn-tokens» med vektene
fra API-prisene per desember 2026: skriving til cache 1,25 (5 minutter) eller 2 (1 time), lesing 0,025 til 0,1 etter
modell. Abonnementet kan regne annerledes. Kilde: https://platform.claude.com/docs/en/about-claude/pricing
"""
import json
import sys
from pathlib import Path

LESING = {"fable-5-2": 0.025, "mythos-5-2": 0.025, "opus-5-6": 0.05, "opus-5-5": 0.05, "sonnet-5-6": 0.05, "sonnet-5-5": 0.05}
GRENSER = [0, 50, 100, 150, 250, float("inf")]


def svar(mappe):
    """Ett (chatlengde, kostnad) for hvert svar. Et svar kan stå på flere linjer, men telles én gang."""
    sett = set()
    for fil in sorted(Path(mappe).rglob("*.jsonl")):
        with fil.open(errors="ignore") as linjer:
            for linje in linjer:
                if '"usage"' not in linje:
                    continue
                try:
                    melding = json.loads(linje)["message"]
                    bruk, navn = melding["usage"], melding["id"]
                except (ValueError, KeyError, TypeError):
                    continue
                if navn in sett or not isinstance(bruk, dict):
                    continue
                sett.add(navn)
                ny, skrevet, lest = (bruk.get(felt) or 0 for felt in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"))
                time = min((bruk.get("cache_creation") or {}).get("ephemeral_1h_input_tokens") or 0, skrevet)
                vekt = next((v for modell, v in LESING.items() if modell in str(melding.get("model"))), 0.1)
                if ny + skrevet + lest:
                    yield ny + skrevet + lest, ny + 2 * time + 1.25 * (skrevet - time) + vekt * lest


def tabell(alle):
    sum_kost, rader = sum(kost for _, kost in alle), []
    for fra, til in zip(GRENSER, GRENSER[1:]):
        her = [kost for lengde, kost in alle if fra * 1000 <= lengde < til * 1000]
        navn = f"over {fra}k" if til == float("inf") else f"{fra}–{til}k"
        if her:
            rader.append((navn, len(her), sum(her) / len(her), 100 * len(her) / len(alle), 100 * sum(her) / sum_kost))
    return rader


if __name__ == "__main__":
    alle = list(svar(sys.argv[1] if len(sys.argv) > 1 else Path.home() / ".claude/projects"))
    if not alle:
        sys.exit("Fant ingen svar i loggene.")
    print(f"{len(alle)} svar\n{'Chatlengde':<12}{'Svar':>8}{'Kostnad per svar':>18}{'Andel svar':>12}{'Andel kostnad':>15}")
    for navn, antall, snitt, andel, kost in tabell(alle):
        print(f"{navn:<12}{antall:>8}{snitt:>18.0f}{andel:>11.0f}%{kost:>14.0f}%")
