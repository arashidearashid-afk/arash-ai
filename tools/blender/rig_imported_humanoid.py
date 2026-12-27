#!/usr/bin/env python3
"""Import an existing humanoid mesh, build a proportional armature, auto-skin and export GLB."""
import argparse, os, sys, json
import bpy
from mathutils import Vector

def arguments():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--input", required=True)
    p.add_argument("--output-dir", default="arash_rig_output")
    p.add_argument("--name", default="ARASH_CHARACTER")
    return p.parse_args(argv)

def import_mesh(path):
    ext = os.path.splitext(path)[1].lower()
    if ext in (".glb", ".gltf"): bpy.ops.import_scene.gltf(filepath=path)
    elif ext == ".fbx": bpy.ops.import_scene.fbx(filepath=path)
    elif ext == ".obj":
        if hasattr(bpy.ops.wm, "obj_import"): bpy.ops.wm.obj_import(filepath=path)
        else: bpy.ops.import_scene.obj(filepath=path)
    else: raise RuntimeError("Supported input formats: GLB, GLTF, FBX, OBJ")
    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    if not meshes: raise RuntimeError("The imported file contains no mesh objects.")
    return meshes

def bounds(meshes):
    points=[o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
    if not points: raise RuntimeError("Cannot calculate mesh bounds.")
    return (Vector((min(p.x for p in points),min(p.y for p in points),min(p.z for p in points))),
            Vector((max(p.x for p in points),max(p.y for p in points),max(p.z for p in points))))

def build_armature(name, low, high, mesh_count):
    width=max(high.x-low.x,0.001); depth=max(high.y-low.y,0.001); height=max(high.z-low.z,0.001)
    cx,cy=(low.x+high.x)/2,(low.y+high.y)/2
    z=lambda f: low.z+height*f
    x=lambda f: cx+width*f
    data=bpy.data.armatures.new(name+"_Armature")
    rig=bpy.data.objects.new(name+"_RIG",data)
    bpy.context.collection.objects.link(rig)
    bpy.context.view_layer.objects.active=rig; rig.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    specs=[
      ("root",(cx,cy,z(.04)),(cx,cy,z(.12)),None),
      ("pelvis",(cx,cy,z(.48)),(cx,cy,z(.57)),"root"),
      ("spine",(cx,cy,z(.55)),(cx,cy,z(.76)),"pelvis"),
      ("chest",(cx,cy,z(.72)),(cx,cy,z(.82)),"spine"),
      ("neck",(cx,cy,z(.80)),(cx,cy,z(.88)),"chest"),
      ("head",(cx,cy,z(.86)),(cx,cy,z(.99)),"neck"),
      ("upper_arm.L",(cx,cy,z(.78)),(x(.42),cy,z(.76)),"chest"),
      ("forearm.L",(x(.42),cy,z(.76)),(x(.49),cy,z(.62)),"upper_arm.L"),
      ("hand.L",(x(.49),cy,z(.62)),(x(.52),cy,z(.59)),"forearm.L"),
      ("upper_arm.R",(cx,cy,z(.78)),(x(-.42),cy,z(.76)),"chest"),
      ("forearm.R",(x(-.42),cy,z(.76)),(x(-.49),cy,z(.62)),"upper_arm.R"),
      ("hand.R",(x(-.49),cy,z(.62)),(x(-.52),cy,z(.59)),"forearm.R"),
      ("thigh.L",(x(.10),cy,z(.50)),(x(.11),cy,z(.28)),"pelvis"),
      ("shin.L",(x(.11),cy,z(.28)),(x(.11),cy,z(.07)),"thigh.L"),
      ("foot.L",(x(.11),cy,z(.07)),(x(.11),low.y,z(.035)),"shin.L"),
      ("thigh.R",(x(-.10),cy,z(.50)),(x(-.11),cy,z(.28)),"pelvis"),
      ("shin.R",(x(-.11),cy,z(.28)),(x(-.11),cy,z(.07)),"thigh.R"),
      ("foot.R",(x(-.11),cy,z(.07)),(x(-.11),low.y,z(.035)),"shin.R")]
    made={}
    for n,h,t,parent in specs:
        b=data.edit_bones.new(n); b.head=h; b.tail=t
        if parent: b.parent=made[parent]
        made[n]=b
    bpy.ops.object.mode_set(mode="OBJECT")
    rig.show_in_front=True
    rig["arash_rig_method"]="proportional-armature-auto-weights"
    rig["arash_input_mesh_count"]=mesh_count
    rig["arash_note"]="Automatic humanoid rig; inspect deformations before production use."
    return rig

def main():
    a=arguments(); source=os.path.abspath(a.input)
    if not os.path.isfile(source): raise RuntimeError("Input model file not found: "+source)
    out=os.path.abspath(a.output_dir); os.makedirs(out,exist_ok=True)
    bpy.ops.object.select_all(action="SELECT"); bpy.ops.object.delete(use_global=False)
    meshes=import_mesh(source); low,high=bounds(meshes)
    if high.z-low.z<=1e-5: raise RuntimeError("Imported mesh has no usable height.")
    rig=build_armature(a.name[:60],low,high,len(meshes))
    for obj in meshes:
        bpy.context.view_layer.objects.active=obj; obj.select_set(True)
        bpy.ops.object.transform_apply(location=False,rotation=True,scale=True)
        obj.select_set(False)
    bpy.ops.object.select_all(action="DESELECT")
    for obj in meshes: obj.select_set(True)
    rig.select_set(True); bpy.context.view_layer.objects.active=rig
    try: bpy.ops.object.parent_set(type="ARMATURE_AUTO")
    except Exception as exc: raise RuntimeError("Blender automatic skin weighting failed: "+str(exc))
    weighted=[]
    for obj in meshes:
        mod=any(m.type=="ARMATURE" and m.object==rig for m in obj.modifiers)
        positive=sum(1 for v in obj.data.vertices if any(g.weight>1e-6 for g in v.groups))
        if mod and positive: weighted.append(obj.name)
    if not weighted: raise RuntimeError("No mesh received both an Armature modifier and positive vertex weights.")
    glb=os.path.join(out,a.name+"_RIGGED.glb"); blend=os.path.join(out,a.name+"_RIGGED.blend")
    bpy.ops.object.select_all(action="SELECT"); bpy.context.view_layer.objects.active=rig
    bpy.ops.export_scene.gltf(filepath=glb,export_format="GLB",use_selection=False)
    bpy.ops.wm.save_as_mainfile(filepath=blend)
    report={"status":"rigged-and-exported","input":os.path.basename(source),"meshObjects":len(meshes),
      "weightedMeshObjects":weighted,"boneCount":len(rig.data.bones),"glb":os.path.basename(glb),
      "blend":os.path.basename(blend),"warning":"Auto weights are a starting point; inspect deformations in motion."}
    with open(os.path.join(out,"rig-report.json"),"w",encoding="utf-8") as f: json.dump(report,f,ensure_ascii=False,indent=2)
    print("ARASH_RIG_RESULT="+json.dumps(report,ensure_ascii=False))
    print("ARASH_RIG_VALIDATION=passed")

if __name__=="__main__": main()
