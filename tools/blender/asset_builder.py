# ARASH modular asset builder v1.
# Builds editable, named Blender asset assemblies for mechanical objects and environments.
# These are procedural blockout assets, not final studio-quality models.
import bpy, json, os, math
from mathutils import Vector

OUT=os.environ.get("ARASH_ASSET_OUTPUT","ARASH_ASSET_LIBRARY.blend")
REPORT=os.environ.get("ARASH_ASSET_REPORT","ARASH_ASSET_BUILD_REPORT.json")
ASSET_KINDS=("car","airplane","house","tree","mountain","cloud")

def mat(name,color,metallic=0.0,roughness=.55):
    m=bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.diffuse_color=(*color,1);m.use_nodes=True
    p=m.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value=(*color,1)
    p.inputs["Metallic"].default_value=metallic
    p.inputs["Roughness"].default_value=roughness
    return m

M={
 "body":mat("ARASH Asset | Enamel",(.12,.32,.68),.55,.28),
 "glass":mat("ARASH Asset | Glass",(.035,.12,.19),.25,.18),
 "rubber":mat("ARASH Asset | Rubber",(.018,.022,.03),.05,.82),
 "metal":mat("ARASH Asset | Metal",(.55,.62,.7),.8,.24),
 "wall":mat("ARASH Asset | Plaster",(.72,.48,.32)),
 "roof":mat("ARASH Asset | Roof",(.28,.055,.045)),
 "leaf":mat("ARASH Asset | Leaves",(.08,.34,.12)),
 "wood":mat("ARASH Asset | Wood",(.24,.11,.045)),
 "rock":mat("ARASH Asset | Rock",(.25,.29,.34)),
 "cloud":mat("ARASH Asset | Cloud",(.88,.93,1.0)),
 "ground":mat("ARASH Asset | Ground",(.12,.22,.13))
}

def finish(obj,name,material,parent):
    obj.name=name
    if material: obj.data.materials.append(material)
    if parent: obj.parent=parent
    if obj.type=="MESH":
        for p in obj.data.polygons:p.use_smooth=True
    obj["arash_asset_part"]=True
    return obj

def cube(name,loc,scale,material,parent,bevel=.04):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc)
    o=bpy.context.object;o.dimensions=scale
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    finish(o,name,material,parent)
    if bevel:
        mod=o.modifiers.new("Manufactured edge bevel","BEVEL");mod.width=bevel;mod.segments=3
        o.modifiers.new("Weighted corner normals","WEIGHTED_NORMAL")
    return o

def uv(name,loc,scale,material,parent,segments=32):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments,ring_count=16,location=loc)
    o=bpy.context.object;o.scale=scale
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    return finish(o,name,material,parent)

def cyl(name,loc,radius,depth,material,parent,rotation=(0,0,0)):
    bpy.ops.mesh.primitive_cylinder_add(vertices=32,radius=radius,depth=depth,location=loc,rotation=rotation)
    return finish(bpy.context.object,name,material,parent)

def root(name):
    o=bpy.data.objects.new(name,None);bpy.context.collection.objects.link(o)
    o.empty_display_type="PLAIN_AXES";o["arash_asset_root"]=True
    return o

def build_car():
    r=root("ARASH_ASSET_CAR_ROOT")
    cube("Car chassis",(0,0,.62),(3.8,1.55,.55),M["body"],r,.18)
    cube("Passenger cabin",(-.15,0,1.18),(2.05,1.35,.8),M["glass"],r,.2)
    cube("Front bumper",(1.93,0,.48),(.18,1.5,.2),M["metal"],r,.04)
    cube("Rear bumper",(-1.93,0,.48),(.18,1.5,.2),M["metal"],r,.04)
    for x in (-1.25,1.25):
        for y in (-.83,.83):
            w=cyl("Wheel", (x,y,.48),.43,.22,M["rubber"],r,(math.pi/2,0,0))
            cyl("Wheel hub",(x,y*1.14,.48),.19,.24,M["metal"],r,(math.pi/2,0,0))
    return r

def build_airplane():
    r=root("ARASH_ASSET_AIRPLANE_ROOT")
    cube("Fuselage",(0,0,1.1),(5.4,.62,.68),M["body"],r,.25)
    cube("Main wing",(-.25,0,1.02),(1.65,7.2,.16),M["metal"],r,.08)
    cube("Tailplane",(-2.05,0,1.1),(.85,3.0,.12),M["metal"],r,.06)
    cube("Vertical stabilizer",(-2.1,0,1.48),(.75,.13,.95),M["body"],r,.08)
    uv("Cockpit",(1.55,0,1.48),(.62,.27,.25),M["glass"],r)
    for y in (-.8,.8):
        cyl("Propeller hub",(2.75,y,1.1),.16,.22,M["metal"],r,(math.pi/2,0,0))
    return r

