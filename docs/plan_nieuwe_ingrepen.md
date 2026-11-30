# Plan: drie nieuwe ingrepen (galblaas, amandelen, rughernia)

Status: galblaas voorbereid maar geparkeerd (zie `docs/backlog.md`); amandelen en hernia nog niet gestart.

## Waarom deze drie
Veelvoorkomende, planbare operaties waarbij patiënten zelf een ziekenhuis kiezen, met genoeg patiënten per
ziekenhuis voor een eerlijke vergelijking (Zorginstituut open data 2025):

| Ingreep | Ziekenhuizen | Per ziekenhuis/jaar (mediaan) | NL/jaar | Uitkomst die we kunnen beoordelen |
|---|---|---|---|---|
| Galblaas verwijderen | 63 | ± 365 | ± 23.000 | Heropname binnen 30 dagen |
| Amandelen knippen | 55 | ± 390 | ± 24.000 | Nabloeding na de operatie |
| Rughernia (lage rug) | 48 | ± 170 | ± 13.500 | Minder kracht in het been direct na de operatie |

## Volgorde (klein en heel goed): één tegelijk, pas door als de vorige klopt
1. **Galblaas**: de meeste patiënten, een duidelijke uitkomst (heropname) die Kees en Annie snappen.
2. **Amandelen**: veel kinderen; "nabloeding" is concreet. Let op: vooral ouders kiezen, dus de tekst daarop afstemmen.
3. **Rughernia**: als laatste. De uitkomst (krachtverlies in het been) komt weinig voor en er zijn minder patiënten
   per ziekenhuis, dus de meeste ziekenhuizen krijgen "Geen duidelijk verschil". Eerlijk, maar het voegt het minst toe.

## Werk per ingreep (± 1–2 dagen per ingreep)

| Stap | Wat | Wie/waar | Moeite |
|---|---|---|---|
| 1. Indicatoren bepalen | Per indicator uit de officiële indicatorgids (Zorginstituut): hoger of lager beter, beoordelen of alleen tonen, gecorrigeerd voor patiëntmix? Nooit gokken. | `data/manual/indicators.csv` | ½–1 dag |
| 2. Ingreep toevoegen | Naam in gewone taal, patroon voor de indicatorset (bv. `^galsteenlijden$` en de oude naam `galblaasverwijdering`), NZa-wachttijdlabels | `data/manual/procedures.csv` | uur |
| 3. Uitleg in gewone taal | Domein en zinnen: "Minder vaak terug in het ziekenhuis", "Minder vaak een nabloeding" | `pipeline/quality.py` (DOMAINS), `pipeline/explain.py` | paar uur |
| 4. Contracten | CZ, Menzis en Zilveren Kruis: niets te doen (status per ziekenhuis geldt voor alle ingrepen). VGZ geeft ook status per specialisme: Chirurgie, KNO en Neurochirurgie toevoegen; specialisme per ingreep in `procedures.csv` zetten in plaats van vast in de code | `scrapers/vgz_zorgzoeker.py`, `pipeline/insurer_contracts.py`, `pipeline/score.py`, `app/data_access.py` | ½ dag (eenmalig) |
| 5. Wachttijden | NZa-labels voor deze ingrepen opzoeken in het volledige NZa-bestand. Dat bestand moet weer met de hand worden gedownload (de NZa blokkeert bots); ons bestand bevat alleen heup/knie/staar | `data/manual/nza/` | uur + jouw download |
| 6. Tests en tekst | Testgevallen, en teksten die nu "heup/knie/staar" noemen | `tests/`, app | paar uur |
| 7. Controle als Kees en Annie | Screenshots per ingreep, steekproef van drie ziekenhuizen tegen de bron | — | uur |

## Eén keer vooraf: specialisme per ingreep in de data
Nu staat in `pipeline/score.py` en `app/data_access.py` vast dat heup/knie bij orthopedie horen en staar bij
oogheelkunde. Dat wordt een kolom `specialisme` in `procedures.csv`, zodat een nieuwe ingreep alleen een regel
data is. Dat maakt stap 4 voor elke volgende ingreep gratis.

## Wat jij moet doen
- Het volledige NZa-wachttijdenbestand nog eens downloaden (zoals op 10 november), voor de nieuwe wachttijdlabels.
- Akkoord geven op de volgorde, of een andere ingreep eerst kiezen.

## Risico's en eerlijkheid
- Per ingreep vaak maar **één** beoordeelde uitkomst (heup/knie hebben er meer). Dat zeggen we op de pagina.
- Heropname na een galblaasoperatie hangt deels af van de patiënt, niet alleen van het ziekenhuis. Alleen
  beoordelen als de indicator in de gids gecorrigeerd is of als het verschil heel duidelijk is (zelfde drempels als nu).
- De indicatorset voor galblaas heet in 2025 "Galsteenlijden" en eerder "Galblaasverwijdering": voor trends moeten
  beide namen gekoppeld worden, maar alleen als de definitie gelijk is gebleven.
