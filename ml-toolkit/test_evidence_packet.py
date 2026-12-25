import unittest
from evidence_packet import build


class PacketTest(unittest.TestCase):
    def setUp(self):
        self.docs=[dict(id="d",text="🧪 Қазақ тілі")]
        self.chunks=[dict(id="a",doc_id="d",start=2,end=7,text="Қазақ"),
                     dict(id="b",doc_id="d",start=8,end=12,text="тілі")]

    def test_budget_and_source_offsets(self):
        r=build(self.docs,self.chunks,[dict(id="q",ranked=["a","b"])],5)[0]
        self.assertEqual(r["context"],"Қазақ")
        self.assertEqual(r["skipped"],["b"])
        self.assertEqual(r["evidence"],[dict(chunk_id="a",doc_id="d",start=2,end=7,quote="Қазақ")])

    def test_invalid_chunk_even_if_not_ranked(self):
        bad=self.chunks+[dict(id="c",doc_id="d",start=2,end=7,text="wrong")]
        with self.assertRaisesRegex(ValueError,"bad source citations"):
            build(self.docs,bad,[dict(id="q",ranked=["a"])],10)
