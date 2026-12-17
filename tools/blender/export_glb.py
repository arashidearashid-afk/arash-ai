# Export the current ARASH character scene to glTF binary (.glb).
# Run after creating the rig and optional IK/motion library:
# blender --background ARASH_CHARACTER_RIG.blend --python tools/blender/export_glb.py
#
# Exports meshes, armature, materials and the currently active action.
# For a multi-animation GLB, arrange actions as NLA tracks before export.

import bpy
import os

rig = bpy.data.objects.get("ARASH_CHARACTER_RIG")
if rig is None:
    raise RuntimeError("ARASH_CHARACTER_RIG not found.")

# Select only the character armature and its mesh modules; omit camera/lights.
bpy.ops.object.select_all(action="DESELECT")
rig.select_set(True)
for obj in bpy.context.scene.objects:
    if obj.type == "MESH" and (obj.parent == rig or obj.parent_type == "BONE"):
        obj.select_set(True)

bpy.context.view_layer.objects.active = rig
output_path = os.path.abspath("//ARASH_CHARACTER.glb")

if not hasattr(bpy.ops.export_scene, "gltf"):
    raise RuntimeError("glTF exporter is unavailable. Enable Blender's glTF 2.0 exporter.")

bpy.ops.export_scene.gltf(
    filepath=output_path,
    export_format="GLB",
    use_selection=True,
    export_animations=True,
    export_skins=True,
    export_morph=True,
    export_apply=False,
)
print("ARASH GLB exported to: " + output_path)
