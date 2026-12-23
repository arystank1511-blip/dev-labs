import hashlib
from pathlib import Path
import tempfile
import unittest
from experiment_manifest import manifest,compare


class ManifestTest(unittest.TestCase):
    def test_content_and_change(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d,"a.txt")
            p.write_bytes(b"abc")
            initial=manifest(d,["a.txt"])
            self.assertEqual(initial["files"]["a.txt"]["sha256"],hashlib.sha256(b"abc").hexdigest())
            p.write_bytes(b"xyz")
            self.assertNotEqual(initial,manifest(d,["a.txt"]))

    def test_escape_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):
                manifest(d,["../x"])
            with self.assertRaises(ValueError):
                manifest(d,["."])

    def test_compare_added_removed_changed(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            for name in ("a","b","c"):
                (p/name).write_text(name)
            before=manifest(d,["a","b"])
            (p/"a").write_text("changed")
            after=manifest(d,["a","c"])
            self.assertEqual(compare(after,before),dict(added=["c"],removed=["b"],changed=["a"]))

    def test_invalid_manifest_rejected(self):
        with self.assertRaises(ValueError):
            compare({"files":{}},None)
