# Kwaliteitsmonitor

Automatisch gemaakt door `pipeline/quality_monitor.py` uit de openbare kwaliteitsdata van Zorginzicht. Een ziekenhuis heet 'onder gemiddeld' pas bij 95%-zekerheid na correctie voor spreiding tussen ziekenhuizen (overdispersie) en toeval bij kleine aantallen; voor 'boven gemiddeld' geldt een 80%-drempel met dezelfde correcties. Geen ranglijst: kleine aantallen en verschillen in patiëntengroepen maken een exacte volgorde misleidend.

**Let op patiëntenmix.** Bij heup- en knieprothesen zijn het revisiepercentage én de 12-maands PROM-verschilscores in de LROI gecorrigeerd voor patiëntkenmerken (zoals leeftijd, geslacht, ASA en BMI), maar postoperatieve wondinfecties en staarindicatoren zijn ongecorrigeerd. Academische en topklinische centra behandelen vaker complexere patiënten of ogen met bijkomende aandoeningen; zelfstandige klinieken behandelen vaker patiënten met minder bijkomende risico's.

## Heupprothese

### Landelijk niveau per indicator

(landelijk percentage voor tellingen; ziekenhuismediaan voor gecorrigeerde revisies en 12-maands PROM-verbetering)

| indicator | 2022 | 2023 | 2024 | 2025 |
|---|---|---|---|---|
| Diepe wondinfectie binnen 90 dagen | 0.79 | 0.78 | 0.74 |  |
| Heroperatie (revisie) binnen 1 jaar | 0.97 | 0.92 | 1.18 | 1.04 |
| Verbetering volgens patiënt na 12 maanden: algemene gezondheid | 0.38 | 0.40 | 0.39 | 0.37 |
| Verbetering volgens patiënt na 12 maanden: eigen gezondheidscijfer | 13.46 | 14.18 | 13.59 | 13.18 |
| Verbetering volgens patiënt na 12 maanden: functie van de heup | 19.52 | 19.54 | 19.05 | 18.86 |
| Verbetering volgens patiënt na 12 maanden: pijn bij bewegen | 5.88 | 5.85 | 5.72 | 5.79 |
| Verbetering volgens patiënt na 12 maanden: pijn in rust | 4.39 | 4.34 | 4.30 | 4.33 |

### Aantal ziekenhuislocaties per oordeel

| verslagjaar | boven_gemiddeld | gemiddeld | gemengd | onder_gemiddeld | geen_data |
|---|---|---|---|---|---|
| 2022 | 17 | 57 | 3 | 8 | 0 |
| 2023 | 13 | 69 | 0 | 6 | 0 |
| 2024 | 15 | 67 | 0 | 6 | 0 |
| 2025 | 12 | 65 | 0 | 6 | 6 |

### Structureel boven gemiddeld (minstens 2 van 2023, 2024, 2025)

| ziekenhuis | jaren |
|---|---|
| Admiraal de Ruyter Ziekenhuis (Goes) | 2023, 2024, 2025 |
| Antonius Ziekenhuis Sneek (Sneek) | 2023, 2024, 2025 |
| Bergman Clinics / Bewegen / Naarden (Naarden) | 2023, 2024 |
| Bergman Clinics / Bewegen / Rijswijk (Rijswijk) | 2023, 2024 |
| CortoClinics B.V. (Nederweert) | 2024, 2025 |
| Kliniek ViaSana (Mill) | 2024, 2025 |
| Noordwest Ziekenhuisgroep, concern (Alkmaar) | 2024, 2025 |
| Ommelander Ziekenhuis Groningen (Scheemda) | 2023, 2025 |
| Rivas Zorggroep, Beatrixziekenhuis (Gorinchem) | 2024, 2025 |
| Saxenburgh Medisch Centrum (Hardenberg) | 2023, 2024 |
| Stichting Park Medisch Centrum (Rotterdam) | 2023, 2024, 2025 |
| Ziekenhuis Gelderse Vallei (Ede Gld.) | 2023, 2024, 2025 |

### Structureel onder gemiddeld (minstens 2 van 2023, 2024, 2025)

| ziekenhuis | jaren |
|---|---|
| Albert Schweitzer Ziekenhuis (Dordrecht) | 2024, 2025 |
| Amsterdam UMC - concern (Amsterdam) | 2023, 2024 |
| Stichting Acibadem International Medical Center (Amsterdam) | 2023, 2024 |
| Stichting Martini Ziekenhuis (Groningen) | 2023, 2025 |

### Verbeterd van 2024 naar 2025

