# Fra én chat til den neste

[English](README.md)

En agent vet bare det som står i chatten, og alt i chatten sendes på nytt for hvert svar. Derfor holder jeg chattene korte og skriver ned hvor jobben står. Slik gjør jeg det.

## Hva jeg velger når

| Situasjon | Hva jeg gjør | Hvorfor |
|---|---|---|
| Jobben er ferdig | `/clear`, eller en ny terminal | Neste jobb trenger ikke den gamle chatten |
| Jobben er ikke ferdig, men chatten er lang | `/ny-chat`, så `/clear` | Status ligger i en fil jeg kan lese og rette |
| Midt i noe som ikke kan deles opp | `/compact` | Agenten lager et sammendrag og fortsetter. Detaljer kan bli borte |
| Mange filer å lete i, og jeg trenger bare svaret | En subagent med en liten modell | Filene blir i dens chat, ikke i min |
| En kvote nærmer seg slutten | Den andre modellen fortsetter fra samme fil | Arbeidet stopper ikke halvveis |
| Noe kjører i bakgrunnen | Venter med å bytte | Svaret kommer til chatten som startet det |

Jeg bytter ved omtrent 150 000 tokens, eller når en jobb er ferdig. Jeg glemte det stadig, så nå minner [et lite skript](#påminnelsen-om-en-ny-chat) meg på det.

`/clear` alene husker ingenting om jobben. Bare de faste reglene, minnet og filene følger med. Med en liten hook holder det med to kommandoer og to ord:

1. `/ny-chat` skriver overleveringen.
2. `/clear` tømmer chatten. Hooken forteller den nye chatten hvilken fil den skal lese.
3. «gå videre», så leser agenten filen og fortsetter.

Hooken ligger i `~/.claude/settings.json`. Har du hooks der fra før, legger du denne ved siden av:

```json
{
  "hooks": {
    "SessionStart": [
      {
        "matcher": "clear",
        "hooks": [
          {
            "type": "command",
            "command": "python3 ~/.claude/skills/ny-chat/neste_chat.py",
            "timeout": 10
          }
        ]
      }
    ]
  }
}
```

Den sier ingenting etter en vanlig `/clear`, så et nytt tema starter fortsatt tomt.

## Overleveringsfilen

Én fil per jobb, høyst 60 linjer. Den skrives underveis, for en kvote kan ta slutt midt i en setning. Et oppdiktet eksempel:

```md
# Butikk: søk på forsiden

Mål: kundene finner en vare på navn, også med skrivefeil.
Neste steg: rett testen som feiler i search.test.ts. Mappe: ~/shop-search, gren feature/12-search.

Ferdig og sjekket: selve søket (commit 4f1c2aa, 31 tester besto).
Ikke testet: telefon. Hele testpakken er ikke kjørt.
Igjen: 1) testen, 2) gjennomgang av den andre modellen, 3) hele testpakken.

Godkjent: «ja, merge #12 når testene er grønne» (3. mars). Gjelder ikke release.
Ubesvart: skal utsolgte varer vises?
Lovet: si fra når det er bilder å se på.
Feller: testdatabasen må startes først, ellers feiler alle testene.
```

To regler gjør at det virker:

1. **Filen sier hva som var ment. Koden sier hva som er sant.** Neste agent sjekker `git status` og kjører testene før den fortsetter.
2. **Godkjenninger siteres.** «Det var godkjent» er ikke nok. Neste agent må kunne se hva jeg sa ja til, og hva jeg ikke sa ja til.

## Mest mulig ut av to abonnement

- **Bruk først det som utløper først.** Kvote som er igjen når uken eller de fem timene nullstilles, er borte. Er det godkjent arbeid og under en time til nullstilling, starter en gjennomgang som bare leser, med en gang. Ingenting går tapt om den stopper, og den kan fortsette etterpå.
- **Den med mest igjen bygger.** Skriptet sammenligner det trangeste vinduet hos hver. Er det omtrent likt, bygger den som nullstilles først, for den kvoten forsvinner først. Den andre gjennomgår.
- **Ingen dødtid.** Når en modell stopper, ser jeg på hva den andre har igjen. Har den kvote, tar den neste godkjente jobb, eller gjør ferdig den som stoppet, fra overleveringen. Jobben venter bare på sin egen økt når grensen snart åpner, eller når noe annet kan gjøres imens.
- **Nivået følger jobben, og et skript velger det.** Jeg hadde dette som en regel, og betalte likevel for den sterkeste modellen til å kontrollere vanlige tekster. Nå velger `codex_niva.py` modell og nivå, og sier hva den valgte. Ekstra høyt er bare for én stor gjennomgang, og bare når det er nok kvote igjen.
- **Planlegg uken også.** Ett fullt femtimersvindu tok omtrent 16 % av Codex-uken min, så uken holder til omtrent seks.
- **Er den ene tom for uken,** bygger den andre alene. En ny agent som ikke har sett arbeidet, kontrollerer vanlige endringer, og rapporten sier at det var samme modell.
- **Under 25 % igjen av fem timer:** start ikke noe stort. **Ved 15 %:** gjør ferdig delen, oppdater filen, stopp.
- **Én stor jobb om gangen per modell.** Tre samtidig brukte en gang halvparten av fem timer på under ti minutter.
- **Bytt roller fra jobb til jobb.** Codex bygger én og Claude leser gjennom, og så omvendt. Den som leser gjennom, får kravene, overleveringen og koden, ikke hele chatten. Den som bygget, er aldri den eneste som kontrollerer.
- **Spar aldri på risiko.** Innlogging, database, kontodata og penger får alltid en grundig gjennomgang. Er det ikke kvote til det, venter endringen.
- **Et skript gjør tellingen.** `skills/team/kvote.py` koster ingen tokens. Å spørre en modell om hvilken modell du skal bruke, gjør det.

## Når jeg er borte

- Agenten kan følge sin egen anbefaling når jeg ikke svarer, men bare for ting som kan angres og som blir på min maskin. Se `skills/fortsett`.
- Et ja gjelder én ting. Ja til merge er ikke ja til release.
- Tunge tester venter på hverandre: `python3 scripts/one-at-a-time.py <kommando>`.
- Jeg vil ha bilder av det som er bygget, ikke bare beskjed om at testene er grønne.

## Før jeg blir bedt om et ja

- **Se på det først.** Agenten legger den ekte komponenten på en liten egen side og tar bilder på telefon og PC. Det tar sekunder, og finner det testene ikke ser. Et teppe var for kantete og et badegulv altfor sterkt i fargen, selv om alle testene var grønne.
- **Test det som skal ut.** Nettleserprøvene kjører mot den ferdig bygde appen, ikke utviklingsserveren. Det er mer stabilt, og det er den folk skal bruke.
- **Se på hele endringen.** Lista over commits og filer viser om grenen inneholder mer enn spørsmålet sier.
- **Si hva som ikke er prøvd.** «Innloggingssiden svarer, men jeg har ikke klikket gjennom den» er nyttigere enn «ferdig».
- **Sjekk faget også.** To modeller som er enige, kan begge ta feil om en muskel eller et næringsstoff. `skills/fagsjekk` krever en kilde for hvert funn.

## Påminnelsen om hvem som bygger

Legg dette under `hooks` i `~/.claude/settings.json`. Finnes `PreToolUse` fra før, legger du objektet inn i den lista. Det gjelder alle prosjektene dine, og sier ingenting med mindre Codex bør bygge.

```json
"PreToolUse": [
  {
    "matcher": "Agent",
    "hooks": [
      { "type": "command", "command": "python3 ~/.claude/skills/team/bygger_hook.py", "timeout": 10 }
    ]
  }
]
```

## Påminnelsen om en ny chat

Denne skal også under `hooks`. Finnes `UserPromptSubmit` fra før, legger du objektet inn i den lista.

```json
"UserPromptSubmit": [
  {
    "hooks": [
      { "type": "command", "command": "python3 ~/.claude/skills/ny-chat/chatvakt.py", "timeout": 10 }
    ]
  }
]
```

Jeg ser én linje når chatten passerer 150 000 tokens, og én til for hver 100 000 etter det. Agenten får beskjed ved hver melding så lenge chatten er lang, også etter et sammendrag, så den kan spørre før den starter en ny, stor jobb. Spørsmål og små endringer går som vanlig.

Skriptet leser bare tallene for lengde i Claude Codes egen logg, og stopper aldri en melding. Grensene står øverst i filen. Om en jobb er «stor», må agenten fortsatt vurdere selv.
