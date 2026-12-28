import bpy
import json
import os
import re
import sys
import urllib.request
from urllib.parse import urlparse

def args_after_dash():
    args = sys.argv
    return args[args.index("--") + 1:] if "--" in args else []

args = args_after_dash()
if not args:
    raise RuntimeError("Usage: blender --background --python import_ai_glb.py -- GLB_URL [ASSET_NAME]")

source_url = args[0].strip()
asset_name = (args[1] if len(args) > 1 else "arash-ai-generated-asset").strip()
asset_name = re.sub(r"[^A-Za-z0-9_-]+", "-", asset_name)[:64] or "arash-ai-generated-asset"
parsed = urlparse(source_url)
if parsed.scheme != "https" or not parsed.hostname:
    raise ValueError("Only public HTTPS GLB URLs are accepted.")
if parsed.hostname in {"localhost", "127.0.0.1", "::1"} or parsed.hostname.endswith(".local"):
    raise ValueError("Local network URLs are not accepted.")

out_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "AI_ASSET_IMPORT"))
os.makedirs(out_dir, exist_ok=True)
glb_path = os.path.join(out_dir, asset_name + ".glb")
blend_path = os.path.join(out_dir, asset_name + ".blend")
report_path = os.path.join(out_dir, asset_name + "-report.json")

request = urllib.request.Request(source_url, headers={"User-Agent": "ARASH-AI-Blender-Asset-Importer/1.0"})
with urllib.request.urlopen(request, timeout=90) as response:
    final_host = urlparse(response.geturl()).hostname or ""
    if response.status != 200 or not response.geturl().startswith("https://"):
        raise RuntimeError("The GLB download did not return a secure successful response.")
    length = int(response.headers.get("Content-Length", "0") or 0)
    if length > 150 * 1024 * 1024:
        raise RuntimeError("The GLB is larger than the 150 MB safety limit.")
    total = 0
    with open(glb_path, "wb") as target:
        while True:
            chunk = response.read(1024 * 1024)
            if not chunk:
                break
            total += len(chunk)
            if total > 150 * 1024 * 1024:
                raise RuntimeError("The GLB exceeded the 150 MB safety limit.")
            target.write(chunk)

if total < 16 or open(glb_path, "rb").read(4) != b"glTF":
    raise RuntimeError("Downloaded file is not a valid binary glTF (GLB).")

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb_path)
meshes = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
armatures = [obj for obj in bpy.context.scene.objects if obj.type == "ARMATURE"]
if not meshes:
    raise RuntimeError("The imported GLB contains no mesh objects.")

report = {
    "success": True,
    "assetName": asset_name,
    "sourceHost": parsed.hostname,
    "downloadBytes": total,
    "meshCount": len(meshes),
    "armatureCount": len(armatures),
    "rigged": bool(armatures),
    "meshes": [{
        "name": obj.name,
        "vertices": len(obj.data.vertices),
        "polygons": len(obj.data.polygons),
        "materials": [slot.material.name for slot in obj.material_slots if slot.material]
    } for obj in meshes],
    "blendFile": os.path.basename(blend_path),
    "note": "A GLB mesh is not automatically production-rigged. Rigging and animation must be validated separately."
}
with open(report_path, "w", encoding="utf-8") as handle:
    json.dump(report, handle, ensure_ascii=False, indent=2)
bpy.ops.wm.save_as_mainfile(filepath=blend_path)
print("ARASH_AI_GLB_IMPORT=" + json.dumps(report, ensure_ascii=False))
