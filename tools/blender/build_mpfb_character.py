# ARASH AI — MakeHuman/MPFB character pipeline for Blender 4.2
# Builds a real continuous human base mesh, applies CC0 skin/clothing assets when found,
# creates a deforming humanoid rig and authored looping motion actions.
import bpy, sys, os, glob, math, importlib
from mathutils import Vector

args=sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
addon_root=args[0] if len(args)>0 else ""
assets_root=args[1] if len(args)>1 else ""
if addon_root and addon_root not in sys.path: sys.path.insert(0,addon_root)
bpy.ops.object.select_all(action="SELECT"); bpy.ops.object.delete(use_global=False)

# MPFB2 currently calls extension_path_user() even when loaded as a legacy add-on.
# Blender 4.2 rejects the plain package name in that API, so provide its user config path.
_original_extension_path_user = bpy.utils.extension_path_user
bpy.utils.extension_path_user = lambda package: os.path.join(bpy.utils.user_resource("CONFIG"), "mpfb")

# Enable MPFB installed from its official community add-on archive.
try:
    bpy.ops.preferences.addon_enable(module="mpfb")
except Exception:
    import mpfb
    if hasattr(mpfb,"register"): mpfb.register()
base=next((m for m in list(sys.modules) if m.endswith(".mpfb") or m=="mpfb"),None)
if not base: raise RuntimeError("MPFB add-on failed to load; refusing to fall back to primitive mannequin.")
HumanService=importlib.import_module(base+".services.humanservice").HumanService
TargetService=importlib.import_module(base+".services.targetservice").TargetService

macro=TargetService.get_default_macro_info_dict()
# Stylized young adult female base; proportions remain human and mesh remains continuous.
macro["gender"]=0.0
macro["age"]=0.24
macro["muscle"]=0.34
macro["weight"]=0.43
macro["height"]=0.53
macro["proportions"]=0.55
human=HumanService.create_human(macro_detail_dict=macro)
if human is None or human.type!="MESH" or len(human.data.vertices)<5000:
    raise RuntimeError("MPFB did not create a sufficiently detailed continuous human mesh.")

# Register the downloaded CC0 asset pack as an MPFB data root. MPFB does not
# recursively scan arbitrary download folders unless they are registered here.
from mpfb.services.assetservice import AssetService
original_roots = AssetService.get_available_data_roots
extra_roots = []
if assets_root and os.path.isdir(assets_root):
    for walk_root, dirs, files in os.walk(assets_root):
        if any(os.path.isdir(os.path.join(walk_root, section)) for section in
               ("clothes","skins","hair","eyes","eyebrows","eyelashes","teeth","tongue")):
            extra_roots.append(walk_root)
            dirs[:] = [d for d in dirs if d not in ("clothes","skins","hair","eyes","eyebrows","eyelashes","teeth","tongue")]
AssetService.get_available_data_roots = staticmethod(
    lambda: list(dict.fromkeys(original_roots() + extra_roots))
)
AssetService.update_all_asset_lists()
print("ARASH_ASSET_ROOTS", AssetService.get_available_data_roots())

def asset_path(filename, section):
    # First ask MPFB's index. Its asset_subdir lookup can miss nested hair folders,
    # so fall back to an exact filename search inside the downloaded CC0 library.
    path = AssetService.find_asset_absolute_path(filename, asset_subdir=section)
    if not path and assets_root and os.path.isdir(assets_root):
        candidates = []
        wanted_section = section.split("/")[0].lower()
        for walk_root, dirs, files in os.walk(assets_root):
            if filename in files:
                rel = os.path.relpath(walk_root, assets_root).lower()
                if wanted_section in rel or wanted_section == "clothes":
                    candidates.append(os.path.join(walk_root, filename))
        if candidates:
            path = sorted(candidates, key=lambda p: (len(p), p))[0]
            print("ARASH_ASSET_FOUND_BY_RECURSIVE_FALLBACK", section, filename, path)
    if path:
        print("ARASH_ASSET_FOUND", section, filename, path)
    else:
        print("ARASH_ASSET_MISSING", section, filename)
    return path