| ziekenhuis | 2024 | 2025 |
|---|---|---|
| Amsterdam UMC - concern (Amsterdam) | onder_gemiddeld | gemiddeld |
| Bergman Clinics / Bewegen / Arnhem (ARNHEM) | gemiddeld | boven_gemiddeld |
| Bergman Clinics / Bewegen / Rotterdam (Rotterdam) | gemiddeld | boven_gemiddeld |
| Isala concern (Zwolle) | gemiddeld | boven_gemiddeld |
| Meander Medisch Centrum (Amersfoort) | onder_gemiddeld | gemiddeld |
| Medisch Spectrum Twente (Enschede) | onder_gemiddeld | gemiddeld |
| Ommelander Ziekenhuis Groningen (Scheemda) | gemiddeld | boven_gemiddeld |
| Stichting Acibadem International Medical Center (Amsterdam) | onder_gemiddeld | gemiddeld |
| Zuyderland Medisch Centrum (Heerlen) | onder_gemiddeld | gemiddeld |

### Verslechterd van 2024 naar 2025

| ziekenhuis | 2024 | 2025 |
|---|---|---|
| Amphia ziekenhuis (Breda) | gemiddeld | onder_gemiddeld |
| Bergman Clinics / Bewegen / Naarden (Naarden) | boven_gemiddeld | gemiddeld |
| Bergman Clinics / Bewegen / Rijswijk (Rijswijk) | boven_gemiddeld | gemiddeld |
| Canisius Wilhelmina Ziekenhuis (Nijmegen) | boven_gemiddeld | gemiddeld |
| Groene Hart Ziekenhuis (Gouda) | gemiddeld | onder_gemiddeld |
| Haaglanden Medisch Centrum (Den Haag) | boven_gemiddeld | gemiddeld |
| Saxenburgh Medisch Centrum (Hardenberg) | boven_gemiddeld | gemiddeld |
| Stichting Martini Ziekenhuis (Groningen) | gemiddeld | onder_gemiddeld |
| Zaans Medisch Centrum (Zaandam) | boven_gemiddeld | gemiddeld |
| Ziekenhuis Nij Smellinghe (Drachten) | gemiddeld | onder_gemiddeld |
| ZorgSaam Ziekenhuis (Terneuzen) | gemiddeld | onder_gemiddeld |

## Knieprothese

### Landelijk niveau per indicator

(landelijk percentage voor tellingen; ziekenhuismediaan voor gecorrigeerde revisies en 12-maands PROM-verbetering)

| indicator | 2022 | 2023 | 2024 | 2025 |
|---|---|---|---|---|
| Diepe wondinfectie binnen 90 dagen | 0.64 | 0.58 | 0.56 |  |
| Heroperatie (revisie) binnen drie jaar | 1.08 | 1.29 | 1.25 | 1.30 |
| Verbetering volgens patiënt na 12 maanden: algemene gezondheid | 0.31 | 0.33 | 0.32 | 0.30 |
| Verbetering volgens patiënt na 12 maanden: eigen gezondheidscijfer | 8.73 | 8.78 | 9.38 | 9.17 |
| Verbetering volgens patiënt na 12 maanden: functie van de knie | 15.67 | 15.75 | 15.37 | 15.31 |
| Verbetering volgens patiënt na 12 maanden: pijn bij bewegen | 4.95 | 5.01 | 4.95 | 4.95 |
| Verbetering volgens patiënt na 12 maanden: pijn in rust | 3.68 | 3.59 | 3.63 | 3.52 |

### Aantal ziekenhuislocaties per oordeel

| verslagjaar | boven_gemiddeld | gemiddeld | onder_gemiddeld | geen_data |
|---|---|---|---|---|
| 2022 | 13 | 66 | 6 | 1 |
| 2023 | 14 | 67 | 6 | 0 |
| 2024 | 10 | 68 | 9 | 0 |
| 2025 | 14 | 58 | 6 | 11 |

### Structureel boven gemiddeld (minstens 2 van 2023, 2024, 2025)

| ziekenhuis | jaren |
|---|---|
| Admiraal de Ruyter Ziekenhuis (Goes) | 2023, 2025 |
| Alrijne Zorggroep (Leiderdorp) | 2024, 2025 |
| Bergman Clinics / Bewegen / Naarden (Naarden) | 2023, 2025 |
| Dijklander Ziekenhuis (Hoorn) | 2024, 2025 |
| Frisius MC, locatie Leeuwarden (Leeuwarden) | 2023, 2025 |
| Rivas Zorggroep, Beatrixziekenhuis (Gorinchem) | 2023, 2024, 2025 |
| Saxenburgh Medisch Centrum (Hardenberg) | 2023, 2025 |
| Stichting Martini Ziekenhuis (Groningen) | 2023, 2024 |
| Stichting Park Medisch Centrum (Rotterdam) | 2023, 2024 |
| Ziekenhuis Nij Smellinghe (Drachten) | 2024, 2025 |

### Structureel onder gemiddeld (minstens 2 van 2023, 2024, 2025)

