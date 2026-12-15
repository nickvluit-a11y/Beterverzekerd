# Zorgzoeker zilveren_kruis (browser-verkenning 2026-12-15)

- start: https://www.zilverenkruis.nl/consumenten/zorgzoeker
- zoekpagina: https://www.zilverenkruis.nl/consumenten/zorgzoeker

## Invoervelden

- ch-main-nav-search-input Zoeken  Zoekterm (INPUT/search)
- ch-mobile-main-nav-search-input Zoeken  Zoekterm (INPUT/search)
- autofill-Zorgtype-input Bijvoorbeeld: fysiotherapie  Welke zorg * (INPUT/text)
- autofill-Locatie-input Bijvoorbeeld: Leiden  Plaats of postcode 
Informatie weergeven
Plaats of postcode

Vul een postcode in voor een nauwkeuriger resultaat (INPUT/text)
- autofill-Instelling-input Bijvoorbeeld: UMC  Naam van organisatie of zorgverlener (INPUT/text)
- #autofill-Zorgtype-input: gekozen suggestie voor Ziekenhuis
- #autofill-Locatie-input: ingevuld 3584 CX
- zoekknoppen gevonden: 2

Zichtbare knoppen en keuzevelden:

- BUTTON |  |  |  | Zoeken | 
- BUTTON |  | global-header-desktop-top-trigger-1 |  | Verzekeringen | 
- BUTTON |  | global-header-desktop-top-trigger-2 |  | Vergoedingen | 
- BUTTON |  | global-header-desktop-top-trigger-3 |  | Zorg regelen | 
- BUTTON |  | global-header-desktop-top-trigger-4 |  | Betalen | 
- BUTTON |  | global-header-desktop-top-trigger-5 |  | Gezonder leven | 
- BUTTON |  | global-header-desktop-top-trigger-6 |  | Over ons | 
- BUTTON |  | global-header-desktop-top-trigger-7 |  | Contact | 
- LABEL |  | autofill-Zorgtype-label |  | Welke zorg * | 
- INPUT | combobox | autofill-Zorgtype-input |  | Ziekenhuis | 
- BUTTON |  | autofill-Zorgtype-clear-button |  | Invoerveld leegmaken | 
- LABEL |  | autofill-Locatie-label |  | Plaats of postcode 
Informatie weergeven
Plaats of postcode
 | 
- BUTTON |  | autofill-Locatie-label-trigger |  | Informatie weergeven | 
- INPUT | combobox | autofill-Locatie-input |  | 3584CX | 
- BUTTON |  | autofill-Locatie-clear-button |  | Invoerveld leegmaken | 
- LABEL |  | autofill-Instelling-label |  | Naam van organisatie of zorgverlener | 
- INPUT | combobox | autofill-Instelling-input |  |  | 
- BUTTON |  | zorgzoeker-search__submit |  | Zoeken | 
- BUTTON |  | buttonJa |  | Ja | 
- BUTTON |  | buttonNee |  | Nee | 

- #select-Basisverzekering-button: TimeoutError
- #Basisverzekering-button: TimeoutError

- na zoeken: https://www.zilverenkruis.nl/consumenten/zorgzoeker
- zichtbare tekst: 2,391 tekens
- JSON-antwoorden voor/na zoeken: 0/2

## JSON-antwoorden na het zoeken (grootste eerst)

### POST 200 https://www.zilverenkruis.nl/clientcontroller/zorgzoekerclient/getautofillzorgtype (401 tekens)

Verzonden:
```
{"ZoekstringZorgtype":"Ziekenhuis"}
```
```
{"isSucces":true,"options":[{"id":"2012","label":"Ziekenhuispsychiatrie","value":"Ziekenhuispsychiatrie","category":"Geestelijke gezondheidszorg","subtext":null},{"id":"1861","label":"Ziekenhuis","value":"Ziekenhuis","category":"Ziekenhuis","subtext":null},{"id":"2067","label":"Ziekenhuis in het buitenland","value":"Ziekenhuis in het buitenland","category":"Zorg in het buitenland","subtext":null}]}
```

### POST 200 https://www.zilverenkruis.nl/clientcontroller/zorgzoekerclient/getautofilllocatie (126 tekens)

Verzonden:
```
{"ZoekstringLocatie":"3584CX"}
```
```
{"isSucces":true,"options":[{"id":"194117","label":"3584CX UTRECHT","value":"3584CX UTRECHT","category":null,"subtext":null}]}
```

