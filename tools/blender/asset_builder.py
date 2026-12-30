# ARASH procedural environment and hard-surface builder v0.3
# Builds detailed, editable Blender assets using explicit modeling recipes.
# These are procedural prototypes; production readiness requires visual QA.
import bpy, json, os, math, random
from mathutils import Vector

OUT=os.environ.get("ARASH_ASSET_OUTPUT","ARASH_ASSET_LIBRARY.blend")
REPORT=os.environ.get("ARASH_ASSET_REPORT","ARASH_ASSET_BUILD_REPORT.json")
random.seed(42)

def mat(name,color,metallic=0.0,roughness=.55):
    m=bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.diffuse_color=(*color,1);m.use_nodes=True
    p=m.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value=(*color,1)
    p.inputs["Metallic"].default_value=metallic
    p.inputs["Roughness"].default_value=roughness
    return m

M={
 "body":mat("ARASH | Aircraft enamel",(.12,.29,.52),.55,.28),
 "glass":mat("ARASH | Tinted glass",(.018,.075,.12),.25,.16),
 "rubber":mat("ARASH | Rubber",(.018,.022,.03),.05,.82),
 "metal":mat("ARASH | Brushed alloy",(.58,.66,.72),.8,.24),
 "wall":mat("ARASH | Warm plaster",(.72,.53,.36)),
 "roof":mat("ARASH | Terracotta roof",(.32,.065,.035)),
 "leaf":mat("ARASH | Deep foliage",(.055,.25,.075)),
 "leaf2":mat("ARASH | Light foliage",(.12,.39,.09)),
 "wood":mat("ARASH | Bark",(.22,.095,.035)),
 "rock":mat("ARASH | Granite",(.22,.27,.31)),
 "snow":mat("ARASH | Snow",(.88,.93,.98),0,.8),
 "cloud":mat("ARASH | Cloud",(.88,.94,1.0)),
 "ground":mat("ARASH | Forest floor",(.075,.19,.075)),
 "trim":mat("ARASH | Ivory trim",(.82,.78,.68)),
 "glasshouse":mat("ARASH | Window glass",(.025,.16,.22),.2,.2)
}

def finish(obj,name,material,parent):
    obj.name=name
    if material: obj.data.materials.append(material)
    if parent: obj.parent=parent
    if obj.type=="MESH":
        for p in obj.data.polygons:p.use_smooth=True
    obj["arash_asset_part"]=True
    return obj

def mesh_obj(name,verts,faces,material,parent, smooth=False):
    mesh=bpy.data.meshes.new(name+"Mesh");mesh.from_pydata(verts,[],faces);mesh.materials.append(material);mesh.update()
    obj=bpy.data.objects.new(name,mesh);bpy.context.collection.objects.link(obj)
    if parent:obj.parent=parent
    obj["arash_asset_part"]=True
    for p in mesh.polygons:p.use_smooth=smooth
    return obj

def cube(name,loc,scale,material,parent,bevel=.04):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc)
    o=bpy.context.object;o.dimensions=scale
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    finish(o,name,material,parent)
    if bevel:
        mod=o.modifiers.new("Soft manufactured edges","BEVEL");mod.width=bevel;mod.segments=3
        o.modifiers.new("Weighted corner normals","WEIGHTED_NORMAL")
    return o

def uv(name,loc,scale,material,parent,segments=32):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments,ring_count=16,location=loc)
    o=bpy.context.object;o.scale=scale
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    return finish(o,name,material,parent)

def cyl(name,loc,radius,depth,material,parent,rotation=(0,0,0),vertices=24):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices,radius=radius,depth=depth,location=loc,rotation=rotation)
    return finish(bpy.context.object,name,material,parent)

def cone(name,loc,r1,r2,depth,material,parent,vertices=12):
    bpy.ops.mesh.primitive_cone_add(vertices=vertices,radius1=r1,radius2=r2,depth=depth,location=loc)
    return finish(bpy.context.object,name,material,parent)

def root(name):
    o=bpy.data.objects.new(name,None);bpy.context.collection.objects.link(o)
    o.empty_display_type="PLAIN_AXES";o["arash_asset_root"]=True
    return o

