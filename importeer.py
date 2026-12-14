"""Indexeer nieuwe teksten ook terwijl de scraper nog loopt."""
import subprocess
import sys
import time
from pathlib import Path
import rag

if __name__ == "__main__":
    with rag.connect() as db:
        rag.setup(db)
        proc = subprocess.Popen([sys.executable, "-u", "scraper.py", *sys.argv[1:]])
        try:
            while proc.poll() is None:
                time.sleep(30)
                if Path("data/rvvb.sqlite").is_file():
                    rag.sync(db)
            rag.sync(db)
        finally:
            if proc.poll() is None:
                proc.terminate()
                proc.wait()
        sys.exit(proc.returncode)
