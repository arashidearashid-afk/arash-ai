# ARASH ANIMATION — export the character and all NLA animation clips to GLB.
# Run after create_character.py, setup_ik_controls.py and create_motion_library.py.

import bpy
import os

rig = bpy.data.objects.get("ARASH_CHARACTER_RIG")
if rig is None or rig.type != "ARMATURE":
    raise RuntimeError("ARASH_CHARACTER_RIG not found.")

# Require the complete five-clip library instead of silently exporting one pose.
expected = {
    "ARASH_IDLE_LOOP",
    "ARASH_WALK_LOOP",
    "ARASH_RUN_LOOP",
    "ARASH_TALK_LOOP",
    "ARASH_DANCE_LOOP",
}
tracks = {track.name for track in rig.animation_data.nla_tracks} if rig.animation_data else set()
missing = expected - tracks
if missing:
    raise RuntimeError("Missing NLA animation tracks: " + ", ".join(sorted(missing)))

# Keep all clips enabled and export only the rig and its modular mesh parts.
for track in rig.animation_data.nla_tracks:
    track.mute = False
rig.animation_data.action = None

bpy.ops.object.select_all(action="DESELECT")
rig.select_set(True)
for obj in bpy.context.scene.objects:
    if obj.type == "MESH" and obj.parent == rig:
        obj.select_set(True)

bpy.context.view_layer.objects.active = rig
output_path = os.path.abspath("ARASH_CHARACTER.glb")

if not hasattr(bpy.ops.export_scene, "gltf"):
    raise RuntimeError("glTF exporter is unavailable. Enable Blender's glTF 2.0 exporter.")

# Use Blender's installed exporter options; fail clearly if NLA export is absent.
available = {prop.identifier for prop in bpy.ops.export_scene.gltf.get_rna_type().properties}
if "export_nla_strips" not in available:
    raise RuntimeError("This glTF exporter does not support NLA strip animation export.")

bpy.ops.export_scene.gltf(
    filepath=output_path,
    export_format="GLB",
    use_selection=True,
    export_animations=True,
    export_nla_strips=True,
    export_anim_single_armature=True,
    export_skins=True,
    export_morph=True,
    export_apply=False,
)
if not os.path.isfile(output_path) or os.path.getsize(output_path) < 1024:
    raise RuntimeError("GLB export did not create a valid output file.")

print("ARASH GLB exported with five NLA animation clips: " + output_path)