# The rig must exist BEFORE loading clothes/hair so MPFB can bind them to it.
HumanService.add_builtin_rig(human,"game_engine")
rig=next((o for o in bpy.data.objects if o.type=="ARMATURE"),None)
if rig is None: raise RuntimeError("MPFB human rig was not created.")
rig.name="ARASH_CHARACTER_RIG"
rig.data.name="ARASH_MPFB_HUMANOID_SKELETON"
human.name="ARASH_CONTINUOUS_HUMAN_BODY"

skin_file = asset_path("toigo_light_skin_female_freckles.mhmat", "skins")
if not skin_file:
    raise RuntimeError("Required natural female skin material is missing; refusing white/untextured character.")
HumanService.set_character_skin(skin_file,human,skin_type="GAMEENGINE")
print("ARASH_SKIN_APPLIED", os.path.basename(skin_file))

# Load actual MPFB-fitted accessories and garments, using its documented service API.
# Pick complete fitted assets from the registered library; never replace missing
# assets with disconnected primitive geometry.
asset_specs = [
    ("eyes", "high-poly.mhclo", "Eyes"),
    ("eyebrows", "eyebrow001.mhclo", "Eyebrows"),
    ("eyelashes", "eyelashes01.mhclo", "Eyelashes"),
    ("teeth", "teeth_base.mhclo", "Teeth"),
    ("clothes", "joepal_crude_t-shirt_female.mhclo", "Clothes"),
    ("clothes", "toigo_tiered_mini_skirt.mhclo", "Clothes"),
    ("clothes", "shoes02.mhclo", "Clothes"),
    ("hair/ponytail01", "ponytail01.mhclo", "Hair"),
]
loaded_assets = []
loaded_asset_types = set()
for section, filename, asset_type in asset_specs:
    path = asset_path(filename, section)
    if not path:
        continue
    try:
        obj = HumanService.add_mhclo_asset(
            path, human, asset_type=asset_type, material_type="GAMEENGINE",
            subdiv_levels=1, set_up_rigging=True, interpolate_weights=True,
            import_subrig=False, import_weights=True
        )
        if obj:
            loaded_assets.append(obj.name)
            loaded_asset_types.add(asset_type)
            print("ARASH_ASSET_LOADED", asset_type, obj.name, len(obj.data.vertices))
    except Exception as exc:
        print("ARASH_ASSET_LOAD_FAILED", asset_type, filename, repr(exc))
print("ARASH_LOADED_ASSETS", loaded_assets)

# Art direction: make the outfit colors intentional and readable in the GLB.
# These are local procedural materials; no external image service or paid asset is used.
def arash_material(name, color, roughness=0.72):
    mat=bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.diffuse_color=(*color,1.0)
    mat.use_nodes=True
    bs=mat.node_tree.nodes.get("Principled BSDF")
    if bs:
        bs.inputs["Base Color"].default_value=(*color,1.0)
        bs.inputs["Roughness"].default_value=roughness
    return mat

shirt_mat=arash_material("ARASH_SUNFLOWER_YELLOW_SHIRT",(0.95,0.66,0.035))
skirt_mat=arash_material("ARASH_BLUE_PLAID_SKIRT_BASE",(0.045,0.16,0.42))
# A woven blue/sky-blue checker gives the skirt a visible plaid-like pattern.
nodes=skirt_mat.node_tree.nodes; links=skirt_mat.node_tree.links
tex=nodes.new("ShaderNodeTexChecker"); tex.inputs["Color1"].default_value=(0.025,0.09,0.28,1)
tex.inputs["Color2"].default_value=(0.22,0.48,0.82,1); tex.inputs["Scale"].default_value=34
coord=nodes.new("ShaderNodeTexCoord")
links.new(coord.outputs["Generated"],tex.inputs["Vector"])
links.new(tex.outputs["Color"],nodes.get("Principled BSDF").inputs["Base Color"])
shoe_white=arash_material("ARASH_SNEAKER_WHITE",(0.92,0.92,0.88))
shoe_pink=arash_material("ARASH_SNEAKER_PINK_ACCENT",(0.95,0.24,0.48))
# Resolve the exact MPFB-returned object names rather than relying on a global
# scene scan; MPFB may link fitted assets through nested collections.
def assign_material_to_loaded_asset(fragment, materials, label):
    matches=[]
    for object_name in loaded_assets:
        if fragment in object_name.lower():
            obj=bpy.data.objects.get(object_name)
            if obj and obj.type=="MESH":
                obj.data.materials.clear()
                for material in materials:
                    obj.data.materials.append(material)
                matches.append(obj)
                print("ARASH_MATERIAL_ASSIGNED",label,obj.name,"slots",len(obj.data.materials))
    if not matches:
        raise RuntimeError("Could not apply required outfit material to loaded asset: "+label+" / "+fragment)
    return matches

