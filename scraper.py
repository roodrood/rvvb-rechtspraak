"""Lokale DBRC-index voor de Raad voor Vergunningsbetwistingen."""
import argparse
import csv
import hashlib
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import time
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit, parse_qs
from urllib.request import Request, urlopen

BASE = "https://www.dbrc.be/legislation"
TYPES = {"A": 49, "S": 53, "UDN": 54}


class Listing(HTMLParser):
    def __init__(self, url, html):
        super().__init__()
        self.url = url
        self.pdfs = []
        self.next = None
        self.feed(html)
        self.close()
        count = re.search(r'(\d+)\s+resultaten?\b', html)
        if not count or not self.pdfs:
            raise ValueError(f"Onbekende resultatenpagina {url}")
        self.total = int(count[1])

    def handle_starttag(self, tag, attrs):
        if tag != "a":
            return
        a = dict(attrs)
        link = urljoin(self.url, a.get("href") or "")
        parts = urlsplit(link)
        if parts.scheme != "https" or parts.hostname not in ("www.dbrc.be", "dbrc.be"):
            return
        if a.get("rel") == "next" and parts.path == "/legislation":
            self.next = link
        if a.get("type", "").startswith("application/pdf") and parts.path.lower().endswith(".pdf") and parts.path.startswith("/sites/default/files/"):
            self.pdfs.append(link)


def fetch(url):
    for attempt in range(4):
        time.sleep(2 ** attempt)
        try:
            with urlopen(Request(url, headers={"User-Agent": "RvVb-index/1.0 (+https://github.com/roodrood/rvvb-rechtspraak)"}), timeout=90) as response:
                return response.read()
        except OSError as exc:
            if attempt == 3 or getattr(exc, "code", 0) in (403, 404):
                raise
            if getattr(exc, "code", 0) == 429:
                time.sleep(60)


def scan(db, kind, limit):
    facet = f"document_type:{TYPES[kind]}"
    url = BASE + "?f%5B0%5D=" + facet.replace(":", "%3A")
    seen = set()
    pages = set()
    while url:
        if url in pages or parse_qs(urlsplit(url).query).get("f[0]") != [facet]:
            raise ValueError(f"Ongeldige paginering {url}")
        page = Listing(url, fetch(url).decode())
        pages.add(url)
        seen.update(page.pdfs)
        with db:
            db.executemany("INSERT OR IGNORE INTO arresten(url,procedure) VALUES (?,?)",
                           ((pdf, kind) for pdf in page.pdfs))
        print(kind, len(seen), "/", page.total, flush=True)
        if limit and len(pages) >= limit:
            return
        url = page.next
    if len(seen) != page.total:
        raise ValueError(f"{kind} telt {len(seen)} unieke links, DBRC vermeldt {page.total}")


def metadata(text):
    header = " ".join(text[:2000].split())
    def match(pattern):
        result = re.search(pattern, header, re.I)
        return result[1] if result else None
    return (match(r'\bvan (\d{1,2} [a-z]+ \d{4})'),
            match(r'\bnummer ([\w./-]+)'),
            match(r'rolnummer (?:is )?([\w./-]+)'))


def process(db, root, url):
    path = root / (hashlib.sha256(url.encode()).hexdigest() + ".pdf")
    data = path.read_bytes() if path.exists() else fetch(url)
    if b"%PDF-" not in data[:1024]:
        raise ValueError("Geen PDF")
    if not path.exists():
        tmp = path.with_suffix(".part")
        tmp.write_bytes(data)
        tmp.replace(path)
    if os.getenv("RVVB_PYPDF") == "1":
        command = [sys.executable, "-c",
                   "import sys,io; from pypdf import PdfReader; "
                   "pdf=PdfReader(io.BytesIO(sys.stdin.buffer.read())); "
                   "sys.stdout.buffer.write(chr(12).join(p.extract_text() for p in pdf.pages).encode())"]
    else:
        command = ["pdftotext", "-enc", "UTF-8", "-", "-"]
    result = subprocess.run(command, input=data, capture_output=True, timeout=120)
    if result.returncode:
        raise ValueError(result.stderr.decode(errors="replace").strip()[-300:] or "Extractiefout")
    text = result.stdout.decode().strip()
    if not text:
        raise ValueError("Geen tekstlaag, OCR nodig")
    with db:
        db.execute("""UPDATE arresten SET datum=?, nummer=?, rolnummer=?, bestand=?,
                      sha256=?, tekst=?, fout=NULL WHERE url=?""",
                   (*metadata(text), path.name, hashlib.sha256(data).hexdigest(), text, url))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pages", type=int, help="Maximaal aantal pagina's per procedure")
    parser.add_argument("--index-only", action="store_true")
    parser.add_argument("--resume", action="store_true", help="Sla de indexering over")
    parser.add_argument("--out", type=Path, default=Path("data"))
    args = parser.parse_args()
    root = args.out
    root.mkdir(exist_ok=True, parents=True)
    db = sqlite3.connect(root / "rvvb.sqlite")
    db.execute("""CREATE TABLE IF NOT EXISTS arresten(
        url TEXT PRIMARY KEY, procedure TEXT, datum TEXT, nummer TEXT,
        rolnummer TEXT, bestand TEXT, sha256 TEXT, tekst TEXT, fout TEXT)""")
    failed = False
    try:
        if not args.resume:
            for kind in TYPES:
                try:
                    scan(db, kind, args.pages)
                except (OSError, ValueError) as exc:
                    print(exc, file=sys.stderr)
                    failed = True
        if not args.index_only:
            if os.getenv("RVVB_PYPDF") != "1" and not shutil.which("pdftotext"):
                raise SystemExit("Installeer poppler-utils voor tekstextractie")
            rows = db.execute("SELECT url, bestand FROM arresten").fetchall()
            for i, (url, name) in enumerate(rows, 1):
                if name and (root / name).is_file():
                    continue
                try:
                    print(f"[{i}/{len(rows)}] {url}", flush=True)
                    process(db, root, url)
                except (OSError, ValueError, subprocess.SubprocessError) as exc:
                    failed = True
                    print(url, exc, file=sys.stderr)
                    with db:
                        db.execute("UPDATE arresten SET fout=? WHERE url=?", (str(exc), url))
    finally:
        rows = db.execute("""SELECT procedure, datum, nummer, rolnummer, url,
                            bestand, sha256, fout FROM arresten ORDER BY procedure,url""")
        with (root / "arresten.csv").open("w", newline="", encoding="utf-8-sig") as file:
            writer = csv.writer(file, delimiter=";")
            writer.writerow([col[0] for col in rows.description])
            writer.writerows(rows)
        total, ready, errors = db.execute("SELECT COUNT(*),COUNT(tekst),COUNT(fout) FROM arresten").fetchone()
        print(f"{total} links | {ready} teksten | {errors} fouten")
        db.close()
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