| ziekenhuis | jaren |
|---|---|
| Frisius MC, locatie Heerenveen (Heerenveen) | 2024, 2025 |
| OLVG Concern (Amsterdam) | 2023, 2024 |
| Sint Jans Gasthuis (Weert) | 2024, 2025 |
| Stichting Gelre Ziekenhuizen (Apeldoorn) | 2023, 2024 |
| VieCuri Medisch centrum voor NoordLimburg (Venlo) | 2023, 2025 |

### Verbeterd van 2024 naar 2025

| ziekenhuis | 2024 | 2025 |
|---|---|---|
| Admiraal de Ruyter Ziekenhuis (Goes) | gemiddeld | boven_gemiddeld |
| Bergman Clinics / Bewegen / Naarden (Naarden) | gemiddeld | boven_gemiddeld |
| Bergman Clinics / Bewegen / Rotterdam (Rotterdam) | gemiddeld | boven_gemiddeld |
| Bernhoven (Uden) | onder_gemiddeld | gemiddeld |
| Franciscus Concern (Rotterdam) | gemiddeld | boven_gemiddeld |
| Frisius MC, locatie Leeuwarden (Leeuwarden) | gemiddeld | boven_gemiddeld |
| Maxima Medisch Centrum (Veldhoven) | onder_gemiddeld | gemiddeld |
| Meander Medisch Centrum (Amersfoort) | gemiddeld | boven_gemiddeld |
| Medisch Spectrum Twente (Enschede) | onder_gemiddeld | gemiddeld |
| OLVG Concern (Amsterdam) | onder_gemiddeld | gemiddeld |
| Saxenburgh Medisch Centrum (Hardenberg) | gemiddeld | boven_gemiddeld |
| Sint Antonius Ziekenhuis, concern (Nieuwegein) | onder_gemiddeld | gemiddeld |
| Stichting Gelre Ziekenhuizen (Apeldoorn) | onder_gemiddeld | gemiddeld |
| Stichting het van Weel-Bethesda Ziekenhuis, Dirksland (Dirksland) | onder_gemiddeld | gemiddeld |
| Xpert Clinics Utrecht Janssoniuslaan (Utrecht) | gemiddeld | boven_gemiddeld |
| Ziekenhuis St Jansdal (Harderwijk) | gemiddeld | boven_gemiddeld |
| ZorgSaam Ziekenhuis (Terneuzen) | gemiddeld | boven_gemiddeld |

### Verslechterd van 2024 naar 2025

| ziekenhuis | 2024 | 2025 |
|---|---|---|
| Bergman Clinics / Bewegen / Rijswijk (Rijswijk) | gemiddeld | onder_gemiddeld |
| CortoClinics B.V. (Nederweert) | boven_gemiddeld | gemiddeld |
| Sint Maartenskliniek, concern (Ubbergen) | gemiddeld | onder_gemiddeld |
| Spaarne Gasthuis, concern (Haarlem) | boven_gemiddeld | gemiddeld |
| Stichting Laurentius Ziekenhuis Roermond (Roermond) | boven_gemiddeld | gemiddeld |
| Stichting Martini Ziekenhuis (Groningen) | boven_gemiddeld | gemiddeld |
| Stichting Park Medisch Centrum (Rotterdam) | boven_gemiddeld | gemiddeld |
| VieCuri Medisch centrum voor NoordLimburg (Venlo) | gemiddeld | onder_gemiddeld |
| Ziekenhuis Gelderse Vallei (Ede Gld.) | gemiddeld | onder_gemiddeld |

## Staaroperatie (cataract)

### Landelijk niveau per indicator

(landelijk percentage voor tellingen; ziekenhuismediaan voor gecorrigeerde revisies en 12-maands PROM-verbetering)

| indicator | 2022 | 2023 | 2024 | 2025 |
|---|---|---|---|---|
| Minstens 1 regel beter zien | 95.81 | 95.22 | 94.47 | 94.49 |
| Refractie binnen 0.5 dioptrie van doel |  |  |  | 77.88 |
| Refractie binnen 1 dioptrie van doel | 94.95 | 94.66 | 94.75 |  |

### Aantal ziekenhuislocaties per oordeel

| verslagjaar | boven_gemiddeld | gemiddeld | gemengd | onder_gemiddeld | geen_data |
|---|---|---|---|---|---|
| 2022 | 21 | 71 | 0 | 5 | 3 |
| 2023 | 18 | 74 | 0 | 6 | 4 |
| 2024 | 17 | 61 | 0 | 9 | 1 |
| 2025 | 20 | 75 | 1 | 4 | 0 |

### Structureel boven gemiddeld (minstens 2 van 2023, 2024, 2025)

