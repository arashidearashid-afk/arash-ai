import bpy, json

collection=bpy.data.collections.get("ARASH_WARDROBE_LIBRARY")
if collection is None:
    raise RuntimeError("ARASH wardrobe collection is missing")
assets=[o for o in collection.objects if o.get("arash_library_asset")]
shoes=[o for o in assets if o.get("asset_kind")=="wearable_shoe_mesh"]
uppers=[o for o in shoes if o.get("shoe_component")=="upper_shell"]
soles=[o for o in shoes if o.get("shoe_component")=="rubber_outsole"]
if len(uppers)<12 or len(soles)<12:
    raise RuntimeError("Expected paired upper and outsole meshes for six sneaker designs")
for obj in uppers+soles:
    if obj.type!="MESH" or len(obj.data.polygons)<90:
        raise RuntimeError("Shoe component is not a sufficiently resolved mesh: "+obj.name)
if any(o.type=="MESH" and o.get("asset_kind")=="sneaker_pair_part" for o in assets):
    raise RuntimeError("Legacy primitive sneaker assets detected")
garments=[o for o in assets if o.name.startswith(("TEE_","PANTS_","SHORTS_")) or o.get("asset_kind")=="tailored_skirt_mesh"]
if len(garments)<17:
    raise RuntimeError("Expected separate garment shell objects for shirts, skirts, trousers and shorts")
pants=[o for o in assets if o.name.startswith(("PANTS_","SHORTS_"))]
if len(pants)<7:
    raise RuntimeError("Expected four trouser and three shorts prototype meshes")
for obj in pants:
    if obj.type!="MESH" or len(obj.data.polygons)<20:
        raise RuntimeError("Trouser/short mesh is missing or empty: "+obj.name)
eye_palette=[bpy.data.materials.get("ARASH Eye "+n) for n in ("Brown","Blue","Green","Hazel","Gray")]
eye_palette=[m for m in eye_palette if m is not None]
if len(eye_palette)<5:
    raise RuntimeError("Expected five named eye-color material swatches; found "+str(len(eye_palette)))
for obj in garments:
    if obj.type!="MESH" or len(obj.data.polygons)<20:
        raise RuntimeError("Garment mesh is missing or empty: "+obj.name)
skirts=[o for o in assets if o.get("asset_kind")=="tailored_skirt_mesh"]
if len(skirts)<5:
    raise RuntimeError("Expected five independent A-line skirt meshes")
brows=[o for o in assets if o.get("asset_kind")=="eyebrow_curve"]
if len(brows)<2:
    raise RuntimeError("Both independent eyebrow meshes must be generated")
# Require the new head-fitted scalp surface and a single groom curve; both still need visual QA.
hair_mesh=[o for o in assets if o.get("asset_kind")=="head_fitted_scalp_mesh"]
hair_curve=[o for o in assets if o.get("asset_kind")=="hairstyle_curve"]
if len(hair_mesh)!=1 or len(hair_curve)!=1:
    raise RuntimeError("Expected exactly one head-fitted scalp mesh and one ponytail groom curve")
if hair_mesh[0].type!="MESH" or len(hair_mesh[0].data.polygons)<20:
    raise RuntimeError("Head-fitted scalp mesh is missing or too sparse")
if hair_curve[0].type!="CURVE" or len(hair_curve[0].data.splines)<1:
    raise RuntimeError("Ponytail groom curve is missing or empty")
if any(o.get("asset_kind") in ("hairstyle_cap","hairstyle_bundle","hairstyle_strand") for o in assets):
    raise RuntimeError("Unsafe provisional hair geometry detected")
selected=[o for o in assets if o.get("arash_default_outfit_item")]
required=("TEE_02_White","SKIRT_01_Denim_Aline","SNEAKER_06_White_Pink_UPPER_L","SNEAKER_06_White_Pink_UPPER_R")
for name in required:
    obj=bpy.data.objects.get(name)
    if obj is None or obj.hide_render:
        raise RuntimeError("Default outfit component missing/hidden: "+name)
report={
 "status":"mesh_structure_checks_passed",
 "asset_count":len(assets),
 "shoe_mesh_count":len(shoes),
 "shoe_upper_count":len(uppers),
 "shoe_outsole_count":len(soles),
 "garment_shell_count":len(garments),
 "trouser_and_shorts_count":len(pants),
 "eye_color_material_count":len(eye_palette),
 "tailored_skirt_count":len(skirts),
 "eyebrow_count":len(brows),
 "hair_asset_count":len(hair_mesh)+len(hair_curve),
 "selected_default_count":len(selected),
 "limitations":["T-shirt shell still requires tailored sleeves, seams and fit review",
                "ponytail scalp and groom require visual and head-motion approval",
                "clothing deformation requires pose review",
                "eye color swatches are ready but require a dedicated iris material slot in the final eye mesh",
                "male body-profile fitting is not yet validated"]
}
with open("ARASH_WARDROBE_VALIDATION.json","w",encoding="utf-8") as f:
    json.dump(report,f,ensure_ascii=False,indent=2)
print("ARASH_WARDROBE_VALIDATION="+json.dumps(report,ensure_ascii=False))
