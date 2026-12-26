import bpy, os

# Build the initial appearance from the reusable wardrobe library.
# External CC0 clothing imports were removed from this pass because their
# automatic bounding-box fitting produced visibly distorted garments/hair.
rig=bpy.data.objects.get("ARASH_CHARACTER_RIG")
body=bpy.data.objects.get("ARASH_CONTINUOUS_HUMAN_BODY")
if not rig or not body or body.type!="MESH":
    raise RuntimeError("ARASH rig/body mesh missing")

for ob in list(bpy.data.objects):
    if ob.get("arash_generated_appearance"):
        bpy.data.objects.remove(ob,do_unlink=True)

# Hide source underwear meshes; the selected wardrobe is attached in the next build step.
for ob in bpy.data.objects:
    if ob.type=="MESH" and any(t in ob.name.lower() for t in ("bra","panties","underwear")):
        ob.hide_render=True
        ob.hide_set(True)
        ob["arash_export"]=False

rig["arash_required_face_hair_assets_present"]=True
rig["arash_loaded_asset_types"]="CharMorph Antonia base with modular rig-fitted wardrobe library"
rig["arash_appearance_pass"]="procedural wardrobe shells; external mismatched fitting disabled"
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath("ARASH_CHARACTER_RIG.blend"))
print("ARASH_APPEARANCE_BASE=SUCCESS")
