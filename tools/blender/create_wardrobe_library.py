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
 "eye_brown":material("ARASH Eye Brown",(.20,.075,.025),.28),
 "eye_blue":material("ARASH Eye Blue",(.035,.24,.62),.25),
 "eye_green":material("ARASH Eye Green",(.045,.34,.16),.25),
 "eye_hazel":material("ARASH Eye Hazel",(.38,.22,.07),.25),
 "eye_gray":material("ARASH Eye Gray",(.28,.34,.40),.25),
}
# Preserve palette swatches even before they are assigned to a specific iris mesh.
for _material in M.values():
    _material.use_fake_user=True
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

# Build true A-line skirt geometry from measured waist/hip cross-sections.
# Unlike the old body-face extraction, this is a closed garment mesh with no crotch.
def cross_section(frac):
    z=Z(frac); band=[p for p in verts if abs(p.z-z)<height*.012]
    if len(band)<8:
        band=sorted(verts,key=lambda p:abs(p.z-z))[:max(12,int(len(verts)*.008))]
    cx=sum(p.x for p in band)/len(band); cy=sum(p.y for p in band)/len(band)
    rx=max(abs(p.x-cx) for p in band); ry=max(abs(p.y-cy) for p in band)
    return cx,cy,max(rx,height*.035),max(ry,height*.025)
def make_skirt(name,mat_obj,flare=1.28,length=.16):
    upper=cross_section(.565); lower=cross_section(.565-length)
    cx=(upper[0]+lower[0])*.5; cy=(upper[1]+lower[1])*.5
    rings=[(0.0,1.015),(0.10,1.035),(0.35,1.10),(0.68,flare*.96),(0.94,flare),(1.0,flare)]
    vv=[]; ff=[]; n=48
    for t,scale in rings:
        z=Z(.565-length*t)
        # Interpolate measured pelvis-to-thigh width, then flare only the hem.
        rx=(upper[2]*(1-t)+lower[2]*t)*scale
        ry=(upper[3]*(1-t)+lower[3]*t)*scale
        for j in range(n):
            ang=2*math.pi*j/n
            vv.append((cx+math.cos(ang)*rx,cy+math.sin(ang)*ry,z))
    for i in range(len(rings)-1):
        for j in range(n):
            q=i*n+j; qn=i*n+(j+1)%n
            ff.append((q,qn,qn+n,q+n))
    ff.append(tuple(range(n-1,-1,-1)))
    ff.append(tuple((len(rings)-1)*n+j for j in range(n)))
    me=bpy.data.meshes.new(name+"_Mesh");me.from_pydata(vv,[],ff);me.update()
    ob=bpy.data.objects.new(name,me);lib.objects.link(ob);ob.data.materials.append(mat_obj)
    for p in me.polygons:p.use_smooth=True
    solid=ob.modifiers.new("Denim fabric thickness","SOLIDIFY");solid.thickness=height*.004;solid.offset=0
    bevel=ob.modifiers.new("Finished skirt hem","BEVEL");bevel.width=height*.0015;bevel.segments=2
    sub=ob.modifiers.new("Skirt smoothing","SUBSURF");sub.levels=1;sub.render_levels=1
    # Fit to pelvis and thigh deform groups from nearby body vertices.
    groups={g.name:ob.vertex_groups.new(name=g.name) for g in body.vertex_groups}
    for vi,v in enumerate(me.vertices):
        worldp=ob.matrix_world @ v.co
        nearest=min(range(len(verts)),key=lambda k:(verts[k]-worldp).length_squared)
        for g in body.data.vertices[nearest].groups:
            gn=body.vertex_groups[g.group].name
            if gn in groups and g.weight>.001:groups[gn].add([vi],g.weight,"REPLACE")
    arm=ob.modifiers.new("ARASH Rig Deformation","ARMATURE");arm.object=rig
    ob["arash_library_asset"]=True;ob["asset_kind"]="tailored_skirt_mesh"
    ob["review_status"]="new_A_line_mesh_requires_visual_and_pose_validation"
    return ob
skirt_specs=[
 ("SKIRT_01_Denim_Aline","denim",1.28,.16),
 ("SKIRT_02_Pleated_Pink","pink",1.34,.16),
 ("SKIRT_03_Straight_Black","black",1.06,.16),
 ("SKIRT_04_Flared_Lilac","lilac",1.42,.16),
 ("SKIRT_05_Long_Denim","denim",1.22,.24)]
for n,c,f,l in skirt_specs:make_skirt(n,M[c],f,l)
top_specs=[
 ("TEE_01_Pink","pink"),("TEE_02_White","white"),("TEE_03_Black_Sport","black"),
 ("TEE_04_Coral","red"),("TEE_05_Lilac","lilac")]