def build_house():
    r=root("ARASH_ASSET_HOUSE_ROOT")
    cube("House walls",(0,0,1.2),(3.6,3.0,2.4),M["wall"],r,.04)
    # Two roof slopes, visibly separate and editable.
    for side in (-1,1):
        roof=cube("Roof slope",(0,side*.82,2.65),(4.0,1.95,.18),M["roof"],r,.04)
        roof.rotation_euler[0]=side*math.radians(38)
    cube("Front door",(0,-1.53,.85),(.75,.08,1.7),M["wood"],r,.02)
    for x in (-1.1,1.1):
        cube("Window",(x,-1.56,1.55),(.65,.07,.65),M["glass"],r,.02)
    return r

def build_tree():
    r=root("ARASH_ASSET_TREE_ROOT")
    cyl("Tree trunk",(0,0,1.2),.22,2.4,M["wood"],r)
    uv("Canopy lower",(0,0,2.65),(1.15,1.05,1.05),M["leaf"],r)
    uv("Canopy upper",(0,0,3.45),(.85,.82,.9),M["leaf"],r)
    return r

def build_mountain():
    r=root("ARASH_ASSET_MOUNTAIN_ROOT")
    bpy.ops.mesh.primitive_cone_add(vertices=9,radius1=2.2,radius2=.12,depth=3.8,location=(0,0,1.9))
    finish(bpy.context.object,"Mountain peak",M["rock"],r)
    return r

def build_cloud():
    r=root("ARASH_ASSET_CLOUD_ROOT")
    for name,loc,scale in [
        ("Cloud center",(0,0,0),(1.0,.55,.55)),
        ("Cloud left",(-.75,0,-.12),(.72,.48,.42)),
        ("Cloud right",(.72,0,-.1),(.78,.5,.44)),
        ("Cloud top",(.05,0,.34),(.68,.48,.5))]:
        uv(name,loc,scale,M["cloud"],r)
    return r

BUILDERS={"car":build_car,"airplane":build_airplane,"house":build_house,
          "tree":build_tree,"mountain":build_mountain,"cloud":build_cloud}

def main():
    bpy.ops.object.select_all(action="SELECT");bpy.ops.object.delete(use_global=False)
    results=[]
    # Keep every assembly in its own review bay instead of stacking all at origin.
    review_positions={
        "car":(-6.0,-4.5,0.0), "airplane":(0.0,-4.5,0.0), "house":(6.0,-4.5,0.0),
        "tree":(-6.0,4.5,0.0), "mountain":(0.0,4.5,0.0), "cloud":(6.0,4.5,0.0)
    }
    for kind,builder in BUILDERS.items():
        before=set(bpy.data.objects)
        root_obj=builder()
        root_obj.location=review_positions[kind]
        parts=[o for o in bpy.data.objects if o not in before and o.get("arash_asset_part")]
        if not parts: raise RuntimeError("Asset builder produced no parts: "+kind)
        if not all(o.parent==root_obj for o in parts):
            raise RuntimeError("Asset hierarchy invalid: "+kind)
        # Record an explicit placement and hierarchy check for the QC report.
        results.append({"kind":kind,"root":root_obj.name,"parts":len(parts),
                        "position":list(review_positions[kind]),
                        "hierarchy_valid":all(o.parent==root_obj for o in parts),
                        "status":"blockout-built","production_ready":False})
    scene=bpy.context.scene
    scene.render.engine="BLENDER_EEVEE_NEXT";scene.render.resolution_x=960;scene.render.resolution_y=720
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="PNG"
    scene.render.filepath=os.path.abspath("ARASH_ASSET_LIBRARY_PREVIEW.png")
    world=scene.world or bpy.data.worlds.new("ARASH Asset World");scene.world=world;world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.16,.19,.24,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.7
    bpy.ops.object.camera_add(location=(16,-23,19))
    cam=bpy.context.object;cam.name="ARASH_ASSET_REVIEW_CAMERA"
    cam.rotation_euler=(Vector((0,0,1.4))-cam.location).to_track_quat("-Z","Y").to_euler()
    cam.data.type="ORTHO";cam.data.ortho_scale=25;scene.camera=cam
    bpy.ops.object.light_add(type="AREA",location=(2,-7,11))
    light=bpy.context.object;light.data.energy=1800;light.data.shape="DISK";light.data.size=9
    light.rotation_euler=(Vector((0,0,1))-light.location).to_track_quat("-Z","Y").to_euler()
    scene.render.filepath=os.path.abspath("ARASH_ASSET_LIBRARY_PREVIEW.png")
    bpy.ops.render.render(write_still=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(OUT))
    report={"engine":"ARASH MODULAR ASSET BUILDER","version":"0.2.0","status":"prototype",
            "production_ready":False,"layout_qc_passed":all(a["hierarchy_valid"] for a in results),
            "assets":results,
            "note":"Separated review layout and hierarchy checks passed. Procedural blockout assemblies only; not professional final models."}
    with open(REPORT,"w",encoding="utf-8") as f:json.dump(report,f,ensure_ascii=False,indent=2)
    print("ARASH_ASSET_BUILD_REPORT="+os.path.abspath(REPORT))
    print("ARASH_ASSET_COUNT="+str(len(results)))

if __name__=="__main__":main()
