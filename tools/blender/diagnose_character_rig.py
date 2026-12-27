"""Emit a detailed, machine-readable inventory of the ARASH Blender character.

Run:
  blender --background character.blend --python tools/blender/diagnose_character_rig.py -- --output artifacts/character_diagnostic.json
"""
import json
import os
import sys
import bpy


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    output = "character_diagnostic.json"
    if "--output" in argv:
        output = argv[argv.index("--output") + 1]

    scene = bpy.context.scene
    armatures = []
    for arm in [o for o in bpy.data.objects if o.type == "ARMATURE"]:
        armatures.append({
            "object": arm.name,
            "parent": arm.parent.name if arm.parent else None,
            "bones": [{
                "name": bone.name,
                "parent": bone.parent.name if bone.parent else None,
                "use_deform": bool(bone.use_deform),
                "head": [round(float(v), 5) for v in bone.head_local],
                "tail": [round(float(v), 5) for v in bone.tail_local],
            } for bone in arm.data.bones],
            "actions": sorted({track.name for track in arm.animation_data.nla_tracks}) if arm.animation_data else [],
        })

    objects = []
    for obj in sorted(bpy.data.objects, key=lambda item: item.name.lower()):
        item = {
            "name": obj.name,
            "type": obj.type,
            "parent": obj.parent.name if obj.parent else None,
            "parent_type": obj.parent_type,
            "parent_bone": obj.parent_bone or None,
            "location": [round(float(v), 5) for v in obj.location],
            "dimensions": [round(float(v), 5) for v in obj.dimensions],
            "modifiers": [{
                "name": mod.name,
                "type": mod.type,
                "target": mod.object.name if mod.type == "ARMATURE" and mod.object else None,
            } for mod in obj.modifiers],
            "materials": [slot.material.name if slot.material else None for slot in obj.material_slots],
        }
        if obj.type == "MESH":
            groups = []
            positive_counts = {}
            for group in obj.vertex_groups:
                positive = 0
                for vertex in obj.data.vertices:
                    try:
                        if group.weight(vertex.index) > 0.00001:
                            positive += 1
                    except RuntimeError:
                        pass
                groups.append(group.name)
                positive_counts[group.name] = positive
            item["vertex_count"] = len(obj.data.vertices)
            item["polygon_count"] = len(obj.data.polygons)
            item["vertex_groups"] = groups
            item["positive_weight_vertices_by_group"] = positive_counts
            item["armature_modifiers"] = [
                mod.object.name if mod.object else None
                for mod in obj.modifiers if mod.type == "ARMATURE"
            ]
        objects.append(item)

    report = {
        "blend_file": bpy.data.filepath,
        "blender_version": bpy.app.version_string,
        "scene": scene.name if scene else None,
        "active_scene_object_names": [obj.name for obj in scene.objects],
        "armatures": armatures,
        "objects": objects,
        "actions": sorted(action.name for action in bpy.data.actions),
        "summary": {
            "object_count": len(objects),
            "mesh_count": sum(1 for obj in objects if obj["type"] == "MESH"),
            "armature_count": len(armatures),
            "action_count": len(bpy.data.actions),
        },
    }
    os.makedirs(os.path.dirname(os.path.abspath(output)), exist_ok=True)
    with open(output, "w", encoding="utf-8") as handle:
        json.dump(report, handle, ensure_ascii=False, indent=2)
    print("ARASH_CHARACTER_DIAGNOSTIC=" + json.dumps(report, ensure_ascii=False))
    print("ARASH_CHARACTER_DIAGNOSTIC_FILE=" + os.path.abspath(output))


if __name__ == "__main__":
    main()
