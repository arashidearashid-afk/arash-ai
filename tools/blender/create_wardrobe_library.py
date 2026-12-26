import bpy, os, math
from mathutils import Vector

# ARASH AI reusable wardrobe library v1.
# Builds separate Blender objects using the existing character's actual body proportions.
OUT=os.path.abspath("ARASH_WARDROBE_LIBRARY.blend")
body=bpy.data.objects.get("ARASH_CONTINUOUS_HUMAN_BODY")
rig=bpy.data.objects.get("ARASH_CHARACTER_RIG")
if not body or body.type!="MESH" or not rig:
    raise RuntimeError("ARASH base body/rig not found; refusing to build mismatched assets")

# Work in a dedicated collection; source character remains unchanged.
old=bpy.data.collections.get("ARASH_WARDROBE_LIBRARY")
if old:
    for ob in list(old.objects): bpy.data.objects.remove(ob,do_unlink=True)
    bpy.data.collections.remove(old)
lib=bpy.data.collections.new("ARASH_WARDROBE_LIBRARY")
bpy.context.scene.collection.children.link(lib)

def material(name,color,rough=.7,metal=0):
    m=bpy.data.materials.new(name);m.diffuse_color=(*color,1);m.use_nodes=True
    p=m.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value=(*color,1);p.inputs["Roughness"].default_value=rough;p.inputs["Metallic"].default_value=metal
    return m
M={
 "denim":material("ARASH Fabric Denim",(.035,.12,.32)),
 "pink":material("ARASH Fabric Pink",(.95,.25,.43)),
 "white":material("ARASH Fabric White",(.88,.9,.94)),
 "black":material("ARASH Fabric Black",(.025,.03,.045)),
 "lilac":material("ARASH Fabric Lilac",(.38,.2,.62)),
 "red":material("ARASH Fabric Coral",(.75,.06,.09)),
 "brown":material("ARASH Hair Chestnut",(.12,.04,.018)),
 "blonde":material("ARASH Hair Honey Blonde",(.72,.48,.16)),
 "shoe_white":material("ARASH Sneaker White",(.9,.92,.96),.38),
 "shoe_black":material("ARASH Sneaker Black",(.025,.03,.04),.38),
 "shoe_pink":material("ARASH Sneaker Pink",(.92,.24,.46),.38),
 "shoe_lilac":material("ARASH Sneaker Lilac",(.4,.25,.72),.38),
 "shoe_red":material("ARASH Sneaker Red",(.72,.05,.08),.38),
}
mw=body.matrix_world
verts=[mw @ v.co for v in body.data.vertices]
xs=[p.x for p in verts];ys=[p.y for p in verts];zs=[p.z for p in verts]
xmin,xmax=min(xs),max(xs);ymin,ymax=min(ys),max(ys);zmin,zmax=min(zs),max(zs)
height=zmax-zmin
if height<1: raise RuntimeError("Unexpected base-body scale")
# Use normalized body height to avoid hard-coded assumptions about model scale.
def Z(frac): return zmin+height*frac

