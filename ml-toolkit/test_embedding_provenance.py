import json
import subprocess
import sys
import tempfile
from pathlib import Path
import unittest

from embedding_provenance import audit,input_key


SPEC=dict(model_sha256="a"*64,tokenizer_sha256="b"*64,prefix="passage: ",
          pooling="mean-l2",max_tokens=256,dimensions=2)


class ProvenanceTests(unittest.TestCase):
    def test_exact_text_and_spec(self):
        self.assertNotEqual(input_key("Қазақ",SPEC),input_key("Қазақ ",SPEC))
        self.assertNotEqual(input_key("Қазақ",SPEC),input_key("Қазақ",dict(SPEC,prefix="query: ")))
        self.assertNotEqual(input_key("Қазақ",SPEC),input_key("Қазақ",dict(SPEC,max_tokens=128)))
        self.assertEqual(input_key("Қазақ",SPEC),input_key("Қазақ",dict(reversed(list(SPEC.items())))))

    def test_distinct_failures_and_healthy(self):
        source=[dict(id="one",text="бір"),dict(id="two",text="екі")]
        row=dict(id="one",input_key=input_key("бір",SPEC),vector=[1,0])
        other=dict(id="two",input_key=input_key("екі",SPEC),vector=[0,1])
        self.assertTrue(audit(source,[row,other],SPEC)["healthy"])
        result=audit(source,[dict(row,input_key=input_key("old",SPEC),vector=[True,0]),
                             dict(row,id="extra")],SPEC)
        self.assertEqual(result["missing"],["two"])
        self.assertEqual(result["stale"],["one"])
        self.assertEqual(result["malformed"],["one"])
        self.assertEqual(result["extra"],["extra"])
        with self.assertRaises(ValueError):audit(source,[row,row],SPEC)

    def test_cli_gate(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths=[Path(tmp)/name for name in ("inputs","spec","export")]
            paths[0].write_text(json.dumps(dict(id="one",text="бір"))+"\n")
            paths[1].write_text(json.dumps(SPEC))
            paths[2].write_text("")
            result=subprocess.run([sys.executable,str(Path(__file__).with_name("embedding_provenance.py")),
                                   *map(str,paths)],capture_output=True,text=True)
            self.assertEqual(result.returncode,1,result.stderr)
            self.assertEqual(json.loads(result.stdout)["missing"],["one"])
