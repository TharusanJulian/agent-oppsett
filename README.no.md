# Slik jobber jeg med Claude Code og Codex

[English](README.md)

Jeg bygger en app med to AI-agenter. Som regel bygger den ene, og den andre leser koden og leter etter feil. Jeg bestemmer hva som skal lages og hva som går ut.

Målet er å bygge trygt og få mest mulig ut av to vanlige abonnementer. Her ligger reglene, skillene og sjekkene jeg bruker, uten koden til appen. Det er et oppsett som virker for meg, ikke en ferdig pakke.

## Hva jeg har målt

| Spørsmål | Svar | Grunnlag |
|---|---|---|
| Finner en ekstra gjennomgang ekte feil? | 19 av 27 funn var ekte | Tre større jobber |
| Hva slapp likevel gjennom? | 3 feil, blant annet engelsk tekst i en norsk app | Samme logg |
| Hva koster en lang chat? | Omtrent 4 ganger så mye per svar over 250 000 tokens som på 50 000–100 000 | 20 500 svar på seks uker |
| Hvor går forbruket? | 58 % av kostnaden for det som sendes inn, kom fra den tredelen av svarene som lå i de lengste chattene | Samme svar |

Det siste overrasket meg mest. Alt i chatten sendes inn på nytt for hvert svar, så en ny chat per jobb er det enkleste jeg kan gjøre for å bruke mindre. [Veiledningen](guide/README.no.md) viser hvordan jeg flytter en jobb fra én chat til den neste. Mål dine egne chatter:

```sh
python3 skills/ny-chat/chatkost.py
```

Tallene bruker vektene fra API-prisene. Svarene modellen skriver, er ikke med, og abonnementet kan regne annerledes. Lange chatter kan også ha hatt vanskeligere jobber.

## Flyten

```mermaid
flowchart TD
    A[Jeg velger en sak] --> B[Hovedagenten lager en plan]
    B -->|innlogging, database, penger| C{Jeg sier ja}
    B -->|vanlig endring| D[Egen branch: kode og tester]
    C --> D
    D --> E[Sjekk før commit]
    E --> F[Den andre modellen leser gjennom]
    F -->|ekte feil| D
    F --> G[Full test på min maskin]
    G --> H{Jeg sier ja}
    H --> I[Testmiljø]
    I --> J{Jeg prøver og sier ja}
    J --> K[Produksjon]
```

## Hvem bestemmer hva

| Hvem | Hva |
|---|---|
| Jeg | Hva som bygges, og alt som går ut: merge, release, database, penger |
| Hovedagenten | Plan, kode, tester og hvilke funn som er ekte |
| Den andre modellen | Leser gjennom uten å kunne endre, eller bygger en avgrenset del |

Høyst to skriver kode samtidig, hver i sin egen mappe (`git worktree`).

## Det viktigste jeg har lært

**En regel i tekst er et ønske. En regel i kode er en sperre.** Agenter kan overse tekst. Derfor blir en feil som skjer to ganger til en sjekk, ikke en ny setning.

| Stoppes av kode | Bare tekst |
|---|---|
| En fil mister det meste av innholdet | Vente på mitt ja |
| Push rett til `main` | Gjennomgang fra den andre modellen |
| Kode som ikke består prosjektets egne sjekker | Starte de tunge testene gjennom køen |

Sperrene på maskinen kan omgås med vilje. Skal de være helt faste, må de ligge på serveren også.

## Fem ting som gikk galt

1. **Et dokument ble nesten tømt.** 96 linjer ble til én, og ingen merket det før etterpå. Nå stopper `scripts/diff-guard.mjs` en fil som mister minst halvparten av linjene. Er det meningen, må det skrives ned.
2. **CI ble dyrt.** På én måned gikk det rundt 9 200 minutter. Mye var samme test to ganger, eller tester som endringen ikke kunne påvirke. Nå velges testene etter hva som er endret, og de tunge kjøres på min maskin.
3. **Falske testfeil.** To agenter kjørte tunge tester samtidig, og maskinen ble for treg. Regelen «én om gangen» ble brutt igjen senere, fordi den bare var tekst. Nå setter `scripts/one-at-a-time.py` tunge jobber i kø, men agenten må huske å bruke det.
4. **Det ene abonnementet sto ubrukt.** Kvoteskriptet vurderte hver modell for seg. Det sa «spar» om Codex, selv om Codex hadde mest igjen, og Claude fikk begge byggejobbene. Jeg måtte påpeke det flere ganger. Nå sammenligner skriptet de to og sier hvem som bygger neste jobb, og en påminnelse kommer når agenten er i ferd med å gi jobben til feil modell.
5. **Jeg sa ja til tre ting, og grenen inneholdt fire.** Én jobb var bygget oppå en annen som jeg ikke hadde godkjent. Agenten så det i lista over endrede filer, stoppet og spurte på nytt. Nå ser den på hele endringen før den ber om et ja, ikke etterpå.