assign_material_to_loaded_asset("t-shirt_female",[shirt_mat],"yellow shirt")
skirt_objects=assign_material_to_loaded_asset("toigo_tiered_mini_skirt",[skirt_mat],"blue plaid pleated skirt")
for obj in skirt_objects:
    if not any(m.type=="SOLIDIFY" for m in obj.modifiers):
        solid=obj.modifiers.new("ARASH_SKIRT_LINING_THICKNESS","SOLIDIFY")
        solid.thickness=0.008
        solid.offset=0.0
    if not any(m.type=="SUBSURF" for m in obj.modifiers):
        smooth=obj.modifiers.new("ARASH_SKIRT_SOFT_FINISH","SUBSURF")
        smooth.levels=1
        smooth.render_levels=1
shoe_objects=assign_material_to_loaded_asset("shoes02",[shoe_white,shoe_pink],"white/pink sneakers")
for obj in shoe_objects:
    zs=[v.co.z for v in obj.data.vertices]
    zmin=min(zs); zmax=max(zs); cutoff=zmin+(zmax-zmin)*0.20
    for poly in obj.data.polygons:
        if poly.center.z<=cutoff: poly.material_index=1
    print("ARASH_SHOE_MATERIAL_SPLIT",obj.name,"pink_polygons",sum(1 for p in obj.data.polygons if p.material_index==1))


rig["arash_loaded_asset_types"] = ",".join(sorted(loaded_asset_types))
rig["arash_required_face_hair_assets_present"] = {"Eyes", "Eyebrows", "Eyelashes", "Hair"}.issubset(loaded_asset_types)
missing_required_types = sorted({"Eyes", "Eyebrows", "Eyelashes", "Hair"} - loaded_asset_types)
if missing_required_types:
    raise RuntimeError("Required face/hair assets missing; refusing bald or blank-face render: " + ", ".join(missing_required_types))
if len(human.data.vertices)<5000: raise RuntimeError("Human mesh vertex count below quality floor.")
human["arash_source"]="MPFB2 / MakeHuman Community"
human["arash_mesh_type"]="continuous_human_base_mesh"
human["arash_license"]="MPFB GPL; bundled MakeHuman system assets CC0"
rig["arash_topology_validated"]=False
rig["arash_deformation_tests_passed"]=False
rig["arash_facial_expression_tests_passed"]=False
rig["arash_hand_articulation_tests_passed"]=False
rig["arash_cinematic_review_passed"]=False

# Bake body proportions into base geometry; keep any facial morphs that are later authored.
if human.data.shape_keys:
    mix=human.shape_key_add(name="_ARASH_BAKE_MACRO",from_mix=True)
    coords=[v.co.copy() for v in mix.data]
    bpy.context.view_layer.objects.active=human
    bpy.ops.object.shape_key_remove(all=True)
    for i,co in enumerate(coords): human.data.vertices[i].co=co

# Build five loopable clips on the actual MakeHuman skeleton.
pb=rig.pose.bones
for b in pb: b.rotation_mode="XYZ"
def findbone(*names):
    for n in names:
        if n in pb: return n
    return None
thL=findbone("thigh_l","upperleg_l","upper_leg.L")
thR=findbone("thigh_r","upperleg_r","upper_leg.R")
calL=findbone("calf_l","lowerleg_l","lower_leg.L")
calR=findbone("calf_r","lowerleg_r","lower_leg.R")
armL=findbone("upperarm_l","upper_arm.L")
armR=findbone("upperarm_r","upper_arm.R")
spine=findbone("spine_02","spine_01","spine")
head=findbone("head")
foreL=findbone("lowerarm_l","forearm.L")
foreR=findbone("lowerarm_r","forearm.R")
def action(name, frames, pose_fn):
    ad=rig.animation_data_create()
    act=bpy.data.actions.new(name); ad.action=act
    for b in pb: b.rotation_euler=(0,0,0)
    for frame,phase in frames:
        pose_fn(frame,phase)
    for fc in act.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation="BEZIER"; kp.handle_left_type="AUTO"; kp.handle_right_type="AUTO"
        fc.modifiers.new("CYCLES")
    ad.action=None
    track=ad.nla_tracks.new(); track.name=name
    strip=track.strips.new(name,1,act); strip.blend_type="REPLACE"
    return act
