import csv
from pathlib import Path
from collections import Counter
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
    with Path(manifest).open(encoding="utf-8-sig", newline="") as file:
        rows = list(csv.DictReader(file))
    rows = [r for r in rows if r["split"] != "exclude"]
    clips, hashes, signers = set(), set(), {}
    for row in rows:
        path = Path(row["clip"])
        if path.is_absolute() or ".." in path.parts or row["clip"] in clips:
            raise ValueError(f"Invalid or duplicate clip: {path}")
        clips.add(row["clip"])
        if row["label"] not in LABELS or row["split"] not in {"train","validation","test"}:
            raise ValueError(f"Invalid label or split for {path}")
        sha = row["sha256"].strip()
        if len(sha) != 64 or sha in hashes:
            raise ValueError(f"Missing or duplicate video digest: {path}")
        hashes.add(sha)
        signer = row["signer_id"].strip()
        if split_mode == "signer" and not signer:
            raise ValueError(f"Missing verified signer in {path}; use reviewed IDs or --split-mode clip.")
        if signer and signers.setdefault(signer, row["split"]) != row["split"]:
            raise ValueError(f"Signer {signer} appears in multiple splits")
    for split in ("train", "validation", "test"):
        counts = Counter(r["label"] for r in rows if r["split"] == split)
        if set(counts) != set(LABELS):
            raise ValueError(f"Every phrase needs representation in {split}: {counts}")
    return rows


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