## Forbruk

- `skills/team/kvote.py` leser hvor mye som er igjen hos begge, og foreslår modell og hvem som bør bygge neste jobb. Den bruker verken nett eller en språkmodell.
- `skills/team/codex_niva.py` starter Codex med modell og nivå som passer jobben og kvoten. Med `auto` ser den på filene som er endret: innlogging, tilganger, database og betaling får den sterkeste modellen, resten en rimeligere. Med `ln -s ~/.claude/skills/team/codex_niva.py ~/.local/bin/cx` blir det én kort kommando, `cx`.
- `skills/team/bygger_hook.py` minner Claude Code på det når den er i ferd med å starte en agent selv om Codex har mest kvote igjen. Den stopper aldri noe. [Slik slår du den på](guide/README.no.md#påminnelsen-om-hvem-som-bygger).
- `skills/team/kvotevakt.py` sier fra når en kvote nærmer seg slutten, så arbeidet kan gis videre i tide (macOS).
- `skills/ny-chat` lagrer hvor jobben står, så neste jobb kan starte i en ren chat.
- `skills/team/logg.py` teller hvor mange funn fra gjennomgangen som var ekte.
- `skills/ny-chat/neste_chat.py` forteller den nye chatten hvor overleveringen ligger, rett etter `/clear`.
- `skills/ny-chat/chatvakt.py` sier fra når chatten er blitt lang, og får agenten til å spørre før den starter en ny, stor jobb der. [Slik slår du den på](guide/README.no.md#påminnelsen-om-en-ny-chat).
- `skills/ny-chat/chatkost.py` viser hva lange chatter koster.

Jeg har målt hva lange chatter koster, men ikke hvor mye hele oppsettet sparer. Til det trengs samme jobb gjort med og uten.

## Hva ligger hvor

| Mappe | Innhold |
|---|---|
| `guide` | Når jeg bytter chat, hvordan en overlevering ser ut, og hvordan jeg bruker to kvoter |
| `skills/team` | Én bygger, den andre leser gjennom |
| `skills/fortsett` | Hva agenten kan gjøre når jeg ikke svarer, og hva den aldri kan |
| `skills/ny-chat` | Overlevering til en ny chat, og måling av hva lange chatter koster |
| `skills/fagsjekk` | Sjekker innhold om helse, trening og ernæring mot kilder, med to modeller som ikke ser hverandres svar |
| `skills/skisse` | En klikkbar skisse før en ny skjerm bygges |
| `.githooks`, `scripts` | Sperrene, med tester |
| `eksempler` | Regler og CI du kan tilpasse |

## Prøv det

Du trenger Node 22 eller nyere, Python 3, Claude Code og eventuelt Codex.

```sh
cp -R skills/* ~/.claude/skills/          # se over først: overskriver skills med samme navn
git config core.hooksPath .githooks       # i ditt eget repo, etter at du har kopiert .githooks og scripts
node --test scripts/*.test.mjs
python3 scripts/test_one_at_a_time.py && python3 skills/team/test_kvote.py && python3 skills/team/test_bygger.py && python3 skills/team/test_codex_niva.py && python3 skills/team/test_logg.py && python3 skills/ny-chat/test_chatkost.py && python3 skills/ny-chat/test_neste_chat.py && python3 skills/ny-chat/test_chatvakt.py
```

Bytt `<your-github-user>` i `skills/team/SKILL.md` med ditt eget brukernavn.

Kvotetallene for Claude krever at statuslinjen lagrer dem i `~/.claude/state/statusline-last.json`. Uten den fila svarer `kvote.py` «ukjent», og resten virker likevel. Filformatene er ikke dokumentert av leverandørene og kan endre seg.

## Svakheter

- Gjennomgang og godkjenning er tekstregler. En agent kan hoppe over dem.
- To modeller kan overse den samme feilen. Jeg må fortsatt prøve appen selv.
- Regler på flere steder kommer ut av takt. Jeg fant selv en kopi der agentnavnene var byttet om.

## Lisens

[MIT](LICENSE)