def build_airplane():
    r=root("ARASH_AIRPLANE_ROOT")
    # Elliptical lofted fuselage: nose, cabin, and tapered tail.
    rings=[(-3.7,.04,.05),(-3.25,.25,.24),(-2.5,.34,.32),(1.8,.34,.32),(2.8,.25,.24),(3.5,.09,.10)]
    verts=[]
    for x,ry,rz in rings:
        for i in range(16):
            a=2*math.pi*i/16
            verts.append((x,ry*math.cos(a),1.45+rz*math.sin(a)))
    faces=[]
    for j in range(len(rings)-1):
        for i in range(16):
            a=j*16+i;b=j*16+(i+1)%16
            faces.append((a,b,b+16,a+16))
    faces.extend([tuple(range(15,-1,-1)),tuple((len(rings)-1)*16+i for i in range(16))])
    mesh_obj("Aerodynamic fuselage",verts,faces,M["body"],r,True)
    # Swept wings with thickness and tapered tips.
    def wing(name,side,span,chord):
        outline=[(-1.0,0),(.9,0),(.35,side*span),(-.25,side*span)]
        vv=[]
        for z in (1.34,1.48):
            vv += [(x,y,z) for x,y in outline]
        ff=[(0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)]
        ob=mesh_obj(name,vv,ff,M["metal"],r)
        bevel=ob.modifiers.new("Wing edge radius","BEVEL");bevel.width=.045;bevel.segments=2
    wing("Swept main wing left",1,5.1,2.0);wing("Swept main wing right",-1,5.1,2.0)
    wing("Tailplane left",1,2.0,1.0);wing("Tailplane right",-1,2.0,1.0)
    fin=mesh_obj("Vertical tail fin",[(2.35,0,1.55),(3.35,0,1.55),(2.95,0,2.65),(2.55,0,2.65),
                                     (2.35,.12,1.55),(3.35,.12,1.55),(2.95,.12,2.65),(2.55,.12,2.65)],
                 [(0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)],M["body"],r)
    # Passenger windows along both sides.
    for side in (-1,1):
        for x in [-2.0,-1.45,-.9,-.35,.2,.75,1.3,1.75]:
            uv("Passenger window",(x,side*.333,1.56),(.105,.025,.075),M["glass"],r,16)
    uv("Cockpit windshield",(-3.0,0,1.61),(.27,.245,.17),M["glass"],r)
    # Twin under-wing turbofan nacelles.
    for side in (-1,1):
        x=-.35;y=side*2.15
        cyl("Engine nacelle",(x,y,1.05),.34,1.35,M["body"],r,(0,math.pi/2,0),32)
        cyl("Engine intake rim",(x-.69,y,1.05),.29,.08,M["metal"],r,(0,math.pi/2,0),32)
        cyl("Engine dark intake",(x-.745,y,1.05),.22,.025,M["glass"],r,(0,math.pi/2,0),32)
    return r

def build_house():
    r=root("ARASH_HOUSE_ROOT")
    cube("Stone foundation",(0,0,.18),(4.45,3.72,.36),M["rock"],r,.09)
    cube("Main plaster walls",(0,0,1.48),(4.2,3.5,2.6),M["wall"],r,.07)
    # True gable end geometry with a visible triangular attic face.
    for side in (-1,1):
        y=side*1.76
        mesh_obj("Triangular gable", [(-2.1,y,2.76),(2.1,y,2.76),(0,y,4.05)],
                 [(0,1,2)],M["wall"],r)
    # Thick pitched roof, ridge cap and individually modeled terracotta tile courses.
    slope=math.atan2(1.46,2.05)
    for side in (-1,1):
        ob=mesh_obj("Pitched roof plane",[(-2.4,0,4.12),(2.4,0,4.12),(2.4,side*2.12,2.62),(-2.4,side*2.12,2.62)],
                    [(0,1,2,3)],M["roof"],r)
        solid=ob.modifiers.new("Roof thickness","SOLIDIFY");solid.thickness=.16
        bevel=ob.modifiers.new("Roof edge","BEVEL");bevel.width=.045;bevel.segments=3
        for row in range(5):
            y=side*(.28+row*.36);z=4.12-(abs(y)/2.12)*1.5+.11
            for col in range(10):
                x=-2.12+col*.47+(row%2)*.12
                tile=cube("Individual roof tile",(x,y,z),(.43,.34,.075),M["roof"],r,.035)
                tile.rotation_euler[0]=-side*slope
    cyl("Ridge cap",(0,0,4.16),.12,4.9,M["trim"],r,(0,math.pi/2,0),24)
    # Chimney with cap and subtle masonry bands.
    cube("Chimney",(1.45,.65,4.35),(.55,.55,1.15),M["wall"],r,.045)
    cube("Chimney cap",(1.45,.65,4.94),(.68,.68,.12),M["rock"],r,.035)
    for z in (4.12,4.32,4.52):
        cube("Chimney masonry band",(1.45,.365,z),(.55,.035,.035),M["trim"],r,.008)
    cube("Front door",(0,-1.79,.95),(.82,.09,1.9),M["wood"],r,.035)
    cube("Door inset",(0,-1.845,1.05),(.58,.025,1.35),M["trim"],r,.015)
    uv("Door knob",(.28,-1.88,.95),(.045,.035,.045),M["metal"],r,16)
    # Covered entrance porch and two broad steps.
    cube("Porch platform",(0,-2.05,.28),(2.0,.75,.22),M["rock"],r,.06)
    cube("Lower porch step",(0,-2.38,.13),(2.25,.42,.18),M["trim"],r,.045)
    for x in (-.88,.88):
        cyl("Porch support column",(x,-2.28,1.42),.075,2.25,M["trim"],r,vertices=16)
    cube("Porch lintel",(0,-2.28,2.48),(2.0,.18,.16),M["trim"],r,.035)
    for x in (-1.25,1.25):
        cube("Window frame",(x,-1.79,1.75),(.95,.1,.95),M["trim"],r,.025)
        cube("Window glass",(x,-1.85,1.75),(.78,.035,.78),M["glasshouse"],r,.015)
        cube("Window mullion vertical",(x,-1.88,1.75),(.045,.025,.78),M["trim"],r,.008)
        cube("Window mullion horizontal",(x,-1.88,1.75),(.78,.025,.045),M["trim"],r,.008)
    for x in (-1.5,1.5):
        cube("Corner trim",(x,-1.78,1.35),(.09,.08,2.65),M["trim"],r,.02)
    return r

