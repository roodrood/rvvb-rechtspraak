"""Lokale FTS5-kopie met kwaliteitsrapport. Lees de bron uitsluitend in leesmodus."""
import csv
import gzip
import json
import sqlite3
from pathlib import Path


def build(root):
    source = root / 'rvvb.sqlite'
    target = root / 'kennisbank.sqlite'
    temp = root / 'kennisbank.tmp'
    src = sqlite3.connect(source.resolve().as_uri()+'?mode=ro', uri=True)
    src.execute('BEGIN')
    total, ready = src.execute("SELECT count(*),count(*) FILTER(WHERE length(trim(tekst))>0) FROM arresten").fetchone()
    if not ready:
        raise ValueError('Geen teksten in de bron')
    temp.unlink(missing_ok=True)
    db = sqlite3.connect(temp)
    db.execute('CREATE VIRTUAL TABLE zoek USING fts5(nummer,rolnummer,tekst,datum UNINDEXED,url UNINDEXED,procedure UNINDEXED)')
    rows = src.execute("""SELECT nummer,rolnummer,tekst,datum,url,procedure,sha256 FROM arresten
                          WHERE length(trim(tekst))>0 ORDER BY url""")
    seen = {}
    counts = dict(bronlinks=total, overgeslagen=total-ready, teksten=ready,
                  identieke_pdfs_extra=0, zonder_nummer=0, zonder_rolnummer=0, zonder_datum=0)
    with gzip.open(root/'teksten.tmp','wt',encoding='utf8') as out, (root/'controle.tmp').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.writer(f,delimiter=';')
        writer.writerow(['url','ontbrekend','identieke_pdf'])
        for i,row in enumerate(rows,1):
            db.execute('INSERT INTO zoek VALUES (?,?,?,?,?,?)', row[:6])
            record=dict(zip(('nummer','rolnummer','tekst','datum','url','procedure','sha256'),row))
            out.write(json.dumps(record,ensure_ascii=False)+'\n')
            missing=[k for k in ('nummer','rolnummer','datum') if not record[k]]
            for k in missing:
                counts['zonder_'+k]+=1
            url,digest=row[4],row[6]
            duplicate=seen.get(digest,'')
            if digest:
                seen.setdefault(digest,url)
            if duplicate:
                counts['identieke_pdfs_extra']+=1
            if missing or duplicate:
                writer.writerow([url,', '.join(missing),duplicate])
            if i%250==0:
                print(i,'/',ready,flush=True)
    src.close()
    if i!=ready:
        raise ValueError('Aantal teksten klopt niet')
    db.execute("INSERT INTO zoek(zoek) VALUES('integrity-check')")
    db.commit()
    db.close()
    temp.replace(target)
    archive=root/'teksten.jsonl.gz'
    (root/'teksten.tmp').replace(archive)
    (root/'controle.tmp').replace(root/'controle.csv')
    counts.update(index_bytes=target.stat().st_size,archief_bytes=archive.stat().st_size)
    report=json.dumps(counts,indent=2)
    print(report)
    (root/'rapport.json').write_text(report,encoding='utf8')


def search(root):
    db=sqlite3.connect((root/'kennisbank.sqlite').resolve().as_uri()+'?mode=ro',uri=True)
    print('Zoek op woorden of een exacte zin tussen dubbele aanhalingstekens. Lege regel stopt.')
    while query:=input('Zoeken > ').strip():
        try:
            rows=db.execute("""SELECT nummer,datum,rolnummer,url,snippet(zoek,2,'[',']',' ... ',32)
                               FROM zoek WHERE zoek MATCH ? ORDER BY rank LIMIT 10""",(query,)).fetchall()
            if not rows:
                print('Geen resultaten')
            for n,d,r,url,excerpt in rows:
                print(n or '?',d or '?',r or '?')
                print(' '.join(excerpt.split()),url,sep='\n',end='\n\n')
        except sqlite3.OperationalError:
            print('Controleer de zoekterm. Zet een arrestnummer tussen dubbele aanhalingstekens.')
    db.close()


if __name__=='__main__':
    root=Path(__file__).resolve().parent/'data'
    if not (root/'kennisbank.sqlite').exists() or input('Index vernieuwen? [j/N] ').lower()=='j':
        build(root)
    search(root)
