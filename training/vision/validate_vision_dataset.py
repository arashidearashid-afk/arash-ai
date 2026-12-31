#!/usr/bin/env python3
"""Validate owner-prepared image/mask pairs for ARASH visual learning."""
import argparse, json
from pathlib import Path
from PIL import Image
import numpy as np


def load_classes(path: Path):
    raw = json.loads(path.read_text(encoding="utf-8"))

    # Accept the documented name->ID mapping and common exported variants:
    # {"classes": {...}}, {"name": "id"}, ["background", "person"], or
    # [{"name": "background", "id": 0}, ...].
    if isinstance(raw, dict) and "classes" in raw and isinstance(raw["classes"], (dict, list)):
        raw = raw["classes"]

    if isinstance(raw, list):
        if all(isinstance(item, str) for item in raw):
            classes = {name: index for index, name in enumerate(raw)}
        elif all(isinstance(item, dict) and "name" in item and "id" in item for item in raw):
            classes = {item["name"]: item["id"] for item in raw}
        else:
            raise ValueError("classes.json list entries must be names or objects with name and id")
    elif isinstance(raw, dict) and raw:
        classes = raw
    else:
        raise ValueError("classes.json must contain a non-empty class mapping or list")

    normalized = {}
    for name, class_id in classes.items():
        if not isinstance(name, str) or not name.strip():
            raise ValueError("Every class must have a non-empty string name")
        if isinstance(class_id, str) and class_id.strip().isdigit():
            class_id = int(class_id.strip())
        if type(class_id) is not int:
            raise ValueError(f"Class ID for '{name}' must be an integer (or numeric string)")
        normalized[name] = class_id

    ids = sorted(normalized.values())
    if len(set(ids)) != len(ids) or ids != list(range(len(ids))):
        raise ValueError(f"Class IDs must be unique contiguous integers starting at 0; received {normalized}")
    if "background" not in normalized or normalized["background"] != 0:
        raise ValueError("Class 'background' must have ID 0")
    return normalized


def validate(root: Path):
    root = Path(root)
    image_dir, mask_dir = root / "images", root / "masks"
    classes_path = root / "classes.json"
    if not image_dir.is_dir() or not mask_dir.is_dir() or not classes_path.is_file():
        raise ValueError("Expected images/, masks/, and classes.json")
    classes = load_classes(classes_path)
    images = {p.stem: p for p in image_dir.iterdir() if p.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp"}}
    masks = {p.stem: p for p in mask_dir.iterdir() if p.suffix.lower() == ".png"}
    missing = sorted(set(images) - set(masks))
    orphan = sorted(set(masks) - set(images))
    if missing or orphan:
        raise ValueError(f"Image/mask mismatch; missing masks={missing[:5]}, orphan masks={orphan[:5]}")
    counts = {name: 0 for name in classes}
    samples = []
    for stem in sorted(images):
        with Image.open(images[stem]) as im, Image.open(masks[stem]) as mask:
            if im.size != mask.size:
                raise ValueError(f"Dimension mismatch for {stem}: image={im.size}, mask={mask.size}")
            arr = np.asarray(mask.convert("L"))
            unknown = sorted(set(np.unique(arr).tolist()) - set(classes.values()))
            if unknown:
                raise ValueError(f"Mask {stem} contains unknown class IDs: {unknown}")
            for name, class_id in classes.items():
                counts[name] += int((arr == class_id).any())
        samples.append(stem)
    if len(samples) < 20:
        raise ValueError(f"At least 20 paired images required for a smoke-ready dataset; found {len(samples)}")
    return {"valid": True, "image_pairs": len(samples), "classes": classes, "images_containing_each_class": counts}


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--dataset", default="dataset")
    args = p.parse_args()
    print(json.dumps(validate(Path(args.dataset)), ensure_ascii=False, indent=2))
