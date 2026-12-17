import copy
import csv
import json
import tempfile
import unittest
from pathlib import Path

from adaption import release_contract as contract
from adaption import training_v2 as pipeline


class TrainingV2Tests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.data = copy.deepcopy(contract.mapping())

    def test_legacy_conversion_and_conflicting_labels(self):
        src = self.root / "raw.csv"
        prompt = contract.render("Could you repeat my address?", "en")
        with src.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=["prompt", "completion"])
            writer.writeheader()
            for decision in [
                {"action": "clarify", "phrase_id": None},
                {"action": "SHOW_CAPTION", "sign_id": None, "clarification": None},
            ]:
                writer.writerow({"prompt": prompt, "completion": json.dumps(decision)})
        before = pipeline.digest(src)
        queue, report = pipeline.audit_csv(src)
        self.assertEqual(before, pipeline.digest(src))
        self.assertEqual(report["approved"], 0)
        self.assertEqual(report["rows"], 2)
        self.assertIn("conflicting_labels", queue[0]["issues"])
        self.assertIn("clarification_requires_authoring", queue[0]["issues"])
        self.assertIsNone(queue[0]["decision"])

    def approved(self, i, split, message):
        return {"example_id": str(i), "message": message, "language": "en",
                "review_status": "approved", "reviewer": "test-fixture",
                "catalogue_version": self.data["version"],
                "family_id": split + "-family", "split": split,
                "decision": {"action": "SHOW_CAPTION", "sign_id": None, "clarification": None}}

    def approve_fixture(self):
        for sign in self.data["signs"]:
            sign["meaning_review_status"] = "approved"

    def test_pending_catalogue_blocks_export(self):
        with self.assertRaisesRegex(ValueError, "Catalogue meanings"):
            pipeline.reviewed_splits([], {}, self.data)

    def test_group_split_and_duplicate_gates(self):
        self.approve_fixture()
        rows = [self.approved(i, s, "message " + s) for i, s in enumerate(["train", "dev", "test"])]
        registry = {r["family_id"]: r["split"] for r in rows}
        self.assertEqual(len(pipeline.reviewed_splits(rows, registry, self.data)["train"]), 1)
        rows[2]["message"] = rows[0]["message"]
        with self.assertRaisesRegex(ValueError, "duplicate message"):
            pipeline.reviewed_splits(rows, registry, self.data)
        rows[2]["message"] = "new message"
        rows[2]["family_id"] = rows[0]["family_id"]
        with self.assertRaisesRegex(ValueError, "family split mismatch"):
            pipeline.reviewed_splits(rows, registry, self.data)

    def test_export_separates_held_out_rows(self):
        self.approve_fixture()
        rows = [self.approved(i, s, "message " + s) for i, s in enumerate(["train", "dev", "test"])]
        source = self.root / "approved.jsonl"
        registry = self.root / "registry.json"
        pipeline.write_jsonl(source, rows)
        registry.write_text(json.dumps({"families": {r["family_id"]: r["split"] for r in rows}}), encoding="utf-8")
        dest = self.root / "export"
        manifest = pipeline.export_splits(source, registry, dest, self.data)
        self.assertEqual(manifest["counts"], {"train": 1, "dev": 1, "test": 1})
        with (dest / "train.csv").open(encoding="utf-8") as handle:
            contents = list(csv.DictReader(handle))
        self.assertEqual(len(contents), 1)
        self.assertIn("message train", contents[0]["prompt"])
        self.assertNotIn("message test", contents[0]["prompt"])

    def test_paired_score_rejects_incomplete_predictions(self):
        bench, pred = self.root / "bench.jsonl", self.root / "pred.jsonl"
        caption = json.dumps({"action": "SHOW_CAPTION", "sign_id": None, "clarification": None})
        sign = json.dumps({"action": "PLAY_SIGN", "sign_id": "REQUEST_REPEAT", "clarification": None})
        pipeline.write_jsonl(bench, [{"example_id": "a", "language": "en", "completion": caption}])
        pipeline.write_jsonl(pred, [{"example_id": "a", "base_raw": sign, "adapter_raw": caption}])
        result = pipeline.score(bench, pred, self.data)
        self.assertEqual(result["accuracy_gain_percentage_points"], 100)
        self.assertEqual(result["overall"]["base"]["false_sign_on_non_sign_rate"], 1)
        self.assertEqual(result["overall"]["adapter"]["false_sign_on_non_sign_rate"], 0)
        missing = self.root / "missing.jsonl"
        missing.touch()
        with self.assertRaisesRegex(ValueError, "cover the locked benchmark"):
            pipeline.score(bench, missing, self.data)


if __name__ == "__main__":
    unittest.main()
