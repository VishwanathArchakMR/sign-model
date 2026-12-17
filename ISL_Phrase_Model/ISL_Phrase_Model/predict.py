"""Predict a candidate phrase for one pre-segmented video. Always require confirmation."""
import argparse
import json
from pathlib import Path

import torch

from network import LABELS, ROOT, cli_device, load_model
from pose import extract, normalize, usable


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--video", required=True, type=Path)
    p.add_argument("--model", type=Path, default=ROOT/"model"/"recognizer.pt")
    p.add_argument("--device", choices=["auto","cpu","cuda"], default="auto")
    args = p.parse_args()
    torch.set_num_threads(2)
    device = cli_device(args.device)
    model, _ = load_model(args.model, device)
    xy, tracked = extract(args.video)
    result = {"frames": len(tracked), "tracked_frames": int(tracked.sum())}
    if usable(tracked):
        with torch.inference_mode():
            probs = model(torch.from_numpy(normalize(xy)).unsqueeze(0).to(device)).softmax(1)[0].cpu()
        best = int(probs.argmax())
        result.update(action="confirm_or_repeat", candidate=LABELS[best],
                      scores={label: round(float(p), 5) for label,p in zip(LABELS,probs)})
    else:
        result.update(action="retake", candidate=None, reason="insufficient_landmark_tracking")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
