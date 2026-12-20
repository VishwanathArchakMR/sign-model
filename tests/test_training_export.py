import csv
import json
import tempfile
import unittest
from pathlib import Path

from adaption.selection import ROOT, catalogue, make_upload


class TrainingExportTests(unittest.TestCase):
    def test_invalid_second_row_does_not_overwrite_existing_export(self):
        family = next(k for k, v in json.loads((ROOT / "adaption/data/family_splits.json").read_text())["families"].items() if v == "train")
        first = {"example_id": "one", "family_id": family, "split": "train",
                 "review_status": "approved", "catalogue_version": catalogue()["version"],
                 "expected_action": "caption_only", "expected_phrase_id": None,
                 "message": "A unique unsupported phrase", "language": "en"}
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "rows.jsonl"
            target = Path(directory) / "upload.csv"
            target.write_text("existing export", encoding="utf-8")
            for second in (dict(first, example_id="two", catalogue_version="old"),
                           dict(first, example_id="two")):
                source.write_text("\n".join(map(json.dumps, [first, second])), encoding="utf-8")
                with self.assertRaises(ValueError):
                    make_upload(source, target)
                self.assertEqual(target.read_text(encoding="utf-8"), "existing export")
            source.write_text(json.dumps(first), encoding="utf-8")
            make_upload(source, target)
            with target.open(encoding="utf-8", newline="") as handle:
                rows = list(csv.DictReader(handle))
            self.assertEqual(len(rows), 1)
            self.assertEqual(json.loads(rows[0]["completion"])["action"], "caption_only")


if __name__ == "__main__":
    unittest.main()
