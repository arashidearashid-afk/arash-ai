import bpy, json, os, math
from mathutils import Vector
from datetime import datetime, timezone

ROOT=os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
SOURCE=os.path.join(ROOT,"gallery","woman-rigged.glb")
OUT=os.path.abspath("ARASH_BALD_CHARACTER_INSPECTION.json")
if not os.path.isfile(SOURCE):
    raise RuntimeError("Expected bald/base character GLB is missing: "+SOURCE)
if not hasattr(bpy.ops.import_scene,"gltf"):
    raise RuntimeError("Blender glTF importer is unavailable")
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=SOURCE)

meshes=[]; armatures=[]
all_points=[]
for obj in bpy.context.scene.objects:
    if obj.type=="MESH":
        bpy.context.view_layer.update()
        pts=[obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
        all_points.extend(pts)
        meshes.append({
            "name":obj.name,
            "vertices":len(obj.data.vertices),
            "polygons":len(obj.data.polygons),
            "materials":[m.name if m else None for m in obj.data.materials],
            "vertex_groups":[g.name for g in obj.vertex_groups],
            "armature_modifiers":[m.object.name for m in obj.modifiers if m.type=="ARMATURE" and m.object],
            "world_scale":[round(float(v),6) for v in obj.matrix_world.to_scale()],
            "world_bounds_min":[round(float(min(p[i] for p in pts)),6) for i in range(3)],
            "world_bounds_max":[round(float(max(p[i] for p in pts)),6) for i in range(3)]
        })
    elif obj.type=="ARMATURE":
        armatures.append({
            "name":obj.name,
            "bones":len(obj.data.bones),
            "deform_bones":sum(1 for b in obj.data.bones if b.use_deform),
            "actions":[a.name for a in bpy.data.actions],
            "nla_tracks":[t.name for t in obj.animation_data.nla_tracks] if obj.animation_data else []
        })
if not meshes:
    raise RuntimeError("Imported GLB contains no mesh objects; cannot fit wardrobe safely.")
if not all_points:
    raise RuntimeError("No world-space bounds available.")
mn=[min(p[i] for p in all_points) for i in range(3)]
mx=[max(p[i] for p in all_points) for i in range(3)]
dims=[mx[i]-mn[i] for i in range(3)]
if min(dims)<=1e-8:
    raise RuntimeError("Invalid character dimensions; wardrobe fitting blocked.")
height=dims[2]
rigged=bool(armatures)
weighted=any(bool(m["vertex_groups"]) for m in meshes)
skinned=any(bool(m["armature_modifiers"]) for m in meshes)
report={
 "schema":"arash.character-fit-inspection.v1",
 "created_at":datetime.now(timezone.utc).isoformat(),
 "source":"gallery/woman-rigged.glb",
 "blender_version":bpy.app.version_string,
 "status":"inspected_fit_not_yet_attempted",
 "character_world_bounds":{"min":mn,"max":mx,"dimensions":dims,"height":height},
 "mesh_count":len(meshes),"meshes":meshes,"armatures":armatures,
 "checks":{
   "mesh_present":bool(meshes),"armature_present":rigged,
   "skinning_weights_present":weighted,"armature_modifier_present":skinned,
   "plausible_humanoid_height_units":0.5<=height<=3.0,
   "wardrobe_fit_allowed":bool(meshes and rigged and weighted and skinned and 0.5<=height<=3.0)
 },
 "learning":{
   "kind":"measured_asset_constraints_not_model_training",
   "source_file":"gallery/woman-rigged.glb",
   "rules":[
     "Fit garment patterns from measured character world-space bounds, never hard-coded Antonia coordinates.",
     "Preserve the source GLB and create a separate fitted candidate.",
     "Transfer skin weights from the nearest body surface vertex and validate vertex-group coverage.",
     "Bind hairstyle to the actual deform head bone, not an assumed bone name.",
     "Block automatic approval until front, side, back and deformation reviews pass."
   ]
 },
 "next_step":"Only attempt garment/hair fitting when wardrobe_fit_allowed is true; otherwise report the exact missing prerequisite."
}
with open(OUT,"w",encoding="utf-8") as f: json.dump(report,f,ensure_ascii=False,indent=2)
print("ARASH_BARE_CHARACTER_STATUS="+report["status"])
print("ARASH_CHARACTER_HEIGHT="+str(height))
print("ARASH_RIGGED="+str(rigged))
print("ARASH_SKINNED="+str(weighted and skinned))
print("ARASH_WARDROBE_FIT_ALLOWED="+str(report["checks"]["wardrobe_fit_allowed"]))
print("ARASH_INSPECTION_REPORT="+OUT)
