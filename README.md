# Rechtspraak van de Raad voor Vergunningsbetwistingen

## Windows zonder Docker

1. Download [de ZIP](https://github.com/roodrood/rvvb-rechtspraak/archive/refs/heads/main.zip) op de computer die gaat scrapen. Kies **Alles uitpakken** in een lokale map buiten OneDrive, bijvoorbeeld C:\\RvVb. Bewaar voldoende vrije ruimte, bij voorkeur minstens 15 GB.
2. Installeer zo nodig [Python 3.12 of hoger voor Windows](https://www.python.org/downloads/windows/) met de optie Add Python to PATH. De scraper ondersteunt Python vanaf 3.10.
3. Dubbelklik op **START.cmd**. Bij de eerste start installeert het script pypdf met cryptografie in de lokale map .rvvb. Internet is nodig voor installatie en DBRC. Er worden geen arresten naar GitHub of een clouddienst gestuurd.
4. Kies **1** voor een proef met de eerste pagina van elke procedure. Controleer proef\\arresten.csv en de pdf's. Kies daarna **2** voor de volledige verzameling in data. De proefmap staat apart.
5. Laat de pc aan en voorkom slaapstand. Stop zo nodig met Ctrl+C. Kies bij een onderbroken paginascan opnieuw **2**. Kies **3** als de volledige paginascan afgerond was en alleen downloads overblijven. Gebruik telkens dezelfde uitgepakte map. Sluit Excel tijdens de verwerking en start maar één venster.

Na afloop bevat data de pdf's, rvvb.sqlite met de teksten en arresten.csv met metadata en fouten. Controleer de aantallen per procedure, ook na hervatten. Bewaar een kopie van de hele map data na afsluiting. De .rvvb-map is vervangbaar. De instructies hieronder voor Docker zijn optioneel.

## Lokale zoekinterface met bronverwijzingen

Installeer Docker met Compose v2. Voer in de gekloonde projectmap de volgende opdrachten uit (Bash, met OpenSSL). De eerste opdracht maakt alleen bij de eerste start een wachtwoord aan. Bewaar dit bestand bij het bijbehorende databasevolume.

```bash
test -e .env || (umask 077 && echo "DB_PASSWORD=$(openssl rand -hex 24)" > .env)
docker compose up -d --build
docker compose logs -f import
```

Open [de zoekinterface](http://127.0.0.1:8501) nadat de modellen zijn geladen. Ctrl+C stopt het volgen van de logs. De import blijft draaien zolang Docker en de computer actief blijven. Voor een beperkte eerste proef gebruik je in plaats van de laatste twee opdrachten:

```bash
docker compose up -d --build web
docker compose run --rm import python -u importeer.py --pages 1
```

Dat beperkt de scan tot één pagina per procedure. Eerder geregistreerde links worden ook verwerkt. Start nooit twee imports tegelijk. Voor een volledige nieuwe scan of update gebruik je opnieuw de gewone startopdracht. Na een volledige paginascan kun je alleen de downloads hervatten met `docker compose run --rm import python -u importeer.py --resume`. Met `docker compose run --rm import python rag.py` indexeer je alleen reeds aanwezige teksten.

### Gebruik en controle

Probeer een arrestnummer zoals RvVb-UDN-2526-0627 of een vraag over schorsing. De app combineert Nederlandse tekstzoekopdrachten en lokale BGE-M3-vectoren. De beste passage per bron-URL verschijnt voor maximaal zes documenten. Het optionele Qwen2.5 7B-antwoord verwijst naar de getoonde fragmenten. De controle op verwijzingsnummers bewijst niet dat de inhoud klopt. Controleer het origineel. De zoekmachine kan ook zwakke overeenkomsten tonen en heeft geen geïntegreerde historische wetteksten.

De import verwerkt beschikbare teksten in opeenvolgende rondes. De eerste volledige scan kan uren duren, de lokale modelberekeningen op CPU mogelijk dagen. Reserveer ruimte voor meerdere GB aan modellen plus pdf's, tekst en vectorindex. Controleer met `docker compose ps -a` of de import eindigde met code 0 en vergelijk de teller in de interface met de log en data/arresten.csv. De teller telt geïndexeerde bronlinks, geen juridisch unieke zaken.

De database en modellen blijven in Docker-volumes. De pdf's en SQLite-bron staan in data/. Maak regelmatig een kopie van data/ en .env en exporteer PostgreSQL met `docker compose exec -T db pg_dump -U postgres -Fc postgres > rvvb.dump` buiten versiebeheer. Gebruik `docker compose down` om te stoppen en behoud de volumes. Houd de interface lokaal, ze heeft geen gebruikersauthenticatie.

## Losse scraper zonder Docker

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
