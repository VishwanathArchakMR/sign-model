"""One inference contract for the CLI, cached examples and live turns."""
from pathlib import Path

import numpy as np
import torch

from network import ROOT, LABELS, load_model
from pose import normalize, read_pose, usable


class Recognizer:
    def __init__(self, checkpoint=ROOT / "model/recognizer.pt", device="cpu"):
        self.device = device
        self.model, self.metadata = load_model(checkpoint, device)

    @torch.inference_mode()
    def predict(self, xy, tracked):
        if (tracked.dtype != np.bool_ or tracked.shape != (len(xy),)
                or xy.shape != (len(xy), 27, 2) or not np.isfinite(xy).all()):
            raise ValueError("Invalid landmark sequence")
        result = {"frames": len(tracked), "tracked_frames": int(tracked.sum())}
        if not len(tracked) or not usable(tracked):
            return dict(result, action="retake", candidate=None,
                        reason="insufficient_landmark_tracking")
        if np.linalg.norm(xy[:, 3] - xy[:, 4], axis=-1).mean() <= 1e-6:
            return dict(result, action="retake", candidate=None, reason="missing_shoulder_scale")
        x = torch.from_numpy(normalize(xy)).unsqueeze(0).to(self.device)
        logits = self.model(x)
        if logits.shape != (1, len(LABELS)) or not torch.isfinite(logits).all():
            raise ValueError("Invalid model output")
        probs = logits.softmax(1)[0].cpu()
        return dict(result, action="confirm_or_repeat", candidate=LABELS[int(probs.argmax())],
                    scores={label: round(float(p), 5) for label, p in zip(LABELS, probs)})

    def cached(self, row, poses=ROOT / "poses"):
        path = Path(poses) / Path(row["clip"]).with_suffix(".npz")
        return self.predict(*read_pose(path, row["sha256"]))
