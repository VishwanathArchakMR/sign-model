"""Video feature contract for the released 27-joint INCLUDE ST-GCN."""
from pathlib import Path
import hashlib

import numpy as np

POSE_VERSION = "holistic-0.10.21-heavy-min27-xy-v1"
JOINTS = [0, 2, 5, 11, 12, 13, 14, 33, 37, 38, 41, 42, 45, 46, 49,
          50, 53, 54, 58, 59, 62, 63, 66, 67, 70, 71, 74]


def digest(path):
    with open(path, "rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def extract(path):
    import cv2
    cap = cv2.VideoCapture(str(path))

    def frames():
        while True:
            ok, frame = cap.read()
            if not ok:
                return
            yield cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

    try:
        if not cap.isOpened():
            raise ValueError(f"Could not open video {path}")
        return extract_rgb(frames())
    finally:
        cap.release()


def extract_rgb(frames):
    """Process an ordered RGB sequence with fresh tracking state per turn."""
    import mediapipe as mp
    if mp.__version__ != "0.10.21":
        raise ValueError("Install the pinned MediaPipe version from requirements.txt.")
    xy, tracked = [], []
    with mp.solutions.holistic.Holistic(static_image_mode=False, model_complexity=2) as detector:
        for rgb in frames:
            if rgb.ndim != 3 or rgb.shape[-1] != 3 or rgb.dtype != np.uint8:
                raise ValueError("Expected RGB8 frames")
            rgb.flags.writeable = False
            result = detector.process(rgb)
            points = np.zeros((75, 2), dtype=np.float32)
            parts = (result.pose_landmarks, result.left_hand_landmarks, result.right_hand_landmarks)
            for start, part in zip((0, 33, 54), parts):
                if part is not None:
                    points[start:start+len(part.landmark)] = [(p.x, p.y) for p in part.landmark]
            xy.append(points[JOINTS])
            shoulders_visible = parts[0] is not None and min(
                parts[0].landmark[i].visibility for i in (11, 12)) >= 0.5
            tracked.append(shoulders_visible and any(p is not None for p in parts[1:]))
    if not xy:
        raise ValueError("No decodable frames")
    return np.stack(xy), np.array(tracked, dtype=bool)


def usable(tracked):
    return int(tracked.sum()) >= 3 and float(tracked.mean()) >= 0.10


def normalize(xy):
    """Match the released clip-level shoulder midpoint and mean 2-D distance."""
    if xy.ndim != 3 or xy.shape[1:] != (27, 2) or not len(xy) or not np.isfinite(xy).all():
        raise ValueError("Expected a finite, nonempty [frames,27,2] array")
    left, right = xy[:, 3], xy[:, 4]
    scale = np.linalg.norm(left - right, axis=-1).mean()
    if scale > 0:
        xy = (xy - ((left + right) * 0.5).mean(axis=0)) / scale
    return np.ascontiguousarray(xy.transpose(2, 0, 1), dtype=np.float32)


def read_pose(path, sha256):
    """Check cache provenance and array contracts even for rejected clips."""
    with np.load(path, allow_pickle=False) as data:
        if str(data["version"]) != POSE_VERSION or str(data["video_sha256"]) != sha256:
            raise ValueError(f"Stale cache for {path}. Rerun prepare.py")
        xy, tracked = data["xy"], data["tracked"]
    if (tracked.ndim != 1 or xy.dtype != np.float32 or xy.shape != (len(tracked), 27, 2)
            or not len(tracked) or not np.isfinite(xy).all()
            or tracked.dtype != np.bool_):
        raise ValueError(f"Invalid pose or tracking data in {path}")
    return xy, tracked


def save_pose(video, output):
    from tempfile import NamedTemporaryFile
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    xy, tracked = extract(video)
    with NamedTemporaryFile(dir=output.parent, delete=False) as temp:
        np.savez_compressed(temp, xy=xy, tracked=tracked, version=POSE_VERSION,
                            video_sha256=digest(video))
    Path(temp.name).replace(output)
    return len(tracked), int(tracked.sum())
