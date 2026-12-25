import bpy, math, os
# ARASH appearance pass v2: pink fitted top, denim skirt, sneakers, high ponytail and brows.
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
pink=mat("ARASH Rose Pink Fabric",(.92,.20,.43),.58)
denim=mat("ARASH Indigo Denim",(.035,.12,.34),.82)
stitch=mat("ARASH Denim Stitch",(.48,.62,.82),.7)
white=mat("ARASH Porcelain Sneakers",(.96,.97,1.0),.34)
sole=mat("ARASH Sneaker Sole",(.72,.76,.82),.58)
pink_detail=mat("ARASH Pink Details",(.98,.38,.60),.38)
hair=mat("ARASH Chestnut Hair",(.075,.022,.009),.28)
hi=mat("ARASH Hair Highlights",(.22,.065,.022),.30)
brow=mat("ARASH Chestnut Eyebrows",(.055,.018,.008),.42)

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

# Fitted rose-pink top with short sleeves and a clean neckline.
loft("ARASH_PINK_FITTED_TOP",[(1.045,0,0,.222,.127),(1.12,0,0,.235,.132),(1.25,0,0,.245,.137),(1.36,0,0,.265,.145),(1.405,0,0,.205,.12)],pink,("spine","chest","torso"))
sleeve("ARASH_PINK_SLEEVE_L",.22,.43,pink,("upper_arm","shoulder"))
sleeve("ARASH_PINK_SLEEVE_R",-.43,-.22,pink,("upper_arm","shoulder"))
# Denim mini-skirt: fitted waistband and gently flared hem.
loft("ARASH_DENIM_SKIRT_WAIST",[(.865,0,0,.245,.137),(.925,0,0,.25,.14),(.965,0,0,.245,.137)],denim,("hips","pelvis","spine"))
loft("ARASH_DENIM_SKIRT_BODY",[(.70,0,0,.285,.155),(.735,0,0,.29,.16),(.82,0,0,.265,.15),(.91,0,0,.25,.14)],denim,("hips","pelvis","spine"))
loft("ARASH_SKIRT_HEM_TRIM",[(.695,0,0,.287,.157),(.712,0,0,.288,.158)],stitch,("hips","pelvis"))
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
    ellipsoid("ARASH_SNEAKER_PINK_"+side,(x+(.07 if side=="L" else -.07),-.12,.105),(.018,.035,.018),pink_detail,("foot","toe"))
# Smooth scalp cap, high ponytail, flowing locks and shaped eyebrows.
vs=[];fs=[];seg=48;rows=14
for j in range(rows):
    ph=(j/(rows-1))*math.pi*.88
    for i in range(seg):
        th=2*math.pi*i/seg
        vs.append((.17*math.sin(ph)*math.cos(th),.155*math.sin(ph)*math.sin(th),1.665+.19*math.cos(ph)))
for j in range(rows-1):
    for i in range(seg):
        aa=j*seg+i;bb=j*seg+(i+1)%seg;fs.append((aa,bb,bb+seg,aa+seg))
mesh_obj("ARASH_CHESTNUT_HAIR_BASE",vs,fs,hair,("head",))
def lock(name,pts,ma,r=.016):
    cu=bpy.data.curves.new(name+"Curve","CURVE");cu.dimensions="3D";cu.resolution_u=20;cu.bevel_depth=r;cu.bevel_resolution=5
    sp=cu.splines.new("BEZIER");sp.bezier_points.add(len(pts)-1)
    for bp,co in zip(sp.bezier_points,pts):
        bp.co=co;bp.handle_left_type="AUTO";bp.handle_right_type="AUTO"
    ob=bpy.data.objects.new(name,cu);bpy.context.scene.collection.objects.link(ob);ob.data.materials.append(ma)
    ob.parent=rig;ob.matrix_parent_inverse=rig.matrix_world.inverted();ob["arash_export"]=True
    bpy.ops.object.select_all(action="DESELECT");bpy.context.view_layer.objects.active=ob;ob.select_set(True);bpy.ops.object.convert(target="MESH")
    ob=bpy.context.object;ob.name=name
    hb=next((bn for bn in rig.data.bones if bn.use_deform and "head" in bn.name.lower()),None)
    if hb:
        vg=ob.vertex_groups.new(name=hb.name);vg.add(list(range(len(ob.data.vertices))),1,"REPLACE")
        md=ob.modifiers.new("Hair or brow follows head","ARMATURE");md.object=rig
    return ob
# Face-framing strands.
for i in range(16):
    ang=math.pi*(.12+i*.76/15)
    x=.16*math.cos(ang);y=-.145*math.sin(ang)
    lock("ARASH_FACE_FRAME_LOCK_%02d"%i,[(x*.8,y*.7,1.79),(x*1.04,y,1.72),(x*1.08,y*.95,1.60),(x*.95,y*.9,1.51)],hi if i%4==0 else hair,.012)
# High ponytail rooted at the back crown.
lock("ARASH_PONYTAIL_CORE",[(0,.105,1.80),(0,.22,1.79),(0,.34,1.69),(0,.39,1.52),(0,.34,1.36)],hair,.052)
for i in range(11):
    x=(i-5)*.014; sway=((i%3)-1)*.025
    lock("ARASH_PONYTAIL_LOCK_%02d"%i,[(x*.35,.12,1.80),(x,.23,1.78),(x*1.45+sway,.36,1.66),(x*1.8+sway,.40,1.49),(x*1.5+sway,.34,1.34)],hi if i%3==0 else hair,.014)
# Pink hair tie.
bpy.ops.mesh.primitive_torus_add(major_radius=.055,minor_radius=.012,major_segments=32,minor_segments=10,location=(0,.19,1.78),rotation=(math.pi/2,0,0))
tie=bpy.context.object;tie.name="ARASH_PINK_PONYTAIL_TIE";tie.data.materials.append(pink_detail);tie.parent=rig;tie.matrix_parent_inverse=rig.matrix_world.inverted();tie["arash_export"]=True
# Tapered arched eyebrows above the eyes; face points toward negative Y.
for side,x in (("L",-.058),("R",.058)):
    lock("ARASH_EYEBROW_"+side,[(x-.035,-.151,1.724),(x,-.166,1.739),(x+.035,-.151,1.724)],brow,.009)
rig["arash_required_face_hair_assets_present"]=True
rig["arash_loaded_asset_types"]="Antonia base; chestnut high ponytail with layered locks and pink tie; shaped eyebrows; rose-pink fitted top; indigo denim mini-skirt; white sneakers with pink accents"
# Do not mark topology, deformations, expressions, hands or cinematic review as passed without tests.
for k in ("arash_topology_validated","arash_deformation_tests_passed","arash_facial_expression_tests_passed","arash_hand_articulation_tests_passed","arash_cinematic_review_passed"):rig[k]=False
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath("ARASH_CHARACTER_RIG.blend"))
print("ARASH_APPEARANCE_PASS_V2=SUCCESS")
