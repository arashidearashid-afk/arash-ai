# Apply the selected wardrobe assets to the existing ARASH rig.
# Run after create_wardrobe_library.py while ARASH_CHARACTER_RIG.blend is open.
import bpy, os
from mathutils import Matrix

rig=bpy.data.objects.get("ARASH_CHARACTER_RIG")
if not rig or rig.type!="ARMATURE":
    raise RuntimeError("ARASH_CHARACTER_RIG is required; refusing to attach wardrobe to a different character")
library_path=os.path.abspath("ARASH_WARDROBE_LIBRARY.blend")
if not os.path.isfile(library_path):
    raise RuntimeError("ARASH_WARDROBE_LIBRARY.blend not found; build the wardrobe catalog first")

with bpy.data.libraries.load(library_path, link=False) as (source, target):
    if "ARASH_WARDROBE_LIBRARY" not in source.collections:
        raise RuntimeError("ARASH_WARDROBE_LIBRARY collection missing from source file")
    target.collections=["ARASH_WARDROBE_LIBRARY"]

wardrobe=target.collections[0]
if wardrobe is None:
    raise RuntimeError("Wardrobe collection could not be appended")
if not any(child == wardrobe for child in bpy.context.scene.collection.children):
    bpy.context.scene.collection.children.link(wardrobe)

def find_bone(parent, candidates):
    for name in candidates:
        if name in parent.data.bones and name in parent.pose.bones:
            return name
    raise RuntimeError("None of the expected rig bones exist: "+", ".join(candidates)+". Available: "+", ".join(b.name for b in parent.data.bones))

def preserve_parent(obj, parent, parent_type="OBJECT", bone_name=None):
    world=obj.matrix_world.copy()
    obj.parent=parent
    if parent_type=="BONE":
        if not bone_name or bone_name not in parent.data.bones:
            raise RuntimeError("Required attachment bone missing: "+str(bone_name))
        obj.parent_type="BONE"
        obj.parent_bone=bone_name
        obj.matrix_parent_inverse=(parent.matrix_world @ parent.pose.bones[bone_name].matrix).inverted()
    else:
        obj.parent_type="OBJECT"
        obj.parent_bone=""
        obj.matrix_parent_inverse=parent.matrix_world.inverted()
    obj.matrix_world=world

attached=[]
for obj in list(wardrobe.objects):
    active=bool(obj.get("arash_default_outfit_item",False))
    obj.hide_render=not active
    obj.hide_set(not active)
    if not active:
        continue
    world=obj.matrix_world.copy()
    if obj.type=="MESH":
        for modifier in obj.modifiers:
            if modifier.type=="ARMATURE":
                modifier.object=rig
        # Hair strands and shoes follow their dedicated bones; garments follow the rig object
        # and retain the weighted armature modifier copied from the body surface.
        if obj.get("asset_kind") in ("sneaker_pair_part","wearable_shoe_mesh"):
            bone_side="L" if obj.name.endswith("_L") or "_LACE_" in obj.name and obj.name.split("_LACE_",1)[1].startswith("L_") else "R"
            bone=find_bone(rig,["DEF-foot."+bone_side,"foot."+bone_side,"ORG-foot."+bone_side,"foot_fk."+bone_side,"foot_ik."+bone_side])
            preserve_parent(obj,rig,"BONE",bone)
        elif obj.get("asset_kind") in ("hairstyle_bundle","hairstyle_cap","head_fitted_scalp_mesh"):
            bone=find_bone(rig,["head","DEF-head","ORG-head","DEF-spine.006","spine.006"])
            preserve_parent(obj,rig,"BONE",bone)
        else:
            preserve_parent(obj,rig)
    elif obj.type=="CURVE":
        if "HAIR_" in obj.name or "ARASH_EYEBROW_" in obj.name:
            bone=find_bone(rig,["head","DEF-head","ORG-head","DEF-spine.006","spine.006"])
        else:
            bone_side="L" if obj.name.endswith("_L") else "R"
            bone=find_bone(rig,["DEF-foot."+bone_side,"foot."+bone_side,"ORG-foot."+bone_side,"foot_fk."+bone_side,"foot_ik."+bone_side])
        preserve_parent(obj,rig,"BONE",bone)
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active=obj
        bpy.ops.object.convert(target="MESH")
        obj=bpy.context.object
        obj.name=obj.name.replace("_Curve","_Mesh")
    else:
        continue
    obj["arash_export"]=True
    obj["arash_attached_to_existing_character"]=True
    obj["arash_default_outfit_item"]=True
    attached.append(obj.name)

required=("SNEAKER_06_White_Pink_UPPER_","SNEAKER_06_White_Pink_LACE_","HAIR_04_Ponytail_ScalpFit","HAIR_04_Ponytail_Groom")
missing=[prefix for prefix in required if not any(name.startswith(prefix) for name in attached)]
if missing:
    raise RuntimeError("Default hair/shoe assets incomplete; missing: "+", ".join(missing))
required_visible=("TEE_02_White","SKIRT_01_Denim_Aline","SNEAKER_06_White_Pink_UPPER_L","SNEAKER_06_White_Pink_UPPER_R")
missing_visible=[name for name in required_visible if bpy.data.objects.get(name) is None or bpy.data.objects[name].hide_render]
if missing_visible:
    raise RuntimeError("Selected modular outfit items missing or hidden: "+", ".join(missing_visible))

rig["arash_wardrobe_attached"]=True
rig["arash_wardrobe_selection"]="white short-sleeve tee; short denim skirt; white/pink sneakers; head-fitted scalp and ponytail prototype pending visual QA"
rig["arash_wardrobe_asset_count"]=len(attached)
bpy.ops.object.select_all(action="DESELECT")
rig.select_set(True)
bpy.context.view_layer.objects.active=rig
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath("ARASH_CHARACTER_RIG.blend"))
print("ARASH_WARDROBE_ATTACH_STATUS=prototype_attached")
print("ARASH_WARDROBE_ATTACHED_OBJECTS="+str(len(attached)))
print("ARASH_WARDROBE_ITEMS="+",".join(attached))
