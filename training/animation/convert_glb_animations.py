#!/usr/bin/env python3
"""Convert CC0 humanoid GLB clips to JSON pose sequences inside Blender.

NumPy is deliberately not required in Blender's embedded Python. A separate
system-Python step packs these JSON sequences into NPZ after Blender exits.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import bpy

SOURCE_URL = "https://huggingface.co/datasets/Kinemiq/free-game-animations"
LICENSE_URL = "https://creativecommons.org/publicdomain/zero/1.0/"
LICENSE_SPDX = "CC0-1.0"
FPS = 30
MIN_FRAMES = 5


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
    raw_dir = output_dir / "raw_sequences"
    raw_dir.mkdir(parents=True, exist_ok=True)
    glb_files = sorted(source_dir.rglob("*.glb"))
    if not glb_files:
        raise RuntimeError(f"No .glb files found under {source_dir}")

    sequence_records = []
    skipped_short_actions = []
    discovered_actions = 0
    canonical_joint_names = None
    root_index = 0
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
        # Blender's glTF importer may expose clips through NLA tracks as well as
        # newly-created actions. Include those actions once, preserving order.
        if armature.animation_data:
            for track in armature.animation_data.nla_tracks:
                for strip in track.strips:
                    if strip.action is not None and strip.action not in actions:
                        actions.append(strip.action)
        if not actions and armature.animation_data and armature.animation_data.action:
            actions = [armature.animation_data.action]
        joint_names = [bone.name for bone in armature.data.bones]
        if len(joint_names) < 3:
            raise RuntimeError(f"Too few joints in {glb_path.name}")
        if canonical_joint_names is None:
            canonical_joint_names = joint_names
            root_index = next(
                (i for i, name in enumerate(joint_names)
                 if name.lower() in {"root", "hips", "pelvis"}),
                0,
            )
        elif joint_names != canonical_joint_names:
            raise RuntimeError(
                f"Skeleton mismatch in {glb_path.name}; all clips must use the same ordered skeleton."
            )

        for action in actions:
            discovered_actions += 1
            armature.animation_data_create()
            armature.animation_data.action = action
            start, end = (int(round(v)) for v in action.frame_range)
            frames = list(range(start, end + 1))
            if len(frames) < MIN_FRAMES:
                skipped_short_actions.append({"file": glb_path.name, "action": action.name,
                                              "frames": len(frames)})
                continue
            poses = []
            for frame in frames:
                scene.frame_set(frame)
                bpy.context.view_layer.update()
                frame_pose = []
                for joint_name in joint_names:
                    pose_bone = armature.pose.bones.get(joint_name)
                    if pose_bone is None:
                        raise RuntimeError(f"Missing pose bone {joint_name} in {glb_path.name}")
                    point = armature.matrix_world @ pose_bone.head
                    frame_pose.append([float(point.x), float(point.y), float(point.z)])
                poses.append(frame_pose)

            stem = safe_name(glb_path.stem + "__" + action.name)
            relative_file = f"raw_sequences/{stem}.json"
            (output_dir / relative_file).write_text(
                json.dumps({"poses": poses}, separators=(",", ":")), encoding="utf-8"
            )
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
            f"Only {len(sequence_records)} usable clips found from {discovered_actions} actions; "
            f"{len(skipped_short_actions)} were shorter than {MIN_FRAMES} frames. "
            "At least 2 clips are required. Check the diagnostic action ranges above."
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
            "name": "kinemiq_cc0_humanoid",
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
        "discovered_actions": discovered_actions,
        "skipped_short_actions": skipped_short_actions,
        "joint_count": len(canonical_joint_names),
        "train_sequences": sum(x["split"] == "train" for x in sequence_records),
        "evaluation_sequences": sum(x["split"] == "evaluation" for x in sequence_records),
        "output": str(output_dir),
        "license": LICENSE_SPDX,
        "format": "JSON staging; packed to NPZ by host Python after Blender exits",
    }, indent=2))


if __name__ == "__main__":
    main()
