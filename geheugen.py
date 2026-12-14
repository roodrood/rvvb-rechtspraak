"""Doorzoek lokaal gedownloade RvVb-arresten met SQLite FTS5."""
import argparse
import sqlite3
import subprocess
import sys
from pathlib import Path

CODEX = {
    "VCRO": "https://codex.vlaanderen.be/PrintDocument.ashx?id=1018245",
    "Omgevingsvergunningsdecreet": "https://codex.vlaanderen.be/PrintDocument.ashx?id=1024690",
}


def index(db):
    # De bron blijft in arresten. Synchroniseer ook na een onderbroken download.
    with db:
        db.execute("""CREATE VIRTUAL TABLE IF NOT EXISTS zoek USING fts5(
            nummer, rolnummer, tekst, content='arresten', content_rowid='rowid')""")
        db.execute("CREATE TABLE IF NOT EXISTS verwerkt(url TEXT PRIMARY KEY, id INTEGER, hash TEXT)")
        db.execute("""CREATE TRIGGER IF NOT EXISTS wis_zoek BEFORE DELETE ON arresten
            WHEN EXISTS(SELECT 1 FROM verwerkt WHERE url=old.url)
            BEGIN
              INSERT INTO zoek(zoek,rowid,nummer,rolnummer,tekst)
              VALUES('delete',old.rowid,old.nummer,old.rolnummer,old.tekst);
              DELETE FROM verwerkt WHERE url=old.url;
            END""")
        db.execute("""CREATE TRIGGER IF NOT EXISTS wijzig_zoek BEFORE UPDATE OF nummer,rolnummer,tekst,url ON arresten
            WHEN EXISTS(SELECT 1 FROM verwerkt WHERE url=old.url)
            BEGIN
              INSERT INTO zoek(zoek,rowid,nummer,rolnummer,tekst)
              VALUES('delete',old.rowid,old.nummer,old.rolnummer,old.tekst);
              DELETE FROM verwerkt WHERE url=old.url;
            END""")
    pending = db.execute("""SELECT a.rowid FROM arresten a LEFT JOIN verwerkt v ON v.url=a.url
        WHERE a.tekst IS NOT NULL AND v.url IS NULL""").fetchall()
    for start in range(0, len(pending), 100):
        batch = pending[start:start+100]
        with db:
            db.executemany("""INSERT INTO zoek(rowid,nummer,rolnummer,tekst)
                SELECT rowid,nummer,rolnummer,tekst FROM arresten WHERE rowid=?""", batch)
            db.executemany("""INSERT INTO verwerkt SELECT url,rowid,sha256 FROM arresten
                WHERE rowid=?""", batch)


def search(db, query, limit=10):
    return db.execute("""SELECT a.nummer,a.datum,a.rolnummer,a.url,
        snippet(zoek,2,'[',']',' … ',40) FROM zoek
        JOIN arresten a ON a.rowid=zoek.rowid
        WHERE zoek MATCH ? ORDER BY rank LIMIT ?""", (query, limit))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("query", nargs="?", help="FTS5-zoekopdracht")
    parser.add_argument("--out", type=Path, default=Path("data"))
    parser.add_argument("--vul", action="store_true", help="Scan DBRC en download ontbrekende arresten")
    parser.add_argument("--limiet", type=int, default=10)
    args = parser.parse_args()
    status = 0
    if args.vul:
        status = subprocess.call([sys.executable, str(Path(__file__).with_name("scraper.py")),
                                  "--out", str(args.out)])
    path = args.out / "rvvb.sqlite"
    if not path.exists():
        parser.error("Start eerst met --vul")
    db = sqlite3.connect(path)
    index(db)
    total, ready, errors = db.execute("SELECT count(*),count(tekst),count(fout) FROM arresten").fetchone()
    print(f"{ready} doorzoekbaar van {total} bekende links, {errors} fouten")
    if args.query:
        try:
            for number, date, case, url, excerpt in search(db, args.query, args.limiet):
                print(number or '?', date or '?', case or '?', url, ' '.join(excerpt.split()), sep='\n')
                print()
        except sqlite3.OperationalError as exc:
            parser.error(f"Controleer de zoekopdracht ({exc}). Zet nummers tussen dubbele aanhalingstekens.")
        for label, link in CODEX.items():
            if label.lower() in args.query.lower():
                print("Algemene wettekst", label, link)
    db.close()
    return status


if __name__ == "__main__":
    sys.exit(main())