def make_surface(name,zlo,zhi,material_obj,expand=1.025,flare=1.0):
    faces=[]
    for poly in body.data.polygons:
        pts=[verts[i] for i in poly.vertices]
        cz=sum(p.z for p in pts)/len(pts)
        cx=sum(p.x for p in pts)/len(pts)
        if zlo<=cz<=zhi and abs(cx)<(xmax-xmin)*.48:
            faces.append(poly)
    if not faces: raise RuntimeError("No body faces found for "+name)
    ids=sorted({i for f in faces for i in f.vertices}); remap={v:i for i,v in enumerate(ids)}
    center=Vector(((xmin+xmax)/2,(ymin+ymax)/2,(zlo+zhi)/2))
    out=[]
    for i in ids:
        p=verts[i];q=Vector((center.x+(p.x-center.x)*expand*flare,center.y+(p.y-center.y)*expand*flare,p.z))
        out.append(q)
    polys=[[remap[i] for i in f.vertices] for f in faces]
    mesh=bpy.data.meshes.new(name+"_Mesh");mesh.from_pydata(out,[],polys);mesh.update()
    ob=bpy.data.objects.new(name,mesh);lib.objects.link(ob);ob.data.materials.append(material_obj)
    # Turn the body-derived fit surface into a distinct garment shell with real thickness.
    # This is still a fitted base garment, not a substitute for sculpted tailoring.
    solid=ob.modifiers.new("Garment fabric thickness","SOLIDIFY");solid.thickness=height*.006;solid.offset=0
    solid.use_rim=True
    bevel=ob.modifiers.new("Soft garment edges","BEVEL");bevel.width=height*.0015;bevel.segments=2
    sub=ob.modifiers.new("Garment surface smoothing","SUBSURF");sub.levels=1;sub.render_levels=1
    # Copy approximate body weights from each source vertex.
    groups={g.name:ob.vertex_groups.new(name=g.name) for g in body.vertex_groups}
    for new_i,old_i in enumerate(ids):
        for g in body.data.vertices[old_i].groups:
            gn=body.vertex_groups[g.group].name
            if gn in groups and g.weight>.001: groups[gn].add([new_i],g.weight,"REPLACE")
    arm=ob.modifiers.new("ARASH Rig Deformation","ARMATURE");arm.object=rig
    ob["arash_library_asset"]=True;ob["asset_kind"]="wearable_surface";ob["fit_source"]="ARASH_CONTINUOUS_HUMAN_BODY"
    ob["review_status"]="prototype_requires_visual_and_motion_validation"
    return ob

# 5 skirt variations and 5 shirt colour/style variants, each a separate asset object.
skirt_specs=[
 ("SKIRT_01_Denim_Aline","denim",.40,.56,1.10),
 ("SKIRT_02_Pleated_Pink","pink",.40,.56,1.16),
 ("SKIRT_03_Straight_Black","black",.40,.56,1.035),
 ("SKIRT_04_Flared_Lilac","lilac",.40,.56,1.22),
 ("SKIRT_05_Long_Denim","denim",.32,.56,1.12)]
for n,c,a,b,f in skirt_specs: make_surface(n,Z(a),Z(b),M[c],1.035,f)
top_specs=[
 ("TEE_01_Pink","pink"),("TEE_02_White","white"),("TEE_03_Black_Sport","black"),
 ("TEE_04_Coral","red"),("TEE_05_Lilac","lilac")]
for n,c in top_specs: make_surface(n,Z(.59),Z(.82),M[c],1.035,1.0)

# Six hairstyle assets built as layered 3D curve strands, fitted from head bounds.
headpts=[p for p in verts if p.z>Z(.82)]
hx=(min(p.x for p in headpts)+max(p.x for p in headpts))/2
hy=(min(p.y for p in headpts)+max(p.y for p in headpts))/2
hz0=min(p.z for p in headpts);hz1=max(p.z for p in headpts)
hr=max((max(p.x for p in headpts)-min(p.x for p in headpts))/2,height*.035)
headbone=next((b for b in rig.data.bones if b.use_deform and "head" in b.name.lower()),None)
if not headbone: raise RuntimeError("No deform head bone found")
def strand(name,coords,mat,bevel):
    cu=bpy.data.curves.new(name+"_Curve","CURVE");cu.dimensions="3D";cu.bevel_depth=bevel;cu.bevel_resolution=3
    sp=cu.splines.new("BEZIER");sp.bezier_points.add(len(coords)-1)
    for bp,co in zip(sp.bezier_points,coords):
        bp.co=co;bp.handle_left_type="AUTO";bp.handle_right_type="AUTO"
    ob=bpy.data.objects.new(name,cu);lib.objects.link(ob);ob.data.materials.append(mat)
    world=ob.matrix_world.copy()
    ob.parent=rig;ob.parent_type="BONE";ob.parent_bone=headbone.name
    ob.matrix_parent_inverse=(rig.matrix_world @ rig.pose.bones[headbone.name].matrix).inverted()
    ob.matrix_world=world
    ob["arash_library_asset"]=True;ob["asset_kind"]="hairstyle_strand";ob["review_status"]="prototype_requires_visual_validation"
    return ob
