import bpy, json, math, os, subprocess, sys
from mathutils import Vector

def args_after_dash():
    a=sys.argv
    return a[a.index("--")+1:] if "--" in a else []
a=args_after_dash()
model=os.path.abspath(a[0] if a else "../../gallery/woman-rigged.glb")
out=os.path.abspath(a[1] if len(a)>1 else "WOMAN_DANCE_FOREST")
os.makedirs(out,exist_ok=True)
if not os.path.isfile(model): raise FileNotFoundError(model)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=model)
scene=bpy.context.scene
arms=[o for o in scene.objects if o.type=="ARMATURE"]
meshes=[o for o in scene.objects if o.type=="MESH"]
if not arms or not meshes: raise RuntimeError("Imported GLB must contain a mesh and armature")
arm=max(arms,key=lambda x:len(x.data.bones))
if arm.animation_data: arm.animation_data.action=None
arm.animation_data_create()
# Bounds of the imported character.
deps=bpy.context.evaluated_depsgraph_get(); pts=[]
for ob in meshes:
 for c in ob.bound_box: pts.append(ob.matrix_world @ Vector(c))
lo=Vector((min(p.x for p in pts),min(p.y for p in pts),min(p.z for p in pts)))
hi=Vector((max(p.x for p in pts),max(p.y for p in pts),max(p.z for p in pts)))
center=(lo+hi)*.5; h=max(hi.z-lo.z,1.0); w=max(hi.x-lo.x,1.0)
# Build a looping, beat-like dance from the imported rig's own bones.
for pb in arm.pose.bones: pb.rotation_mode='XYZ'
scene.frame_start=1; scene.frame_end=60; scene.render.fps=12
for frame in range(1,121,4):
 t=(frame-1)/120.0*math.tau
 for pb in arm.pose.bones:
  n=pb.name.lower()
  x=y=z=0.0
  if any(k in n for k in ("upperarm","arm","shoulder")):
   side=-1 if any(k in n for k in ("left","_l",".l")) else 1
   x=0.55+0.38*math.sin(t*2+side)
   y=0.22*math.sin(t*2+side)
   z=side*(0.48+0.28*math.sin(t*2))
  elif any(k in n for k in ("forearm","lowerarm","hand","wrist")):
   side=-1 if any(k in n for k in ("left","_l",".l")) else 1
   x=0.35+0.22*math.sin(t*2+side)
   z=side*0.25*math.sin(t*2+side)
  elif any(k in n for k in ("thigh","upleg","upperleg","calf","shin","foot")):
   side=-1 if any(k in n for k in ("left","_l",".l")) else 1
   x=0.22*math.sin(t*2+side)
  elif any(k in n for k in ("spine","chest","torso")):
   z=0.12*math.sin(t*2)
   x=0.08*math.sin(t)
  elif "head" in n or "neck" in n:
   z=0.08*math.sin(t*2)
  pb.rotation_euler=(x,y,z)
  pb.keyframe_insert(data_path="rotation_euler",frame=frame,group=pb.name)
# Make looping action.
act=arm.animation_data.action
for fc in act.fcurves:
 for kp in fc.keyframe_points: kp.interpolation='BEZIER'
 try: fc.modifiers.new('CYCLES')
 except Exception: pass
# Forest floor.
def mat(name,color,rough=0.85):
 m=bpy.data.materials.new(name); m.diffuse_color=(*color,1); m.roughness=rough; return m
grass=mat("Forest grass",(0.055,0.22,0.065)); bark=mat("Warm tree bark",(0.16,0.075,0.035)); leaf1=mat("Deep green leaves",(0.035,0.23,0.07)); leaf2=mat("Sunlit leaves",(0.12,0.38,0.09)); sky=mat("Forest clearing",(0.18,0.34,0.48))
def cube(name,loc,scale,material):
 bpy.ops.mesh.primitive_cube_add(size=1,location=loc); o=bpy.context.object; o.name=name; o.dimensions=scale; bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); o.data.materials.append(material); return o
