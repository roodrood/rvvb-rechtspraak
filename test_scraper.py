import sqlite3
import unittest
from unittest.mock import patch
import scraper


def listing(name, more=True):
    return f"""2 resultaten
    <a href="/sites/default/files/{name}.pdf" type="application/pdf; length=10">arrest</a>
    <a href="/sites/default/files/footer.pdf">footer</a>
    """ + ('<a href="?f%5B0%5D=document_type%3A49&amp;page=1" rel="next">Volgende</a>' if more else '')


class Tests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.db.execute("CREATE TABLE arresten(url TEXT PRIMARY KEY, procedure TEXT)")

    @patch("scraper.fetch", side_effect=[listing("a").encode(), listing("b", False).encode()]*2)
    def test_pagination_and_repeat(self, fetch):
        for _ in range(2):
            scraper.scan(self.db, "A", None)
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM arresten").fetchone()[0], 2)

    @patch("scraper.fetch", return_value=listing("a", False).encode())
    def test_missing_page(self, fetch):
        with self.assertRaises(ValueError):
            scraper.scan(self.db, "A", None)

    def test_header(self):
        self.assertEqual(scraper.metadata("van 27 maart 2026 met nummer RvVb-UDN-2526-0627\nin de zaak met rolnummer 2526-RvVb-0613-UDN"),
                         ("27 maart 2026", "RvVb-UDN-2526-0627", "2526-RvVb-0613-UDN"))
