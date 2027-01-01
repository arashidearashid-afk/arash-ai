#!/usr/bin/env python3
"""Download a small, stratified sample of 100STYLE source-skeleton GLB clips.

The 100STYLE dataset is CC BY 4.0. This downloader records attribution and
SHA-256 hashes, and intentionally downloads only a bounded sample for CPU CI.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import urllib.request
from pathlib import Path
from urllib.parse import quote

API = "https://huggingface.co/api/datasets/codepawl/100style-glb/tree/main/skeleton?recursive=true&expand=false&limit=1000"
BASE = "https://huggingface.co/datasets/codepawl/100style-glb/resolve/main/"
SOURCE = "https://huggingface.co/datasets/codepawl/100style-glb"
LICENSE = "CC-BY-4.0"
ATTRIBUTION = (
    "100STYLE Dataset by Ian Mason; GLB packaging and retargeted variants by "
    "CodePawl. Paper: Ian Mason, Sebastian Starke, and Taku Komura, "
    "Real-Time Style Modelling of Human Locomotion via Feature-Wise "
    "Transformations and Local Motion Phases (2022)."
)
MOVEMENTS = {"FW", "BW", "FR", "BR", "SW", "SR", "ID", "TR1", "TR2", "TR3"}


def list_paths(payload):
    if not isinstance(payload, list):
        raise ValueError("Hugging Face file listing was not a JSON array")
    paths = []
    for item in payload:
        path = item.get("path", "")
        if path.startswith("skeleton/") and path.endswith("_skeleton.glb"):
            paths.append(path)
    return sorted(set(paths))


def select_paths(paths, per_movement=6):
    if per_movement < 1:
        raise ValueError("per_movement must be positive")
    buckets = {movement: [] for movement in MOVEMENTS}
    for path in sorted(paths):
        filename = Path(path).name.removesuffix("_skeleton.glb")
        movement = filename.rsplit("_", 1)[-1]
        if movement in buckets:
            buckets[movement].append(path)
    selected = []
    for movement in sorted(MOVEMENTS):
        bucket = buckets[movement]
        if len(bucket) <= per_movement:
            selected.extend(bucket)
            continue
        # Spread picks across the sorted style list instead of taking only
        # the first few alphabetically adjacent character styles.
        if per_movement == 1:
            indexes = [len(bucket) // 2]
        else:
            indexes = [round(i * (len(bucket) - 1) / (per_movement - 1))
                       for i in range(per_movement)]
        selected.extend(bucket[index] for index in indexes)
    if len(selected) < 2:
        raise ValueError(
            f"Expected at least two 100STYLE skeleton clips, found {len(selected)}"
        )
    return selected


def download(url, destination):
    request = urllib.request.Request(url, headers={"User-Agent": "ARASH-AI-training/1.0"})
    with urllib.request.urlopen(request, timeout=90) as response:
        data = response.read()
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(data)
    return hashlib.sha256(data).hexdigest(), len(data)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", default="training/animation/100style")
    parser.add_argument("--per-movement", type=int, default=6)
    args = parser.parse_args()

    request = urllib.request.Request(API, headers={"User-Agent": "ARASH-AI-training/1.0"})
    with urllib.request.urlopen(request, timeout=60) as response:
        listing = json.load(response)
    paths = select_paths(list_paths(listing), args.per_movement)
    root = Path(args.output_dir)
    records = []
    for index, path in enumerate(paths, start=1):
        relative = path.removeprefix("skeleton/")
        target = root / "glb" / relative
        url = BASE + quote(path, safe="/")
        digest, size = download(url, target)
        records.append({
            "source_path": path,
            "file": str(target.relative_to(root)).replace("\\", "/"),
            "sha256": digest,
            "bytes": size,
            "movement": Path(path).name.removesuffix("_skeleton.glb").rsplit("_", 1)[-1],
        })
        print(f"[{index}/{len(paths)}] {path} ({size} bytes)")

    manifest = {
        "dataset": "100STYLE source skeleton motion clips",
        "source_url": SOURCE,
        "license_spdx": LICENSE,
        "license_url": "https://creativecommons.org/licenses/by/4.0/",
        "attribution": ATTRIBUTION,
        "rights_confirmed": True,
        "selection": {"strategy": "stratified-by-movement", "per_movement": args.per_movement},
        "clip_count": len(records),
        "clips": records,
    }
    root.mkdir(parents=True, exist_ok=True)
    (root / "download-manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps({
        "downloaded_clips": len(records),
        "movements": sorted({item["movement"] for item in records}),
        "total_bytes": sum(item["bytes"] for item in records),
        "manifest": str(root / "download-manifest.json"),
        "license_spdx": LICENSE,
    }, indent=2))


if __name__ == "__main__":
    main()