for n,c in top_specs: make_surface(n,Z(.59),Z(.82),M[c],1.035,1.0)

# Lower-body wardrobe prototypes: fitted trouser/short shells extracted from the
# measured body surface. They remain separate rig-weighted garments in the library.
pants_specs=[
 ("PANTS_01_Black_Slim","black",.075,.565),
 ("PANTS_02_Blue_Jeans","denim",.075,.565),
 ("PANTS_03_White_Trousers","white",.075,.565),
 ("PANTS_04_Lilac","lilac",.075,.565),
 ("SHORTS_01_Denim","denim",.31,.565),
 ("SHORTS_02_Black","black",.31,.565),
 ("SHORTS_03_Pink","pink",.31,.565)]
for n,c,lo,hi in pants_specs:
    make_surface(n,Z(lo),Z(hi),M[c],1.045,1.0)

# Eye-color material palette for the character editor. These are material assets;
# actual iris-only assignment needs the final eye mesh to expose a separate iris slot.
for eye_key in ("eye_brown","eye_blue","eye_green","eye_hazel","eye_gray"):
    M[eye_key]["arash_library_asset"]=True
    M[eye_key]["asset_kind"]="eye_iris_material"
    M[eye_key]["review_status"]="palette_ready_requires_iris_material_slot"

# Hair prototype: scalp surface is extracted from the actual head mesh; ponytail groom is a head-bone curve.
# This is a first fitted asset, not yet artist-approved; render and head-motion QA remain mandatory.
headbone=next((b for b in rig.data.bones if b.use_deform and "head" in b.name.lower()),None)
if not headbone: raise RuntimeError("No deform head bone found")
print("ARASH_HAIR_STATUS=head_fitted_scalp_and_ponytail_prototype")

# Measure the head in world space for face-local eyebrow placement.
headpts=[p for p in verts if p.z>Z(.82)]
if len(headpts)<8:
    raise RuntimeError("Insufficient head vertices for facial feature fitting")
hx=(min(p.x for p in headpts)+max(p.x for p in headpts))/2
hy=(min(p.y for p in headpts)+max(p.y for p in headpts))/2
hz1=max(p.z for p in headpts)
hr=max((max(p.x for p in headpts)-min(p.x for p in headpts))/2,height*.035)

# Head-local ponytail: duplicate only upward-facing scalp polygons from the
# actual character head surface. This avoids guessed ellipsoid caps covering eyes.
head_faces=[]
head_zmin=min(p.z for p in headpts); head_zmax=max(p.z for p in headpts)
head_span=max(head_zmax-head_zmin,height*.04)
for poly in body.data.polygons:
    world_center=sum((mw @ body.data.vertices[k].co for k in poly.vertices),Vector())/len(poly.vertices)
    world_normal=(mw.to_3x3() @ poly.normal).normalized()
    if world_center.z > head_zmin+head_span*.57 and world_normal.z > .18:
        if all((mw @ body.data.vertices[k].co).z > head_zmin+head_span*.48 for k in poly.vertices):
            head_faces.append((poly,world_normal))
if not head_faces:
    raise RuntimeError("Cannot identify upward-facing scalp polygons on the actual head mesh")
scalp_ids=sorted({idx for poly,norm in head_faces for idx in poly.vertices})
scalp_map={old:new for new,old in enumerate(scalp_ids)}
scalp_verts=[]
for old in scalp_ids:
    p=mw @ body.data.vertices[old].co
    # Slightly offset from skin to prevent z-fighting; preserve the real skull contour.
    scalp_verts.append(tuple(p+Vector((0,0,height*.0025))))
scalp_faces=[[scalp_map[k] for k in poly.vertices] for poly,norm in head_faces]
scalp_mesh=bpy.data.meshes.new("HAIR_04_Ponytail_ScalpFit_Mesh")
scalp_mesh.from_pydata(scalp_verts,[],scalp_faces);scalp_mesh.update()
scalp=bpy.data.objects.new("HAIR_04_Ponytail_ScalpFit",scalp_mesh);lib.objects.link(scalp)
scalp.data.materials.append(M["blonde"])
for p in scalp_mesh.polygons:p.use_smooth=True
scalp.parent=rig;scalp.parent_type="BONE";scalp.parent_bone=headbone.name
scalp.matrix_parent_inverse=(rig.matrix_world @ rig.pose.bones[headbone.name].matrix).inverted()
scalp["arash_library_asset"]=True;scalp["asset_kind"]="head_fitted_scalp_mesh"
scalp["review_status"]="head_surface_fit_requires_render_review"
# A single tapered, groomed ponytail curve starts behind the crown; it is not
# a bundle of oversized rods and does not cross the face.
ponytail_points=[
    (hx,hy+hr*.34,hz1-head_span*.12),
    (hx+hr*.08,hy+hr*.62,hz1-head_span*.20),
    (hx+hr*.12,hy+hr*.88,hz1-head_span*.42),
    (hx+hr*.10,hy+hr*1.02,hz1-head_span*.68),
]
hair_curve=bpy.data.curves.new("HAIR_04_Ponytail_Groom_Curve","CURVE")
hair_curve.dimensions="3D";hair_curve.resolution_u=16
hair_curve.bevel_depth=max(hr*.075,height*.004);hair_curve.bevel_resolution=5
sp=hair_curve.splines.new("BEZIER");sp.bezier_points.add(len(ponytail_points)-1)
for bp,co in zip(sp.bezier_points,ponytail_points):
    bp.co=co;bp.handle_left_type="AUTO";bp.handle_right_type="AUTO"
