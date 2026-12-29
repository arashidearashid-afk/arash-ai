# Review two fully dressed Ara3D preset characters and their baked walk clips.
import bpy, os, json, math
from mathutils import Vector
ROOT=os.path.dirname(os.path.abspath(__file__))
ASSET=os.path.join(ROOT,"assets","ara3d")
OUT=os.path.join(ROOT,"ARASH_ARA3D_PAIR_REVIEW")
os.makedirs(OUT,exist_ok=True)
scene=bpy.context.scene
scene.render.engine="BLENDER_EEVEE_NEXT"
scene.render.resolution_x=480
scene.render.resolution_y=640
scene.render.resolution_percentage=100
scene.render.image_settings.file_format="PNG"
scene.render.image_settings.color_mode="RGBA"
scene.view_settings.view_transform="AgX"
scene.eevee.taa_render_samples=16
world=scene.world
if world:
    world.color=(0.16,0.16,0.16)
def area(name,loc,power,size):
    d=bpy.data.lights.new(name,"AREA");d.energy=power;d.shape="DISK";d.size=size
    o=bpy.data.objects.new(name,d);scene.collection.objects.link(o);o.location=loc
    o.rotation_euler=(Vector((0,0,1))-o.location).to_track_quat("-Z","Y").to_euler()
area("ARASH_PAIR_KEY",(-3,-4,5),700,4)
area("ARASH_PAIR_FILL",(4,-2,3),450,3)
area("ARASH_PAIR_RIM",(0,3,4),600,3)
camd=bpy.data.cameras.new("ARASH_PAIR_CAMERA_DATA")
cam=bpy.data.objects.new("ARASH_PAIR_CAMERA",camd);scene.collection.objects.link(cam);scene.camera=cam
camd.type="ORTHO"
def aim(point): cam.rotation_euler=(point-cam.location).to_track_quat("-Z","Y").to_euler()
report={"status":"review_required","production_ready":False,"characters":[]}
for key,label in (("female","Female Executive"),("male","Soldier")):
    path=os.path.join(ASSET,"ARASH_ARA3D_"+key.upper()+".glb")
    if not os.path.isfile(path) or os.path.getsize(path)<10000:
        raise RuntimeError("Missing dressed Ara3D GLB "+path)
    before=set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    objs=[o for o in bpy.data.objects if o not in before]
    meshes=[o for o in objs if o.type=="MESH" and len(o.data.vertices)]
    rigs=[o for o in objs if o.type=="ARMATURE"]
    if not meshes or not rigs:
        raise RuntimeError(label+" export has no skinned mesh/armature")
    pts=[o.matrix_world@v.co for o in meshes for v in o.data.vertices]
    lo=Vector((min(p.x for p in pts),min(p.y for p in pts),min(p.z for p in pts)))
    hi=Vector((max(p.x for p in pts),max(p.y for p in pts),max(p.z for p in pts)))
    height=hi.z-lo.z
    # A scale mismatch is recorded for review, not treated as a failed GLB export.
    # This allows the visual and animation checks to run and exposes both results.
    height_status="within_expected_range" if 1.0<=height<=2.4 else "scale_warning_human_review"
    center=(lo+hi)*.5
    actions=list(bpy.data.actions)
    walk=next((a for a in actions if "walk" in a.name.lower()),None)
    anim_count=len(actions)
    cam.location=(center.x,lo.y-5.0,lo.z+height*.56)
    aim(Vector((center.x,center.y,lo.z+height*.50)))
    camd.ortho_scale=max(2.15,height*1.22)
    scene.frame_set(scene.frame_start)
    scene.render.filepath=os.path.join(OUT,key+"_front.png")
    bpy.ops.render.render(write_still=True)
    walk_rendered=False
    if walk:
        rig=rigs[0]
        if not rig.animation_data: rig.animation_data_create()
        rig.animation_data.action=walk
        start,end=map(int,walk.frame_range)
        scene.frame_set((start+end)//2)
        scene.render.filepath=os.path.join(OUT,key+"_walk_pose.png")
        bpy.ops.render.render(write_still=True)
        walk_rendered=True
    report["characters"].append({
      "label":label,"source":os.path.basename(path),"mesh_count":len(meshes),
      "armature_count":len(rigs),"height_m":round(height,3),
      "height_status":height_status,
      "mesh_vertices":sum(len(o.data.vertices) for o in meshes),
      "animation_count":anim_count,"animation_names":[a.name for a in actions],
      "walk_clip_found":walk is not None,"walk_pose_rendered":walk_rendered,
      "visual_approval":"pending_human_review"
    })
    for o in objs:o.hide_render=True
with open(os.path.join(OUT,"ARASH_ARA3D_PAIR_REPORT.json"),"w",encoding="utf-8") as f:
    json.dump(report,f,ensure_ascii=False,indent=2)
print("ARASH_ARA3D_PAIR_REPORT="+json.dumps(report,ensure_ascii=False))
