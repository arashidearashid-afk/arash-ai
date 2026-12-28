# ARASH experimental integration: MPFB2 (MakeHuman-compatible) + Blender Hair Curves.
# Run: blender --background --factory-startup --python mpfb2_haircurves_integration.py -- /path/to/mpfb2/src
import bpy, sys, os, json, math
from mathutils import Vector

args = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
mpfb_src = args[0] if args else os.environ.get("MPFB2_SRC")
if not mpfb_src or not os.path.isdir(os.path.join(mpfb_src, "mpfb")):
    raise RuntimeError("MPFB2 source directory missing; expected <repo>/src/mpfb")
if tuple(bpy.app.version) < (4, 2, 0):
    raise RuntimeError("MPFB2 integration requires Blender 4.2 or newer")

sys.path.insert(0, mpfb_src)
import mpfb
mpfb.register()

# Start with a clean scene and create a human using MPFB2's documented operator.
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
if not hasattr(bpy.ops.mpfb, "create_human"):
    raise RuntimeError("MPFB2 registered but mpfb.create_human operator is unavailable")
result = bpy.ops.mpfb.create_human()
if "FINISHED" not in result:
    raise RuntimeError("MPFB2 create_human did not finish: " + str(result))
if bpy.context.object and bpy.context.object.mode != "OBJECT":
    bpy.ops.object.mode_set(mode="OBJECT")

meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
if not meshes:
    raise RuntimeError("MPFB2 did not create a mesh character")
body = max(meshes, key=lambda o: len(o.data.vertices))
body.name = "ARASH_MPFB2_BODY"
body["arash_source"] = "MPFB2 MakeHuman-compatible Blender character creator"
body["arash_source_version"] = ".".join(map(str, mpfb.VERSION))

# Add the documented MPFB2 standard rig and verify a real armature is attached.
bpy.ops.object.select_all(action="DESELECT")
body.select_set(True)
bpy.context.view_layer.objects.active = body
if not hasattr(bpy.ops.mpfb, "add_standard_rig"):
    raise RuntimeError("MPFB2 standard-rig operator is unavailable")
rig_result = bpy.ops.mpfb.add_standard_rig()
if "FINISHED" not in rig_result:
    raise RuntimeError("MPFB2 standard rig creation failed: " + str(rig_result))
rig = body.find_armature()
if not rig:
    rig = next((o for o in bpy.context.scene.objects if o.type == "ARMATURE"), None)
if not rig:
    raise RuntimeError("MPFB2 did not produce an armature")
rig.name = "ARASH_MPFB2_RIG"

# Build actual Blender Hair Curves guides from upper-head vertices.
# These are starter guides, not a finished groom; the report explicitly says so.
verts = body.data.vertices
if len(verts) < 1000:
    raise RuntimeError("MPFB2 base mesh is unexpectedly sparse: " + str(len(verts)))
zs = [v.co.z for v in verts]
zmin, zmax = min(zs), max(zs)
height = zmax - zmin
if height <= 0:
    raise RuntimeError("Invalid MPFB2 body dimensions")
head_floor = zmax - height * 0.17
candidates = [v for v in verts if v.co.z >= head_floor]
if len(candidates) < 30:
    raise RuntimeError("Could not identify enough scalp vertices for Hair Curves guides")
# Deterministic sampling around the scalp, avoiding an excessively dense guide cloud.
stride = max(1, len(candidates) // 72)
roots = candidates[::stride][:72]
point_count = 8
hair_data = bpy.data.hair_curves.new("ARASH_HAIR_GUIDES_DATA")
hair_data.add_curves([point_count] * len(roots))
positions = []
radii = []
for v in roots:
    root = v.co.copy()
    normal = v.normal.copy()
    if normal.length < 1e-6:
        normal = Vector((0, 0, 1))
    normal.normalize()
    # Flow outward from scalp and gently down/back; final styling is a later groom stage.
    flow = (normal * 0.72 + Vector((0.0, 0.22, -0.18))).normalized()
    tangent = Vector((1.0, 0.0, 0.0))
    if abs(flow.dot(tangent)) > 0.9:
        tangent = Vector((0.0, 1.0, 0.0))
    bend = flow.cross(tangent).normalized()
    length = height * 0.105
    for j in range(point_count):
        t = j / (point_count - 1)
        p = root + flow * (length * t) + bend * (length * 0.12 * t * t)
        positions.extend((p.x, p.y, p.z))
        radii.append(0.008 * (1.0 - 0.82 * t))
pos_attr = hair_data.attributes.get("position")
if pos_attr is None:
    raise RuntimeError("Blender Hair Curves position attribute is unavailable")
pos_attr.data.foreach_set("vector", positions)
radius_attr = hair_data.attributes.get("radius")
if radius_attr is None:
    radius_attr = hair_data.attributes.new("radius", "FLOAT", "POINT")
radius_attr.data.foreach_set("value", radii)
hair_obj = bpy.data.objects.new("ARASH_HAIR_CURVES_GUIDES", hair_data)
bpy.context.scene.collection.objects.link(hair_obj)
hair_obj.parent = rig
hair_obj["arash_hair_system"] = "Blender Hair Curves"
hair_obj["arash_guide_count"] = len(roots)
hair_obj["arash_groom_status"] = "starter_guides_need_surface_attachment_and_artist_groom"

# Produce a compact evidence report and a reviewable .blend file.
report = {
    "engine": "ARASH MPFB2 + Hair Curves integration prototype",
    "blender_version": bpy.app.version_string,
    "mpfb2_version": list(mpfb.VERSION),
    "body_object": body.name,
    "body_vertices": len(body.data.vertices),
    "rig_object": rig.name,
    "rig_bones": len(rig.data.bones),
    "hair_object": hair_obj.name,
    "hair_object_type": hair_obj.type,
    "hair_guides": len(roots),
    "hair_points_per_guide": point_count,
    "status": "integration_smoke_test_passed_not_production_ready",
    "limitations": [
        "MPFB2 creates a human base and standard rig; this is not a Pixar-quality cartoon sculpt.",
        "Hair Curves guides are generated and saved, but still need scalp UV attachment, grooming, density, clumping, dynamics and visual review.",
        "This CI test uses MPFB2 inside Blender; importing from the separate MakeHuman desktop app requires that app's socket server to be running on the same machine.",
        "Clothing, footwear, facial animation and cinematic motion are not validated by this integration test."
    ]
}
with open("ARASH_MPFB2_HAIRCURVES_REPORT.json", "w", encoding="utf-8") as f:
    json.dump(report, f, ensure_ascii=False, indent=2)
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath("ARASH_MPFB2_HAIRCURVES.blend"))
print("ARASH_MPFB2_HAIRCURVES_REPORT=" + json.dumps(report, ensure_ascii=False))
