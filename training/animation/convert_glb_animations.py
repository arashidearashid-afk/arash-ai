#!/usr/bin/env python3
"""Convert CC0 humanoid GLB clips to JSON pose sequences inside Blender."""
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
    parser.add_argument("--dataset-name", default="KinemIQ Free Game Animations (CC0)")
    parser.add_argument("--fps", type=int, default=30)
    parser.add_argument("--source-url", default=SOURCE_URL)
    parser.add_argument("--license-spdx", default=LICENSE_SPDX)
    parser.add_argument("--license-url", default=LICENSE_URL)
    parser.add_argument("--attribution", default="Source: Universal Animation Library by Quaternius (CC0-1.0); retargeted, cleaned up and exported by KinemIQ.")
    return parser.parse_args(sys.argv[sys.argv.index("--") + 1:])


def write_sequence(output_dir: Path, stem: str, poses: list, split: str) -> dict:
    relative_file = f"raw_sequences/{stem}.json"
    (output_dir / relative_file).write_text(
        json.dumps({"poses": poses}, separators=(",", ":")), encoding="utf-8"
    )
    return {"id": stem, "file": relative_file, "fps": FPS, "split": split}


def main():
    args = parse_args()
    global FPS
    if not 1 <= args.fps <= 120:
        raise ValueError("--fps must be between 1 and 120")
    FPS = args.fps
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
    imported_rigs = 0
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
            print(f"SKIP {glb_path.name}: importer produced no armature")
            for obj in imported_objects:
                bpy.data.objects.remove(obj, do_unlink=True)
            continue

        imported_rigs += 1
        armature = max(armatures, key=lambda obj: len(obj.data.bones))
        actions = [action for action in bpy.data.actions if action not in before_actions]

        # Collect actions attached to imported objects as well. Blender 5's glTF
        # importer can expose an action through animation_data/NLA even when it
        # is not present in the newly-created action datablock diff.
        for obj in imported_objects:
            animation_data = obj.animation_data
            if not animation_data:
                continue
            if animation_data.action and animation_data.action not in actions:
                actions.append(animation_data.action)
            for track in animation_data.nla_tracks:
                for strip in track.strips:
                    if strip.action and strip.action not in actions:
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
                 if name.lower() in {"root", "hips", "pelvis"}), 0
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
            print(f"ACTION {glb_path.name} :: {action.name} frames={start}..{end} count={len(frames)}")
            if len(frames) < MIN_FRAMES:
                skipped_short_actions.append({
                    "file": glb_path.name, "action": action.name, "frames": len(frames)
                })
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
            sequence_records.append(write_sequence(output_dir, stem, poses, "pending"))

        for obj in imported_objects:
            bpy.data.objects.remove(obj, do_unlink=True)
        for action in actions:
            if action.name in bpy.data.actions:
                try:
                    bpy.data.actions.remove(action)
                except (ReferenceError, RuntimeError):
                    pass

    # A source pack can expose many GLBs but only one usable long action.
    # Split that clip into disjoint chronological halves so training and
    # evaluation windows do not overlap. This is explicitly recorded as a
    # temporal split, not claimed as independent-clip generalization.
    temporal_split = False
    if len(sequence_records) == 1:
        record = sequence_records[0]
        raw_path = output_dir / record["file"]
        poses = json.loads(raw_path.read_text(encoding="utf-8"))["poses"]
        midpoint = len(poses) // 2
        if midpoint < MIN_FRAMES or len(poses) - midpoint < MIN_FRAMES:
            raise RuntimeError(
                f"Only one usable action with {len(poses)} frames; cannot create two "
                f"non-overlapping train/evaluation segments of at least {MIN_FRAMES} frames."
            )
        first = poses[:midpoint]
        second = poses[midpoint:]
        raw_path.unlink()
        sequence_records = [
            write_sequence(output_dir, record["id"] + "__train", first, "train"),
            write_sequence(output_dir, record["id"] + "__evaluation", second, "evaluation"),
        ]
        temporal_split = True

    if len(sequence_records) < 2:
        raise RuntimeError(
            f"Only {len(sequence_records)} usable clips found from {discovered_actions} actions "
            f"across {imported_rigs} rigs; {len(skipped_short_actions)} actions were shorter "
            f"than {MIN_FRAMES} frames. See ACTION/SKIP diagnostics above."
        )

    sequence_records.sort(key=lambda item: item["id"])
    if not temporal_split:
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
            "name": args.dataset_name,
            "source_url": args.source_url,
            "license_spdx": args.license_spdx,
            "license_url": args.license_url,
            "attribution": args.attribution,
            "rights_confirmed": True,
            "split_method": "disjoint-temporal-halves-of-one-action" if temporal_split else "clip-level",
        },
        "sequences": sequence_records,
    }
    (output_dir / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps({
        "converted_sequences": len(sequence_records),
        "discovered_actions": discovered_actions,
        "imported_rigs": imported_rigs,
        "skipped_short_actions": skipped_short_actions,
        "joint_count": len(canonical_joint_names),
        "train_sequences": sum(x["split"] == "train" for x in sequence_records),
        "evaluation_sequences": sum(x["split"] == "evaluation" for x in sequence_records),
        "temporal_split": temporal_split,
        "output": str(output_dir),
        "license": LICENSE_SPDX,
    }, indent=2))


if __name__ == "__main__":
    main()
