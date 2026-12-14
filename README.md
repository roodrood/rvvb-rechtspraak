

## Lokale MCP-server voor AI-assistenten

De MCP-server laat een compatibele MCP-client zoeken in je lokale RvVb-index. De databank verlaat je pc niet. Gebruik eerst START.cmd optie 2 om de arresten te verzamelen en ZOEK.cmd om data/kennisbank.sqlite te maken.

1. Download de nieuwste ZIP en pak uit naar C:\RvVb (of kopieer `rvvb_mcp.py` en `RVVB-MCP.cmd` naar die map).
2. Stel in de instellingen van je MCP-client een lokale server in met het commando `C:\RvVb\RVVB-MCP.cmd`. Gebruik het echte pad waar je de map hebt uitgepakt.
3. Herstart de MCP-client als die daarom vraagt.

De server heeft geen externe verbinding nodig. Hij opent de index alleen-lezen en stuurt geen arresten of zoekopdrachten naar een externe dienst. Als een MCP-client in plaats hiervan Python rechtstreeks kan starten, gebruik dan `C:\RvVb\.rvvb\Scripts\python.exe` als uitvoerbaar bestand en `C:\RvVb\rvvb_mcp.py` als argument.

Beschikbare MCP-tools:

- `search_rvvb` zoekt in de volledige tekst. FTS5 ondersteunt AND, OR, NOT en exacte woordgroepen tussen dubbele aanhalingstekens. Optioneel filter op procedure A, S of UDN.
- `get_rvvb_case` zoekt exact op arrestnummer of rolnummer.
- `rvvb_index_status` toont hoeveel unieke arresten in de index staan.

Een resultaat bevat een passage en een link naar de oorspronkelijke DBRC-pdf. De MCP-server geeft bronmateriaal terug. Laat de assistent zijn juridische conclusie aan die passages koppelen en controleer belangrijke conclusies in het volledige arrest. Er zijn elf bronbestanden die de eerdere tekstextractie oversloeg.

De server gebruikt alleen Python uit de bestaande `.rvvb`-omgeving en de standaardbibliotheek. MCP-protocoltests zijn lokaal uitgevoerd met een tijdelijke FTS5-index.
