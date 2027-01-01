#!/usr/bin/env python3
"""Train a small CPU-friendly GRU to predict the next humanoid pose frame."""
from __future__ import annotations

import argparse
import json
import random
from pathlib import Path

import numpy as np
import torch
from torch import nn
from torch.utils.data import DataLoader, TensorDataset

from validate_motion_dataset import validate_dataset


class PoseGRU(nn.Module):
    def __init__(self, feature_count: int, hidden_size: int = 128):
        super().__init__()
        self.gru = nn.GRU(feature_count, hidden_size, batch_first=True)
        self.head = nn.Sequential(nn.LayerNorm(hidden_size), nn.Linear(hidden_size, feature_count))

    def forward(self, frames: torch.Tensor) -> torch.Tensor:
        _, hidden = self.gru(frames)
        return self.head(hidden[-1])


def load_windows(root: Path, split: str, history: int):
    manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
    inputs, targets = [], []
    joint_count = len(manifest["skeleton"]["joint_names"])
    for item in manifest["sequences"]:
        if item["split"] != split:
            continue
        with np.load(root / item["file"], allow_pickle=False) as archive:
            poses = np.asarray(archive["poses"], dtype=np.float32).reshape(-1, joint_count * 3)
        for end in range(history, len(poses)):
            inputs.append(poses[end-history:end])
            targets.append(poses[end])
    if not inputs:
        raise ValueError(f"No training windows available for split '{split}' and history={history}")
    return torch.from_numpy(np.stack(inputs)), torch.from_numpy(np.stack(targets))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", default="training/animation/dataset")
    parser.add_argument("--output-dir", default="arash-animation-model")
    parser.add_argument("--epochs", type=int, default=5)
    parser.add_argument("--batch-size", type=int, default=32)
    parser.add_argument("--history", type=int, default=16)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    if not 1 <= args.epochs <= 30:
        raise ValueError("epochs must be between 1 and 30")
    if not 1 <= args.batch_size <= 256 or not 2 <= args.history <= 120:
        raise ValueError("batch-size or history is outside supported bounds")

    report = validate_dataset(args.dataset)
    random.seed(args.seed)
    np.random.seed(args.seed)
    torch.manual_seed(args.seed)
    torch.set_num_threads(2)

    root = Path(args.dataset)
    x_train, y_train = load_windows(root, "train", args.history)
    x_eval, y_eval = load_windows(root, "evaluation", args.history)
    model = PoseGRU(x_train.shape[-1])
    optimizer = torch.optim.AdamW(model.parameters(), lr=1e-3, weight_decay=1e-4)
    loss_fn = nn.L1Loss()
    loader = DataLoader(TensorDataset(x_train, y_train), batch_size=args.batch_size, shuffle=True)
    history = []

    for epoch in range(1, args.epochs + 1):
        model.train()
        train_loss = 0.0
        seen = 0
        for batch_x, batch_y in loader:
            optimizer.zero_grad(set_to_none=True)
            loss = loss_fn(model(batch_x), batch_y)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            optimizer.step()
            train_loss += float(loss.item()) * len(batch_x)
            seen += len(batch_x)

        model.eval()
        with torch.no_grad():
            eval_mae = float(loss_fn(model(x_eval), y_eval).item())
        history.append({"epoch": epoch, "train_mae": train_loss / max(seen, 1),
                        "evaluation_mae": eval_mae})

    output = Path(args.output_dir)
    output.mkdir(parents=True, exist_ok=True)
    checkpoint = {
        "architecture": "PoseGRU",
        "feature_count": int(x_train.shape[-1]),
        "joint_names": json.loads((root / "manifest.json").read_text(encoding="utf-8"))["skeleton"]["joint_names"],
        "history_frames": args.history,
        "model_state_dict": model.state_dict(),
        "dataset_validation": report,
    }
    torch.save(checkpoint, output / "arash-motion-gru.pt")
    metrics = {
        "model": "ARASH Motion Predictor — GRU",
        "task": "next-frame-pose-prediction",
        "trained_from_scratch": True,
        "device": "cpu",
        "dataset": report,
        "training_windows": len(x_train),
        "evaluation_windows": len(x_eval),
        "epochs": args.epochs,
        "history_frames": args.history,
        "metrics": history,
        "final_evaluation_mae": history[-1]["evaluation_mae"],
        "limitations": [
            "Not text-to-animation or text-to-video generation",
            "No facial expressions, hands, clothing, hair, camera, or scene generation",
            "No Blender rig retargeting or foot-contact guarantee",
            "Results depend on the quality, scale, and diversity of the licensed dataset",
        ],
    }
    (output / "training-metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
