"""Train head variants, then compare an optional last-block update using validation only."""
import argparse
import copy
import json
import random
from pathlib import Path

import torch
from torch.nn import functional as F

from network import BASE_SHA256, LABELS, PhraseNet, cli_device, pretrained_encoder
from pose import POSE_VERSION, digest
from manifest import manifest_hash
from records import load_rows, metrics, read_clips


def verify_data(clips):
    for split in ("train", "validation"):
        ids = {c.label for c in clips if c.split == split and c.pose is not None}
        if ids != set(range(len(LABELS))):
            raise ValueError(f"Need successfully tracked clips of every label in {split}")


def validation(logits, valid_targets, failed_targets):
    loss = F.cross_entropy(logits, valid_targets).item()
    pred = logits.argmax(1).tolist()
    report = metrics(valid_targets.tolist() + failed_targets, pred + [None]*len(failed_targets))
    return (report["macro_f1"], -loss), report


def pooled_batch(model, tensors):
    return torch.cat([model.embedding(x) for x in tensors])


def stage_report(pooling, stage, epoch, score, report):
    return {"pooling": pooling, "stage": stage, "epoch": epoch, "validation": report,
            "validation_cross_entropy_on_tracked": -score[1]}


def fit_head(model, trunks, ys, skipped_val, epochs):
    model.encoder.requires_grad_(False).eval()
    with torch.no_grad():
        xtr = pooled_batch(model, trunks["train"])
        xval = pooled_batch(model, trunks["validation"])
        model.center.copy_(xtr.mean(0))
        model.scale.copy_(xtr.std(dim=0, unbiased=False).clamp_min(0.10))
    opt = torch.optim.AdamW(model.head.parameters(), lr=0.004, weight_decay=0.05)
    best_score = (-1, float("-inf"))
    for epoch in range(1, epochs+1):
        model.train()
        opt.zero_grad()
        loss = F.cross_entropy(model.classify(xtr), ys["train"], label_smoothing=0.05)
        loss.backward()
        opt.step()
        model.eval()
        with torch.no_grad():
            score, report = validation(model.classify(xval), ys["validation"], skipped_val)
        if score > best_score:
            best_score = score
            best_head = copy.deepcopy(model.head.state_dict())
            result = stage_report(model.pooling, "frozen_encoder", epoch, score, report)
    model.head.load_state_dict(best_head)
    return best_score, result


def tune_last(model, trunks, ys, skipped_val, epochs):
    final = model.encoder.st_gcn_networks[-1]
    edge = model.encoder.edge_importance[-1]
    final.requires_grad_(True)
    edge.requires_grad_(True)
    opt = torch.optim.AdamW([{"params": list(final.parameters())+[edge], "lr": 1e-5},
                             {"params": model.head.parameters(), "lr": 2e-4}], weight_decay=0.02)
    best_score = (-1, float("-inf"))
    for epoch in range(1, epochs+1):
        model.train()
        model.encoder.eval()   # retain pretrained batch norm running statistics
        for idx in torch.randperm(len(trunks["train"])).split(4):
            features = pooled_batch(model, [trunks["train"][i] for i in idx.tolist()])
            logits = model.classify(features)
            loss = F.cross_entropy(logits, ys["train"][idx.to(ys["train"].device)], label_smoothing=0.05)
            opt.zero_grad()
            loss.backward()
            opt.step()
        model.eval()
        with torch.no_grad():
            logits = model.classify(pooled_batch(model, trunks["validation"]))
            score, report = validation(logits, ys["validation"], skipped_val)
        if score > best_score:
            best_score = score
            state = copy.deepcopy(model.state_dict())
            result = stage_report(model.pooling, "last_block", epoch, score, report)
    model.load_state_dict(state)
    return best_score, result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--base", required=True, type=Path)
    p.add_argument("--poses", type=Path, default=Path("poses"))
    p.add_argument("--manifest", type=Path, default=Path("data/pilot.csv"))
    p.add_argument("--split-mode", choices=["signer", "clip"], default="signer")
    p.add_argument("--out", type=Path, default=Path("runs/new"))
    p.add_argument("--head-epochs", type=int, default=80)
    p.add_argument("--tune-epochs", type=int, default=6)
    p.add_argument("--device", default="auto", choices=["auto", "cpu", "cuda"])
    p.add_argument("--seed", type=int, default=2026)
    args = p.parse_args()
    if args.head_epochs < 1 or args.tune_epochs < 0:
        p.error("Specify at least one head epoch and nonnegative tune epochs")
    args.out.mkdir(parents=True, exist_ok=True)
    if any((args.out / f).exists() for f in ("recognizer.pt", "training.json")):
        p.error("Choose a new --out directory to preserve the existing run")
    torch.set_num_threads(2)
    random.seed(args.seed)
    torch.manual_seed(args.seed)
    device = cli_device(args.device)
    rows = load_rows(args.manifest, args.split_mode)
    clips = read_clips(rows, args.poses, {"train", "validation"})
    verify_data(clips)
    base = pretrained_encoder(args.base).to(device).eval()
    prefix = PhraseNet(base, "mean").to(device).eval()
    active = {s: [c for c in clips if c.split == s and c.pose is not None]
              for s in ("train", "validation")}
    skipped_val = [c.label for c in clips if c.split == "validation" and c.pose is None]
    with torch.no_grad():
        trunks = {s: [prefix.trunk(c.pose.to(device)) for c in group] for s, group in active.items()}
    ys = {s: torch.tensor([c.label for c in group], device=device) for s, group in active.items()}
    winner_score = (-1, float("-inf"))
    candidates = []
    for mode in ("mean", "ordered"):
        torch.manual_seed(args.seed)
        candidate = PhraseNet(copy.deepcopy(base), mode).to(device)
        score, result = fit_head(candidate, trunks, ys, skipped_val, args.head_epochs)
        print(result["stage"], mode, score, flush=True)
        candidates.append(result)
        if score > winner_score:
            winner, winner_score, selected = candidate, score, result
    if args.tune_epochs:
        candidate = copy.deepcopy(winner)
        score, result = tune_last(candidate, trunks, ys, skipped_val, args.tune_epochs)
        print(result["stage"], candidate.pooling, score, flush=True)
        candidates.append(result)
        if score > winner_score:
            winner, selected = candidate, result
    pack = {"format": 1, "labels": LABELS, "pose": POSE_VERSION, "base_sha256": BASE_SHA256,
            "pooling": winner.pooling, "state": winner.cpu().state_dict(),
            "selection": selected["stage"], "manifest_sha256": manifest_hash(args.manifest),
            "split_mode": args.split_mode}
    torch.save(pack, args.out / "recognizer.pt")
    counts = {s: len(v) for s,v in active.items()}
    report = {"seed": args.seed, "head_epochs": args.head_epochs, "tune_epochs": args.tune_epochs,
              "split_mode": args.split_mode, "base_sha256": BASE_SHA256, "device": device,
              "manifest_sha256": pack["manifest_sha256"], "tracked_counts": counts,
              "rejected_tracking": [c.name for c in clips if c.pose is None],
              "selection_rule": "highest validation macro F1, then lowest tracked validation cross-entropy",
              "selected": selected, "candidates": candidates}
    (args.out / "training.json").write_text(json.dumps(report, indent=2)+"\n")
    print(f"Saved {args.out / 'recognizer.pt'}", flush=True)


if __name__ == "__main__":
    main()
