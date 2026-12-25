import unittest
from chunk_collapse import collapse


class ChunkCollapseTest(unittest.TestCase):
    def setUp(self):
        self.chunks=[dict(id="a1",doc_id="A",start=0,end=2),dict(id="a2",doc_id="A",start=1,end=3),
                     dict(id="b",doc_id="B",start=5,end=9)]

    def test_unique_documents_and_evidence(self):
        r=collapse(self.chunks,[dict(id="q",ranked=["a2","a1","b"])],2)[0]
        self.assertEqual(r["ranked"],["A","B"])
        self.assertEqual([e["chunk_rank"] for e in r["evidence"]],[1,3])
        self.assertEqual(r["evidence"][0]["start"],1)

    def test_unknown_even_past_cutoff(self):
        with self.assertRaises(ValueError):collapse(self.chunks,[dict(id="q",ranked=["a1","bad"])],1)
        self.assertEqual(collapse(self.chunks,[dict(id="q",ranked=[])],2)[0]["ranked"],[])
