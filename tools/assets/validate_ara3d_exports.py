#!/usr/bin/env python3
"""Validate real Ara GLB exports for mesh, skin and animation payloads."""
import json, pathlib, struct, sys

root = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "build/ara3d")
files = sorted(root.rglob("*.glb"))
report = {"validator": "ARASH Ara 3D Gen GLB validator", "status": "blocked",
          "production_ready": False, "files": [], "errors": []}
if len(files) < 2:
    report["errors"].append(f"Expected at least 2 GLB samples, found {len(files)}")

for path in files:
    try:
        raw = path.read_bytes()
        if len(raw) < 20:
            raise ValueError("file too small to be a GLB")
        magic, version, total = struct.unpack_from("<4sII", raw, 0)
        if magic != b"glTF" or version != 2 or total != len(raw):
            raise ValueError("invalid GLB header/version/length")
        chunk_len, chunk_type = struct.unpack_from("<I4s", raw, 12)
        if chunk_type != b"JSON" or 20 + chunk_len > len(raw):
            raise ValueError("missing or invalid JSON chunk")
        doc = json.loads(raw[20:20 + chunk_len].decode("utf-8").rstrip(" \\0"))
        meshes = len(doc.get("meshes", []))
        skins = len(doc.get("skins", []))
        animations = len(doc.get("animations", []))
        nodes = len(doc.get("nodes", []))
        item = {"file": str(path), "bytes": len(raw), "meshes": meshes,
                "skins": skins, "animations": animations, "nodes": nodes,
                "has_skeleton": skins > 0, "has_animation": animations > 0}
        report["files"].append(item)
        if not meshes or not skins or not animations:
            report["errors"].append(f"{path.name}: mesh/skin/animation missing ({meshes}/{skins}/{animations})")
    except Exception as exc:
        report["errors"].append(f"{path}: {exc}")

report["status"] = "validated_samples" if not report["errors"] else "validation_failed"
report["sample_count"] = len(report["files"])
out = pathlib.Path("build/ARASH_ARA3D_VALIDATION.json")
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(json.dumps(report, indent=2), encoding="utf-8")
print(json.dumps(report, indent=2))
if report["errors"]:
    raise SystemExit(1)
