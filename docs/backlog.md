# Backlog

Dingen die bewust wachten. Bovenaan staat wat het eerst weer opgepakt wordt.

## Nieuwe look (in overleg, 30-11-2026)
De app oogt als een standaard AI-webapp en reageert traag (Streamlit bouwt bij elke klik de pagina opnieuw op).
Voorstel: nieuwe voorkant als gewone website met alle data in de browser; pijplijn, data en tests blijven.
Eerst 2–3 klikbare ontwerprichtingen, dan bouwen. Open vragen aan Nick: Streamlit eruit? Zelf zichtbaar of neutraal merk?

## Naam kiezen (30-11-2026)
"Beterverzekerd" zet de verzekering voorop; de kern is kwaliteit. Werktitel blijft tot er een betere is.
Wensen van Nick: iets met "zorg", opvallend, positief (niet negatief beladen).
Al afgewezen: Beterbehandeld, Zorgpeil, Zorgmaat, Zorgklasse, Goedezorg, Goedgekozen, Bewezen Beter, Zorgkeuze,
Kieskwaliteit, Zorgloep, Zorgradar, ZorgOps, Hulpbijzorg, Zorgkeurmerk, Zorgzoeker (= naam van de VGZ/ZK-tool),
ZoekZelfZorg, Zorgvoorkwaliteit, Geenzorgen, BetereZorg.
Niet gebruiken: namen die lijken op Zorginzicht, Zorgzoeker/Zorgvinder, Kiesbeter, Zorgwijzer, Zorgkaart.
Bij een kandidaat: .nl vrij? BOIP-merkenregister? al in gebruik in de zorg? Daarna naam in site, logo, login en teksten.

## Galblaas verwijderen (geparkeerd 30-11-2026, besluit eigenaar)
Klaar: ingreep in `data/manual/procedures.csv`, NZa-wachttijden (66 locaties), VGZ-status Chirurgie, indicatorgids 2024
(`docs/data_inventory/guides/galblaas_2024.txt`), indicator INID000128 in `data/manual/indicators.csv` op `none`.
Daardoor staat galblaas niet in de app.

Waarom geparkeerd: de enige uitkomst is heropname binnen 30 dagen door een complicatie. Volgens de gids:
- geen correctie voor patiëntmix;
- met de hand geteld, en alleen heropnames in het eigen ziekenhuis.

Met onze regels (2025) zouden 9 locaties 'beter' krijgen, waarvan 6 met 0 heropnames bij 100–340 operaties (landelijk
2,8%: vrijwel onmogelijk, dus waarschijnlijk ondertelling), en 2 'slechter' (Canisius Wilhelmina 6,7%, Amsterdam UMC 8,5%;
academisch = complexere patiënten).

Opties als we het oppakken:
1. Tonen zonder oordeel (wachttijd, aantal operaties, contracten, heropname als informatie). Advies.
2. Alleen 'slechter' tonen.
3. Nul-heropnames bij grote aantallen als 'niet betrouwbaar' markeren en dan beoordelen.
Eerst nagaan of de 2025-gids ('Galsteenlijden') iets heeft veranderd aan de telling.

## Daarna
- Amandelen, dan rughernia (zie `docs/plan_nieuwe_ingrepen.md`). Bij elke ingreep eerst dezelfde toets: is de
  uitkomstmaat eerlijk te beoordelen (correctie patiëntmix, wie telt, onwaarschijnlijke nullen)?
- Link indicatorgids heupprothese 2025 geeft 404 (`scrapers/indicator_guides.py`, `thp_2025`).
- Zilveren Kruis-lijst elke 2 weken verversen; tweede ronde voor zelfstandige klinieken.
