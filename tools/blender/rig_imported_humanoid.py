#!/usr/bin/env python3
"""Import a humanoid 3D mesh, build a proportional armature, auto-skin and export GLB.

Usage:
  blender --background --python tools/blender/rig_imported_humanoid.py -- \
    --input character.glb --output-dir out --name ARASH_CHARACTER

Input must already be a real 3D mesh (GLB/GLTF, FBX, or OBJ).
This does NOT turn a 2D photograph into 3D.
"""
import argparse
import os
import sys
import json
import bpy
from mathutils import Vector

def arguments():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--input", required=True)
    p.add_argument("--output-dir", default="arash_rig_output")
    p.add_argument("--name", default="ARASH_CHARACTER")
    return p.parse_args(argv)

def import_mesh(path):
    ext = os.path.splitext(path)[1].lower()
    if ext in (".glb", ".gltf"):
        bpy.ops.import_scene.gltf(filepath=path)
    elif ext == ".fbx":
        bpy.ops.import_scene.fbx(filepath=path)
    elif ext == ".obj":
        if hasattr(bpy.ops.wm, "obj_import"):
            bpy.ops.wm.obj_import(filepath=path)
        else:
            bpy.ops.import_scene.obj(filepath=path)
    else:
        raise RuntimeError("Supported input formats: GLB, GLTF, FBX, OBJ")
    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    if not meshes:
        raise RuntimeError("The imported file contains no mesh objects.")
    return meshes

def bounds(meshes):
    points = []
    for obj in meshes:
        for corner in obj.bound_box:
            points.append(obj.matrix_world @ Vector(corner))
    if not points:
        raise RuntimeError("Cannot calculate mesh bounds.")
    return (
        Vector((min(p.x for p in points), min(p.y for p in points), min(p.z for p in points))),
        Vector((max(p.x for p in points), max(p.y for p in points), max(p.z for p in points)))
    )

def build_armature(name, low, high):
    width = max(high.x-low.x, 0.001)
    depth = max(high.y-low.y, 0.001)
    height = max(high.z-low.z, 0.001)
    cx, cy = (low.x+high.x)/2, (low.y+high.y)/2
    z = lambda f: low.z + height*f
    x = lambda f: cx + width*f
    # Human proportion assumptions; front of character is toward -Y.
    data = bpy.data.armatures.new(name + "_Armature")
    rig = bpy.data.objects.new(name + "_RIG", data)
    bpy.context.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    rig.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    specs = [
      ("root",(cx,cy,z(.04)),(cx,cy,z(.12)),None),
      ("pelvis",(cx,cy,z(.48)),(cx,cy,z(.57)),"root"),
      ("spine",(cx,cy,z(.55)),(cx,cy,z(.76)),"pelvis"),
      ("chest",(cx,cy,z(.72)),(cx,cy,z(.82)),"spine"),
      ("neck",(cx,cy,z(.80)),(cx,cy,z(.88)),"chest"),
      ("head",(cx,cy,z(.86)),(cx,cy,z(.99)),"neck"),
      ("upper_arm.L",(cx,cy,z(.78)),(x(.42),cy,z(.76)),"chest"),
      ("forearm.L",(x(.42),cy,z(.76)),(x(.49),cy,z(.62)),"upper_arm.L"),
      ("hand.L",(x(.49),cy,z(.62)),(x(.52),cy,z(.59)),"forearm.L"),
      ("upper_arm.R",(cx,cy,z(.78)),(x(-.42),cy,z(.76)),"chest"),
      ("forearm.R",(x(-.42),cy,z(.76)),(x(-.49),cy,z(.62)),"upper_arm.R"),
      ("hand.R",(x(-.49),cy,z(.62)),(x(-.52),cy,z(.59)),"forearm.R"),
      ("thigh.L",(x(.10),cy,z(.50)),(x(.11),cy,z(.28)),"pelvis"),
      ("shin.L",(x(.11),cy,z(.28)),(x(.11),cy,z(.07)),"thigh.L"),
      ("foot.L",(x(.11),cy,z(.07)),(x(.11),low.y,z(.035)),"shin.L"),
      ("thigh.R",(x(-.10),cy,z(.50)),(x(-.11),cy,z(.28)),"pelvis"),
      ("shin.R",(x(-.11),cy,z(.28)),(x(-.11),cy,z(.07)),"thigh.R"),
      ("foot.R",(x(-.11),cy,z(.07)),(x(-.11),low.y,z(.035)),"shin.R"),
    ]
    made = {}
    for bone_name, head, tail, parent in specs:
        bone = data.edit_bones.new(bone_name)
        bone.head, bone.tail = head, tail
        if parent:
            bone.parent = made[parent]
        made[bone_name] = bone
    bpy.ops.object.mode_set(mode="OBJECT")
    rig.show_in_front = True
    rig["arash_rig_method"] = "proportional-armature-auto-weights"
    rig["arash_input_mesh_count"] = len(meshes)
    rig["arash_note"] = "Automatic humanoid rig; inspect deformations before production use."
    return rig

