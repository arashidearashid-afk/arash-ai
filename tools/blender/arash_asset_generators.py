"""ARASH reusable procedural asset generators for Blender 4.2+.

Creates editable, separate mesh/curve assets for hair, tops, skirts, trousers and
shoes using the active character's measured body envelope. These are starter
generators, not a substitute for artist-authored production meshes.
Run: blender --background ARASH_CHARACTER_RIG.blend --python arash_asset_generators.py
"""
import bpy, os, json, math
from mathutils import Vector

BODY_NAME = "ARASH_CONTINUOUS_HUMAN_BODY"
RIG_NAME = "ARASH_CHARACTER_RIG"
OUT = os.path.abspath("ARASH_CHARACTER_RIG.blend")
body = bpy.data.objects.get(BODY_NAME)
rig = bpy.data.objects.get(RIG_NAME)
if not body or body.type != "MESH" or not rig:
    raise RuntimeError("ARASH body and rig are required")

# Replace only this generator's previous collection.
old = bpy.data.collections.get("ARASH_GENERATED_ASSET_LIBRARY")
if old:
    for ob in list(old.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    bpy.data.collections.remove(old)
lib = bpy.data.collections.new("ARASH_GENERATED_ASSET_LIBRARY")
bpy.context.scene.collection.children.link(lib)

world_pts = [body.matrix_world @ v.co for v in body.data.vertices]
xmin, xmax = min(p.x for p in world_pts), max(p.x for p in world_pts)
ymin, ymax = min(p.y for p in world_pts), max(p.y for p in world_pts)
zmin, zmax = min(p.z for p in world_pts), max(p.z for p in world_pts)
H = zmax-zmin
if H <= 0.1: raise RuntimeError("Invalid character dimensions")
cx, cy = (xmin+xmax)/2, (ymin+ymax)/2
def region(a,b):
    pts=[p for p in world_pts if zmin+H*a <= p.z <= zmin+H*b]
    if len(pts)<12: raise RuntimeError("Body region too sparse: "+str((a,b)))
    return pts
def bounds(pts):
    return (min(p.x for p in pts),max(p.x for p in pts),
            min(p.y for p in pts),max(p.y for p in pts),
            min(p.z for p in pts),max(p.z for p in pts))
def mat(name,color,rough=.72):
    m=bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.diffuse_color=(*color,1); m.use_nodes=True
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(*color,1)
    m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value=rough
    return m
FABRIC=mat("ARASH Generator Fabric",(.18,.32,.72))
DENIM=mat("ARASH Generator Denim",(.035,.12,.34))
HAIR=mat("ARASH Generator Chestnut Hair",(.12,.035,.018),.42)
SOLE=mat("ARASH Generator Rubber Sole",(.025,.03,.04),.5)
UPPER=mat("ARASH Generator Shoe Upper",(.82,.84,.9),.38)

def mesh_object(name, verts, faces, material, kind):
    me=bpy.data.meshes.new(name+"_Mesh"); me.from_pydata(verts,[],faces); me.update()
    ob=bpy.data.objects.new(name,me); lib.objects.link(ob); ob.data.materials.append(material)
    ob["arash_generator"]=kind; ob["arash_review_status"]="prototype_visual_and_motion_review_required"
    sol=ob.modifiers.new("Fabric or shell thickness","SOLIDIFY"); sol.thickness=H*.004
    sub=ob.modifiers.new("Surface smoothing","SUBSURF"); sub.levels=1; sub.render_levels=2
    arm=ob.modifiers.new("ARASH Character Deformation","ARMATURE"); arm.object=rig
    ob.parent=rig
    return ob

def ring_shell(name, levels, material, kind, n=32, phase=0.0):
    # levels are (z, half_width, half_depth, x_center, y_center)
    verts=[]; faces=[]
    for z,rx,ry,ox,oy in levels:
        for j in range(n):
            t=2*math.pi*j/n+phase
            verts.append((ox+rx*math.cos(t),oy+ry*math.sin(t),z))
    for k in range(len(levels)-1):
        for j in range(n):
            a=k*n+j; b=k*n+(j+1)%n
            faces.append((a,b,b+n,a+n))
    return mesh_object(name,verts,faces,material,kind)

# 1) Hair: scalp cap plus flowing groom curves, rooted around measured head envelope.
head=region(.80,1.0); hx0,hx1,hy0,hy1,hz0,hz1=bounds(head)
hrx=(hx1-hx0)*.53; hry=(hy1-hy0)*.53; hcx=(hx0+hx1)/2; hcy=(hy0+hy1)/2
curve=bpy.data.curves.new("ARASH_HAIR_GROOM_CURVES","CURVE"); curve.dimensions="3D"
curve.resolution_u=16; curve.bevel_depth=H*.0038; curve.bevel_resolution=4
for i in range(64):
    t=2*math.pi*i/64
    x=hcx+hrx*.96*math.cos(t); y=hcy+hry*.96*math.sin(t)
    z=hz0+(hz1-hz0)*.78
    sp=curve.splines.new("BEZIER"); sp.bezier_points.add(3)
    coords=[(x,y,z),(hcx+hrx*.9*math.cos(t),hcy+hry*.9*math.sin(t),hz1),
            (hcx+hrx*1.05*math.cos(t+.12),hcy+hry*1.05*math.sin(t+.12),hz1-H*.07),
            (hcx+hrx*1.10*math.cos(t+.2),hcy+hry*1.10*math.sin(t+.2),hz1-H*.17)]
    for p,co in zip(sp.bezier_points,coords):
        p.co=co; p.handle_left_type="AUTO"; p.handle_right_type="AUTO"
hair=bpy.data.objects.new("ARASH_GROOMED_HAIR_STARTER",curve); lib.objects.link(hair)
curve.materials.append(HAIR); hair.parent=rig
hair["arash_generator"]="scalp-rooted curve groom"; hair["arash_guide_count"]=64
hair["arash_review_status"]="starter_groom_needs_style_density_and_collision_review"

# 2) Fitted top and 3) skirt: independent ring-based wearable meshes.
torso=region(.55,.83); tx0,tx1,ty0,ty1,tz0,tz1=bounds(torso)
top_levels=[]
for k in range(9):
    f=k/8; z=tz0+(tz1-tz0)*f
    slice_pts=[p for p in torso if abs(p.z-z)<H*.035] or torso
    bx0,bx1,by0,by1,_,_=bounds(slice_pts)
    top_levels.append((z,(bx1-bx0)*.55+H*.008,(by1-by0)*.55+H*.008,(bx0+bx1)/2,(by0+by1)/2))
ring_shell("ARASH_GENERATED_FITTED_TOP",top_levels,FABRIC,"top")

pelvis=region(.40,.59); px0,px1,py0,py1,pz0,pz1=bounds(pelvis)
skirt_levels=[]
for k in range(9):
    f=k/8; z=pz0+(pz1-pz0)*f
    flare=1.0+.20*f
    skirt_levels.append((z,(px1-px0)*.55*flare+H*.012,(py1-py0)*.55*flare+H*.012,cx,cy))
ring_shell("ARASH_GENERATED_A_LINE_SKIRT",skirt_levels,DENIM,"skirt")

# 4) Trousers: two tapered leg tubes derived independently from left/right leg samples.
legs=region(.05,.48)
for side,label in [(-1,"L"),(1,"R")]:
    pts=[p for p in legs if (p.x-cx)*side>0]
    if len(pts)<12: continue
    lx0,lx1,ly0,ly1,lz0,lz1=bounds(pts)
    levels=[]
    for k in range(10):
        f=k/9; z=lz0+(lz1-lz0)*f
        sl=[p for p in pts if abs(p.z-z)<H*.025] or pts
        ax0,ax1,ay0,ay1,_,_=bounds(sl)
        levels.append((z,max((ax1-ax0)*.62,H*.018),max((ay1-ay0)*.62,H*.018),(ax0+ax1)/2,(ay0+ay1)/2))
    ring_shell("ARASH_GENERATED_TROUSER_"+label,levels,DENIM,"trousers_leg",24,math.pi/24)

# 5) Shoes: distinct sole and upper mesh pair fitted to each foot's measured bounds.
feet=region(.0,.17)
for side,label in [(-1,"L"),(1,"R")]:
    fp=[p for p in feet if (p.x-cx)*side>0]
    if len(fp)<8: continue
    fx0,fx1,fy0,fy1,fz0,fz1=bounds(fp)
    wx=max(fx1-fx0,H*.045); dy=max(fy1-fy0,H*.07); thick=max(H*.018,(fz1-fz0)*.22)
    # Elliptical loft rings give a rounded shoe shell rather than a primitive sphere.
    def shoe_mesh(name,zbase,zheight,rx,ry,material,kind):
        levels=[(zbase,rx*.86,ry*.86),(zbase+zheight*.22,rx,ry),
                (zbase+zheight*.78,rx*.94,ry*.92),(zbase+zheight,rx*.78,ry*.82)]
        verts=[]; faces=[]; n=24
        for z,ax,ay in levels:
            for j in range(n):
                t=2*math.pi*j/n
                # Slight toe bias toward the front of the foot.
                verts.append(((fx0+fx1)/2+ax*math.cos(t), (fy0+fy1)/2+ay*math.sin(t)-dy*.08,z))
        for k in range(3):
            for j in range(n): faces.append((k*n+j,k*n+(j+1)%n,(k+1)*n+(j+1)%n,(k+1)*n+j))
        return mesh_object(name,verts,faces,material,kind)
    shoe_mesh("ARASH_GENERATED_SHOE_SOLE_"+label,fz0-thick*.15,thick*.35,wx*.56,dy*.58,SOLE,"shoe_sole")
    shoe_mesh("ARASH_GENERATED_SHOE_UPPER_"+label,fz0+thick*.10,thick*1.65,wx*.53,dy*.54,UPPER,"shoe_upper")

# Keep generator meshes in the character file as a reusable, non-rendering tool library.\n# The production appearance imported earlier remains the visible outfit; these\n# starter meshes are selectable templates for later outfit/style operations.\nlib.hide_render = True\nlib.hide_viewport = True\nfor ob in lib.objects:\n    ob.hide_render = True\n    ob.hide_set(True)\n# Persist the library inside the actual character scene so the next pipeline\n# stages and exported project can access it (rather than saving a disconnected file).\nbpy.ops.wm.save_as_mainfile(filepath=OUT)
report={"generator":"ARASH procedural wearable asset generators","status":"prototype_assets_generated_and_embedded_in_character_file",
        "production_ready":False,"embedded_in":"ARASH_CHARACTER_RIG.blend","render_visibility":"hidden_tool_templates","assets":[o.name for o in lib.objects],
        "counts":{"hair_guides":64,"top":1,"skirt":1,"trouser_legs":2,"shoe_parts":4},
        "limitations":["Procedural starter geometry needs artist sculpt/topology and material review.",
        "Body-envelope fitting is approximate; verify intersections and skin weights in motion.",
        "Hair curves need strand density, clumping, scalp attachment and dynamics for final grooming."]}
with open("ARASH_GENERATED_ASSET_REPORT.json","w",encoding="utf-8") as f: json.dump(report,f,ensure_ascii=False,indent=2)
print("ARASH_GENERATED_ASSET_REPORT="+json.dumps(report,ensure_ascii=False))
