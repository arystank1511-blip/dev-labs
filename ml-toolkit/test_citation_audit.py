import unittest
from citation_audit import audit


class CitationAuditTest(unittest.TestCase):
    def test_offsets_and_errors(self):
        doc=[dict(id="d",text="🧪 Қазақ  тілі")]
        base=dict(id="x",doc_id="d",start=2,end=7,quote="Қазақ")
        rows=[base,dict(base,id="y",quote="қазақ"),dict(base,id="z",end=99),
              dict(base,id="w",doc_id="missing")]
        r=audit(doc,rows)
        self.assertEqual(r["valid"],1)
        self.assertEqual([x["reason"] for x in r["details"]],[None,"quote_mismatch","invalid_bounds","missing_document"])

    def test_duplicate_and_bool_offset(self):
        doc=[dict(id="d",text="a")]
        row=dict(id="x",doc_id="d",start=0,end=1,quote="a")
        for rows in ([row,row],[dict(row,end=True)]):
            with self.assertRaises(ValueError):audit(doc,rows)
