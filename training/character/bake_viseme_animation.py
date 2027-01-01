#!/usr/bin/env python3
"""Stage 20: bake Stage 19 facial curves into the persisted character GLB."""
import argparse
import json
import sys
from pathlib import Path
import bpy


def blender_script_args():
    """Blender forwards script arguments only after its '--' separator."""
    if "--" not in sys.argv:
        raise RuntimeError("Missing Blender '--' separator before Stage 20 arguments")
    return sys.argv[sys.argv.index("--") + 1:]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--curves", required=True)
    ap.add_argument("--output", required=True)
    ap.add_argument("--report", required=True)
    a = ap.parse_args(blender_script_args())

    curves_path = Path(a.curves)
    input_path = Path(a.input)
    if not input_path.is_file() or not curves_path.is_file():
        raise FileNotFoundError("Stage 20 input GLB or Stage 19 curves file is missing")
    data = json.loads(curves_path.read_text(encoding="utf-8"))
    if data.get("schema") != "arash.viseme-curves.v1":
        raise ValueError("Unsupported viseme curve schema")
    fps = int(data["fps"])
    frame_count = int(data["frame_count"])
    names = data["shape_key_names"]
    curves = data["curves"]
    if fps < 1 or frame_count < 2 or not names:
        raise ValueError("Invalid fps/frame_count/shape_key_names")
    if len(names) != len(set(names)):
        raise ValueError("Duplicate shape-key names in viseme data")

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(input_path))
    meshes = [o for o in bpy.context.scene.objects
              if o.type == "MESH" and o.data.shape_keys]
    if not meshes:
        raise RuntimeError("Input GLB has no mesh with facial shape keys")
    keyblocks = {}
    for obj in meshes:
        for key in obj.data.shape_keys.key_blocks:
            if key.name != "Basis":
                keyblocks[key.name] = key
    missing = [name for name in names if name not in keyblocks]
    if missing:
        raise RuntimeError("GLB is missing required shape keys: " + ", ".join(missing))

    for name in names:
        if name not in curves:
            raise ValueError(f"Missing curve data for {name}")
        values = curves[name]
        if len(values) != frame_count:
            raise ValueError(f"Curve length mismatch for {name}")
        key = keyblocks[name]
        for i, raw_value in enumerate(values):
            value = float(raw_value)
            if not 0.0 <= value <= 1.0:
                raise ValueError(f"Out-of-range weight in {name} at frame {i + 1}")
            key.value = value
            key.keyframe_insert(data_path="value", frame=i + 1, group="ARASH_LipSync")

    scene = bpy.context.scene
    scene.render.fps = fps
    scene.frame_start = 1
    scene.frame_end = frame_count
    scene.frame_set(1)
    output_path = Path(a.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=str(output_path), export_format="GLB",
        export_animations=True, export_skins=True,
        export_morph=True, export_apply=False
    )
    if not output_path.is_file() or output_path.stat().st_size < 20:
        raise RuntimeError("Blender did not produce a valid non-empty GLB")

    report = {
        "stage": 20, "status": "passed",
        "input_glb": input_path.name, "output_glb": output_path.name,
        "fps": fps, "frame_count": frame_count,
        "animated_shape_key_count": len(names),
        "shape_key_names": names,
        "method": "Blender keyframe baking from Stage 19 curves",
        "neural_training": False,
        "limitations": [
            "Uses deterministic Stage 19 viseme curves.",
            "Does not validate perceptual realism or human-speech accuracy.",
            "One sample character only; per-character shape-key calibration is required."
        ]
    }
    report_path = Path(a.report)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n",
                           encoding="utf-8")
    print(json.dumps({"status": "passed", "animated_shape_keys": len(names),
                      "frames": frame_count}))


if __name__ == "__main__":
    main()
