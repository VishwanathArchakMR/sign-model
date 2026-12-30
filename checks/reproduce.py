"""Re-run both released visual artifacts. Never tune on these twelve examples."""
import json
from pathlib import Path
import sys

import numpy as np
import torch

ROOT = Path(__file__).resolve().parents[1] / "ISL_Phrase_Model/ISL_Phrase_Model"
sys.path.insert(0, str(ROOT))
from inference import Recognizer
from manifest import verify_manifest
from network import LABELS
from pose import digest, normalize, read_pose
from records import load_rows, metrics


def main():
    torch.set_num_threads(2)
    report = json.loads((ROOT / "model/test.json").read_text())
    manifest = ROOT / "data/pilot.csv"
    verify_manifest(manifest, report["manifest_sha256"])
    assert digest(ROOT / "model/recognizer.pt") == report["model_sha256"]
    assert report["labels"] == LABELS
    model = Recognizer()
    verify_manifest(manifest, model.metadata["manifest_sha256"])
    exported = torch.jit.load(str(ROOT / "model/recognizer.ts"), map_location="cpu").eval()
    expected = {r["clip"]: r for r in report["examples"]}
    targets, predictions = [], []
    for row in load_rows(manifest, report["split_mode"]):
        path = ROOT / "poses" / Path(row["clip"]).with_suffix(".npz")
        xy, tracked = read_pose(path, row["sha256"])
        if row["split"] != "test":
            continue
        truth = expected.pop(row["clip"])
        assert truth["expected"] == row["label"]
        result = model.cached(row)
        label = result["candidate"]
        assert label == truth["predicted"], (row["clip"], result)
        targets.append(LABELS.index(row["label"]))
        predictions.append(None if label is None else LABELS.index(label))
        with torch.inference_mode():
            tensor = torch.from_numpy(normalize(xy)).unsqueeze(0)
            torch.testing.assert_close(exported(tensor), model.model(tensor), rtol=1e-4, atol=1e-4)
        assert model.predict(xy, np.zeros_like(tracked))["action"] == "retake"
    assert not expected
    measured = metrics(targets, predictions)
    for key in ("n", "correct", "confusion", "tracking_rejects"):
        assert measured[key] == report[key], key
    print(json.dumps(measured))


if __name__ == "__main__":
    main()
