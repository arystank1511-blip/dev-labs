import unittest
from pathlib import Path
from bm25_search import read,search

FIXTURE=Path(__file__).parent/"fixtures/support-triage"

class SupportFixtureTest(unittest.TestCase):
    def test_matched_pairs_and_metadata(self):
        docs=read(FIXTURE/"corpus.jsonl")
        queries=read(FIXTURE/"queries.jsonl")
        self.assertEqual(len(docs),9)
        self.assertEqual(len(queries),16)
        by={d["id"]:d for d in docs}
        for ru,kk in zip(queries[::2],queries[1::2]):
            self.assertEqual((ru["language"],kk["language"]),("ru","kk"))
            for key in ("family","platform","version","expected","action","relevant"):
                self.assertEqual(ru[key],kk[key])
            for relevant in ru["relevant"]:
                self.assertEqual(by[relevant]["state"],"active")
                self.assertEqual(by[relevant]["action"],ru["action"])
        for mode in ("word","char3"):
            self.assertEqual(len(search(docs,queries,3,mode=mode)),len(queries))