def build_tree_at(name,x,y,scale=1.0,kind="broadleaf",parent=None):
    r=root(name) if parent is None else parent
    h=3.0*scale
    cyl("Tree trunk",(x,y,h*.42),.19*scale,h*.84,M["wood"],r,vertices=16)
    # Branches are tapered and lean outward.
    for i in range(5):
        z=h*(.38+i*.105);ang=i*2.4
        dx=math.cos(ang)*.55*scale;dy=math.sin(ang)*.55*scale
        branch=cyl("Branch",(x+dx*.5,y+dy*.5,z+.18*scale),.065*scale,.9*scale,M["wood"],r)
        branch.rotation_euler=(dy*.6,-dx*.6,0)
    if kind=="pine":
        for i in range(4):
            z=h*(.52+i*.14)
            cone("Layered pine foliage",(x,y,z),(.95-i*.15)*scale,.03*scale,1.0*scale,M["leaf"],r,12)
    else:
        for i,(dx,dy,dz,s) in enumerate([(-.55,0,.0,.78),(.48,.05,.05,.82),(0,-.48,.08,.8),(0,.48,.12,.76),(0,0,.55,.88)]):
            uv("Leaf canopy cluster",(x+dx*scale,y+dy*scale,h*.78+dz*scale),(s*scale,s*.82*scale,s*.9*scale),M["leaf"] if i%2 else M["leaf2"],r,24)
    return r

def build_tree():
    r=root("ARASH_TREE_ROOT")
    build_tree_at("Broadleaf tree",0,0,1.0,"broadleaf",r)
    return r

def build_mountain():
    r=root("ARASH_MOUNTAIN_ROOT")
    # Height-field terrain with deterministic ridges and irregular peaks.
    n=32;size=5.5;verts=[]
    for j in range(n+1):
        y=-size+2*size*j/n
        for i in range(n+1):
            x=-size+2*size*i/n
            ridge=math.sin(x*.72+math.cos(y*.55))*math.cos(y*.66)*.6
            peak=3.8*math.exp(-((x-.8)**2+(y+.4)**2)/5.5)
            secondary=2.0*math.exp(-((x+3.0)**2+(y-2.0)**2)/3.2)
            z=max(.08, .35+peak+secondary+ridge+0.22*math.sin(x*1.7)*math.cos(y*1.3))
            verts.append((x,y,z))
    faces=[]
    for j in range(n):
        for i in range(n):
            a=j*(n+1)+i
            faces.append((a,a+1,a+n+2,a+n+1))
    ob=mesh_obj("Sculpted mountain terrain",verts,faces,M["rock"],r,True)
    # Snow is assigned directly to high terrain faces, so it follows the summit instead of floating.
    ob.data.materials.append(M["snow"])
    for poly in ob.data.polygons:
        avg=sum(ob.data.vertices[i].co.z for i in poly.vertices)/len(poly.vertices)
        if avg>2.65: poly.material_index=1
    sub=ob.modifiers.new("Terrain smoothing","SUBSURF");sub.levels=1
    solid=ob.modifiers.new("Terrain thickness","SOLIDIFY");solid.thickness=-.35
    # Layered foothill shoulders and exposed rock spurs add a readable mountain silhouette.
    for loc,sc in [((-3.7,-1.2,1.05),(1.8,1.4,.85)),((3.5,1.8,.85),(1.7,1.5,.7))]:
        uv("Rocky mountain shoulder",loc,sc,M["rock"],r,24)
    return r

