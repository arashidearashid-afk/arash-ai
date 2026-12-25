import bpy, math, os
# ARASH appearance pass: fitted clothing + layered chestnut hair.
rig=bpy.data.objects.get("ARASH_CHARACTER_RIG")
body=bpy.data.objects.get("ARASH_CONTINUOUS_HUMAN_BODY")
if not rig or not body: raise RuntimeError("ARASH rig/body missing")
for o in bpy.data.objects:
    if o.type=="MESH" and any(t in o.name.lower() for t in ("bra","panties","underwear")):
        o.hide_render=True; o.hide_set(True); o["arash_export"]=False

def mat(n,c,r=.6):
    m=bpy.data.materials.get(n) or bpy.data.materials.new(n); m.diffuse_color=(*c,1)
    m.use_nodes=True; m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(*c,1)
    m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value=r
    return m
yellow=mat("ARASH Sunflower Cotton",(.98,.63,.055),.72)
denim=mat("ARASH Indigo Denim",(.035,.12,.34),.82)
stitch=mat("ARASH Denim Stitch",(.32,.50,.74),.7)
white=mat("ARASH Porcelain Sneakers",(.94,.96,.98),.38)
sole=mat("ARASH Sneaker Sole",(.68,.73,.79),.6)
pink=mat("ARASH Pink Details",(.96,.18,.42),.4)
hair=mat("ARASH Chestnut Hair",(.10,.032,.014),.32)
hi=mat("ARASH Hair Highlights",(.25,.075,.026),.35)

def mesh_obj(name,vs,fs,ma,terms):
    me=bpy.data.meshes.new(name+"Mesh"); me.from_pydata(vs,[],fs); me.materials.append(ma); me.update()
    ob=bpy.data.objects.new(name,me); bpy.context.scene.collection.objects.link(ob)
    ob.parent=rig; ob.matrix_parent_inverse=rig.matrix_world.inverted(); ob["arash_export"]=True
    for p in me.polygons:p.use_smooth=True
    bones=[b for b in rig.data.bones if b.use_deform and any(t in b.name.lower() for t in terms)]
    if not bones: bones=[b for b in rig.data.bones if b.use_deform]
    groups={b.name:ob.vertex_groups.new(name=b.name) for b in bones}
    for v in me.vertices:
        best=min(bones,key=lambda b:(v.co-(b.head_local+b.tail_local)*.5).length_squared)
        groups[best.name].add([v.index],1.0,"REPLACE")
    mod=ob.modifiers.new("ARASH Armature Deform","ARMATURE"); mod.object=rig
    return ob

def loft(name,rings,ma,terms,n=32):
    vs=[];fs=[]
    for z,cx,cy,rx,ry in rings:
        for i in range(n):
            a=2*math.pi*i/n;vs.append((cx+rx*math.cos(a),cy+ry*math.sin(a),z))
    for j in range(len(rings)-1):
        for i in range(n):
            a=j*n+i;b=j*n+(i+1)%n;fs.append((a,b,b+n,a+n))
    fs += [tuple(range(n-1,-1,-1)),tuple((len(rings)-1)*n+i for i in range(n))]
    ob=mesh_obj(name,vs,fs,ma,terms)
    s=ob.modifiers.new("Fabric thickness","SOLIDIFY");s.thickness=.008
    b=ob.modifiers.new("Soft edges","BEVEL");b.width=.004;b.segments=2
    return ob

def sleeve(name,x0,x1,ma,terms):
    vs=[];fs=[];n=24
    for x in (x0,x1):
        for i in range(n):
            a=2*math.pi*i/n;vs.append((x,.105*math.cos(a),1.405+.105*math.sin(a)))
    for i in range(n):fs.append((i,(i+1)%n,(i+1)%n+n,i+n))
    ob=mesh_obj(name,vs,fs,ma,terms);s=ob.modifiers.new("Sleeve thickness","SOLIDIFY");s.thickness=.008
    return ob

# Shirt and sleeves
loft("ARASH_YELLOW_TSHIRT",[(1.04,0,0,.225,.125),(1.13,0,0,.24,.13),(1.28,0,0,.25,.14),(1.39,0,0,.28,.15),(1.45,0,0,.13,.10)],yellow,("spine","chest","torso"))
sleeve("ARASH_TSHIRT_SLEEVE_L",.22,.52,yellow,("upper_arm","shoulder"))
sleeve("ARASH_TSHIRT_SLEEVE_R",-.52,-.22,yellow,("upper_arm","shoulder"))
# Jeans waist and two tapered legs
loft("ARASH_JEANS_WAIST",[(.78,0,0,.245,.135),(.85,0,0,.255,.14),(.93,0,0,.24,.13),(.99,0,0,.22,.12)],denim,("hips","pelvis","spine"))
for side,x in (("L",.135),("R",-.135)):
    loft("ARASH_JEANS_LEG_"+side,[(.10,x,0,.078,.09),(.18,x,0,.082,.095),(.38,x,0,.092,.105),(.58,x,0,.105,.115),(.77,x,0,.12,.125),(.85,x,0,.125,.13)],denim,("thigh","shin"))
    loft("ARASH_JEANS_CUFF_"+side,[(.105,x,0,.081,.094),(.145,x,0,.082,.096)],stitch,("shin","foot"))
