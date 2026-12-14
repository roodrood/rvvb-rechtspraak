"""Herstel lokale RvVb-pdf's met coderingsfouten of zonder tekstlaag."""
import csv
import hashlib
import sqlite3
import time
from pathlib import Path
from scraper import metadata

def extract(path, error):
    if 'UnicodeEncodeError' in error:
        from pypdf import PdfReader
        raw = '\f'.join(p.extract_text() for p in PdfReader(str(path)).pages)
        return raw.encode('utf8', 'replace').decode().strip(), 'Unicode met vervanging'
    import pypdfium2 as pdfium
    from rapidocr_onnxruntime import RapidOCR
    engine = RapidOCR()
    pages = []
    with pdfium.PdfDocument(str(path)) as pdf:
        for i in range(len(pdf)):
            print('  pagina', i+1, '/', len(pdf))
            page = pdf[i]
            image = page.render(scale=2.5).to_pil()
            lines, _ = engine(image)
            pages.append('\n'.join(line[1] for line in (lines or [])))
            page.close()
    if not pages or not all(p.strip() for p in pages):
        raise ValueError('Minstens een pagina zonder OCR-tekst, controle nodig')
    return '\f'.join(pages), 'OCR'

def repair(root):
    db = sqlite3.connect((root/'rvvb.sqlite').resolve().as_uri()+'?mode=rw',uri=True)
    jobs = db.execute("""SELECT url,fout FROM arresten WHERE tekst IS NULL AND
        (fout LIKE '%UnicodeEncodeError%' OR fout LIKE 'Geen tekstlaag%')""").fetchall()
    if jobs:
        backup = root / ('backup-'+str(time.time_ns())+'.sqlite')
        print('Reservekopie', backup)
        with sqlite3.connect(backup) as dest:
            db.backup(dest)
        dest.close()
        db.execute('CREATE TABLE IF NOT EXISTS herstel(url TEXT PRIMARY KEY, methode TEXT)')
    for url,error in jobs:
        print(url)
        path = root / (hashlib.sha256(url.encode()).hexdigest()+'.pdf')
        try:
            text,method = extract(path,error)
            if not text:
                raise ValueError('Geen tekst')
            with db:
                db.execute("""UPDATE arresten SET datum=?,nummer=?,rolnummer=?,bestand=?,
                    sha256=?,tekst=?,fout=NULL WHERE url=? AND tekst IS NULL""",
                    (*metadata(text),path.name,hashlib.sha256(path.read_bytes()).hexdigest(),text,url))
                db.execute('INSERT OR REPLACE INTO herstel VALUES (?,?)',(url,method))
        except Exception as exc:
            print('Controle nodig:',exc)
    rows = db.execute('SELECT procedure,datum,nummer,rolnummer,url,bestand,sha256,fout FROM arresten ORDER BY procedure,url')
    temp = root/'herstel.tmp'
    with temp.open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.writer(f,delimiter=';')
        writer.writerow([c[0] for c in rows.description])
        writer.writerows(rows)
    temp.replace(root/'arresten.csv')
    total,ready,errors=db.execute('SELECT count(*),count(tekst),count(fout) FROM arresten').fetchone()
    print(f'{total} links | {ready} teksten | {errors} fouten')
    db.close()
    return int(ready!=total)

if __name__=='__main__':
    raise SystemExit(repair(Path('data')))
