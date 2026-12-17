"""Transfer the released INCLUDE encoder and classify one complete signed turn."""
import json
from pathlib import Path

import torch
from torch import nn
from torch.nn import functional as F

from pose import POSE_VERSION, digest
from vendor.st_gcn import STGCN

ROOT = Path(__file__).resolve().parent
BASE_SHA256 = "4431c46087b2f71a824274a4654179e7bcc7d443cbc60bb95d12a9f11361c7ef"
LABELS = ["can_i_help_you", "can_you_repeat_that_please", "could_you_please_talk_slower",
          "hi_how_are_you", "thank_you_so_much", "what_is_your_phone_number"]


def new_encoder():
    graph = json.loads((ROOT / "model" / "graph.json").read_text())
    return STGCN(2, graph, edge_importance_weighting=True)


def pretrained_encoder(path):
    # This older Lightning checkpoint stores two callback classes as dictionary keys.
    # Only allow inert stand-ins for these names, and only for the known release.
    if digest(path) != BASE_SHA256:
        raise ValueError("Checkpoint SHA-256 differs from OpenHands checkpoints_v1/include_stgcn.zip.")
    class EarlyStopping:
        pass
    class ModelCheckpoint:
        pass
    aliases = [(EarlyStopping, "pytorch_lightning.callbacks.early_stopping.EarlyStopping"),
               (ModelCheckpoint, "pytorch_lightning.callbacks.model_checkpoint.ModelCheckpoint")]
    with torch.serialization.safe_globals(aliases):
        state = torch.load(path, map_location="cpu", weights_only=True)["state_dict"]
    weights = {k.removeprefix("model.encoder."): v for k, v in state.items()
               if k.startswith("model.encoder.")}
    encoder = new_encoder()
    if not torch.equal(encoder.A, weights["A"]):
        raise ValueError("Checkpoint adjacency differs from graph.json")
    encoder.load_state_dict(weights, strict=True)
    return encoder


class PhraseNet(nn.Module):
    def __init__(self, encoder, pooling):
        super().__init__()
        if pooling not in {"mean", "ordered"}:
            raise ValueError(f"Unknown pooling mode {pooling}")
        self.encoder = encoder
        self.pooling = pooling
        width = 256 if pooling == "mean" else 512
        self.register_buffer("center", torch.zeros(width))
        self.register_buffer("scale", torch.ones(width))
        self.head = nn.Linear(width, len(LABELS))
        nn.init.zeros_(self.head.weight)
        nn.init.zeros_(self.head.bias)

    def trunk(self, x):
        # Same OpenHands forward through block 9; the frozen prefix can be cached.
        n, c, t, v = x.shape
        x = x.permute(0, 3, 1, 2).reshape(n, v*c, t)
        x = self.encoder.data_bn(x).reshape(n, v, c, t).permute(0, 2, 3, 1).contiguous()
        for block, importance in zip(self.encoder.st_gcn_networks[:-1], self.encoder.edge_importance[:-1]):
            x, _ = block(x, self.encoder.A * importance)
        return x

    def embedding(self, trunk):
        edge = self.encoder.A * self.encoder.edge_importance[-1]
        x, _ = self.encoder.st_gcn_networks[-1](trunk, edge)
        avg = x.mean(dim=(2, 3))
        if self.pooling == "mean":
            return avg
        # The second feature preserves the direction of change between two temporal bins.
        t = x.size(2)
        early = x[:, :, :(t+1)//2].mean(dim=(2, 3))
        late = x[:, :, t//2:].mean(dim=(2, 3))
        return torch.cat((avg, late - early), dim=1)

    def classify(self, features):
        scaled = (features - self.center) / self.scale
        return self.head(F.dropout(scaled, p=0.20, training=self.training))

    def forward(self, x):
        return self.classify(self.embedding(self.trunk(x)))


def load_model(path, device="cpu"):
    pack = torch.load(path, map_location="cpu", weights_only=True)
    if (pack["format"] != 1 or pack["labels"] != LABELS or pack["pose"] != POSE_VERSION
            or pack["base_sha256"] != BASE_SHA256):
        raise ValueError("Incompatible checkpoint or preprocessing contract")
    model = PhraseNet(new_encoder(), pack["pooling"])
    model.load_state_dict(pack["state"], strict=True)
    return model.to(device).eval(), pack


def cli_device(value):
    if value == "auto":
        return "cuda" if torch.cuda.is_available() else "cpu"
    return value