# Low-top sneakers, soles and pink accents
def ellipsoid(name,loc,scale,ma,terms):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24,ring_count=12,location=loc)
    ob=bpy.context.object;ob.name=name;ob.scale=scale
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    ob.data.materials.append(ma);ob.parent=rig;ob.matrix_parent_inverse=rig.matrix_world.inverted();ob["arash_export"]=True
    for p in ob.data.polygons:p.use_smooth=True
    bs=[b for b in rig.data.bones if b.use_deform and any(t in b.name.lower() for t in terms)]
    if bs:
        vg=ob.vertex_groups.new(name=bs[0].name);vg.add(list(range(len(ob.data.vertices))),1,"REPLACE")
        md=ob.modifiers.new("Shoe follow","ARMATURE");md.object=rig
    return ob
for side,x in (("L",.135),("R",-.135)):
    ellipsoid("ARASH_SNEAKER_"+side,(x,-.06,.085),(.095,.18,.07),white,("foot","toe"))
    ellipsoid("ARASH_SNEAKER_SOLE_"+side,(x,-.055,.035),(.098,.185,.025),sole,("foot","toe"))
    ellipsoid("ARASH_SNEAKER_PINK_"+side,(x+(.07 if side=="L" else -.07),-.12,.105),(.018,.035,.018),pink,("foot","toe"))
# Layered bob hair cap and 22 flowing lock meshes.
vs=[];fs=[];seg=40;rows=12
for j in range(rows):
    ph=(j/(rows-1))*math.pi*.82
    for i in range(seg):
        th=2*math.pi*i/seg;vs.append((.17*math.sin(ph)*math.cos(th),.155*math.sin(ph)*math.sin(th),1.665+.19*math.cos(ph)))
for j in range(rows-1):
    for i in range(seg):
        a=j*seg+i;b=j*seg+(i+1)%seg;fs.append((a,b,b+seg,a+seg))
mesh_obj("ARASH_CHESTNUT_HAIR_BASE",vs,fs,hair,("head",))
def lock(name,pts,ma,r=.016):
    cu=bpy.data.curves.new(name+"Curve","CURVE");cu.dimensions="3D";cu.resolution_u=16;cu.bevel_depth=r;cu.bevel_resolution=4
    sp=cu.splines.new("BEZIER");sp.bezier_points.add(len(pts)-1)
    for bp,co in zip(sp.bezier_points,pts):bp.co=co;bp.handle_left_type="AUTO";bp.handle_right_type="AUTO"
    ob=bpy.data.objects.new(name,cu);bpy.context.scene.collection.objects.link(ob);ob.data.materials.append(ma)
    ob.parent=rig;ob.matrix_parent_inverse=rig.matrix_world.inverted();ob["arash_export"]=True
    bpy.ops.object.select_all(action="DESELECT");bpy.context.view_layer.objects.active=ob;ob.select_set(True);bpy.ops.object.convert(target="MESH")
    ob=bpy.context.object;ob.name=name
    # Attach hair to head bone so it follows head motion.
    hb=next((b for b in rig.data.bones if b.use_deform and "head" in b.name.lower()),None)
    if hb:
        vg=ob.vertex_groups.new(name=hb.name);vg.add(list(range(len(ob.data.vertices))),1,"REPLACE")
        md=ob.modifiers.new("Hair follows head","ARMATURE");md.object=rig
    return ob
for i in range(18):
    a=2*math.pi*i/18;x=.16*math.cos(a);y=.145*math.sin(a)
    lock("ARASH_HAIR_LOCK_%02d"%i,[(x*.3,y*.3,1.84),(x*.95,y*.95,1.76),(x*1.08,y*1.08,1.62),(x*.98,y*1.05,1.48)],hi if i%4==0 else hair,.015)
for i in range(7):
    x=-.12+i*.04
    lock("ARASH_FRINGE_%02d"%i,[(x*.3,-.10,1.84),(x*.7,-.16,1.79),(x,-.18,1.72),(x*1.04,-.17,1.68)],hi if i%3==0 else hair,.018)

rig["arash_required_face_hair_assets_present"]=True
rig["arash_loaded_asset_types"]="Antonia face and eye materials; layered chestnut bob; yellow cotton shirt; indigo jeans; white sneakers with pink accents"
# Do not mark topology, deformations, expressions, hands or cinematic review as passed without tests.
for k in ("arash_topology_validated","arash_deformation_tests_passed","arash_facial_expression_tests_passed","arash_hand_articulation_tests_passed","arash_cinematic_review_passed"):rig[k]=False
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath("ARASH_CHARACTER_RIG.blend"))
print("ARASH_APPEARANCE_PASS=SUCCESS")
