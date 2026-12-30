"""A sample is an evaluation example. It can never be a signed reply."""
import hashlib
import json
from pathlib import Path
import sys

from adaption.selection import catalogue
from adaption.release_contract import mapping

ROOT = Path(__file__).resolve().parent
MODEL = ROOT / "ISL_Phrase_Model/ISL_Phrase_Model"
VIDEOS = ROOT / "ISL-CSLTR_Six_Phrases"
sys.path.insert(0, str(MODEL))
from manifest import load_rows, verify_manifest


class Session:
    def __init__(self, live=False):
        self.phrases = {c["id"]: c["captions"]["en"] for c in catalogue()["cards"]}
        self.drafts = json.loads((ROOT / "ui/drafts.json").read_text(encoding="utf-8"))
        if (set(self.drafts) != set(self.phrases) or any(
                set(pair) != {"kn", "hi"} or not all(isinstance(s, str) and s.strip() for s in pair.values())
                for pair in self.drafts.values())):
            raise ValueError("Missing draft translation")
        visual_ids = {s["visual_phrase_id"] for s in mapping()["signs"]}
        report = json.loads((MODEL / "model/test.json").read_text(encoding="utf-8"))
        if set(self.phrases) != visual_ids or list(self.phrases) != report["labels"]:
            raise ValueError("Catalogue and visual labels disagree")
        manifest = MODEL / "data/pilot.csv"
        verify_manifest(manifest, report["manifest_sha256"])
        rows = load_rows(manifest, report["split_mode"], report["labels"])
        test = {r["clip"]: r for r in rows if r["split"] == "test"}
        self.samples = {}
        for item in report["examples"]:
            row = test.pop(item["clip"])
            if row["label"] != item["expected"] or item["predicted"] not in self.phrases:
                raise ValueError("Report disagrees with manifest or catalogue")
            key = Path(row["clip"]).stem
            if not key.isdecimal() or key in self.samples:
                raise ValueError("Expected unique numeric clip IDs")
            self.samples[key] = row, item["predicted"]
        if test or len(self.samples) != report["n"]:
            raise ValueError("Incomplete evaluation report")
        self.engine = None
        if live:
            import torch
            from inference import Recognizer
            torch.set_num_threads(2)
            self.engine = Recognizer()
            verify_manifest(manifest, self.engine.metadata["manifest_sha256"])

    def describe(self):
        return {"phrases": self.phrases, "drafts": self.drafts, "samples": list(self.samples),
                "live": self.engine is not None}

    def video(self, key):
        row, _ = self.samples[key]
        video = (VIDEOS / row["clip"]).read_bytes()
        if hashlib.sha256(video).hexdigest() != row["sha256"]:
            raise ValueError("The sample video has changed")
        return video

    def sample(self, key):
        row, saved = self.samples[key]
        if self.engine is None:
            result = dict(candidate=saved, action="confirm_or_repeat", source="Saved test result")
        else:
            result = self.engine.cached(row)
            result["source"] = "Model on cached landmarks"
        return dict(result, expected=row["label"])

    def recognize(self, payload):
        if self.engine is None:
            raise ValueError("Start with --model to recognize new turns")
        from frames import rgb_frames
        from pose import extract_rgb
        return dict(self.engine.predict(*extract_rgb(rgb_frames(payload))), source="Model on new frames")
