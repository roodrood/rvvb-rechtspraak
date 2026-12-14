# Lokaal rechtspraakgeheugen

Volg de installatie in README.md. Python moet SQLite met FTS5 ondersteunen. Voer vanuit de projectmap uit:

```sh
python3 geheugen.py --vul
python3 geheugen.py
python3 geheugen.py '"goede ruimtelijke ordening" AND mobiliteit'
python3 geheugen.py '"4.3.1" AND VCRO' --limiet 20
python3 geheugen.py '"RvVb-UDN-2526-0627"'
```

De eerste opdracht scant alle procedures en bouwt daarna de zoekindex in data/rvvb.sqlite. Herhaal voor updates. Na een onderbreking kun je zonder opties de reeds opgehaalde teksten indexeren en de tussenstand zien. Gebruik na een volledige paginascan eventueel eerst python3 scraper.py --resume om resterende pdf's te downloaden. Gebruik steeds dezelfde map en voer opdrachten na elkaar uit. Bewaar een reservekopie van de hele map na afsluiten.

De teller betreft URL's met een tekstlaag, geen gegarandeerd unieke uitspraken. Vergelijk met de proceduretellingen van de laatste volledige scan en controleer fouten in arresten.csv. De site kan sinds de eerste telling gewijzigd zijn.

Zoeken gebeurt lokaal op woorden, exacte woordgroepen, arrest- en rolnummers. Gebruik AND, OR of NOT in hoofdletters. Resultaten tonen een fragment en de bron. Een treffer kan ook het standpunt van een partij zijn. Controleer de motivering in de pdf. De algemene Codex-links bij zoekopdrachten met VCRO of Omgevingsvergunningsdecreet selecteren geen historische versie of individueel artikel.
