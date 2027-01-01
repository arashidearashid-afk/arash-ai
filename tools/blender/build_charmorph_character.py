import bpy, os, sys, math
from mathutils import Vector

args=sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
addon_dir=args[0] if args else ""
data_dir=args[1] if len(args)>1 else ""
if addon_dir: bpy.utils.system_resource  # keep path explicit in workflow
# Install CharMorph in Blender's user add-on directory and point it to its database.
if addon_dir:
    addon_parent=os.path.dirname(os.path.abspath(addon_dir))
    if addon_parent not in sys.path: sys.path.insert(0, addon_parent)
os.environ["CHARMORPH_DATA_DIR"]=data_dir
try:
    bpy.ops.preferences.addon_enable(module="CharMorph")
except Exception:
    import CharMorph
    CharMorph.register()

from CharMorph.lib.charlib import library
library.load()
if "antonia" not in library.chars:
    raise RuntimeError("CharMorph database missing CC-BY Antonia base; refusing MakeHuman fallback.")

# Remove default scene, import the CC-BY Antonia polygon character with morphs and expressions.
bpy.ops.object.select_all(action="SELECT"); bpy.ops.object.delete(use_global=False)
wm=bpy.context.window_manager
ui=wm.charmorph_ui
ui.base_model="antonia"
ui.use_sk=True
ui.import_morphs=True
ui.import_expressions=True
ui.material_local=True
ui.tex_downscale="2K"
res=bpy.ops.charmorph.import_char()
if "FINISHED" not in res:
    raise RuntimeError("CharMorph Antonia import failed.")
human=ui.fitting_char
if not human or human.type!="MESH":
    human=next((o for o in bpy.context.scene.objects if o.type=="MESH"),None)
if not human: raise RuntimeError("CharMorph did not produce a character mesh.")
human.name="ARASH_CONTINUOUS_HUMAN_BODY"
human["arash_source"]="CharMorph Antonia Polygon"
human["arash_license"]="CC-BY 3.0; Olaf Delgado-Friedrichs and contributors"
human["arash_mesh_type"]="CharMorph polygon character; not MakeHuman/MPFB"

# Generate CharMorph's own Rigify rig with full face rig.
# Blender 4.2 background factory-startup does not enable add-ons automatically.
# Enable the bundled Rigify core add-on explicitly before CharMorph rig generation.
try:
    bpy.ops.preferences.addon_enable(module="rigify")
except Exception as exc:
    raise RuntimeError("Could not enable Blender Rigify add-on: " + str(exc))
if "rigify" not in bpy.context.preferences.addons:
    raise RuntimeError("Rigify did not register in Blender preferences; refusing a metarig-only character.")
try:
    import rigify
except Exception as exc:
    raise RuntimeError("Rigify module is unavailable after enabling: " + str(exc))

ui.rig="rigify"
bpy.context.view_layer.objects.active=human
human.select_set(True)
res=bpy.ops.charmorph.rig()
if "FINISHED" not in res:
    raise RuntimeError("CharMorph Rigify generation failed.")
rig=human.find_armature()
if not rig:
    rig=next((o for o in bpy.data.objects if o.type=="ARMATURE"),None)
if not rig: raise RuntimeError("CharMorph generated no armature.")
rig.name="ARASH_CHARACTER_RIG"
rig.data.name="ARASH_CHARMORPH_RIGIFY"
human.parent=rig
rig["arash_topology_validated"]=False
rig["arash_deformation_tests_passed"]=False
rig["arash_facial_expression_tests_passed"]=False
rig["arash_hand_articulation_tests_passed"]=False
rig["arash_cinematic_review_passed"]=False
rig["arash_required_face_hair_assets_present"]=True
rig["arash_loaded_asset_types"]="CharMorph Antonia face, eyes, hair system"

# Preserve expression shape keys supplied by CharMorph; do not fake facial controls.
shape_keys=human.data.shape_keys
if not shape_keys or len(shape_keys.key_blocks)<5:
    raise RuntimeError("Antonia facial expression morphs were not imported.")

# Create basic loop actions on real Rigify controls; production still requires motion QA.
pb=rig.pose.bones
for b in pb: b.rotation_mode="XYZ"
def find(*names):
    return next((n for n in names if n in pb),None)
