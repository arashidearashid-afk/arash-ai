"""Validate an ARASH Blender character rig and export a GLB only when checks pass.

Run:
  blender --background character.blend --python tools/blender/validate_character_rig.py -- --output out.glb
"""
import argparse
import json
import os
import sys
import bpy


def arguments():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="ARASH_CHARACTER_VALIDATED.glb")
    return parser.parse_args(argv)


def main():
    args = arguments()
    scene = bpy.context.scene
    meshes = [o for o in scene.objects if o.type == "MESH"]
    armatures = [o for o in scene.objects if o.type == "ARMATURE"]
    report = {
        "blend_file": bpy.data.filepath,
        "blender_version": bpy.app.version_string,
        "scene": scene.name if scene else None,
        "mesh_objects": [o.name for o in meshes],
        "armatures": [o.name for o in armatures],
        "checks": {},
        "errors": [],
        "warnings": [],
    }

    report["checks"]["has_mesh"] = bool(meshes)
    report["checks"]["has_armature"] = bool(armatures)
    if not meshes:
        report["errors"].append("No mesh objects found in the active scene.")
    if not armatures:
        report["errors"].append("No armature found; character is not rigged.")

    deform_bones = []
    for arm in armatures:
        deform_bones.extend([b.name for b in arm.data.bones if b.use_deform])
    report["deform_bone_count"] = len(set(deform_bones))
    report["checks"]["has_deform_bones"] = report["deform_bone_count"] >= 8
    if not report["checks"]["has_deform_bones"]:
        report["errors"].append("Armature has fewer than 8 deform bones.")

    weighted_meshes = []
    for mesh in meshes:
        arm_mods = [m for m in mesh.modifiers if m.type == "ARMATURE" and m.object in armatures]
        deform_group_indices = {vg.index for vg in mesh.vertex_groups if vg.name in deform_bones}
        has_weights = any(
            any(group.group in deform_group_indices and group.weight > 0.0 for group in vertex.groups)
            for vertex in mesh.data.vertices
        )
        if arm_mods and has_weights:
            weighted_meshes.append(mesh.name)
        else:
            report["warnings"].append(
                f"{mesh.name}: missing armature modifier or vertex groups; verify skin binding."
            )
    report["weighted_meshes"] = weighted_meshes
    report["checks"]["has_weighted_mesh"] = bool(weighted_meshes)
    if meshes and not weighted_meshes:
        report["errors"].append("No mesh is both armature-modified and vertex-group weighted.")

    actions = [a.name for a in bpy.data.actions]
    report["actions"] = actions
    report["checks"]["has_animation_action"] = bool(actions)
    if not actions:
        report["warnings"].append("No animation action found; rig may be valid but has no reusable motion yet.")

    report["checks"]["has_camera"] = any(o.type == "CAMERA" for o in scene.objects)
    report["checks"]["has_lights"] = any(o.type == "LIGHT" for o in scene.objects)
    if not report["checks"]["has_camera"]:
        report["warnings"].append("No camera found; preview rendering is not configured.")
    if not report["checks"]["has_lights"]:
        report["warnings"].append("No lights found; preview rendering is not configured.")

    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)
    report_path = os.path.splitext(args.output)[0] + ".validation.json"
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print("ARASH_RIG_VALIDATION=" + json.dumps(report, ensure_ascii=False))

    if report["errors"]:
        print("ARASH_RIG_VALIDATION_FAILED=" + report_path, file=sys.stderr)
        sys.exit(1)

    bpy.ops.object.select_all(action="DESELECT")
    for obj in meshes + armatures:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = armatures[0]
    bpy.ops.export_scene.gltf(
        filepath=os.path.abspath(args.output),
        export_format="GLB",
        use_selection=True,
        export_animations=True,
        export_skins=True,
    )
    print("ARASH_GLB_EXPORTED=" + os.path.abspath(args.output))


if __name__ == "__main__":
    main()