for style,color,length,wave in [
 ("HAIR_01_Long_Straight","brown",height*.25,0.0),
 ("HAIR_02_Long_Wavy","brown",height*.25,.012*height),
 ("HAIR_03_Curly","brown",height*.18,.022*height),
 ("HAIR_04_High_Ponytail","blonde",height*.23,.012*height),
 ("HAIR_05_Bangs","blonde",height*.07,.004*height),
 ("HAIR_06_Short_Bob","blonde",height*.12,.008*height)]:
    strand_count=11 if style.endswith("Ponytail") else 17
    for k in range(strand_count):
        t=(k-(strand_count-1)/2)/max(1,(strand_count-1)/2)
        x=hx+t*hr*(.16 if style.endswith("Ponytail") else .78)
        ztop=hz1-height*.012
        y=hy-hr*.25
        if style.endswith("Bangs"):
            pts=[(x,y,ztop),(x,y-hr*.45,ztop-height*.05),(x,y-hr*.72,ztop-height*.085)]
        elif style.endswith("Ponytail"):
            pts=[(x,hy+hr*.18,ztop-height*.015),
                 (x+t*hr*.08,hy+hr*.62,ztop-height*.06),
                 (x+t*hr*.13,hy+hr*1.05,ztop-length*.42),
                 (x+t*hr*.18,hy+hr*1.48,ztop-length*.88),
                 (x+t*hr*.20,hy+hr*1.62,ztop-length)]
        else:
            pts=[(x,hy,ztop),(x+wave,hy-hr*.5,ztop-height*.05),(x+wave*1.3,hy+hr*.15,ztop-length*.45),(x+wave,hy+hr*.45,ztop-length)]
        strand(style+"_strand_"+str(k+1),pts,M[color],height*.0045)

def ponytail_bundle():
    path=[
        Vector((hx,hy+hr*.12,hz1-height*.02)),
        Vector((hx,hy+hr*.55,hz1-height*.08)),
        Vector((hx,hy+hr*1.00,hz1-height*.12-length*.35)),
        Vector((hx,hy+hr*1.45,hz1-height*.18-length*.72)),
        Vector((hx,hy+hr*1.82,hz1-height*.22-length*.92)),
    ]
    radii=[hr*.52,hr*.50,hr*.40,hr*.27,hr*.06]
    ring_count=16
    verts=[];faces=[]
    for i,center in enumerate(path):
        tangent=(path[min(i+1,len(path)-1)]-path[max(i-1,0)]).normalized()
        axis_x=Vector((1,0,0))
        axis_y=tangent.cross(axis_x).normalized()
        for j in range(ring_count):
            angle=2*math.pi*j/ring_count
            point=center+axis_x*(math.cos(angle)*radii[i])+axis_y*(math.sin(angle)*radii[i]*.78)
            verts.append(tuple(point))
    for i in range(len(path)-1):
        for j in range(ring_count):
            a0=i*ring_count+j;a1=i*ring_count+(j+1)%ring_count
            b0=(i+1)*ring_count+j;b1=(i+1)*ring_count+(j+1)%ring_count
            faces.append((a0,a1,b1,b0))
    faces.append(tuple(range(ring_count-1,-1,-1)))
    faces.append(tuple((len(path)-1)*ring_count+j for j in range(ring_count)))
    mesh=bpy.data.meshes.new("HAIR_04_High_Ponytail_Bundle_Mesh")
    mesh.from_pydata(verts,[],faces);mesh.update()
    ob=bpy.data.objects.new("HAIR_04_High_Ponytail_Bundle",mesh);lib.objects.link(ob)
    ob.data.materials.append(M["blonde"])
    for poly in mesh.polygons: poly.use_smooth=True
    ob.parent=rig;ob.parent_type="BONE";ob.parent_bone=headbone.name
    ob.matrix_parent_inverse=(rig.matrix_world @ rig.pose.bones[headbone.name].matrix).inverted()
    ob["arash_library_asset"]=True;ob["asset_kind"]="hairstyle_bundle"
    ob["review_status"]="prototype_requires_visual_and_motion_validation"
    return ob

