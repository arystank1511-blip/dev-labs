import hashlib
from pathlib import Path
import tempfile
import unittest
from experiment_manifest import manifest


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