def tree(x,y,zscale,idx):
 bpy.ops.mesh.primitive_cylinder_add(vertices=10,radius=0.16,depth=2.2*zscale,location=(x,y,1.1*zscale))
 trunk=bpy.context.object; trunk.name=f"Forest trunk {idx}"; trunk.data.materials.append(bark)
 for j in range(3):
  bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=0.8*zscale*(1-j*.12),location=(x,y,2.1*zscale+j*.48*zscale))
  crown=bpy.context.object; crown.name=f"Leaf canopy {idx}-{j}"; crown.scale=(1.0,0.85,0.9); crown.data.materials.append(leaf1 if j%2==0 else leaf2)
cube("Soft green forest floor",(center.x,center.y,lo.z-0.18),(22,22,0.25),grass)
# Surrounding trees leave an open clearing around the dancer.
for i,(x,y,s) in enumerate([(-5,-1,1.5),(5,-1,1.4),(-6,3,1.7),(6,3,1.6),(-4,7,1.8),(4,7,1.7),(-8,8,1.5),(8,8,1.5),(-2,10,1.6),(2,10,1.7)]): tree(center.x+x,center.y+y,s,i)
# Lighting and camera.
scene.render.engine="BLENDER_EEVEE_NEXT"; scene.render.resolution_x=480; scene.render.resolution_y=640; scene.render.resolution_percentage=50; scene.eevee.taa_render_samples=8
scene.render.image_settings.file_format="PNG"; scene.render.film_transparent=False
if scene.world is None: scene.world=bpy.data.worlds.new("ARASH Forest World")
scene.world.color=(0.12,0.22,0.12)
def light(name,loc,power,size):
 d=bpy.data.lights.new(name,"AREA"); d.energy=power; d.shape="DISK"; d.size=size
 o=bpy.data.objects.new(name,d); scene.collection.objects.link(o); o.location=loc
 o.rotation_euler=(Vector((center.x,center.y,center.z))-o.location).to_track_quat("-Z","Y").to_euler()
light("Warm forest sunlight",(center.x-4,center.y-5,hi.z+5),1500,6)
light("Soft forest fill",(center.x+4,center.y-3,center.z+2),900,5)
camd=bpy.data.cameras.new("Forest dance camera"); cam=bpy.data.objects.new("Forest dance camera",camd); scene.collection.objects.link(cam)
cam.location=(center.x,center.y- max(h*3.0,7),center.z+0.15*h)
cam.rotation_euler=(Vector((center.x,center.y,center.z))-cam.location).to_track_quat("-Z","Y").to_euler()
camd.type="ORTHO"; camd.ortho_scale=max(h*1.65,w*2.4); scene.camera=cam
scene.frame_set(1)
still=os.path.join(out,"woman-dancing-green-forest.png"); scene.render.filepath=still; bpy.ops.render.render(write_still=True)
frames=os.path.join(out,"frames"); os.makedirs(frames,exist_ok=True)
scene.render.filepath=os.path.join(frames,"frame_"); scene.render.image_settings.file_format="PNG"; scene.render.image_settings.color_mode="RGBA"
bpy.ops.render.render(animation=True)
mp4=os.path.join(out,"woman-dancing-green-forest.mp4")
subprocess.run(["ffmpeg","-y","-framerate","12","-i",os.path.join(frames,"frame_%04d.png"),"-c:v","libx264","-pix_fmt","yuv420p","-movflags","+faststart",mp4],check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
report={"success":True,"source":os.path.relpath(model),"bones":len(arm.data.bones),"frames":60,"duration_seconds":5,"fps":12,"scene":"green forest clearing","dance":"procedural looping rig pose","mp4":os.path.basename(mp4)}
with open(os.path.join(out,"dance-forest-report.json"),"w",encoding="utf-8") as f: json.dump(report,f,ensure_ascii=False,indent=2)
print("ARASH_DANCE_FOREST_REPORT="+json.dumps(report,ensure_ascii=False))
