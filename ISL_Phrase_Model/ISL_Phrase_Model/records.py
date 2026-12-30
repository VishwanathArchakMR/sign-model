from pathlib import Path
import manifest as splits
from dataclasses import dataclass

import numpy as np
import torch

from network import LABELS
from pose import POSE_VERSION, normalize, usable


@dataclass
class Clip:
    name: str
    label: int
    split: str
    pose: torch.Tensor | None


def load_rows(manifest, split_mode):
    return splits.load_rows(manifest, split_mode, LABELS)


def read_clips(rows, root, splits):
    clips = []
    for row in rows:
        if row["split"] not in splits:
            continue
        path = Path(root) / Path(row["clip"]).with_suffix(".npz")
        with np.load(path, allow_pickle=False) as d:
            if str(d["version"]) != POSE_VERSION or str(d["video_sha256"]) != row["sha256"]:
                raise ValueError(f"Stale cache for {row['clip']}; rerun prepare.py")
            xy, tracked = d["xy"], d["tracked"]
            if tracked.shape != (len(xy),):
                raise ValueError(f"Invalid tracking data in {path}")
            pose = torch.from_numpy(normalize(xy)).unsqueeze(0) if usable(tracked) else None
        clips.append(Clip(row["clip"], LABELS.index(row["label"]), row["split"], pose))
    return clips


def metrics(targets, preds):
    # A final column is reserved for tracking rejects and counts as a miss.
    matrix = np.zeros((len(LABELS), len(LABELS)+1), dtype=int)
    for target, pred in zip(targets, preds, strict=True):
        matrix[target, pred if pred is not None else len(LABELS)] += 1
    tp = np.diag(matrix[:, :len(LABELS)])
    actual = matrix.sum(axis=1)
    predicted = matrix.sum(axis=0)[:len(LABELS)]
    f1 = 2 * tp / np.maximum(actual + predicted, 1)
    return {"n": len(targets), "correct": int(tp.sum()), "accuracy": float(tp.sum()/len(targets)),
            "macro_f1": float(f1.mean()), "per_class_f1": dict(zip(LABELS, f1.tolist())),
            "tracking_rejects": int(matrix[:, -1].sum()), "confusion": matrix.tolist()}