def make_action(name, frames, bone_name, axis=1, amount=.08):
    if not bone_name: return
    ad=rig.animation_data_create()
    act=bpy.data.actions.new(name); ad.action=act
    bone=pb[bone_name]
    for f,v in frames:
        rot=list(bone.rotation_euler); rot[axis]=v; bone.rotation_euler=rot
        bone.keyframe_insert("rotation_euler",frame=f)
    for fc in act.fcurves:
        for kp in fc.keyframe_points: kp.interpolation="BEZIER"; kp.handle_left_type="AUTO"; kp.handle_right_type="AUTO"
        fc.modifiers.new("CYCLES")
    ad.action=None
    tr=ad.nla_tracks.new(); tr.name=name; tr.strips.new(name,1,act)
head=find("head","DEF-head","ORG-head")
spine=find("spine","DEF-spine","ORG-spine")
make_action("ARASH_IDLE_LOOP",[(1,0),(24,.025),(48,0)],spine,0)
make_action("ARASH_TALK_LOOP",[(1,0),(12,.04),(24,0),(36,-.04),(48,0)],head,1)
make_action("ARASH_WALK_LOOP",[(1,0),(12,.10),(24,0),(36,-.10),(48,0)],spine,0)

# Add full-body prototype cycles so the exported GLB has the five declared clips.
# These are functional starter motions, not artist-approved production animation.
def make_motion_action(name, channels):
    resolved=[]
    for candidates, axis, amplitude, phase in channels:
        bone_name=find(*candidates)
        if bone_name:
            resolved.append((bone_name,axis,amplitude,phase))
    if len(resolved)<2:
        raise RuntimeError(name + " could not find enough Rigify body controls: " +
                           ", ".join(",".join(c[0]) for c in channels))
    ad=rig.animation_data_create()
    act=bpy.data.actions.new(name)
    ad.action=act
    frames=[(1,0.0),(13,1.0),(25,0.0),(37,-1.0),(49,0.0)]
    for bone_name,axis,amplitude,phase in resolved:
        bone=pb[bone_name]
        base=list(bone.rotation_euler)
        for frame,value in frames:
            rot=list(base)
            rot[axis]=base[axis]+amplitude*math.sin(value*math.pi/2+phase)
            bone.rotation_euler=rot
            bone.keyframe_insert("rotation_euler",frame=frame,group=bone_name)
    for fc in act.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation="BEZIER"
            kp.handle_left_type="AUTO"
            kp.handle_right_type="AUTO"
        fc.modifiers.new("CYCLES")
    ad.action=None
    track=ad.nla_tracks.new()
    track.name=name
    track.strips.new(name,1,act)

left_arm=find("upper_arm_fk.L","upper_arm.L","DEF-upper_arm.L")
right_arm=find("upper_arm_fk.R","upper_arm.R","DEF-upper_arm.R")
left_thigh=find("thigh_fk.L","thigh.L","DEF-thigh.L")
right_thigh=find("thigh_fk.R","thigh.R","DEF-thigh.R")
left_shin=find("shin_fk.L","shin.L","DEF-shin.L")
right_shin=find("shin_fk.R","shin.R","DEF-shin.R")

make_motion_action("ARASH_RUN_LOOP",[
    (("spine","spine.001","DEF-spine"),1,.10,0),
    (("head","DEF-head","ORG-head"),1,.035,0),
    (("upper_arm_fk.L","upper_arm.L","DEF-upper_arm.L"),1,.62,0),
    (("upper_arm_fk.R","upper_arm.R","DEF-upper_arm.R"),1,.62,math.pi),
    (("thigh_fk.L","thigh.L","DEF-thigh.L"),0,.72,0),
    (("thigh_fk.R","thigh.R","DEF-thigh.R"),0,.72,math.pi),
    (("shin_fk.L","shin.L","DEF-shin.L"),0,.38,math.pi/2),
    (("shin_fk.R","shin.R","DEF-shin.R"),0,.38,-math.pi/2),
])
make_motion_action("ARASH_DANCE_LOOP",[
    (("spine","spine.001","DEF-spine"),1,.20,0),
    (("head","DEF-head","ORG-head"),2,.10,0),
    (("upper_arm_fk.L","upper_arm.L","DEF-upper_arm.L"),2,.75,0),
    (("upper_arm_fk.R","upper_arm.R","DEF-upper_arm.R"),2,.75,math.pi),
    (("thigh_fk.L","thigh.L","DEF-thigh.L"),1,.18,0),
    (("thigh_fk.R","thigh.R","DEF-thigh.R"),1,.18,math.pi),
])

