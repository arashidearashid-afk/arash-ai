#!/usr/bin/env python3
"""Register an evaluated ONNX candidate in the private ARASH model registry."""
import hashlib
import json
import os
from pathlib import Path
import requests

API = os.environ.get("ARASH_ADMIN_API_URL") or "https://arash-ai-api.arashidearashid.workers.dev/admin-api"
ORIGIN = "https://arashidearashid-afk.github.io"

def main():
    password = os.environ.get("ARASH_ADMIN_PASSWORD", "")
    if not password:
        raise SystemExit("Missing GitHub Actions secret ARASH_ADMIN_PASSWORD")
    model_path = Path("arash-vision-segmentation.onnx")
    metrics_path = Path("training-metrics.json")
    manifest_path = Path("dataset/dataset-manifest.json")
    if not all(p.is_file() for p in (model_path, metrics_path, manifest_path)):
        raise SystemExit("Model, metrics, or dataset manifest is missing.")
    manifest_hash = hashlib.sha256(manifest_path.read_bytes()).hexdigest()
    metrics = json.loads(metrics_path.read_text(encoding="utf-8"))
    version = os.environ.get("GITHUB_RUN_NUMBER", "1")
    with model_path.open("rb") as model:
        response = requests.post(
            API,
            headers={"Origin": ORIGIN},
            data={
                "action": "visual-model-register",
                "password": password,
                "modelName": "arash-vision-segmentation",
                "version": version,
                "runtimeAdapter": "onnxruntime-web",
                "datasetManifestSha256": manifest_hash,
                "metricsJson": json.dumps(metrics, separators=(",", ":")),
            },
            files={"modelFile": (model_path.name, model, "application/onnx")},
            timeout=180,
        )
    try:
        result = response.json()
    except Exception:
        raise SystemExit(f"Registry returned a non-JSON response (HTTP {response.status_code}).")
    if not response.ok or not result.get("success"):
        raise SystemExit(result.get("error", f"Model registration failed (HTTP {response.status_code})."))
    print(json.dumps(result, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
