"""Predict a candidate phrase for one pre-segmented video. Always require confirmation."""
import argparse
import json
from pathlib import Path

import torch

from network import ROOT, cli_device
from inference import Recognizer
from pose import extract


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--video", required=True, type=Path)
    p.add_argument("--model", type=Path, default=ROOT/"model"/"recognizer.pt")
    p.add_argument("--device", choices=["auto","cpu","cuda"], default="auto")
    args = p.parse_args()
    torch.set_num_threads(2)
    device = cli_device(args.device)
    model = Recognizer(args.model, device)
    result = model.predict(*extract(args.video))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
