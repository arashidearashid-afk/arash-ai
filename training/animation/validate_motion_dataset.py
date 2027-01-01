#!/usr/bin/env python3
"""Validate licensed pose-sequence datasets before ARASH motion training."""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any

import numpy as np

ALLOWED_LICENSES = {"CC0-1.0", "CC-BY-4.0", "CC-BY-SA-4.0"}
ALLOWED_SPLITS = {"train", "evaluation", "test"}


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def validate_dataset(root: str | Path) -> dict[str, Any]:
    root = Path(root).resolve()
    manifest_path = root / "manifest.json"
    _require(manifest_path.is_file(), "Missing manifest.json")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    _require(isinstance(manifest, dict), "manifest.json must contain an object")
    _require(manifest.get("schema_version") == 1, "schema_version must be 1")

    skeleton = manifest.get("skeleton")
    _require(isinstance(skeleton, dict), "skeleton metadata is required")
    joint_names = skeleton.get("joint_names")
    _require(
        isinstance(joint_names, list)
        and len(joint_names) >= 3
        and all(isinstance(n, str) and n.strip() for n in joint_names),
        "skeleton.joint_names must contain at least 3 non-empty names",
    )
    _require(len(set(joint_names)) == len(joint_names), "joint_names must be unique")
    _require(
        isinstance(skeleton.get("coordinate_system"), str)
        and bool(skeleton["coordinate_system"].strip()),
        "skeleton.coordinate_system must be documented",
    )
    root_index = skeleton.get("root_index")
    _require(type(root_index) is int and 0 <= root_index < len(joint_names),
             "skeleton.root_index is out of range")

    source = manifest.get("dataset")
    _require(isinstance(source, dict), "dataset provenance metadata is required")
    for field in ("name", "source_url", "license_url", "attribution"):
        _require(isinstance(source.get(field), str) and source[field].strip(),
                 f"dataset.{field} is required")
    _require(source.get("license_spdx") in ALLOWED_LICENSES,
             f"Unsupported license. Allowed: {sorted(ALLOWED_LICENSES)}")
    _require(source.get("rights_confirmed") is True,
             "dataset.rights_confirmed must be true only after license verification")

    entries = manifest.get("sequences")
    _require(isinstance(entries, list) and len(entries) >= 2,
             "At least two sequences are required for train/evaluation")
    seen_ids: set[str] = set()
    seen_files: set[str] = set()
    split_counts = {split: 0 for split in ALLOWED_SPLITS}
    total_frames = 0
    joint_count = len(joint_names)

    for index, entry in enumerate(entries):
        _require(isinstance(entry, dict), f"sequences[{index}] must be an object")
        sequence_id = entry.get("id")
        relative_file = entry.get("file")
        _require(isinstance(sequence_id, str) and sequence_id.strip(),
                 f"sequences[{index}].id is required")
        _require(sequence_id not in seen_ids, f"Duplicate sequence id: {sequence_id}")
        seen_ids.add(sequence_id)
        _require(isinstance(relative_file, str) and relative_file.strip(),
                 f"sequences[{index}].file is required")
        rel = Path(relative_file)
        _require(not rel.is_absolute() and ".." not in rel.parts,
                 f"Unsafe sequence path: {relative_file}")
        _require(relative_file not in seen_files, f"Duplicate sequence file: {relative_file}")
        seen_files.add(relative_file)
        path = (root / rel).resolve()
        _require(path.is_relative_to(root), f"Sequence escapes dataset root: {relative_file}")
        _require(path.is_file(), f"Missing sequence file: {relative_file}")

        split = entry.get("split")
        _require(split in ALLOWED_SPLITS, f"Invalid split for {sequence_id}: {split}")
        split_counts[split] += 1
        fps = entry.get("fps")
        _require(type(fps) in (int, float) and math.isfinite(fps) and 1 <= fps <= 120,
                 f"Invalid fps for {sequence_id}")

        with np.load(path, allow_pickle=False) as archive:
            _require("poses" in archive.files, f"{relative_file} must contain a 'poses' array")
            poses = archive["poses"]
        _require(poses.ndim == 3 and poses.shape[1:] == (joint_count, 3),
                 f"{relative_file} poses must have shape [frames, {joint_count}, 3]")
        _require(poses.shape[0] >= 2, f"{relative_file} must contain at least 2 frames")
        _require(np.issubdtype(poses.dtype, np.number), f"{relative_file} poses must be numeric")
        _require(bool(np.isfinite(poses).all()), f"{relative_file} contains NaN or infinity")
        total_frames += int(poses.shape[0])

    _require(split_counts["train"] >= 1, "At least one train sequence is required")
    _require(split_counts["evaluation"] >= 1, "At least one evaluation sequence is required")
    return {
        "valid": True,
        "sequence_count": len(entries),
        "joint_count": joint_count,
        "total_frames": total_frames,
        "split_counts": split_counts,
        "license_spdx": source["license_spdx"],
        "dataset_name": source["name"],
        "status": "licensed-data-validated",
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", default="training/animation/dataset")
    parser.add_argument("--output", default="motion-dataset-validation.json")
    args = parser.parse_args()
    report = validate_dataset(args.dataset)
    Path(args.output).write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
