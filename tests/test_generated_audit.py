import csv
import json
import tempfile
import unittest
from pathlib import Path
from adaption.audit_generated import audit


class GeneratedAuditTests(unittest.TestCase):
    def test_rejects_blank_and_ragged_rows_and_counts_unicode_duplicates(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "generated.csv"
            completion = json.dumps({"action": "caption_only", "phrase_id": None})
            with source.open("w", encoding="utf-8", newline="") as handle:
                writer = csv.writer(handle)
                writer.writerows([
                    ["prompt", "completion"],
                    ["", completion],
                    ["missing"],
                    ["Café", completion],
                    ["Cafe\u0301", completion],
                    ["bad", '{"action":[],"phrase_id":null}'],
                ])
            result = audit(source)
            counts = result["counts"]
            self.assertEqual(counts["rows"], 5)
            self.assertEqual(counts["invalid:empty_prompt"], 1)
            self.assertEqual(counts["invalid:malformed_csv_row"], 1)
            self.assertEqual(counts["duplicate_prompts"], 1)
            self.assertEqual(counts["invalid:invalid_decision"], 1)
            self.assertEqual(counts["action:caption_only"], 2)
            self.assertTrue(all("completion" not in issue for issue in result["first_issues"]))

    def test_duplicate_csv_columns_refused(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bad.csv"
            path.write_text("prompt,prompt,completion\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                audit(path)


if __name__ == "__main__":
    unittest.main()
