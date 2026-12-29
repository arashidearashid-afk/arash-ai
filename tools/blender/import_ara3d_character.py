# Import Ara 3D Gen as a separate, intact rigged character beside the
# canonical ARASH/Antonia character. Never replace or merge the canonical rig.
import bpy, os, json
from mathutils import Vector

ROOT=os.path.dirname(os.path.abspath(__file__))
src=os.path.join(ROOT,"assets","ara3d","random_101.glb")
if not os.path.isfile(src) or os.path.getsize(src)<10000:
    raise RuntimeError("Ara 3D Gen sample GLB missing: "+src)
before=set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=src)
created=[o for o in bpy.data.objects if o not in before]
meshes=[o for o in created if o.type=="MESH" and len(o.data.vertices)>0]
armatures=[o for o in created if o.type=="ARMATURE"]
if not meshes or not armatures:
    raise RuntimeError("Ara import must contain at least one mesh and one armature")
# Keep imported skinning/armature relationships unchanged. Group all imported
# objects in a dedicated collection and place the complete character beside
# the canonical one for a side-by-side review.
coll=bpy.data.collections.get("ARASH_ARA3D_IMPORTED_CHARACTER") or bpy.data.collections.new("ARASH_ARA3D_IMPORTED_CHARACTER")
if coll.name not in bpy.context.scene.collection.children:
    bpy.context.scene.collection.children.link(coll)
for ob in created:
    for old in list(ob.users_collection):
        old.objects.unlink(ob)
    coll.objects.link(ob)
    ob["arash_source"]="Ara 3D Gen 0.34.0"
    ob["arash_role"]="independent_imported_character"
# Determine mesh bounds in world coordinates and normalize height to the
# canonical body's measured height without disturbing the imported rig hierarchy.
def bounds(objects):
    pts=[ob.matrix_world @ v.co for ob in objects for v in ob.data.vertices]
    return (min(p.z for p in pts),max(p.z for p in pts),min(p.x for p in pts),max(p.x for p in pts))
body=bpy.data.objects.get("ARASH_CONTINUOUS_HUMAN_BODY")
if not body: raise RuntimeError("Canonical ARASH body missing")
bpts=[body.matrix_world @ v.co for v in body.data.vertices]
body_h=max(p.z for p in bpts)-min(p.z for p in bpts)
z0,z1,x0,x1=bounds(meshes)
ara_h=z1-z0
if body_h<=0.1 or ara_h<=0.1: raise RuntimeError("Invalid character height")
factor=body_h/ara_h
# A single parent empty scales the imported character as a unit. Mesh-to-rig
# parenting and skin bind relationships remain intact.
root=bpy.data.objects.new("ARASH_ARA3D_CHARACTER_ROOT",None)
coll.objects.link(root)
root.empty_display_type="PLAIN_AXES"
for ob in created:
    world=ob.matrix_world.copy()
    ob.parent=root
    ob.matrix_world=world
root.scale=(factor,factor,factor)
root.location.x=(max(p.x for p in bpts)-min(p.x for p in bpts))*.9+.55
root.location.z=min(p.z for p in bpts)-z0*factor
root["arash_source"]="Ara 3D Gen 0.34.0"
root["arash_role"]="independent_imported_character"
# Capture real structure, animation and skinning without claiming visual approval.
clips=[]
for act in bpy.data.actions:
    if any((ob.animation_data and ob.animation_data.action==act) for ob in created):
        clips.append(act.name)
report={
 "engine":"ARASH Ara 3D Gen Import Adapter","status":"imported_review_required",
 "production_ready":False,"source":os.path.basename(src),
 "imported_meshes":[o.name for o in meshes],"armatures":[o.name for o in armatures],
 "mesh_count":len(meshes),"armature_count":len(armatures),
 "animations_detected":clips,"animation_count":len(clips),
 "canonical_character_preserved":True,"rigs_merged":False,
 "height_scale_factor":round(factor,6),
 "limitations":["Ara rig remains independent; retargeting/normalization to ARASH anatomical rig is not yet implemented.",
 "Visual face, eyes, skin, garment fit and motion deformation require rendered review."]
}
with open(os.path.join(ROOT,"ARASH_ARA3D_IMPORT_REPORT.json"),"w",encoding="utf-8") as f:
    json.dump(report,f,ensure_ascii=False,indent=2)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT,"ARASH_CHARACTER_RIG.blend"))
print("ARASH_ARA3D_IMPORT="+json.dumps(report,ensure_ascii=False))