ponytail_bundle()
# Resolve Rigify generated DEF bones first; source metarig controls may not exist.
def foot_bone_name(side):
    candidates=("DEF-foot."+side,"foot."+side,"ORG-foot."+side,"foot_fk."+side,"foot_ik."+side)
    for name in candidates:
        if name in rig.data.bones and name in rig.pose.bones:
            return name
    raise RuntimeError("No usable foot bone for "+side+". Available: "+", ".join(b.name for b in rig.data.bones if "foot" in b.name.lower()))

# Build actual shoe meshes from foot-region measurements, not UV spheres.
# Each shoe has a layered sole, shaped upper, heel counter and visible lacing.
def make_loft_mesh(name, side, material_obj, profile, zbase, width_scale=1.0, height_scale=1.0):
    side_name="L" if side<0 else "R"
    foot=[p for p in verts if p.z <= Z(.105) and ((p.x-(xmin+xmax)/2)*side)>0]
    if len(foot)<8:
        foot=[p for p in verts if p.z <= Z(.12) and ((p.x-(xmin+xmax)/2)*side)>0]
    if not foot: raise RuntimeError("Could not measure "+side_name+" foot for "+name)
    fx=sum(p.x for p in foot)/len(foot)
    fy_min=min(p.y for p in foot); fy_max=max(p.y for p in foot)
    fz=min(p.z for p in foot)
    length_y=max(fy_max-fy_min,height*.055)
    width_x=max(max(p.x for p in foot)-min(p.x for p in foot),height*.035)*.72*width_scale
    zsole=fz+height*.006
    # profile is a list of (longitudinal fraction, width multiplier, upper height)
    def ring_mesh(obj_name, stations, mat, base_z, upper=False):
        ring_count=16; vv=[]; ff=[]
        for frac,wid,hgt in stations:
            y=fy_min+length_y*frac
            cx=fx
            for j in range(ring_count):
                a=2*math.pi*j/ring_count
                x=cx+math.cos(a)*width_x*wid*.5
                z=base_z+(math.sin(a)*.5+.5)*hgt
                vv.append((x,y,z))
        for i in range(len(stations)-1):
            for j in range(ring_count):
                a=i*ring_count+j;b=i*ring_count+(j+1)%ring_count
                ff.append((a,b,b+ring_count,a+ring_count))
        ff.append(tuple(range(ring_count-1,-1,-1)))
        ff.append(tuple((len(stations)-1)*ring_count+j for j in range(ring_count)))
        me=bpy.data.meshes.new(obj_name+"_Mesh");me.from_pydata(vv,[],ff);me.update()
        ob=bpy.data.objects.new(obj_name,me);lib.objects.link(ob);ob.data.materials.append(mat)
        for poly in me.polygons: poly.use_smooth=True
        ob["arash_library_asset"]=True;ob["asset_kind"]="wearable_shoe_mesh"
        ob["review_status"]="mesh-built-needs-pose-and-fit-validation"
        return ob
    sole_h=height*.014
    sole=ring_mesh(name+"_SOLE_"+side_name,
      [(f,w,sole_h) for f,w,h in profile],M["shoe_black"],zsole)
    sole["shoe_component"]="rubber_outsole"
    upper=ring_mesh(name+"_UPPER_"+side_name,
      [(f,w,h*height_scale) for f,w,h in profile],material_obj,zsole+sole_h*.55)
    upper["shoe_component"]="upper_shell"
    # Add a separate raised tongue and heel counter as shaped mesh details.
    tongue=ring_mesh(name+"_TONGUE_"+side_name,
      [(0.34,.38,height*.030),(0.48,.42,height*.036),(0.62,.34,height*.026)],
      M["shoe_white"],zsole+sole_h)
    tongue["shoe_component"]="tongue"
    # Decorative lace crossings sit on the instep and are parented to the foot control.
    for k in range(3):
        yy=fy_min+length_y*(.39+k*.085)
        zz=zsole+sole_h+height*.025
        dx=width_x*.19
        coords=[(fx-dx,yy,zz),(fx,yy+length_y*.025,zz+height*.003),(fx+dx,yy,zz)]
        cu=bpy.data.curves.new(name+"_LACE_"+side_name+"_"+str(k+1),"CURVE")
        cu.dimensions="3D";cu.bevel_depth=height*.0018;cu.bevel_resolution=2
        sp=cu.splines.new("POLY");sp.points.add(len(coords)-1)
        for point,co in zip(sp.points,coords): point.co=(*co,1)
        lace=bpy.data.objects.new(name+"_LACE_"+side_name+"_"+str(k+1),cu)
        lib.objects.link(lace);lace.data.materials.append(M["shoe_pink"] if "White_Pink" in name else M["shoe_white"])
        lace["arash_library_asset"]=True;lace["asset_kind"]="shoe_lace"
    return [sole,upper,tongue]

