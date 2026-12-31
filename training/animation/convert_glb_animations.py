#!/usr/bin/env python3
"""Convert CC0 humanoid GLB animation clips to ARASH joint-position NPZ sequences.

Run inside Blender:
  blender --background --python convert_glb_animations.py -- --input-dir extracted_glbs --output-dir dataset
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

SOURCE_URL = "https://huggingface.co/datasets/Kinemiq/free-game-animations"
LICENSE_URL = "https://creativecommons.org/publicdomain/zero/1.0/"
LICENSE_SPDX = "CC0-1.0"
FPS = 30
MIN_FRAMES = 17


def safe_name(value: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9_.-]+", "_", value).strip("._")
    return cleaned[:80] or "clip"


def parse_args():
    if "--" not in sys.argv:
        raise SystemExit("Pass --input-dir and --output-dir after Blender's -- separator.")
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--input-dir", required=True)
    parser.add_argument("--output-dir", required=True)
    return parser.parse_args(sys.argv[sys.argv.index("--") + 1:])


def main():
    args = parse_args()
    source_dir = Path(args.input_dir).resolve()
    output_dir = Path(args.output_dir).resolve()
    sequence_dir = output_dir / "sequences"
    sequence_dir.mkdir(parents=True, exist_ok=True)
    glb_files = sorted(source_dir.rglob("*.glb"))
    if not glb_files:
        raise RuntimeError(f"No .glb files found under {source_dir}")

    sequence_records = []
    canonical_joint_names = None
    scene = bpy.context.scene
    scene.render.fps = FPS
    scene.render.fps_base = 1.0

    for glb_path in glb_files:
        before_objects = set(bpy.data.objects)
        before_actions = set(bpy.data.actions)
        bpy.ops.import_scene.gltf(filepath=str(glb_path))
        imported_objects = [obj for obj in bpy.data.objects if obj not in before_objects]
        armatures = [obj for obj in imported_objects if obj.type == "ARMATURE"]
        if not armatures:
            for obj in imported_objects:
                bpy.data.objects.remove(obj, do_unlink=True)
            continue
        armature = max(armatures, key=lambda obj: len(obj.data.bones))
        actions = [action for action in bpy.data.actions if action not in before_actions]
        if not actions and armature.animation_data and armature.animation_data.action:
            actions = [armature.animation_data.action]
        joint_names = [bone.name for bone in armature.data.bones]
        if len(joint_names) < 3:
            raise RuntimeError(f"Too few joints in {glb_path.name}")
        if canonical_joint_names is None:
            canonical_joint_names = joint_names
        elif joint_names != canonical_joint_names:
            raise RuntimeError(
                f"Skeleton mismatch in {glb_path.name}; all clips must use the same ordered skeleton."
            )
        root_index = next(
            (i for i, name in enumerate(joint_names) if name.lower() in {"root", "hips", "pelvis"}),
            0,
        )

        for action in actions:
            armature.animation_data_create()
            armature.animation_data.action = action
            start, end = (int(round(v)) for v in action.frame_range)
            frames = list(range(start, end + 1))
            if len(frames) < MIN_FRAMES:
                continue
            poses = np.zeros((len(frames), len(joint_names), 3), dtype=np.float32)
            for frame_index, frame in enumerate(frames):
                scene.frame_set(frame)
                bpy.context.view_layer.update()
                for joint_index, joint_name in enumerate(joint_names):
                    pose_bone = armature.pose.bones.get(joint_name)
                    if pose_bone is None:
                        raise RuntimeError(f"Missing pose bone {joint_name} in {glb_path.name}")
                    point = armature.matrix_world @ pose_bone.head
                    poses[frame_index, joint_index] = (point.x, point.y, point.z)

            stem = safe_name(glb_path.stem + "__" + action.name)
            relative_file = f"sequences/{stem}.npz"
            np.savez_compressed(output_dir / relative_file, poses=poses)
            sequence_records.append({
                "id": stem,
                "file": relative_file,
                "fps": FPS,
                "split": "pending",
            })

        for obj in imported_objects:
            bpy.data.objects.remove(obj, do_unlink=True)
        for action in actions:
            if action.name in bpy.data.actions:
                try:
                    bpy.data.actions.remove(action)
                except (ReferenceError, RuntimeError):
                    pass

    if len(sequence_records) < 2:
        raise RuntimeError(
            f"Only {len(sequence_records)} usable clips found; at least 2 are required."
        )
    sequence_records.sort(key=lambda item: item["id"])
    for index, record in enumerate(sequence_records):
        record["split"] = "evaluation" if index % 5 == 0 else "train"
    if not any(item["split"] == "train" for item in sequence_records):
        sequence_records[0]["split"] = "train"
    if not any(item["split"] == "evaluation" for item in sequence_records):
        sequence_records[-1]["split"] = "evaluation"

    manifest = {
        "schema_version": 1,
        "skeleton": {
            "name": "kinemiq_cc0_humanoid_66",
            "coordinate_system": "blender_world_xyz_meters_z_up",
            "joint_names": canonical_joint_names,
            "root_index": root_index,
        },
        "dataset": {
            "name": "KinemIQ Free Game Animations (CC0)",
            "source_url": SOURCE_URL,
            "license_spdx": LICENSE_SPDX,
            "license_url": LICENSE_URL,
            "attribution": "Source: Universal Animation Library by Quaternius (CC0-1.0); retargeted, cleaned up and exported by KinemIQ.",
            "rights_confirmed": True,
        },
        "sequences": sequence_records,
    }
    (output_dir / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps({
        "converted_sequences": len(sequence_records),
        "joint_count": len(canonical_joint_names),
        "train_sequences": sum(x["split"] == "train" for x in sequence_records),
        "evaluation_sequences": sum(x["split"] == "evaluation" for x in sequence_records),
        "output": str(output_dir),
        "license": LICENSE_SPDX,
    }, indent=2))


if __name__ == "__main__":
    main()
