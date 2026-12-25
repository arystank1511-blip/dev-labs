import unittest
from chunk_benchmark import compare


class ChunkBenchmarkTest(unittest.TestCase):
    def test_evidence_offsets_and_same_gold(self):
        corpus=[dict(id="a",text="filler example irrelevant Қазақ тіл"),dict(id="b",text="unrelated")]
        query=[dict(id="q",text="Қазақ тіл")];gold=[dict(id="q",gold=["a"])]
        r=compare(corpus,query,gold,1,2,1,3)
        self.assertEqual(r["whole"]["macro"]["hit"],1)
        self.assertEqual(r["chunked"]["macro"]["hit"],1)
        self.assertGreater(r["indexed_chunks"],2)
        e=r["chunk_document_rankings"][0]["evidence"][0]
        self.assertEqual(corpus[0]["text"][e["start"]:e["end"]],"Қазақ тіл")

    def test_cutoff_invalid(self):
        with self.assertRaises(ValueError):compare([],[],[],3,4,1,2)
