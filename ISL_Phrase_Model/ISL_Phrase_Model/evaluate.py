"""Measure closed-set clip recognition, including tracking failures in the denominator."""
import argparse
import json
from pathlib import Path

import torch
from network import LABELS, ROOT, cli_device, load_model
from pose import digest
from records import load_rows, metrics, read_clips


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--model", type=Path, default=ROOT/"model"/"recognizer.pt")
    p.add_argument("--manifest", type=Path, default=Path("data/pilot.csv"))
    p.add_argument("--poses", type=Path, default=Path("poses"))
    p.add_argument("--out", type=Path)
    p.add_argument("--device", default="auto", choices=["auto","cpu","cuda"])
    args = p.parse_args()
    torch.set_num_threads(2)
    device = cli_device(args.device)
    model, meta = load_model(args.model, device)
    if digest(args.manifest) != meta["manifest_sha256"]:
        p.error("Use the exact split manifest used to train this checkpoint")
    rows = load_rows(args.manifest, meta["split_mode"])
    clips = read_clips(rows, args.poses, {"test"})
    preds = []
    with torch.inference_mode():
        for clip in clips:
            pred = None if clip.pose is None else int(model(clip.pose.to(device)).argmax(1).item())
            preds.append(pred)
    report = metrics([c.label for c in clips], preds)
    report.update(split_mode=meta["split_mode"], labels=LABELS, columns=LABELS+["tracking_reject"],
                  model_sha256=digest(args.model), manifest_sha256=digest(args.manifest),
                  examples=[{"clip": c.name, "expected": LABELS[c.label],
                             "predicted": LABELS[y] if y is not None else None}
                            for c, y in zip(clips,preds)])
    result = json.dumps(report, indent=2)
    if args.out:
        args.out.write_text(result+"\n")
    print(result)


if __name__ == "__main__":
    main()
