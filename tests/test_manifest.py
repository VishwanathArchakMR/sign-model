import json
from pathlib import Path
import sys
import tempfile
import unittest

MODEL = Path(__file__).resolve().parents[1] / "ISL_Phrase_Model/ISL_Phrase_Model"
sys.path.insert(0, str(MODEL))
from manifest import manifest_hash, verify_manifest


class ManifestTests(unittest.TestCase):
    def test_legacy_split_on_both_platforms(self):
        pilot = MODEL / "data/pilot.csv"
        expected = json.loads((MODEL / "model/test.json").read_text())["manifest_sha256"]
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "pilot.csv"
            lf = pilot.read_bytes().replace(b"\r\n", b"\n")
            for form in (lf, lf.replace(b"\n", b"\r\n")):
                path.write_bytes(form)
                verify_manifest(path, expected)
                self.assertEqual(manifest_hash(path), manifest_hash(pilot))
            path.write_bytes(lf.replace(b",test,", b",train,", 1))
            with self.assertRaises(ValueError):
                verify_manifest(path, expected)

    def test_paths_and_split_policy(self):
        from manifest import clip_path, load_rows
        for name in ("/tmp/a.mp4", "../a.mp4", "C:/a.mp4", "a/../b.mp4", "a\\b.mp4", "a.npy"):
            with self.assertRaises(ValueError):
                clip_path(name)
        pilot = MODEL / "data/pilot.csv"
        labels = json.loads((MODEL / "model/test.json").read_text())["labels"]
        self.assertEqual(len(load_rows(pilot, "clip", labels)), 42)
        with self.assertRaisesRegex(ValueError, "Missing verified signer"):
            load_rows(pilot, "signer", labels)
