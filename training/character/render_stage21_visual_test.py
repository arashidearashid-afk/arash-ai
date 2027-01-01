#!/usr/bin/env python3
"""Stage 21: render the persisted Stage 20 GLB as visual evidence and a short MP4."""
import argparse, json
from pathlib import Path
import bpy
from mathutils import Vector

def args_after_dash():
    import sys
    if "--" not in sys.argv:
        raise RuntimeError("Missing -- separator")
    return sys.argv[sys.argv.index("--")+1:]

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--input",required=True)
    ap.add_argument("--output",required=True)
    a=ap.parse_args(args_after_dash())
    src=Path(a.input); out=Path(a.output)
    if not src.is_file(): raise FileNotFoundError(src)
    out.mkdir(parents=True,exist_ok=True)
    frames=out/"frames"; frames.mkdir(exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(src))
    scene=bpy.context.scene
    meshes=[o for o in scene.objects if o.type=="MESH"]
    if not meshes: raise RuntimeError("No mesh imported from animated GLB")
    points=[o.matrix_world @ Vector(corner) for o in meshes for corner in o.bound_box]
    lo=Vector(tuple(min(p[i] for p in points) for i in range(3)))
    hi=Vector(tuple(max(p[i] for p in points) for i in range(3)))
    center=(lo+hi)*0.5
    span=max(hi-lo)
    if span<=0: raise RuntimeError("Character has invalid bounds")
    # Front three-quarter portrait camera; frame the complete character.
    cam_data=bpy.data.cameras.new("ARASH_Stage21_Camera")
    cam=bpy.data.objects.new("ARASH_Stage21_Camera",cam_data); scene.collection.objects.link(cam)
    cam.location=center+Vector((span*0.12,-span*2.8,span*0.12))
    direction=center-cam.location
    cam.rotation_euler=direction.to_track_quat("-Z","Y").to_euler()
    cam_data.type="ORTHO"; cam_data.ortho_scale=span*1.25
    scene.camera=cam
    def area(name,loc,power,size):
        d=bpy.data.lights.new(name,"AREA"); o=bpy.data.objects.new(name,d); scene.collection.objects.link(o)
        o.location=center+Vector(loc)*span; d.energy=power; d.shape="DISK"; d.size=size*span
        o.rotation_euler=(center-o.location).to_track_quat("-Z","Y").to_euler()
    area("Key",(-1.4,-1.8,1.7),900,1.5)
    area("Fill",(1.5,-1.2,0.5),500,1.8)
    area("Rim",(0.2,1.2,1.4),1100,1.2)
    scene.render.engine="BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items else "BLENDER_EEVEE"
    scene.render.resolution_x=320; scene.render.resolution_y=320; scene.render.resolution_percentage=100
    # Bound Eevee CPU cost on GitHub-hosted runners; keep the full 210-frame timeline.
    if hasattr(scene, "eevee"):
        scene.eevee.taa_render_samples=8
        if hasattr(scene.eevee, "use_raytracing"):
            scene.eevee.use_raytracing=False
    scene.render.image_settings.file_format="PNG"
    scene.render.film_transparent=False
    if scene.world is None:
        scene.world=bpy.data.worlds.new("ARASH_Stage21_World")
    scene.world.use_nodes=True
    scene.world.color=(0.08,0.08,0.08)
    scene.view_settings.view_transform="Standard"
    scene.view_settings.look="Medium High Contrast"
    scene.render.fps=30
    scene.frame_start=1
    scene.frame_end=210
    # Render every frame to create a continuous short film, plus selected stills.
    for frame in range(1,211):
        scene.frame_set(frame)
        scene.render.filepath=str(frames/f"frame_{frame:04d}.png")
        bpy.ops.render.render(write_still=True)
    report={"stage":21,"status":"rendered","input":src.name,"fps":30,"frame_count":210,
            "still_frames":[1,50,100,150,210],"rendered_png_count":210,"resolution":"320x320","eevee_render_samples":8,"raytracing":False,
            "video_encoding":"performed by workflow ffmpeg step",
            "visual_human_speech_accuracy_validated":False}
    (out/"RENDER-REPORT.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(report))
if __name__=="__main__": main()
