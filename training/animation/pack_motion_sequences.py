#!/usr/bin/env python3
"""Pack Blender-produced JSON pose sequences into NumPy NPZ files."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np


def pack_dataset(root: str | Path) -> dict:
    root = Path(root).resolve()
    manifest_path = root / "manifest.json"
    if not manifest_path.is_file():
        raise FileNotFoundError(f"Blender conversion did not create {manifest_path}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    entries = manifest.get("sequences")
    if not isinstance(entries, list) or not entries:
        raise ValueError("Blender manifest contains no animation sequences")

    sequence_dir = root / "sequences"
    sequence_dir.mkdir(parents=True, exist_ok=True)
    packed = 0
    for entry in entries:
        raw_rel = Path(entry["file"])
        if raw_rel.is_absolute() or ".." in raw_rel.parts:
            raise ValueError(f"Unsafe raw sequence path: {raw_rel}")
        raw_path = (root / raw_rel).resolve()
        if not raw_path.is_relative_to(root) or not raw_path.is_file():
            raise FileNotFoundError(f"Missing raw sequence: {raw_rel}")
        payload = json.loads(raw_path.read_text(encoding="utf-8"))
        poses = np.asarray(payload.get("poses"), dtype=np.float32)
        if poses.ndim != 3 or poses.shape[-1] != 3 or poses.shape[0] < 2:
            raise ValueError(f"Invalid pose array in {raw_rel}: shape={poses.shape}")
        if not np.isfinite(poses).all():
            raise ValueError(f"Non-finite pose coordinates in {raw_rel}")
        target_name = raw_path.stem + ".npz"
        target_path = sequence_dir / target_name
        np.savez_compressed(target_path, poses=poses)
        entry["file"] = f"sequences/{target_name}"
        packed += 1

    manifest_path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    report = {
        "packed_sequences": packed,
        "joint_count": len(manifest["skeleton"]["joint_names"]),
        "train_sequences": sum(x["split"] == "train" for x in entries),
        "evaluation_sequences": sum(x["split"] == "evaluation" for x in entries),
        "manifest": str(manifest_path),
        "format": "NPZ float32 [frames, joints, xyz]",
    }
    print(json.dumps(report, indent=2))
    return report


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", default="training/animation/dataset")
    args = parser.parse_args()
    pack_dataset(args.dataset)


if __name__ == "__main__":
    main()