def key(bn,frame,rot):
    if bn:
        pb[bn].rotation_euler=rot
        pb[bn].keyframe_insert("rotation_euler",frame=frame)
def cyclic_pose(kind,frame,phase):
    s=math.sin(phase); c=math.cos(phase)
    if kind=="walk":
        key(thL,frame,(0,.38*s,0)); key(thR,frame,(0,-.38*s,0))
        key(calL,frame,(0,-.42*max(0,c),0)); key(calR,frame,(0,-.42*max(0,-c),0))
        key(armL,frame,(0,-.22*s,0)); key(armR,frame,(0,.22*s,0))
        key(spine,frame,(.018*math.sin(phase*2),0,0))
        key(head,frame,(0,.015*math.sin(phase*2),0))
    elif kind=="run":
        key(thL,frame,(0,.66*s,0)); key(thR,frame,(0,-.66*s,0))
        key(calL,frame,(0,-.72*max(0,c),0)); key(calR,frame,(0,-.72*max(0,-c),0))
        key(armL,frame,(0,-.55*s,0)); key(armR,frame,(0,.55*s,0))
        key(spine,frame,(.10,0,0))
    elif kind=="talk":
        key(head,frame,(.025*s,.025*math.sin(phase*.5),0))
        key(spine,frame,(.015*s,0,0))
        key(armL,frame,(0,.10+.13*max(0,s),0))
        key(foreL,frame,(0,-.18*max(0,s),0))
    elif kind=="dance":
        key(spine,frame,(.12*s,.12*math.sin(phase*2),0))
        key(head,frame,(.06*math.sin(phase*2),-.05*s,0))
        key(armL,frame,(0,.72+.2*s,0)); key(armR,frame,(0,-.72-.2*s,0))
        key(foreL,frame,(0,-.4+.2*math.sin(phase*2),0))
        key(foreR,frame,(0,.4-.2*math.sin(phase*2),0))
        key(thL,frame,(0,.25*s,0)); key(thR,frame,(0,-.25*s,0))
for nm,count in [("ARASH_WALK_LOOP",25),("ARASH_RUN_LOOP",19),("ARASH_TALK_LOOP",49),("ARASH_DANCE_LOOP",49)]:
    kind=nm.split("_")[1].lower()
    frames=[(f,(f-1)/(count-1)*2*math.pi) for f in range(1,count+1,2)]
    if frames[-1][0]!=count: frames.append((count,2*math.pi))
    action(nm,frames,lambda f,p,k=kind:cyclic_pose(k,f,p))
# Idle is a subtle breathing cycle.
action("ARASH_IDLE_LOOP",[(1,0),(24,math.pi),(48,2*math.pi)],
       lambda f,p:(key(spine,f,(.018*math.sin(p),0,0)),key(head,f,(.01*math.sin(p),0,0))))


# ARASH neutral presentation pose: front-facing, arms visible beside the torso,
# hands slightly forward, and legs separated for a clean full-body review.
# This is an editable NLA pose layer; it does not destructively alter the mesh.
def add_presentation_pose():
    pose_action=bpy.data.actions.new("ARASH_PRESENTATION_STAND")
    ad=rig.animation_data_create()
    ad.action=pose_action
    for bn in (armL,armR,foreL,foreR,thL,thR,calL,calR):
        if not bn: continue
        bone=pb[bn]
        bone.rotation_mode="XYZ"
        bone.rotation_euler=(0.0,0.0,0.0)
    # Shoulder swing brings both arms slightly toward the front plane;
    # small outward rotation keeps elbows and hands from disappearing behind hips.
    for bn,sign in ((armL,-1.0),(armR,1.0)):
        if bn:
            pb[bn].rotation_euler=( -0.30, 0.0, sign*0.22 )
            pb[bn].keyframe_insert("rotation_euler",frame=1,group="ARASH presentation")
    for bn in (foreL,foreR):
        if bn:
            pb[bn].rotation_euler=(-0.16,0.0,0.0)
            pb[bn].keyframe_insert("rotation_euler",frame=1,group="ARASH presentation")
    # Gentle symmetric hip abduction creates a visible natural stance.
    for bn,sign in ((thL,-1.0),(thR,1.0)):
        if bn:
            pb[bn].rotation_euler=(0.0,sign*0.085,0.0)
            pb[bn].keyframe_insert("rotation_euler",frame=1,group="ARASH presentation")
    for bn in (calL,calR):
        if bn:
            pb[bn].rotation_euler=(0.0,0.0,0.0)
            pb[bn].keyframe_insert("rotation_euler",frame=1,group="ARASH presentation")
    for fc in pose_action.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation="CONSTANT"
    ad.action=None
    track=ad.nla_tracks.new()
    track.name="ARASH_PRESENTATION_STAND"
    strip=track.strips.new("ARASH_PRESENTATION_STAND",1,pose_action)
    strip.blend_type="REPLACE"
    strip.extrapolation="HOLD"
    print("ARASH_PRESENTATION_POSE_READY",armL,armR,foreL,foreR,thL,thR)
    return pose_action

