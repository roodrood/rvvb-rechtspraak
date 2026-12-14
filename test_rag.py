import unittest
from unittest.mock import patch
import rag


class MemoryTests(unittest.TestCase):
    def test_overlap(self):
        parts = list(rag.chunks(" ".join(map(str, range(421)))))
        self.assertEqual(len(parts), 3)
        self.assertEqual(parts[0].split()[-40:], parts[1].split()[:40])
        self.assertTrue(parts[-1].endswith("420"))

    @patch("rag.api")
    def test_refs(self, api):
        hits = [("arrest", "fragment")]
        api.return_value = {"message":{"content":"Test [2]"}}
        self.assertNotIn("[2]", rag.answer("vraag", hits))
        api.return_value = {"message":{"content":"Test [1]"}}
        self.assertEqual(rag.answer("vraag", hits), "Test [1]")

    def test_no_hits(self):
        self.assertEqual(rag.answer("vraag", []), "Geen bronnen beschikbaar.")
