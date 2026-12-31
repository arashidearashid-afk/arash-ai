#!/usr/bin/env python3
"""Create an honest 2.5D layered cutout scene from an ARASH grayscale segmentation mask.

Run:
blender -b --python tools/blender/vision_mask_to_2_5d.py -- --mask mask.png --classes classes.json --output arash-vision-cutout.blend

This is a layered 2.5D proxy, not volumetric reconstruction or automatic character rigging.
"""
import argparse
import json
import sys
from pathlib import Path

import bpy


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--mask", required=True)
    parser.add_argument("--classes", required=True)
    parser.add_argument("--output", default="arash-vision-cutout.blend")
    return parser.parse_args(argv)


def make_material(name, image, class_id, color):
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    nodes = material.node_tree.nodes
    links = material.node_tree.links
    nodes.clear()
    output = nodes.new("ShaderNodeOutputMaterial")
    shader = nodes.new("ShaderNodeBsdfPrincipled")
    texture = nodes.new("ShaderNodeTexImage")
    separate = nodes.new("ShaderNodeSeparateColor")
    compare = nodes.new("ShaderNodeMath")
    compare.operation = "COMPARE"
    compare.inputs[1].default_value = class_id / 255.0
    compare.inputs[2].default_value = 0.0015
    texture.image = image
    texture.interpolation = "Closest"
    texture.extension = "CLIP"
    texture.image.colorspace_settings.name = "Non-Color"
    shader.inputs["Base Color"].default_value = (*color, 1.0)
    shader.inputs["Roughness"].default_value = 0.82
    links.new(texture.outputs["Color"], separate.inputs["Color"])
    links.new(separate.outputs["Red"], compare.inputs[0])
    links.new(compare.outputs[0], shader.inputs["Alpha"])
    links.new(shader.outputs["BSDF"], output.inputs["Surface"])
    try:
        material.surface_render_method = "DITHERED"
    except Exception:
        pass
    return material


def main():
    args = parse_args()
    mask_path = Path(args.mask).resolve()
    classes_path = Path(args.classes).resolve()
    if not mask_path.is_file() or not classes_path.is_file():
        raise SystemExit("Mask PNG or classes JSON file not found.")
    classes = json.loads(classes_path.read_text(encoding="utf-8"))
    ids = sorted(classes.values())
    if classes.get("background") != 0 or ids != list(range(len(ids))):
        raise SystemExit("classes.json must use contiguous IDs starting with background: 0.")

    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    image = bpy.data.images.load(str(mask_path), check_existing=True)
    image.colorspace_settings.name = "Non-Color"

    palette = [
        (0.12, 0.72, 0.95), (0.95, 0.32, 0.68), (0.35, 0.9, 0.62),
        (0.95, 0.72, 0.24), (0.55, 0.42, 0.95), (0.95, 0.48, 0.2),
        (0.35, 0.82, 0.9), (0.82, 0.72, 0.95)
    ]
    for name, class_id in sorted(classes.items(), key=lambda item: item[1]):
        if class_id == 0:
            continue
        material = make_material(
            "ARASH_MASK_" + name,
            image,
            class_id,
            palette[class_id % len(palette)]
        )
        bpy.ops.mesh.primitive_plane_add(size=2.0, location=(0, 0, class_id * 0.025))
        plane = bpy.context.object
        plane.name = "ARASH_LAYER_" + name
        plane.data.materials.append(material)

    bpy.ops.object.camera_add(location=(0, -3.7, 2.4))
    camera = bpy.context.object
    camera.name = "ARASH_2_5D_CAMERA"
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = 2.65
    camera.rotation_euler = (1.05, 0, 0)
    bpy.context.scene.camera = camera

    bpy.ops.object.light_add(type="AREA", location=(0, -1.8, 3.2))
    light = bpy.context.object
    light.data.energy = 650
    light.data.shape = "DISK"
    light.data.size = 4.0

    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.render.resolution_x = 768
    scene.render.resolution_y = 768
    scene.render.resolution_percentage = 100
    scene.render.fps = 24
    scene.frame_end = 48
    camera.location.x = -0.12
    camera.keyframe_insert(data_path="location", frame=1)
    camera.location.x = 0.12
    camera.keyframe_insert(data_path="location", frame=48)
    scene.frame_set(1)
    scene.render.image_settings.file_format = "PNG"
    output = Path(args.output).resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output))
    print(json.dumps({
        "success": True,
        "output": str(output),
        "layers": len(classes) - 1,
        "classes": classes,
        "geometry": "layered-2.5d-cutout",
        "not_supported": ["true-volume-reconstruction", "automatic-rigging", "hidden-surface-inference"]
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()
