"""Identify the exact split, allowing only Git's CRLF / LF checkout conversion."""
import csv
import hashlib
from collections import Counter
import re
from pathlib import Path, PureWindowsPath


def manifest_hash(path):
    raw = Path(path).read_bytes().replace(b"\r\n", b"\n")
    return hashlib.sha256(raw).hexdigest()


def verify_manifest(path, expected):
    raw = Path(path).read_bytes()
    lf = raw.replace(b"\r\n", b"\n")
    if not any(hashlib.sha256(form).hexdigest() == expected
               for form in (raw, lf, lf.replace(b"\n", b"\r\n"))):
        raise ValueError("The split manifest differs from the one used for training")


def clip_path(value):
    if (not value or "\\" in value or PureWindowsPath(value).drive
            or any(part in ("", ".", "..") for part in value.split("/"))
            or not re.fullmatch(r"[\w ./-]+\.mp4", value, re.IGNORECASE)):
        raise ValueError(f"Invalid relative clip path: {value!r}")
    return Path(value)


def load_rows(manifest, split_mode, labels):
    if split_mode not in {"signer", "clip"}:
        raise ValueError("Unknown split mode")
    with Path(manifest).open(encoding="utf-8-sig", newline="") as file:
        rows = list(csv.DictReader(file))
    rows = [r for r in rows if r["split"] != "exclude"]
    clips, hashes, signers = set(), set(), {}
    for row in rows:
        path = clip_path(row["clip"])
        if row["clip"].casefold() in clips:
            raise ValueError(f"Invalid or duplicate clip: {path}")
        clips.add(row["clip"].casefold())
        if row["label"] not in labels or row["split"] not in {"train","validation","test"}:
            raise ValueError(f"Invalid label or split for {path}")
        sha = row["sha256"].strip().lower()
        row["sha256"] = sha
        if not re.fullmatch("[0-9a-f]{64}", sha) or sha in hashes:
            raise ValueError(f"Missing or duplicate video digest: {path}")
        hashes.add(sha)
        signer = row["signer_id"].strip().casefold()
        if split_mode == "signer" and not signer:
            raise ValueError(f"Missing verified signer in {path}; use reviewed IDs or --split-mode clip.")
        if signer and signers.setdefault(signer, row["split"]) != row["split"]:
            raise ValueError(f"Signer {signer} appears in multiple splits")
    for split in ("train", "validation", "test"):
        counts = Counter(r["label"] for r in rows if r["split"] == split)
        if set(counts) != set(labels):
            raise ValueError(f"Every phrase needs representation in {split}: {counts}")
    return rows
