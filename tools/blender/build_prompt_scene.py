#!/usr/bin/env python3
"""ARASH WORLD procedural environment builder for Blender 4.x.

Usage:
  ARASH_SCENE_SPEC='{"scene":{"environment":"mountain","weather":"snow"}}' \
    blender --background --python tools/blender/build_prompt_scene.py

Creates an editable starter environment and saves ARASH_WORLD_SCENE.blend.
This is a procedural environment prototype; it does not generate detailed humans,
animals, dialogue, or AI video footage.
"""
import bpy
import json
import math
import os
import random
from mathutils import Vector

raw = os.environ.get("ARASH_SCENE_SPEC", "")
if not raw:
    raise RuntimeError("ARASH_SCENE_SPEC must contain a JSON scene specification")
spec = json.loads(raw)
scene_spec = spec.get("scene", spec)
environment = scene_spec.get("environment", "open_land")
weather = scene_spec.get("weather", "clear")

bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)

def mat(name, color, roughness=0.8, metallic=0.0):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    return m

ground_mat = mat("ARASH | Alpine ground", (0.12, 0.19, 0.16))
rock_mat = mat("ARASH | Stone", (0.22, 0.25, 0.29))
snow_mat = mat("ARASH | Snow", (0.82, 0.9, 1.0), 0.65)
water_mat = mat("ARASH | Water", (0.015, 0.18, 0.32), 0.18, 0.25)
bark_mat = mat("ARASH | Tree bark", (0.16, 0.075, 0.035))
leaf_mat = mat("ARASH | Evergreen", (0.025, 0.19, 0.12))

def assign(obj, material):
    obj.data.materials.append(material)
    return obj

# Base terrain
bpy.ops.mesh.primitive_plane_add(size=32, location=(0, 0, 0))
ground = bpy.context.object
ground.name = "ARASH_TERRAIN"
assign(ground, snow_mat if weather == "snow" else ground_mat)

if environment == "mountain":
    for i, (x, y, z, radius) in enumerate([
        (-8, 5, 5, 5), (-2, 8, 7, 6), (5, 7, 6, 5), (10, 3, 4, 4)
    ]):
        bpy.ops.mesh.primitive_cone_add(vertices=8, radius1=radius, radius2=0.35,
                                        depth=z * 2, location=(x, y, z))
        peak = bpy.context.object
        peak.name = "ARASH_MOUNTAIN_%02d" % (i + 1)
        assign(peak, snow_mat if weather == "snow" else rock_mat)
        peak.rotation_euler[2] = i * 0.31

if environment == "coast":
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 8, -0.15))
    sea = bpy.context.object
    sea.name = "ARASH_SEA"
    sea.dimensions = (32, 16, 0.25)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    assign(sea, water_mat)

if environment == "forest":
    random.seed(23)
    for i in range(24):
        x, y = random.uniform(-13, 13), random.uniform(-9, 12)
        bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.18, depth=2.2,
                                            location=(x, y, 1.1))
        trunk = bpy.context.object
        trunk.name = "ARASH_TREE_TRUNK_%02d" % i
        assign(trunk, bark_mat)
        bpy.ops.mesh.primitive_cone_add(vertices=9, radius1=1.05, radius2=0,
                                        depth=2.7, location=(x, y, 2.9))
        crown = bpy.context.object
        crown.name = "ARASH_TREE_CROWN_%02d" % i
        assign(crown, leaf_mat)

if environment == "mountain":
    random.seed(11)
    for i in range(18):
        x, y = random.uniform(-13, 13), random.uniform(-9, 10)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1,
            radius=random.uniform(0.25, 0.8), location=(x, y, 0.25))
        assign(bpy.context.object, rock_mat)

if weather in ("snow", "rain", "storm"):
    random.seed(41)
    particle_mat = snow_mat if weather == "snow" else water_mat
    for i in range(160 if weather == "snow" else 110):
        x, y, z = random.uniform(-15, 15), random.uniform(-10, 15), random.uniform(2, 15)
        radius = 0.045 if weather == "snow" else 0.018
        bpy.ops.mesh.primitive_uv_sphere_add(segments=6, ring_count=4,
            radius=radius, location=(x, y, z))
        drop = bpy.context.object
        drop.name = "ARASH_WEATHER_PARTICLE_%03d" % i
        assign(drop, particle_mat)

# Camera and lighting
bpy.ops.object.camera_add(location=(13, -20, 12))
camera = bpy.context.object
camera.name = "ARASH_WORLD_CAMERA"
target = Vector((0, 2, 1))
camera.rotation_euler = (target - camera.location).to_track_quat("-Z", "Y").to_euler()
camera.data.lens = 42
scene = bpy.context.scene
scene.camera = camera

bpy.ops.object.light_add(type="AREA", location=(0, -8, 16))
key = bpy.context.object
key.name = "ARASH_WORLD_KEY"
key.data.energy = 2200
key.data.shape = "DISK"
key.data.size = 12

scene.render.engine = "BLENDER_EEVEE_NEXT"
scene.render.resolution_x = int(spec.get("renderTarget", {}).get("width", 1280))
scene.render.resolution_y = int(spec.get("renderTarget", {}).get("height", 720))
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.filepath = os.path.abspath("ARASH_WORLD_PREVIEW.png")
scene.world.color = (0.035, 0.045, 0.08)
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath("ARASH_WORLD_SCENE.blend"))
# Render a real PNG when this script runs under Blender; this still requires a Blender host.
bpy.ops.render.render(write_still=True)
print("ARASH_WORLD_SCENE=" + os.path.abspath("ARASH_WORLD_SCENE.blend"))
print("ARASH_WORLD_RENDER=" + scene.render.filepath)
print("ARASH_WORLD_ENVIRONMENT=" + environment)
print("ARASH_WORLD_WEATHER=" + weather)
