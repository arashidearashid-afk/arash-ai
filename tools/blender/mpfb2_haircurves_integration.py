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

# Register MPFB2 through Blender's add-on manager, not by calling register()
# directly. Its register() function first registers MpfbPreferences; Blender then
# exposes the add-on in preferences.addons before importing UI services that call
# get_preference(). A direct mpfb.register() call bypasses that lifecycle and causes
# the headless CI error "The 'mpfb' addon does not exist".
if mpfb_src not in sys.path:
    sys.path.insert(0, mpfb_src)
# MPFB2 is a legacy add-on source checkout, not a Blender 4.2 extension
# package. Its LocationService asks extension_path_user() for a user config path;
# map that legacy request to Blender's regular CONFIG resource directory.
_original_extension_path_user = bpy.utils.extension_path_user
def _mpfb_legacy_user_path(package, *args, **kwargs):
    if package == "mpfb":
        return bpy.utils.user_resource("CONFIG", path="mpfb", create=True)
    return _original_extension_path_user(package, *args, **kwargs)
bpy.utils.extension_path_user = _mpfb_legacy_user_path
if "mpfb" in bpy.context.preferences.addons:
    bpy.ops.preferences.addon_disable(module="mpfb")
enable_result = bpy.ops.preferences.addon_enable(module="mpfb")
if "FINISHED" not in enable_result or "mpfb" not in bpy.context.preferences.addons:
    raise RuntimeError("Blender could not enable MPFB2 as an add-on: " + str(enable_result))
import mpfb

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

# Generate a Rigify human control rig when the bundled add-on is available.
# Keep the MPFB2 base rig as a fallback and report which rig was actually generated.
rigify_status = "unavailable"
rig = None
try:
    bpy.ops.preferences.addon_enable(module="rigify")
    bpy.ops.object.select_all(action="DESELECT")
    bpy.ops.object.armature_human_metarig_add()
    meta = bpy.context.object
    meta.name = "ARASH_RIGIFY_METARIG"
    bpy.ops.object.select_all(action="DESELECT")
    meta.select_set(True)
    bpy.context.view_layer.objects.active = meta
    bpy.ops.pose.rigify_generate()
    generated = next((o for o in bpy.context.scene.objects if o.type == "ARMATURE" and o.name != meta.name), None)
    if generated:
        rig = generated
        rig.name = "ARASH_RIGIFY_CONTROL_RIG"
        rigify_status = "generated"
        bpy.data.objects.remove(meta, do_unlink=True)
except Exception as exc:
    rigify_status = "failed: " + str(exc)[:300]

if rig is None:
    bpy.ops.object.select_all(action="DESELECT")
    body.select_set(True)
    bpy.context.view_layer.objects.active = body
    if not hasattr(bpy.ops.mpfb, "add_standard_rig"):
        raise RuntimeError("Neither Rigify nor MPFB2 standard-rig operator is available")
    rig_result = bpy.ops.mpfb.add_standard_rig()
    if "FINISHED" not in rig_result:
        raise RuntimeError("MPFB2 standard rig creation failed: " + str(rig_result))
    rig = body.find_armature()
    if not rig:
        rig = next((o for o in bpy.context.scene.objects if o.type == "ARMATURE"), None)
    if not rig:
        raise RuntimeError("MPFB2 did not produce an armature")
    rig.name = "ARASH_MPFB2_RIG"

# Blender Modeling tools are native bpy mesh/curve operators. Record availability
# and configure collision on the body for future garment fitting and cloth simulation.
modeling_available = hasattr(bpy.ops.mesh, "primitive_cube_add") and hasattr(bpy.ops.mesh, "primitive_uv_sphere_add")
body.modifiers.new("ARASH_BODY_CLOTH_COLLISION", "COLLISION")
body["arash_modeling_tools"] = "Blender native mesh, curve and sculpt operators"
body["arash_cloth_collision_enabled"] = True

# Configure Cloth simulation on any actual garment meshes already present in the scene.
# This test deliberately does not invent garments; absence is reported as pending.
garment_tokens = ("shirt", "top", "skirt", "pants", "dress", "coat", "garment", "shoe")
garments = [o for o in bpy.context.scene.objects if o.type == "MESH" and o != body and any(t in o.name.lower() for t in garment_tokens)]
cloth_configured = []
for garment in garments:
    cloth = garment.modifiers.get("ARASH_CLOTH_SIMULATION") or garment.modifiers.new("ARASH_CLOTH_SIMULATION", "CLOTH")
    if cloth.type == "CLOTH":
        cloth.settings.quality = 5
        cloth.settings.mass = 0.3
        cloth.collision_settings.use_collision = True
        cloth.collision_settings.distance_min = 0.015
        cloth_configured.append(garment.name)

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
    "rigify_status": rigify_status,
    "modeling_tools_available": modeling_available,
    "cloth_simulation_configured_for": cloth_configured,
    "cloth_simulation_status": "configured_on_existing_garments" if cloth_configured else "ready_but_no_garment_meshes_in_this_test",
    "status": "integration_smoke_test_passed_not_production_ready",
    "limitations": [
        "MPFB2 creates a human base and standard rig; this is not a Pixar-quality cartoon sculpt.",
        "Hair Curves guides are generated and saved, but still need scalp UV attachment, grooming, density, clumping, dynamics and visual review.",
        "This CI test uses MPFB2 inside Blender; importing from the separate MakeHuman desktop app requires that app's socket server to be running on the same machine.",
        "Cloth simulation is configured only when real garment meshes are present; this test does not create tailored clothes or shoes.",
        "Rigify generation is attempted; if it fails, MPFB2 standard rig is used and the report records the fallback.",
        "Blender Modeling is a native toolset, not a single automatic clothing/shoe generator."
    ]
}
with open("ARASH_MPFB2_HAIRCURVES_REPORT.json", "w", encoding="utf-8") as f:
    json.dump(report, f, ensure_ascii=False, indent=2)
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath("ARASH_MPFB2_HAIRCURVES.blend"))
print("ARASH_MPFB2_HAIRCURVES_REPORT=" + json.dumps(report, ensure_ascii=False))
