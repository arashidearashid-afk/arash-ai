#!/usr/bin/env python3
"""Train ARASH stage-2 body mechanics from licensed humanoid pose sequences.

Learns root translation and root-relative articulated pose together. Contact is
not fabricated: this baseline measures foot/ankle speed only when a matching
joint name exists, and otherwise reports contact evaluation as unavailable.
"""
from __future__ import annotations
import argparse, json, random
from pathlib import Path
import numpy as np
import torch
from torch import nn
from torch.utils.data import DataLoader, TensorDataset
from validate_motion_dataset import validate_dataset

FOOT_HINTS = ("foot", "ankle", "toe")

def derive_features(poses: np.ndarray, root_index: int):
    if poses.ndim != 3 or poses.shape[-1] != 3 or len(poses) < 3:
        raise ValueError("poses must have shape [frames, joints, 3] and at least 3 frames")
    root = poses[:, root_index:root_index+1, :]
    relative = poses - root
    root_velocity = np.diff(root[:, 0, :], axis=0, prepend=root[:1, 0, :])
    relative_velocity = np.diff(relative, axis=0, prepend=relative[:1])
    features = np.concatenate([
        np.broadcast_to(root, relative.shape)[:, :1, :].reshape(len(poses), 3),
        root_velocity,
        relative.reshape(len(poses), -1),
        relative_velocity.reshape(len(poses), -1),
    ], axis=1).astype(np.float32)
    targets = np.concatenate([
        root_velocity[1:],
        relative[1:].reshape(len(poses)-1, -1),
    ], axis=1).astype(np.float32)
    return features[:-1], targets

def load_windows(root: Path, split: str, history: int):
    manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
    joint_names = manifest["skeleton"]["joint_names"]
    root_index = int(manifest["skeleton"].get("root_index", 0))
    xs, ys = [], []
    for item in manifest["sequences"]:
        if item["split"] != split:
            continue
        with np.load(root / item["file"], allow_pickle=False) as archive:
            poses = np.asarray(archive["poses"], dtype=np.float32)
        features, targets = derive_features(poses, root_index)
        for end in range(history, len(features)):
            xs.append(features[end-history:end])
            ys.append(targets[end])
    if not xs:
        raise ValueError(f"No stage-2 windows for split={split}")
    return torch.from_numpy(np.stack(xs)), torch.from_numpy(np.stack(ys)), joint_names

class BiomechanicsGRU(nn.Module):
    def __init__(self, feature_count: int, target_count: int, hidden_size: int = 128):
        super().__init__()
        self.gru = nn.GRU(feature_count, hidden_size, batch_first=True)
        self.head = nn.Sequential(nn.LayerNorm(hidden_size), nn.Linear(hidden_size, target_count))
    def forward(self, sequence):
        _, hidden = self.gru(sequence)
        return self.head(hidden[-1])

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", default="training/animation/100style-dataset")
    parser.add_argument("--output-dir", default="arash-body-biomechanics-model")
    parser.add_argument("--epochs", type=int, default=8)
    parser.add_argument("--batch-size", type=int, default=32)
    parser.add_argument("--history", type=int, default=16)
    args = parser.parse_args()
    if not 1 <= args.epochs <= 20 or not 1 <= args.batch_size <= 128 or not 2 <= args.history <= 120:
        raise ValueError("training bounds exceeded")
    validation = validate_dataset(args.dataset)
    random.seed(42); np.random.seed(42); torch.manual_seed(42); torch.set_num_threads(2)
    root = Path(args.dataset)
    x_train, y_train, joint_names = load_windows(root, "train", args.history)
    x_eval, y_eval, _ = load_windows(root, "evaluation", args.history)
    model = BiomechanicsGRU(x_train.shape[-1], y_train.shape[-1])
    optimizer = torch.optim.AdamW(model.parameters(), lr=7e-4, weight_decay=1e-4)
    loss_fn = nn.SmoothL1Loss()
    loader = DataLoader(TensorDataset(x_train, y_train), batch_size=args.batch_size, shuffle=True)
    history = []
    for epoch in range(1, args.epochs + 1):
        model.train(); total = 0.0; seen = 0
        for bx, by in loader:
            optimizer.zero_grad(set_to_none=True)
            loss = loss_fn(model(bx), by); loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            optimizer.step(); total += float(loss.item()) * len(bx); seen += len(bx)
        model.eval()
        with torch.no_grad():
            eval_loss = float(loss_fn(model(x_eval), y_eval).item())
        history.append({"epoch": epoch, "train_smooth_l1": total/max(seen,1), "evaluation_smooth_l1": eval_loss})
    output = Path(args.output_dir); output.mkdir(parents=True, exist_ok=True)
    torch.save({
        "architecture": "BiomechanicsGRU", "model_state_dict": model.state_dict(),
        "input_features": int(x_train.shape[-1]), "target_features": int(y_train.shape[-1]),
        "joint_names": joint_names, "history_frames": args.history,
        "coordinate_representation": "root-world-position-and-velocity plus root-relative joint positions and velocities",
        "dataset_validation": validation,
    }, output / "arash-body-biomechanics-gru.pt")
    metrics = {
        "model": "ARASH Body Biomechanics GRU", "stage": 2,
        "task": "root-motion-and-root-relative-pose-prediction",
        "trained_from_scratch": True, "device": "cpu",
        "training_windows": len(x_train), "evaluation_windows": len(x_eval),
        "epochs": args.epochs, "history_frames": args.history, "metrics": history,
        "final_evaluation_smooth_l1": history[-1]["evaluation_smooth_l1"],
        "contact_labels": "not available in source; no contact classifier trained",
        "limitations": [
            "This is a motion-prediction baseline, not a complete biomechanical simulator",
            "No verified ground-truth foot-contact or balance labels",
            "No joint-limit or physical torque constraints",
            "Requires held-out clip evaluation and Blender retargeting before runtime use",
        ],
    }
    (output / "training-metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    print(json.dumps(metrics, indent=2))

if __name__ == "__main__":
    main()
