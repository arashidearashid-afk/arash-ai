#!/usr/bin/env python3
"""Validate owner-prepared image/mask pairs for ARASH visual learning."""
import argparse, json
from pathlib import Path
from PIL import Image
import numpy as np

def validate(root: Path):
    root = Path(root)
    image_dir, mask_dir = root / "images", root / "masks"
    classes_path = root / "classes.json"
    if not image_dir.is_dir() or not mask_dir.is_dir() or not classes_path.is_file():
        raise ValueError("Expected images/, masks/, and classes.json")
    classes = json.loads(classes_path.read_text(encoding="utf-8"))
    if not isinstance(classes, dict) or not classes:
        raise ValueError("classes.json must map class names to integer IDs")
    ids = sorted(classes.values())
    if any(type(v) is not int for v in classes.values()) or ids != list(range(len(ids))):
        raise ValueError("Class IDs must be unique contiguous integers starting at 0")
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
            unknown = sorted(set(np.unique(arr).tolist()) - set(ids))
            if unknown:
                raise ValueError(f"Mask {stem} contains unknown class IDs: {unknown}")
            for name, class_id in classes.items():
                counts[name] += int((arr == class_id).sum() > 0)
        samples.append(stem)
    if len(samples) < 20:
        raise ValueError(f"At least 20 paired images required for a smoke-ready dataset; found {len(samples)}")
    return {"valid": True, "image_pairs": len(samples), "classes": classes, "images_containing_each_class": counts}

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--dataset", default="dataset")
    args = p.parse_args()
    print(json.dumps(validate(Path(args.dataset)), ensure_ascii=False, indent=2))
