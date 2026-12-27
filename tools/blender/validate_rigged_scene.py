#!/usr/bin/env python3
"""Validate a saved rigged Blender scene and fail if meshes are not skinned."""
import bpy, json, os
rigs=[o for o in bpy.data.objects if o.type=="ARMATURE" and o.name.endswith("_RIG")]
if not rigs: raise RuntimeError("No *_RIG armature found")
rig=rigs[0]
mesh_objects=[o for o in bpy.data.objects if o.type=="MESH"]
weighted=[]
for obj in mesh_objects:
    mod=any(m.type=="ARMATURE" and m.object==rig for m in obj.modifiers)
    positive=sum(1 for v in obj.data.vertices if any(g.weight>1e-6 for g in v.groups))
    if mod and positive: weighted.append(obj.name)
if not weighted: raise RuntimeError("No mesh has an armature modifier and positive vertex weights")
if len(rig.data.bones)<15: raise RuntimeError("Rig has too few bones for a humanoid")
print("ARASH_RIG_SCENE_VALIDATION="+json.dumps({"rig":rig.name,"bones":len(rig.data.bones),"meshObjects":len(mesh_objects),"weightedMeshes":weighted}))
