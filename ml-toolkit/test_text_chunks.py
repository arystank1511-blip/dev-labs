import unittest
from text_chunks import chunk


class ChunkTest(unittest.TestCase):
    def test_offsets_exact_unicode_and_overlap(self):
        text="  Сәлем\nәлем  test words соңғы "
        rows=list(chunk([dict(id="d:1",text=text)],3,1))
        self.assertEqual([r["text"] for r in rows],["Сәлем\nәлем  test","test words соңғы"])
        self.assertTrue(all(text[r["start"]:r["end"]]==r["text"] for r in rows))
        self.assertEqual(len({r["id"] for r in rows}),2)
    def test_no_redundant_tail(self):
        self.assertEqual(len(list(chunk([dict(id="a",text="1 2 3")],3,2))),1)
        with self.assertRaises(ValueError):
            list(chunk([dict(id="a",text="1")],2,2))
