# Export ARASH character and approved starter motion clips to GLB.
import bpy, os
rig=bpy.data.objects.get("ARASH_CHARACTER_RIG")
if rig is None or rig.type!="ARMATURE": raise RuntimeError("ARASH_CHARACTER_RIG not found")
expected={"ARASH_IDLE_LOOP","ARASH_WALK_LOOP","ARASH_RUN_LOOP","ARASH_TALK_LOOP","ARASH_DANCE_LOOP"}
tracks={t.name for t in rig.animation_data.nla_tracks} if rig.animation_data else set()
missing=expected-tracks
if missing: raise RuntimeError("Missing NLA animation tracks: "+", ".join(sorted(missing)))
for t in rig.animation_data.nla_tracks:t.mute=False
rig.animation_data.action=None
bpy.ops.object.select_all(action="DESELECT")
rig.select_set(True)
for obj in bpy.context.scene.objects:
    if obj.type!="MESH" or obj.get("arash_export",True) is False or obj.hide_get():
        continue
    armature_linked=any(mod.type=="ARMATURE" and mod.object==rig for mod in obj.modifiers)
    if obj.parent==rig or armature_linked:
        obj.select_set(True)
bpy.context.view_layer.objects.active=rig
out=os.path.abspath("ARASH_CHARACTER.glb")
if not hasattr(bpy.ops.export_scene,"gltf"):raise RuntimeError("glTF exporter unavailable")
props={p.identifier for p in bpy.ops.export_scene.gltf.get_rna_type().properties}
if "export_nla_strips" not in props:raise RuntimeError("NLA strip export unsupported")
bpy.ops.export_scene.gltf(filepath=out,export_format="GLB",use_selection=True,export_animations=True,export_nla_strips=True,export_anim_single_armature=True,export_skins=True,export_morph=True,export_apply=False)
if not os.path.isfile(out) or os.path.getsize(out)<1024:raise RuntimeError("Invalid GLB output")
print("ARASH GLB exported with wardrobe/hair and five NLA clips: "+out)