def build_cloud():
    r=root("ARASH_CLOUD_ROOT")
    for name,loc,scale in [
        ("Cloud center",(0,0,0),(1.0,.55,.55)),("Cloud left",(-.75,0,-.12),(.72,.48,.42)),
        ("Cloud right",(.72,0,-.1),(.78,.5,.44)),("Cloud top",(.05,0,.34),(.68,.48,.5))]:
        uv(name,loc,scale,M["cloud"],r)
    return r

def build_forest():
    r=root("ARASH_FOREST_ROOT")
    # Ground patch and a varied, non-grid arrangement of trees.
    cube("Forest terrain",(0,0,-.22),(15,13,.4),M["ground"],r,.18)
    placements=[(-5,-3,1.2,"pine"),(-3,-4,.9,"broadleaf"),(0,-4,1.3,"pine"),
                (3,-3,1.0,"broadleaf"),(5,-1,1.25,"pine"),(-5,1,.95,"broadleaf"),
                (-2,1,1.35,"pine"),(1,1,1.0,"broadleaf"),(4,3,1.15,"pine"),
                (-4,4,1.2,"pine"),(-1,4,.9,"broadleaf"),(2,5,1.25,"pine")]
    for i,(x,y,s,k) in enumerate(placements):
        build_tree_at("Forest tree %02d"%i,x,y,s,k,r)
    # Small shrubs and rocks fill the understory.
    for i in range(18):
        x=random.uniform(-6.5,6.5);y=random.uniform(-5.5,5.5)
        uv("Forest shrub",(x,y,.15),(.28,.25,.22),M["leaf2"],r,16)
    for i in range(12):
        x=random.uniform(-6.5,6.5);y=random.uniform(-5.5,5.5)
        uv("Forest rock",(x,y,.05),(.25,.2,.14),M["rock"],r,16)
    return r

BUILDERS={"airplane":build_airplane,"house":build_house,"tree":build_tree,
          "mountain":build_mountain,"cloud":build_cloud,"forest":build_forest}

def main():
    bpy.ops.object.select_all(action="SELECT");bpy.ops.object.delete(use_global=False)
    results=[]
    review_positions={"airplane":(-7,-5,0),"house":(0,-5,0),"tree":(7,-5,0),
                      "mountain":(-7,5,0),"cloud":(0,5,0),"forest":(7,5,0)}
    for kind,builder in BUILDERS.items():
        before=set(bpy.data.objects);root_obj=builder();root_obj.location=review_positions[kind]
        parts=[o for o in bpy.data.objects if o not in before and o.get("arash_asset_part")]
        if not parts:raise RuntimeError("No generated parts for "+kind)
        valid=all(o.parent==root_obj for o in parts)
        if not valid:raise RuntimeError("Invalid asset hierarchy: "+kind)
        results.append({"kind":kind,"root":root_obj.name,"parts":len(parts),
                        "hierarchy_valid":valid,"status":"detailed-prototype",
                        "production_ready":False})
    scene=bpy.context.scene;scene.render.engine="BLENDER_EEVEE_NEXT"
    scene.render.resolution_x=1200;scene.render.resolution_y=900;scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="PNG"
    world=scene.world or bpy.data.worlds.new("ARASH Asset World");scene.world=world;world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.12,.15,.19,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.65
    bpy.ops.object.camera_add(location=(21,-30,25));cam=bpy.context.object
    cam.rotation_euler=(Vector((0,0,1.4))-cam.location).to_track_quat("-Z","Y").to_euler()
    cam.data.type="ORTHO";cam.data.ortho_scale=31;scene.camera=cam
    bpy.ops.object.light_add(type="AREA",location=(0,-8,17));light=bpy.context.object
    light.data.energy=2400;light.data.shape="DISK";light.data.size=12
    light.rotation_euler=(Vector((0,0,1))-light.location).to_track_quat("-Z","Y").to_euler()
    scene.render.filepath=os.path.abspath("ARASH_ASSET_LIBRARY_PREVIEW.png")
    bpy.ops.render.render(write_still=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(OUT))
    report={"engine":"ARASH PROCEDURAL ASSET LEARNING BUILDER","version":"0.3.0",
            "status":"prototype","production_ready":False,
            "learning_recipes":["aerodynamic_loft_and_swept_wings","gable_roof_and_architectural_details",
                                "branched_broadleaf_and_layered_pine","heightfield_ridge_terrain_and_snow_caps",
                                "varied_forest_layout_and_understory"],
            "layout_qc_passed":all(a["hierarchy_valid"] for a in results),
            "assets":results,
            "note":"More detailed procedural modeling recipes are implemented. This is still a procedural prototype and requires visual review; no neural model weights were trained."}
    with open(REPORT,"w",encoding="utf-8") as f:json.dump(report,f,ensure_ascii=False,indent=2)
    print("ARASH_ASSET_BUILD_REPORT="+os.path.abspath(REPORT))
    print("ARASH_ASSET_COUNT="+str(len(results)))

if __name__=="__main__":main()
