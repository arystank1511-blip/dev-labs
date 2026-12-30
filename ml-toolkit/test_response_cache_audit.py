import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from response_cache_audit import audit


def row(id,**kwargs):
    return dict(dict(id=id,key="k",tenant="t",principal_scope="s",corpus_revision="c",
                     model_revision="m",prompt_hash="a"*64,hit_from=None),**kwargs)


class CacheTests(unittest.TestCase):
    def test_safe_and_unsafe(self):
        first=row("fill")
        self.assertTrue(audit([first,row("hit",hit_from="fill")])["healthy"])
        r=audit([first,row("hit",hit_from="fill",tenant="other",corpus_revision="new")])
        self.assertEqual(r["details"][0]["problems"],[
            dict(reason="cache_key_collision",changed=["tenant","corpus_revision"]),
            dict(reason="unsafe_reuse",changed=["tenant","corpus_revision"])])

    def test_misses_and_invalid_origin(self):
        r=audit([row("a"),row("b",principal_scope="other"),
                 row("c",hit_from="missing",key="new")])
        self.assertEqual(r["affected"],2)
        chained=audit([row("a"),row("b",hit_from="a"),row("c",hit_from="b")])
        self.assertEqual(chained["details"][0]["problems"],[dict(reason="origin_not_fill")])
        with self.assertRaises(ValueError):audit([row("a",prompt_hash="raw text")])

    def test_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"trace"
            p.write_text("".join(json.dumps(r)+"\n" for r in [row("a"),row("b",key="different",hit_from="a")]))
            x=subprocess.run([sys.executable,str(Path(__file__).with_name("response_cache_audit.py")),
                              str(p)],capture_output=True,text=True)
            self.assertEqual(x.returncode,1,x.stderr)
            self.assertEqual(json.loads(x.stdout)["hits"],1)