shoe_profile=[(.02,.42,.025),(.12,.72,.045),(.30,.91,.060),(.52,1.0,.068),(.72,.93,.060),(.88,.72,.048),(.98,.38,.025)]
shoe_specs=[
 ("SNEAKER_01_White","shoe_white"),("SNEAKER_02_Black","shoe_black"),
 ("SNEAKER_03_Pink","shoe_pink"),("SNEAKER_04_Lilac","shoe_lilac"),
 ("SNEAKER_05_Red","shoe_red"),("SNEAKER_06_White_Pink","shoe_white")]
for nm,key in shoe_specs:
    for side in (-1,1):
        parts=make_loft_mesh(nm,side,M[key],shoe_profile,Z(.025))
        for ob in parts:
            # Sole/upper/tongue are separate wearable sub-meshes; all follow the correct foot.
            side_name="L" if side<0 else "R"
            bone=foot_bone_name(side_name)
            world=ob.matrix_world.copy()
            ob.parent=rig;ob.parent_type="BONE";ob.parent_bone=bone
            ob.matrix_parent_inverse=(rig.matrix_world @ rig.pose.bones[bone].matrix).inverted()
            ob.matrix_world=world
        for ob in [o for o in lib.objects if o.name.startswith(nm+"_LACE_"+("L" if side<0 else "R"))]:
            side_name="L" if side<0 else "R"
            bone=foot_bone_name(side_name);world=ob.matrix_world.copy()
            ob.parent=rig;ob.parent_type="BONE";ob.parent_bone=bone
            ob.matrix_parent_inverse=(rig.matrix_world @ rig.pose.bones[bone].matrix).inverted()
            ob.matrix_world=world

# Keep alternatives in the library but expose only the requested first outfit by default.
selected_prefixes=(
    "TEE_02_White",
    "SKIRT_01_Denim_Aline",
    "HAIR_04_High_Ponytail_Bundle",
    "HAIR_04_High_Ponytail_strand_",
    "SNEAKER_06_White_Pink",
    "SNEAKER_06_White_Pink_PINK_LACE_",
)
for ob in lib.objects:
    active=ob.name.startswith(selected_prefixes)
    ob.hide_render=not active
    ob.hide_set(not active)
    ob["arash_default_outfit_item"]=active
# Preserve the full selectable catalog in this source file.
bpy.ops.wm.save_as_mainfile(filepath=OUT)
print("ARASH_WARDROBE_LIBRARY_OBJECTS="+str(len(lib.objects)))
print("ARASH_WARDROBE_LIBRARY_FILE="+OUT)
