#!/usr/bin/env python3
"""Create a closed synthetic humanoid-shaped test mesh for Blender CI only.

The workflow verifies the exported GLB exists before attempting import/rigging.
"""
import bpy, os
out=os.path.abspath(os.environ.get("ARASH_FIXTURE_PATH","/tmp/arash-ci-fixture.glb"))
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=32, location=(0,0,1))
body=bpy.context.object
body.name="CI_Humanoid_TestMesh"
body.scale=(0.38,0.22,1.0)
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
for poly in body.data.polygons: poly.use_smooth=True
bpy.ops.export_scene.gltf(filepath=out,export_format="GLB",use_selection=True)
print("ARASH_CI_FIXTURE="+out)
