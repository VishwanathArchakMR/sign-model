"""Export the trained pose-to-logits network as a standalone TorchScript file."""
import argparse
import json
from pathlib import Path
import torch

from network import LABELS, ROOT, load_model
from pose import POSE_VERSION


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--model", type=Path, default=ROOT/"model"/"recognizer.pt")
    p.add_argument("--out", required=True, type=Path)
    args = p.parse_args()
    if args.out.resolve() == args.model.resolve():
        p.error("Choose a different path for the inference export")
    torch.set_num_threads(2)
    torch.manual_seed(2026)
    model, _ = load_model(args.model)
    with torch.inference_mode():
        trace = torch.jit.trace(model, torch.randn(1,2,55,27),
                                check_inputs=[(torch.randn(1,2,32,27),), (torch.randn(1,2,101,27),)])
        graph = torch.jit.freeze(trace)
        for t in (1, 11, 32, 100, 159):
            x = torch.randn(1,2,t,27)
            torch.testing.assert_close(graph(x), model(x), atol=1e-4, rtol=1e-4)
    metadata = {"input": "float32 [N,2,T,27] shoulder-normalized xy", "labels": LABELS,
                "output": "logits [N,6]", "pose_version": POSE_VERSION}
    torch.jit.save(graph, str(args.out), _extra_files={"model.json": json.dumps(metadata)})


if __name__ == "__main__":
    main()
