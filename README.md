# Rechtspraak van de Raad voor Vergunningsbetwistingen

De scraper doorloopt de [DBRC-catalogus](https://www.dbrc.be/legislation) voor vernietiging (A), schorsing (S) en uiterst dringende noodzakelijkheid (UDN). Hij volgt elke volgende pagina, ook als de sortering verandert. Het RSTVB-archief betreft een andere raad.

## Starten

Gebruik Python 3.10+ en pdftotext van Poppler (Ubuntu/Debian `sudo apt install poppler-utils`, macOS `brew install poppler`). Er zijn geen pip-pakketten nodig.

```sh
git clone https://github.com/roodrood/rvvb-rechtspraak.git
cd rvvb-rechtspraak
python3 -m unittest
python3 scraper.py --index-only --pages 1 --out proef
python3 scraper.py
```

De laatste opdracht indexeert alle pagina's en downloadt daarna de pdf's. Reserveer meerdere GB en minstens enkele uren. Verzoeken verlopen na elkaar met minimaal één seconde wachttijd en maximaal vier pogingen. Gebruik één proces per uitvoermap.

- Alleen bronlinks en procedures verzamelen kan met `python3 scraper.py --index-only`.
- Na een volledige indexering hervat `python3 scraper.py --resume` de ontbrekende downloads. Bij onderbroken indexering start je opnieuw met `python3 scraper.py`.
- Herhaal de gewone opdracht voor nieuwe links. Bestaande pdf's blijven behouden. Gebruik een nieuwe map met `--out` voor een verse momentopname die ook wijzigingen onder dezelfde URL opvangt.
- Een paginalimiet geldt alleen voor indexering. Gebruik een aparte proefmap om downloads uit een bestaande index te vermijden.

## Resultaten controleren

In `data/` staan de originele pdf's, `arresten.csv` (UTF-8, puntkomma) en `rvvb.sqlite` met ook de tekst. De tabel arresten heeft één rij per bron-URL. De bestandsnaam is afgeleid van de URL. De kolom sha256 identificeert de inhoud. Publiceer de lokale gegevens niet zomaar, want ze kunnen persoonsgegevens bevatten.

Bij een volledige scan vergelijkt het programma het aantal unieke links per procedure met de DBRC-teller. Bij afwijkingen of verwerkingsfouten eindigt het met exitcode 1. Controleer dan de foutmeldingen en herhaal de scan. Een overeenkomende telling garandeert geen volledige historische dekking. DBRC kan tijdens het ophalen wijzigen.

Datum, arrestnummer en eerste rolnummer worden uit de kop afgeleid. Vooral oudere opmaak kan lege of onjuiste velden geven. Controleer die aan de hand van de pdf. Scans zonder tekstlaag vereisen afzonderlijke OCR.

```sql
SELECT procedure, count(*) AS links, count(tekst) AS verwerkt,
       count(fout) AS fouten, count(nummer) AS met_nummer
FROM arresten GROUP BY procedure;

SELECT nummer, datum, rolnummer, url FROM arresten
WHERE tekst LIKE '%waterhuishouding%';

SELECT url, fout FROM arresten WHERE tekst IS NULL OR nummer IS NULL;
```
