# Koppeling tussen bronnen

Automatisch gemaakt door `pipeline/linkage_report.py` bij elke run. Sleutels: `location_key` (AGB organisatie + postcode) voor locaties, kwaliteit en wachttijden; AGB organisatie voor contracten.

## Locaties (Zorginzicht)

- 359 locaties van 195 organisaties
- met coördinaten: 359/359 (100%)

## Kwaliteit (metingen)

- 59,684 metingen, gekoppeld aan een locatie: 59,684/59,684 (100%)

Aantal locaties met metingen per ingreep en verslagjaar:

| ingreep | 2022 | 2023 | 2024 | 2025 |
|---|---|---|---|---|
| heup | 85 | 88 | 88 | 89 |
| knie | 86 | 87 | 87 | 89 |
| staar | 100 | 102 | 88 | 100 |

## Contracten

- zorgzoekers verzekeraars (directe hoofdbron): 569 organisatie-rijen, 786 locatie-rijen
- ziekenhuizen in `hospitals.csv` met AGB die ook in Zorginzicht staat: 9/9 (100%)
- contractkandidaten uit ziekenhuispagina's (alleen ter controle, niet live): 612
- handmatig gecontroleerde contracten (`contracts.csv`): 0

## Wachttijden (NZa)

- 19,148 rijen, gekoppeld: 19,148/19,148 (100%)

## Integriteit (DuckDB)

| controle | aantal |
|---|---|
| measurement without location | ✅ 0 |
| measurement without indicator | ✅ 0 |
| location without coordinates | ✅ 0 |
| duplicate location_key | ✅ 0 |
| manual hospital AGB not in Zorginzicht | ✅ 0 |

