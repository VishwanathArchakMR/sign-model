"""Extract the same landmark representation used at prediction time."""
import argparse
import csv
from zipfile import BadZipFile
from pathlib import Path

from manifest import clip_path
from pose import read_pose, digest, save_pose

ROOT = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--videos", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, default=ROOT/"data/pilot.csv")
    parser.add_argument("--out", type=Path, default=ROOT/"poses")
    args = parser.parse_args()
    with args.manifest.open(encoding="utf-8-sig", newline="") as file:
        rows = list(csv.DictReader(file))
    for row in rows:
        if row["split"] == "exclude":
            continue
        rel = clip_path(row["clip"])
        video = args.videos / rel
        actual = digest(video)
        if row.get("sha256") and row["sha256"] != actual:
            raise ValueError(f"Video differs from manifest: {rel}")
        out = args.out / rel.with_suffix(".npz")
        if out.exists():
            try:
                read_pose(out, actual)
            except (ValueError, KeyError, OSError, BadZipFile):
                pass
            else:
                print(f"Cached {rel}", flush=True)
                continue
        frames, tracked = save_pose(video, out)
        print(f"{rel}  {tracked}/{frames} frames with a visible hand and shoulders", flush=True)


if __name__ == "__main__":
    main()
