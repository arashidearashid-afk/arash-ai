#!/usr/bin/env python3
"""Re-export the trained PyTorch checkpoint as a self-contained ONNX model."""
import argparse
from pathlib import Path

import onnx
import torch
from torch import nn

from train_segmentation import SIZE, make_model


def export_checkpoint(checkpoint_path, output_path):
    checkpoint = torch.load(checkpoint_path, map_location="cpu", weights_only=True)
    if checkpoint.get("architecture") != "deeplabv3_mobilenet_v3_large":
        raise ValueError("Unsupported checkpoint architecture.")
    classes = checkpoint.get("classes")
    if not isinstance(classes, dict) or classes.get("background") != 0:
        raise ValueError("Checkpoint class map is missing or invalid.")
    ids = sorted(classes.values())
    if any(type(value) is not int for value in ids) or ids != list(range(len(ids))):
        raise ValueError("Checkpoint class IDs must be contiguous integers starting at zero.")

    model = make_model(len(classes), pretrained=False)
    model.load_state_dict(checkpoint["state_dict"], strict=True)
    model.eval()

    class OutputOnly(nn.Module):
        def __init__(self, wrapped):
            super().__init__()
            self.wrapped = wrapped

        def forward(self, images):
            return self.wrapped(images)["out"]

    target = Path(output_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    torch.onnx.export(
        OutputOnly(model),
        torch.zeros(1, 3, SIZE, SIZE, dtype=torch.float32),
        str(target),
        input_names=["image"],
        output_names=["logits"],
        opset_version=17,
        dynamic_axes={"image": {0: "batch"}, "logits": {0: "batch"}},
        external_data=False,
        dynamo=False
    )
    onnx.checker.check_model(str(target))
    if not target.is_file() or target.stat().st_size < 1024 * 1024:
        raise RuntimeError("Self-contained ONNX export is unexpectedly small or missing.")
    return {"onnx": str(target), "bytes": target.stat().st_size, "classes": classes}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkpoint", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    import json
    print(json.dumps(export_checkpoint(args.checkpoint, args.output), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
