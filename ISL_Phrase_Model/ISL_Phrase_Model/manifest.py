"""Identify the exact split, allowing only Git's CRLF / LF checkout conversion."""
import hashlib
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