arash_presentation_pose=add_presentation_pose()

# Add real animator-facing IK controls for elbows, wrists, knees and ankles.
# Targets are placed at the current rest-pose endpoints, so the rig does not jump
# when the constraints are enabled. The controls remain editable in Blender.
def make_control(name, location, display_type="SPHERE", size=0.09):
    obj=bpy.data.objects.new(name,None)
    scene_collection=bpy.context.scene.collection
    scene_collection.objects.link(obj)
    obj.empty_display_type=display_type
    obj.empty_display_size=size
    obj.location=location
    obj.show_in_front=True
    return obj

def add_ik(chain_name, end_names, side, label):
    end_name=findbone(*end_names)
    if not chain_name or not end_name:
        print("ARASH_IK_SKIPPED", label, chain_name, end_name)
        return
    end_data=rig.data.bones.get(end_name)
    chain_data=rig.data.bones.get(chain_name)
    if not end_data or not chain_data:
        return
    target_pos=rig.matrix_world @ end_data.tail
    pole_pos=rig.matrix_world @ chain_data.head
    pole_pos += Vector((0.0, -0.55 if side=="L" else 0.55, 0.0))
    target=make_control("ARASH_IK_"+label+"_TARGET",target_pos,"CUBE",0.07)
    pole=make_control("ARASH_IK_"+label+"_POLE",pole_pos,"CIRCLE",0.11)
    con=rig.pose.bones[chain_name].constraints.new("IK")
    con.name="ARASH_IK_"+label
    con.target=target
    con.pole_target=pole
    con.chain_count=2
    con.use_stretch=False
    con.pole_angle=0.0
    print("ARASH_IK_READY",label,chain_name,end_name)

add_ik(foreL,("hand_l","wrist_l","hand.L"),"L","ARM_L")
add_ik(foreR,("hand_r","wrist_r","hand.R"),"R","ARM_R")
add_ik(calL,("foot_l","ankle_l","foot.L"),"L","LEG_L")
add_ik(calR,("foot_r","ankle_r","foot.R"),"R","LEG_R")

# Finger curl keys make the existing articulated finger bones usable in motion.
finger_bones=[b.name for b in pb if any(t in b.name.lower()
    for t in ("thumb","index","middle","ring","pinky","finger","digit"))]
print("ARASH_FINGER_CONTROLS",finger_bones)
if finger_bones:
    def hand_gesture(frame,phase):
        curl=0.20+0.12*math.sin(phase)
        for index,bn in enumerate(finger_bones):
            # Thumb bends less than the four fingers.
            amount=curl*0.55 if "thumb" in bn.lower() else curl
            key(bn,frame,(amount,0.0,0.0))
    action("ARASH_HAND_GESTURE_LOOP",
           [(1,0),(13,math.pi),(25,2*math.pi)],hand_gesture)