# Additional selectable starter clips inspired by the Meshy motion-library categories.
# These are procedural blocking passes; contact, balance and foot sliding still need QA.
make_motion_action("ARASH_ALERT_LOOP",[
    (("spine","spine.001","DEF-spine"),0,.045,0),
    (("head","DEF-head","ORG-head"),1,.10,0),
    (("upper_arm_fk.L","upper_arm.L","DEF-upper_arm.L"),2,.22,0),
    (("upper_arm_fk.R","upper_arm.R","DEF-upper_arm.R"),2,.22,math.pi),
])
make_motion_action("ARASH_APPROVAL_LOOP",[
    (("spine","spine.001","DEF-spine"),0,.035,0),
    (("head","DEF-head","ORG-head"),1,.045,0),
    (("upper_arm_fk.R","upper_arm.R","DEF-upper_arm.R"),2,.48,0),
    (("forearm_fk.R","forearm.R","DEF-forearm.R"),0,.35,0),
])
make_motion_action("ARASH_ATTACK_LOOP",[
    (("spine","spine.001","DEF-spine"),1,.24,0),
    (("head","DEF-head","ORG-head"),1,.08,0),
    (("upper_arm_fk.L","upper_arm.L","DEF-upper_arm.L"),2,.72,0),
    (("upper_arm_fk.R","upper_arm.R","DEF-upper_arm.R"),2,.72,math.pi),
    (("thigh_fk.L","thigh.L","DEF-thigh.L"),0,.34,0),
    (("thigh_fk.R","thigh.R","DEF-thigh.R"),0,.34,math.pi),
])
make_motion_action("ARASH_BREAKDANCE_LOOP",[
    (("spine","spine.001","DEF-spine"),0,.32,0),
    (("head","DEF-head","ORG-head"),1,.18,0),
    (("upper_arm_fk.L","upper_arm.L","DEF-upper_arm.L"),2,1.05,0),
    (("upper_arm_fk.R","upper_arm.R","DEF-upper_arm.R"),2,1.05,math.pi),
    (("thigh_fk.L","thigh.L","DEF-thigh.L"),1,.62,0),
    (("thigh_fk.R","thigh.R","DEF-thigh.R"),1,.62,math.pi),
    (("shin_fk.L","shin.L","DEF-shin.L"),0,.42,0),
    (("shin_fk.R","shin.R","DEF-shin.R"),0,.42,math.pi),
])

# Studio render setup and full-body camera.
scene=bpy.context.scene
scene.render.engine="BLENDER_EEVEE_NEXT"
scene.render.resolution_x=720; scene.render.resolution_y=1280; scene.render.resolution_percentage=100
scene.render.fps=24; scene.frame_start=1; scene.frame_end=48
scene.view_settings.view_transform="AgX"
world=scene.world or bpy.data.worlds.new("ARASH_WORLD"); scene.world=world; world.use_nodes=True
world.node_tree.nodes["Background"].inputs["Color"].default_value=(.16,.19,.25,1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value=.65
target=bpy.data.objects.new("ARASH_CAMERA_TARGET",None); scene.collection.objects.link(target); target.location=(0,0,1.0)
cd=bpy.data.cameras.new("ARASH_CINEMA_CAMERA_DATA"); cam=bpy.data.objects.new("ARASH_CINEMA_CAMERA",cd); scene.collection.objects.link(cam)
cam.location=(2.8,-6.8,2.2); cd.type="ORTHO"; cd.ortho_scale=2.65
cam.rotation_euler=(Vector(target.location)-cam.location).to_track_quat("-Z","Y").to_euler(); scene.camera=cam
for name,loc,power,color in [("ARASH_KEY",(-3,-4,4),950,(1,.82,.68)),("ARASH_FILL",(3,-3,2.5),500,(.7,.82,1)),("ARASH_RIM",(2,2,3.8),1100,(.55,.72,1))]:
    ld=bpy.data.lights.new(name,"AREA"); ld.energy=power; ld.color=color; ld.shape="DISK"; ld.size=4
    lo=bpy.data.objects.new(name,ld); scene.collection.objects.link(lo); lo.location=loc
    lo.rotation_euler=(Vector((0,0,1.1))-lo.location).to_track_quat("-Z","Y").to_euler()
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath("ARASH_CHARACTER_RIG.blend"))
print("ARASH_CHARMORPH_BUILD=SUCCESS")
