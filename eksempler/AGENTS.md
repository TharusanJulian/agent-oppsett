# Regler for alle agenter i dette repoet

`CLAUDE.md` inneholder bare `@AGENTS.md`, så begge agentene leser de samme reglene.

## Arbeid
- Én sak om gangen, på egen branch: `feature/<sak>-<kort-navn>`.
- Skriv tester for det brukeren merker. Kjør sjekkene prosjektet har, og si fra om noe ikke ble testet.
- Oppdater dokumentasjonen når oppførselen endres. Skill mellom det som finnes og det som er planlagt.

## Spør eieren først
- Push, pull request, merge, release og deploy.
- Databaseendringer utenfor en lokal testdatabase.
- Innlogging, tilganger, kontodata og nye avhengigheter.
- Alt som koster penger eller sletter data.

## Aldri
- Hemmeligheter eller persondata i git, logger eller testdata.
- `--no-verify`, force-push eller push rett til `main`.
- Produksjonsdata i utvikling eller CI.

## Tester
- Én tung testpakke om gangen. Mange trege feil samtidig betyr ofte at maskinen er overbelastet.
- En test som feiler, skal forklares. Den skal ikke bare kjøres på nytt til den er grønn.