| ziekenhuis | jaren |
|---|---|
| Admiraal de Ruyter Ziekenhuis (Goes) | 2023, 2024, 2025 |
| Bergman Clinics / Ogen / Doetinchem (Doetinchem) | 2023, 2024 |
| Bergman Clinics / Ogen / Hoogeveen (Hoogeveen) | 2024, 2025 |
| Bergman Clinics / Ogen / Lelystad (Lelystad) | 2023, 2024, 2025 |
| Diakonessenhuis Utrecht, Zeist, Doorn (Utrecht) | 2023, 2024, 2025 |
| OLVG Concern (Amsterdam) | 2023, 2025 |
| Ommelander Ziekenhuis Groningen (Scheemda) | 2023, 2024 |
| Oogkliniek Maastricht (Maastricht) | 2023, 2025 |
| Rivas Zorggroep, Beatrixziekenhuis (Gorinchem) | 2023, 2024, 2025 |
| Saxenburgh Medisch Centrum (Hardenberg) | 2024, 2025 |
| Stichting Eye P. (Driebergen) | 2023, 2024, 2025 |
| Stichting Laurentius Ziekenhuis Roermond (Roermond) | 2023, 2024 |
| Wilhelmina Ziekenhuis Assen (Assen) | 2023, 2024, 2025 |
| Ziekenhuis Nij Smellinghe (Drachten) | 2023, 2024 |
| Ziekenhuis St Jansdal (Harderwijk) | 2023, 2024, 2025 |

### Structureel onder gemiddeld (minstens 2 van 2023, 2024, 2025)

| ziekenhuis | jaren |
|---|---|
| Concernniveau: Stolmed Klinieken (Bergen op Zoom) | 2023, 2024 |
| Radboud UMC (Nijmegen) | 2023, 2024, 2025 |
| Spijkenisse Medisch Centrum (Spijkenisse) | 2023, 2024 |

### Verbeterd van 2024 naar 2025

| ziekenhuis | 2024 | 2025 |
|---|---|---|
| Bergman Clinics / Ogen / Hilversum (Hilversum) | gemiddeld | boven_gemiddeld |
| Concernniveau: Stolmed Klinieken (Bergen op Zoom) | onder_gemiddeld | gemiddeld |
| Dr. Binkhorst Eye Center (Terneuzen) | onder_gemiddeld | boven_gemiddeld |
| Franciscus Concern (Rotterdam) | onder_gemiddeld | gemiddeld |
| Ikazia Ziekenhuis Rotterdam (Rotterdam) | gemiddeld | boven_gemiddeld |
| Iris Eye Clinics (Boxtel) | gemiddeld | boven_gemiddeld |
| Maasziekenhuis Pantein (Beugen) | onder_gemiddeld | gemiddeld |
| OLVG Concern (Amsterdam) | gemiddeld | boven_gemiddeld |
| Oog en Welzijn B.V. (DOKKUM) | onder_gemiddeld | gemiddeld |
| Oogcentrum Noordholland B.V. (Heerhugowaard) | onder_gemiddeld | gemiddeld |
| Sint Antonius Ziekenhuis, concern (Nieuwegein) | gemiddeld | boven_gemiddeld |
| Spijkenisse Medisch Centrum (Spijkenisse) | onder_gemiddeld | gemiddeld |
| Stichting HagaZiekenhuis (Den Haag) | gemiddeld | boven_gemiddeld |
| Treant Zorggroep (Hoogeveen) | gemiddeld | boven_gemiddeld |
| VieCuri Medisch centrum voor NoordLimburg (Venlo) | gemiddeld | boven_gemiddeld |

### Verslechterd van 2024 naar 2025

| ziekenhuis | 2024 | 2025 |
|---|---|---|
| Bergman Clinics / Ogen / Amersfoort (Amersfoort) | boven_gemiddeld | gemiddeld |
| Bergman Clinics / Ogen / Den Bosch (Den Bosch) | gemiddeld | onder_gemiddeld |
| Bergman Clinics / Ogen / Doetinchem (Doetinchem) | boven_gemiddeld | gemiddeld |
| Dijklander Ziekenhuis (Hoorn) | gemiddeld | onder_gemiddeld |
| Meander Medisch Centrum (Amersfoort) | boven_gemiddeld | gemiddeld |
| Ommelander Ziekenhuis Groningen (Scheemda) | boven_gemiddeld | gemiddeld |
| Stichting Laurentius Ziekenhuis Roermond (Roermond) | boven_gemiddeld | gemiddeld |
| Stichting Oogcentrum Eibergen (EIBERGEN) | boven_gemiddeld | gemiddeld |
| Stichting VISUS (ROTTERDAM) | boven_gemiddeld | gemiddeld |
| UMC Utrecht (Utrecht) | gemiddeld | onder_gemiddeld |
| Ziekenhuis Nij Smellinghe (Drachten) | boven_gemiddeld | gemiddeld |
