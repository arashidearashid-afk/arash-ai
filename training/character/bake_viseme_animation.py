#!/usr/bin/env python3
"""Stage 20: bake Stage 19 facial curves into the persisted character GLB."""
import argparse
import json
from pathlib import Path
import bpy

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--input",required=True)
    ap.add_argument("--curves",required=True)
    ap.add_argument("--output",required=True)
    ap.add_argument("--report",required=True)
    a=ap.parse_args()
    data=json.loads(Path(a.curves).read_text(encoding="utf-8"))
    if data.get("schema") != "arash.viseme-curves.v1":
        raise ValueError("Unsupported viseme curve schema")
    fps=int(data["fps"]); frame_count=int(data["frame_count"])
    if fps < 1 or frame_count < 2:
        raise ValueError("Invalid fps/frame_count")
    curves=data["curves"]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=a.input)
    meshes=[o for o in bpy.context.scene.objects if o.type=="MESH" and o.data.shape_keys]
    if not meshes:
        raise RuntimeError("Input GLB has no mesh with facial shape keys")
    keyblocks={}
    for obj in meshes:
        for key in obj.data.shape_keys.key_blocks:
            if key.name != "Basis":
                keyblocks[key.name]=key
    missing=[name for name in data["shape_key_names"] if name not in keyblocks]
    if missing:
        raise RuntimeError("GLB is missing required shape keys: "+", ".join(missing))
    for name in data["shape_key_names"]:
        values=curves[name]
        if len(values)!=frame_count:
            raise ValueError(f"Curve length mismatch for {name}")
        key=keyblocks[name]
        for i,value in enumerate(values):
            value=float(value)
            if not 0.0 <= value <= 1.0:
                raise ValueError(f"Out-of-range weight in {name}")
            key.value=value
            key.keyframe_insert(data_path="value",frame=i+1,group="ARASH_LipSync")
    scene=bpy.context.scene
    scene.render.fps=fps
    scene.frame_start=1
    scene.frame_end=frame_count
    scene.frame_set(1)
    Path(a.output).parent.mkdir(parents=True,exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=a.output,export_format="GLB",export_animations=True,
        export_skins=True,export_morph=True,export_apply=False)
    report={
      "stage":20,"status":"passed","input_glb":Path(a.input).name,
      "output_glb":Path(a.output).name,"fps":fps,"frame_count":frame_count,
      "animated_shape_key_count":len(data["shape_key_names"]),
      "shape_key_names":data["shape_key_names"],
      "method":"Blender keyframe baking from Stage 19 curves",
      "neural_training":False,
      "limitations":["Uses deterministic Stage 19 viseme curves.",
        "Does not validate perceptual realism or human-speech accuracy.",
        "One sample character only; per-character shape-key calibration is required."]
    }
    Path(a.report).write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\\n",encoding="utf-8")
    print(json.dumps({"status":"passed","animated_shape_keys":len(data["shape_key_names"]),"frames":frame_count}))

if __name__=="__main__":
    main()
