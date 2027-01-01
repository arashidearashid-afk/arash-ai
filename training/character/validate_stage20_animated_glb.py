#!/usr/bin/env python3
import argparse
import json
import struct
from pathlib import Path

def read_glb(path):
    raw=Path(path).read_bytes()
    if len(raw)<20: raise ValueError("GLB is too small")
    magic,version,total=struct.unpack_from("<4sII",raw,0)
    if magic!=b"glTF" or version!=2 or total!=len(raw):
        raise ValueError("Invalid GLB header/length")
    offset=12; document=None
    while offset<len(raw):
        length,kind=struct.unpack_from("<I4s",raw,offset); offset+=8
        chunk=raw[offset:offset+length]; offset+=length
        if kind==b"JSON": document=json.loads(chunk.decode("utf-8").rstrip(" \\t\\r\\n\\0"))
    if document is None: raise ValueError("GLB JSON chunk missing")
    return document

def main():
    p=argparse.ArgumentParser(); p.add_argument("--input",required=True); p.add_argument("--output",required=True)
    a=p.parse_args(); doc=read_glb(a.input)
    animations=doc.get("animations",[])
    channels=[c for anim in animations for c in anim.get("channels",[])]
    weight_channels=[c for c in channels if c.get("target",{}).get("path")=="weights"]
    if not animations or not weight_channels:
        raise ValueError("No exported morph-weight animation channels found")
    result={"stage":20,"status":"passed","animations":len(animations),
      "animation_channels":len(channels),"morph_weight_channels":len(weight_channels),
      "structural_animation_export_validated":True,
      "visual_quality_validated":False,"human_speech_accuracy_validated":False}
    Path(a.output).parent.mkdir(parents=True,exist_ok=True)
    Path(a.output).write_text(json.dumps(result,indent=2)+"\\n",encoding="utf-8")
    print(json.dumps(result))
if __name__=="__main__": main()