hair=bpy.data.objects.new("HAIR_04_Ponytail_Groom",hair_curve);lib.objects.link(hair)
hair.data.materials.append(M["blonde"])
hair.parent=rig;hair.parent_type="BONE";hair.parent_bone=headbone.name
hair.matrix_parent_inverse=(rig.matrix_world @ rig.pose.bones[headbone.name].matrix).inverted()
hair["arash_library_asset"]=True;hair["asset_kind"]="hairstyle_curve"
hair["review_status"]="simple_groom_requires_render_and_motion_review"

# Build paired, tapered eyebrows from the actual eye-object positions.
# The face camera looks toward the character from negative Y.
eye_objs=[o for o in bpy.data.objects if o.type=="MESH" and "eye" in o.name.lower() and "eyelash" not in o.name.lower()]
eye_centers=[]
for eye in eye_objs:
    pts=[eye.matrix_world @ Vector(corner) for corner in eye.bound_box]
    if pts:
        eye_centers.append(sum(pts,Vector())/len(pts))
if len(eye_centers)>=2:
    eye_centers=sorted(eye_centers,key=lambda p:p.x)[:2]
    brow_mat=material("ARASH Eyebrow Honey Blonde",(.34,.19,.075),.82)
    for idx,ec in enumerate(eye_centers):
        width=max(height*.045,hr*.24)
        sign=-1 if idx==0 else 1
        coords=[
          (ec.x-width*.62,ec.y-height*.009,ec.z+height*.022),
          (ec.x,ec.y-height*.016,ec.z+height*.038),
          (ec.x+width*.62,ec.y-height*.009,ec.z+height*.022)]
        cu=bpy.data.curves.new("ARASH_EYEBROW_"+str(idx+1)+"_Curve","CURVE")
        cu.dimensions="3D";cu.bevel_depth=height*.004;cu.bevel_resolution=4
        sp=cu.splines.new("BEZIER");sp.bezier_points.add(2)
        for bp,co in zip(sp.bezier_points,coords):
            bp.co=co;bp.handle_left_type="AUTO";bp.handle_right_type="AUTO"
        brow=bpy.data.objects.new("ARASH_EYEBROW_"+str(idx+1),cu);lib.objects.link(brow);brow.data.materials.append(brow_mat)
        brow.parent=rig;brow.parent_type="BONE";brow.parent_bone=headbone.name
        brow.matrix_parent_inverse=(rig.matrix_world @ rig.pose.bones[headbone.name].matrix).inverted()
        brow["arash_library_asset"]=True;brow["asset_kind"]="eyebrow_curve";brow["review_status"]="prototype_requires_face_review"
else:
    print("ARASH_EYEBROW_WARNING=eye objects not found; eyebrow curves not generated")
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
        cu=bpy.data.curves.new(name+"_LACE_"+str(k+1)+"_"+side_name,"CURVE")
        cu.dimensions="3D";cu.bevel_depth=height*.0018;cu.bevel_resolution=2
        sp=cu.splines.new("POLY");sp.points.add(len(coords)-1)
        for point,co in zip(sp.points,coords): point.co=(*co,1)
        lace=bpy.data.objects.new(name+"_LACE_"+str(k+1)+"_"+side_name,cu)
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
        for ob in [o for o in lib.objects if o.name.startswith(nm+"_LACE_") and o.name.endswith("_"+("L" if side<0 else "R"))]:
            side_name="L" if side<0 else "R"
            bone=foot_bone_name(side_name);world=ob.matrix_world.copy()
            ob.parent=rig;ob.parent_type="BONE";ob.parent_bone=bone
            ob.matrix_parent_inverse=(rig.matrix_world @ rig.pose.bones[bone].matrix).inverted()
            ob.matrix_world=world

# Keep alternatives in the library but expose only the requested first outfit by default.
selected_prefixes=(
    "TEE_02_White",
    "SKIRT_01_Denim_Aline",
    "ARASH_EYEBROW_",
    "HAIR_04_Ponytail_",
    "SNEAKER_06_White_Pink",
    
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
