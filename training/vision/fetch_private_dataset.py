#!/usr/bin/env python3
"""Download the owner-approved private ARASH vision dataset from the authenticated Worker."""
import argparse
import hashlib
import json
import os
import urllib.request
from pathlib import Path

DEFAULT_API = "https://arash-ai-api.arashidearashid.workers.dev/admin-api"
ORIGIN = "https://arashidearashid-afk.github.io"

def post_json(api, password, payload):
    data = json.dumps({"password": password, **payload}).encode()
    req = urllib.request.Request(api, data=data, method="POST", headers={
        "Content-Type": "application/json", "Origin": ORIGIN,
    })
    with urllib.request.urlopen(req, timeout=60) as response:
        return json.loads(response.read().decode())

def fetch_file(api, password, key):
    data = json.dumps({"password": password, "action": "visual-sample-file", "key": key}).encode()
    req = urllib.request.Request(api, data=data, method="POST", headers={
        "Content-Type": "application/json", "Origin": ORIGIN,
    })
    with urllib.request.urlopen(req, timeout=120) as response:
        return response.read()

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--api-url", default=os.environ.get("ARASH_ADMIN_API_URL") or DEFAULT_API)
    parser.add_argument("--output", default="dataset")
    args = parser.parse_args()
    password = os.environ.get("ARASH_ADMIN_PASSWORD", "")
    if not password:
        raise SystemExit("Missing GitHub Actions secret ARASH_ADMIN_PASSWORD")
    status = post_json(args.api_url, password, {"action": "visual-memory-status"})
    manifest_result = post_json(args.api_url, password, {"action": "visual-dataset-manifest"})
    class_result = post_json(args.api_url, password, {"action": "visual-class-map-get"})
    manifest = manifest_result.get("manifest", {})
    if not manifest.get("readyForTraining"):
        raise SystemExit("Dataset is not training-ready: need class map, 100 approved pairs, 10 evaluation pairs and 20 appearances per class/domain.")
    classes = class_result.get("classes")
    if not isinstance(classes, dict) or not classes:
        raise SystemExit("No valid global class map is configured.")
    root = Path(args.output)
    images, masks = root / "images", root / "masks"
    images.mkdir(parents=True, exist_ok=True)
    masks.mkdir(parents=True, exist_ok=True)
    (root / "classes.json").write_text(json.dumps(classes, ensure_ascii=False, indent=2), encoding="utf-8")
    records = manifest.get("samples", [])
    for index, sample in enumerate(records, 1):
        sample_id = sample["sample_id"]
        image_bytes = fetch_file(args.api_url, password, sample["image_object_key"])
        mask_bytes = fetch_file(args.api_url, password, sample["mask_object_key"])
        if hashlib.sha256(image_bytes).hexdigest() != sample["image_sha256"]:
            raise SystemExit(f"Image hash mismatch for {sample_id}")
        if hashlib.sha256(mask_bytes).hexdigest() != sample["mask_sha256"]:
            raise SystemExit(f"Mask hash mismatch for {sample_id}")
        ext = {"image/png": ".png", "image/webp": ".webp", "image/jpeg": ".jpg"}[sample["mime_type"]]
        (images / (sample_id + ext)).write_bytes(image_bytes)
        (masks / (sample_id + ".png")).write_bytes(mask_bytes)
        if index % 20 == 0:
            print(f"Downloaded {index}/{len(records)} approved image/mask pairs")
    (root / "dataset-manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"downloaded_pairs": len(records), "class_count": len(classes),
                      "approved": status.get("samples", {}).get("approved"),
                      "ready": manifest.get("readyForTraining")}, ensure_ascii=False))

if __name__ == "__main__":
    main()
