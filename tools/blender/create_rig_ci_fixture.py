#!/usr/bin/env python3
"""Create synthetic body and modular component GLBs for Blender CI only (not production art)."""
import bpy, os
from mathutils import Vector
root="/tmp/arash-character-engine-fixture"
assets=os.path.join(root,"assets")
os.makedirs(assets,exist_ok=True)
def clear():
    bpy.ops.object.select_all(action="SELECT"); bpy.ops.object.delete(use_global=False)
def sphere(name,loc,scale):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24,ring_count=16,location=loc)
    o=bpy.context.object; o.name=name; o.scale=scale
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    for p in o.data.polygons: p.use_smooth=True
    return o
clear()
parts=[
 sphere("Torso",(0,0,1.15),(.28,.17,.48)),
 sphere("Head",(0,0,1.78),(.19,.18,.21)),
 sphere("ArmL",(.34,0,1.25),(.13,.13,.34)),
 sphere("ArmR",(-.34,0,1.25),(.13,.13,.34)),
 sphere("LegL",(.13,0,.43),(.14,.15,.43)),
 sphere("LegR",(-.13,0,.43),(.14,.15,.43))]
bpy.ops.object.select_all(action="DESELECT")
for o in parts:o.select_set(True)
bpy.context.view_layer.objects.active=parts[0]; bpy.ops.object.join()
body=os.path.join(root,"body.glb")
bpy.ops.export_scene.gltf(filepath=body,export_format="GLB",use_selection=True)
specs={"hair":(.7,.5,.5),"eyes":(.3,.1,.08),"brows":(.3,.06,.03),
       "shirt":(.7,.4,.5),"skirt":(.7,.4,.4),"shoe_l":(.2,.4,.15),"shoe_r":(.2,.4,.15)}
for name,size in specs.items():
    clear()
    if name.startswith("shoe"):
        bpy.ops.mesh.primitive_cube_add(size=1,location=(0,0,0))
        o=bpy.context.object; o.scale=Vector(size)*.5
        bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    else: o=sphere(name,(0,0,0),tuple(v*.5 for v in size))
    o.name=name
    bpy.ops.export_scene.gltf(filepath=os.path.join(assets,name+".glb"),export_format="GLB",use_selection=True)
print("ARASH_ENGINE_FIXTURE="+root)