# Set portrait render and camera. Preview is a true skinned character render.
scene=bpy.context.scene
scene.render.engine="BLENDER_EEVEE_NEXT"
scene.render.resolution_x=720; scene.render.resolution_y=1280; scene.render.resolution_percentage=100
scene.render.fps=24; scene.frame_start=1; scene.frame_end=48
scene.eevee.taa_render_samples=32
scene.view_settings.view_transform="AgX"
world=scene.world or bpy.data.worlds.new("ARASH_WORLD"); scene.world=world
world.use_nodes=True; world.node_tree.nodes["Background"].inputs["Color"].default_value=(.16,.22,.30,1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value=.55
target=bpy.data.objects.new("ARASH_CAMERA_TARGET",None); scene.collection.objects.link(target); target.location=(0,0,1.0)
camd=bpy.data.cameras.new("ARASH_CINEMA_CAMERA_DATA"); cam=bpy.data.objects.new("ARASH_CINEMA_CAMERA",camd)
scene.collection.objects.link(cam); cam.location=(0.0,-7.2,1.95); camd.type="ORTHO"; camd.ortho_scale=1.95
cam.rotation_euler=(Vector(target.location)-cam.location).to_track_quat("-Z","Y").to_euler(); scene.camera=cam
for name,loc,power,color,size in [
 ("ARASH_KEY",(-3,-4,4),900,(1,.82,.68),4),
 ("ARASH_FILL",(3,-3,2.5),500,(.7,.82,1),3),
 ("ARASH_RIM",(2,2,3.8),1100,(.55,.72,1),3)]:
    ld=bpy.data.lights.new(name,"AREA"); ld.energy=power; ld.color=color; ld.shape="DISK"; ld.size=size
    lo=bpy.data.objects.new(name,ld); scene.collection.objects.link(lo); lo.location=loc
    lo.rotation_euler=(Vector((0,0,1.1))-lo.location).to_track_quat("-Z","Y").to_euler()

# Structural checks are recorded, not misrepresented as artistic approval.
meshes=[o for o in bpy.data.objects if o.type=="MESH"]
skinned=[o.name for o in meshes if any(m.type=="ARMATURE" and m.object==rig for m in o.modifiers)]
if not skinned: raise RuntimeError("No mesh is bound to the humanoid armature.")
print("ARASH_MESHS",[(o.name,len(o.data.vertices)) for o in meshes])
print("ARASH_SKINNED_MESHES",skinned)
print("ARASH_BONE_COUNT",len(rig.data.bones))
bpy.ops.object.select_all(action="DESELECT"); rig.select_set(True); bpy.context.view_layer.objects.active=rig

# ARASH facial morph layer: create real deforming shape keys on the continuous
# MPFB face mesh. Coordinates are derived from the actual head bone, not a
# detached primitive face. These are first-pass procedural controls and remain
# subject to visual validation before production approval.
def add_face_morphs(body, armature):
    head_bone = next((b for b in armature.data.bones
                      if b.name.lower() in ("head", "head_joint", "head_end")), None)
    if head_bone is None or len(body.data.vertices) < 5000:
        print("ARASH_FACE_MORPHS_SKIPPED: head bone or detailed body mesh missing")
        return []
    body.shape_key_add(name="Basis", from_mix=False) if not body.data.shape_keys else None
    basis = body.data.shape_keys.key_blocks[0]
    world_matrix = body.matrix_world
    inv3 = world_matrix.to_3x3().inverted()
    head_a = armature.matrix_world @ head_bone.head_local
    head_b = armature.matrix_world @ head_bone.tail_local
    head_len = max((head_b-head_a).length, 0.12)
    head_center = head_a.lerp(head_b, 0.56)
    # MakeHuman faces the camera side of the character (-Y in its standard rig).
    front = Vector((0.0, -1.0, 0.0))
    eye_z = head_a.z + head_len * 0.70
    eye_y = head_center.y - head_len * 0.34
    mouth_z = head_a.z + head_len * 0.34
    mouth_y = head_center.y - head_len * 0.40
    vertices_world = [world_matrix @ v.co for v in body.data.vertices]
    def gaussian(dx, dz, rx, rz):
        return math.exp(-((dx/rx)**2 + (dz/rz)**2)*1.8)
    def create_key(name, displacement):
        key_block = body.shape_key_add(name=name, from_mix=False)
        changed = 0
        for i, co in enumerate(vertices_world):
            delta_world = displacement(co)
            if delta_world.length > 1e-6:
                key_block.data[i].co = basis.data[i].co + (inv3 @ delta_world)
                changed += 1
        print("ARASH_FACE_SHAPE_KEY", name, "affected_vertices", changed)
        return key_block
    # Bilateral eyelid closure: upper lid travels down and lower lid travels up.
    # The falloff is restricted to the front facial surface so the back of the head
    # and cheek volume are not pulled into the blink.
    keys = []
    for side, cx in (("L", -0.075), ("R", 0.075)):
        def blink_delta(co, cx=cx):
            dx = co.x - (head_center.x + cx)
            dz = co.z - eye_z
            g = gaussian(dx, dz, 0.067, 0.040)
            front_depth = max(0.0, min(1.0, (eye_y - co.y + 0.025) / 0.10))
            if dz >= 0.0:
                lid_travel = -0.040 * min(1.0, dz / 0.030)
            else:
                lid_travel = 0.020 * min(1.0, -dz / 0.022)
            return Vector((0.0, 0.0, lid_travel*g*front_depth))
        keys.append(create_key("ARASH_BLINK_"+side, blink_delta))

        def squint_delta(co, cx=cx):
            dx=co.x-(head_center.x+cx); dz=co.z-eye_z
            g=gaussian(dx,dz,0.068,0.042)
            front_depth=max(0.0,min(1.0,(eye_y-co.y+0.025)/0.10))
            travel=(-0.010 if dz>=0 else 0.006)
            return Vector((0.0,0.0,travel*g*front_depth))
        keys.append(create_key("ARASH_EYE_SQUINT_"+side,squint_delta))
    def smile_delta(co):
        dx = co.x-head_center.x; dz=co.z-mouth_z
        g=gaussian(dx,dz,0.12,0.045)
        corner=abs(dx)/0.12
        return Vector((0.0, 0.0, 0.018*g*corner))
    def frown_delta(co):
        dx=co.x-head_center.x; dz=co.z-mouth_z
        g=gaussian(dx,dz,0.12,0.045)
        return Vector((0.0, 0.0, -0.016*g*abs(dx)/0.12))
    def jaw_delta(co):
        dx=co.x-head_center.x; dz=co.z-mouth_z
        g=gaussian(dx,dz,0.095,0.075)
        return Vector((0.0, 0.0, -0.035*g))
    keys += [create_key("ARASH_SMILE",smile_delta),
             create_key("ARASH_FROWN",frown_delta),
             create_key("ARASH_JAW_OPEN",jaw_delta)]

    def brow_raise(co):
        dx=co.x-head_center.x; dz=co.z-(eye_z+head_len*0.075)
        g=gaussian(dx,dz,0.17,0.045)
        return Vector((0.0,0.0,0.020*g))
    def surprise(co):
        dx=co.x-head_center.x; dz=co.z-mouth_z
        g=gaussian(dx,dz,0.095,0.075)
        return Vector((0.0,0.0,-0.030*g))
    def viseme_shape(co, width, height, amount):
        dx=co.x-head_center.x; dz=co.z-mouth_z
        g=gaussian(dx,dz,width,height)
        return Vector((0.0,0.0,-amount*g))
    keys += [create_key("ARASH_BROW_RAISE",brow_raise),
             create_key("ARASH_SURPRISE",surprise),
             create_key("ARASH_VISEME_A",lambda co:viseme_shape(co,0.080,0.060,0.040)),
             create_key("ARASH_VISEME_O",lambda co:viseme_shape(co,0.045,0.080,0.030)),
             create_key("ARASH_VISEME_E",lambda co:viseme_shape(co,0.105,0.035,0.018)),
             create_key("ARASH_VISEME_F",lambda co:viseme_shape(co,0.090,0.025,0.012)),
             create_key("ARASH_VISEME_M",lambda co:viseme_shape(co,0.095,0.020,-0.010))]

    body["arash_facial_morphs"]="procedural_first_pass"
    body["arash_facial_morph_count"]=len(keys)
    # Keyed expression demo action; these controls are reusable by later lip-sync.
    shape_data=body.data.shape_keys
    shape_data.animation_data_create()
    expr=bpy.data.actions.new("ARASH_FACIAL_EXPRESSION_DEMO")
    shape_data.animation_data.action=expr
    for frame, blink, smile, frown, jaw in [
        (1,0.0,0.0,0.0,0.0),(8,1.0,0.0,0.0,0.0),(12,0.0,0.0,0.0,0.0),
        (24,0.0,1.0,0.0,0.0),(36,0.0,0.0,1.0,0.0),(48,0.0,0.0,0.0,0.65),
        (60,0.0,0.0,0.0,0.0)]:
        for name,value in [("ARASH_BLINK_L",blink),("ARASH_BLINK_R",blink),
                           ("ARASH_SMILE",smile),("ARASH_FROWN",frown),
                           ("ARASH_JAW_OPEN",jaw),
                           ("ARASH_BROW_RAISE",1.0 if frame==36 else 0.0),
                           ("ARASH_SURPRISE",1.0 if frame==36 else 0.0),
                           ("ARASH_VISEME_A",0.7 if frame==48 else 0.0),
                           ("ARASH_VISEME_O",0.0),("ARASH_VISEME_E",0.0),
                           ("ARASH_VISEME_F",0.0),("ARASH_VISEME_M",0.0)]:
            kb=shape_data.key_blocks.get(name)
            if kb:
                kb.value=value
                kb.keyframe_insert(data_path="value",frame=frame,group="ARASH facial expressions")
    for fc in expr.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation="BEZIER"
            kp.handle_left_type="AUTO"; kp.handle_right_type="AUTO"
    # Keep the facial demo in NLA; clearing the active action without pushing it
    # to NLA silently discarded the animation from rendered previews.
    shape_data.animation_data.action=None
    face_track=shape_data.animation_data.nla_tracks.new()
    face_track.name="ARASH_FACIAL_DEMO_TRACK"
    face_strip=face_track.strips.new("ARASH_FACIAL_EXPRESSION_DEMO",1,expr)
    face_strip.blend_type="REPLACE"
    print("ARASH_FACE_MORPHS_READY", [k.name for k in keys])
    print("ARASH_EYELID_CONTROLS_READY", ["ARASH_BLINK_L","ARASH_BLINK_R","ARASH_EYE_SQUINT_L","ARASH_EYE_SQUINT_R"])
    return keys


arash_face_keys = add_face_morphs(human, rig)

# Lightweight art-directed secondary motion for separate hair and clothing meshes.
# This is a controllable wind deformation pass, not a full strand/cloth solver.
def add_secondary_motion():
    tex=bpy.data.textures.get("ARASH_WIND_TEXTURE") or bpy.data.textures.new("ARASH_WIND_TEXTURE",type="CLOUDS")
    tex.noise_scale=0.28
    changed=[]
    for obj in bpy.data.objects:
        if obj.type!="MESH" or obj==human:
            continue
        low=obj.name.lower()
        is_hair=any(k in low for k in ("hair","long01"))
        is_cloth=any(k in low for k in ("shirt","t-shirt","pants","trouser"))
        if not (is_hair or is_cloth):
            continue
        group=obj.vertex_groups.get("ARASH_WIND_FALLOFF") or obj.vertex_groups.new(name="ARASH_WIND_FALLOFF")
        zs=[v.co.z for v in obj.data.vertices]
        zmin=min(zs) if zs else 0.0
        zmax=max(zs) if zs else 1.0
        span=max(zmax-zmin,0.001)
        for v in obj.data.vertices:
            t=(v.co.z-zmin)/span
            weight=(t*t) if is_hair else (0.25+0.25*math.sin(math.pi*t))
            if weight>0.015:
                group.add([v.index],float(weight),"REPLACE")
        disp=obj.modifiers.new("ARASH_HAIR_WIND" if is_hair else "ARASH_CLOTH_BREEZE","DISPLACE")
        disp.texture=tex
        disp.texture_coords="LOCAL"
        disp.vertex_group=group.name
        disp.mid_level=0.5
        disp.strength=0.006 if is_hair else 0.002
        disp.keyframe_insert(data_path="strength",frame=1)
        disp.strength=0.014 if is_hair else 0.004
        disp.keyframe_insert(data_path="strength",frame=24)
        disp.strength=0.006 if is_hair else 0.002
        disp.keyframe_insert(data_path="strength",frame=48)
        changed.append((obj.name,"hair" if is_hair else "cloth"))
    print("ARASH_SECONDARY_MOTION",changed)
    return changed

arash_secondary_motion = add_secondary_motion()

bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath("ARASH_CHARACTER_RIG.blend"))
print("ARASH_MPHUMAN_BUILD=SUCCESS")