def main():
    args = arguments()
    source = os.path.abspath(args.input)
    if not os.path.isfile(source):
        raise RuntimeError("Input model file not found: " + source)
    out = os.path.abspath(args.output_dir)
    os.makedirs(out, exist_ok=True)
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    meshes = import_mesh(source)
    low, high = bounds(meshes)
    if (high.z-low.z) <= 1e-5:
        raise RuntimeError("Imported mesh has no usable height; expected an upright humanoid.")
    rig = build_armature(args.name[:60], low, high)
    # Apply object rotations/scales while retaining world-space placement.
    for obj in meshes:
        bpy.context.view_layer.objects.active = obj
        obj.select_set(True)
        bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
        obj.select_set(False)
    bpy.ops.object.select_all(action="DESELECT")
    for obj in meshes:
        obj.select_set(True)
    rig.select_set(True)
    bpy.context.view_layer.objects.active = rig
    try:
        bpy.ops.object.parent_set(type="ARMATURE_AUTO")
    except Exception as exc:
        raise RuntimeError("Blender automatic skin weighting failed. Clean topology or manual weights are required: " + str(exc))
    # Verify actual skinning rather than merely the existence of bones.
    weighted = []
    for obj in meshes:
        has_modifier = any(m.type == "ARMATURE" and m.object == rig for m in obj.modifiers)
        positive = sum(1 for v in obj.data.vertices if any(g.weight > 1e-6 for g in v.groups))
        if has_modifier and positive:
            weighted.append(obj.name)
    if not weighted:
        raise RuntimeError("No imported mesh received both an Armature modifier and positive vertex weights.")
    glb_path = os.path.join(out, args.name + "_RIGGED.glb")
    blend_path = os.path.join(out, args.name + "_RIGGED.blend")
    bpy.ops.object.select_all(action="SELECT")
    bpy.context.view_layer.objects.active = rig
    bpy.ops.export_scene.gltf(filepath=glb_path, export_format="GLB", use_selection=False)
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    report = {
      "status":"rigged-and-exported",
      "input":os.path.basename(source),
      "meshObjects":len(meshes),
      "weightedMeshObjects":weighted,
      "boneCount":len(rig.data.bones),
      "glb":os.path.basename(glb_path),
      "blend":os.path.basename(blend_path),
      "warning":"Auto weights are a starting point. Check shoulders, elbows, hips, knees, hands and feet in motion."
    }
    with open(os.path.join(out,"rig-report.json"),"w",encoding="utf-8") as f:
        json.dump(report,f,ensure_ascii=False,indent=2)
    print("ARASH_RIG_RESULT="+json.dumps(report,ensure_ascii=False))
    print("ARASH_RIG_VALIDATION=passed")

if __name__ == "__main__":
    main()
