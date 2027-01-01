#!/usr/bin/env python3
"""Fast visual preview of Stage 20 GLB: 30 evenly sampled frames."""
import argparse, json, sys
from pathlib import Path
import bpy
from mathutils import Vector
def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--input",required=True); ap.add_argument("--output",required=True)
    a=ap.parse_args(sys.argv[sys.argv.index("--")+1:]); src=Path(a.input); out=Path(a.output)
    if not src.is_file(): raise FileNotFoundError(src)
    out.mkdir(parents=True,exist_ok=True); frames=out/"frames"; frames.mkdir(exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=str(src))
    scene=bpy.context.scene; meshes=[o for o in scene.objects if o.type=="MESH"]
    if not meshes: raise RuntimeError("No mesh imported from animated GLB")
    points=[o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
    lo=Vector(tuple(min(p[i] for p in points) for i in range(3))); hi=Vector(tuple(max(p[i] for p in points) for i in range(3)))
    center=(lo+hi)*.5; span=max(hi-lo)
    if span<=0: raise RuntimeError("Invalid character bounds")
    cd=bpy.data.cameras.new("ARASH_Preview_Camera"); cam=bpy.data.objects.new("ARASH_Preview_Camera",cd); scene.collection.objects.link(cam)
    cam.location=center+Vector((span*.12,-span*2.8,span*.12)); cam.rotation_euler=(center-cam.location).to_track_quat("-Z","Y").to_euler()
    cd.type="ORTHO"; cd.ortho_scale=span*1.25; scene.camera=cam
    def light(name,loc,power,size):
        d=bpy.data.lights.new(name,"AREA"); o=bpy.data.objects.new(name,d); scene.collection.objects.link(o)
        o.location=center+Vector(loc)*span; d.energy=power; d.shape="DISK"; d.size=size*span
        o.rotation_euler=(center-o.location).to_track_quat("-Z","Y").to_euler()
    light("Key",(-1.4,-1.8,1.7),700,1.5); light("Fill",(1.5,-1.2,.5),350,1.8)
    scene.render.engine="BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items else "BLENDER_EEVEE"
    scene.render.resolution_x=320; scene.render.resolution_y=320; scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="PNG"; scene.render.film_transparent=False
    if scene.world is None: scene.world=bpy.data.worlds.new("ARASH_Preview_World")
    scene.world.use_nodes=True; scene.world.color=(.08,.08,.08)
    scene.view_settings.view_transform="Standard"; scene.view_settings.look="Medium High Contrast"
    scene.render.fps=30; scene.frame_start=1; scene.frame_end=210
    selected=[round(1+i*209/29) for i in range(30)]
    for n,frame in enumerate(selected,1):
        scene.frame_set(frame); scene.render.filepath=str(frames/f"frame_{n:04d}.png"); bpy.ops.render.render(write_still=True)
    report={"stage":21,"status":"preview_rendered","input":src.name,"source_fps":30,"source_frame_count":210,
            "rendered_frame_count":len(selected),"sampled_source_frames":selected,"resolution":"320x320",
            "video_duration_seconds":7,"visual_quality_validated":False,"human_speech_accuracy_validated":False}
    (out/"RENDER-REPORT.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8"); print(json.dumps(report))
if __name__=="__main__": main()
