#!/usr/bin/env python3
"""Strict structural checks for the Stage 11 generated GLB."""
import json, struct, sys
from pathlib import Path

REQUIRED={"oral_cavity","upper_lip","lower_lip","upper_gum","lower_gum","tongue","jaw_chin"}
def validate(path):
    data=Path(path).read_bytes()
    if len(data)<20: raise ValueError("GLB is too small")
    magic,version,total=struct.unpack_from("<4sII",data,0)
    if magic!=b"glTF" or version!=2 or total!=len(data): raise ValueError("invalid GLB header")
    length,kind=struct.unpack_from("<I4s",data,12)
    if kind!=b"JSON" or 20+length>len(data): raise ValueError("missing JSON chunk")
    doc=json.loads(data[20:20+length].decode("utf-8").rstrip(" "))
    names={n.get("name") for n in doc.get("nodes",[])}
    missing=REQUIRED-names
    if missing: raise ValueError("missing oral components: "+", ".join(sorted(missing)))
    if not any(n.startswith("upper_tooth_") for n in names) or not any(n.startswith("lower_tooth_") for n in names):
        raise ValueError("upper/lower separated teeth missing")
    if len(doc.get("meshes",[]))<20: raise ValueError("expected separately editable oral meshes")
    bin_offset=20+length
    if bin_offset+8>len(data): raise ValueError("missing BIN chunk header")
    bin_len,bin_kind=struct.unpack_from("<I4s",data,bin_offset)
    if bin_kind!=b"BIN\\x00" or bin_offset+8+bin_len>len(data): raise ValueError("invalid BIN chunk")
    for acc in doc.get("accessors",[]):
        if acc.get("count",0)<=0: raise ValueError("empty accessor")
    return {"status":"passed","node_count":len(names),"mesh_count":len(doc["meshes"]),
            "separate_upper_teeth":sum(n.startswith("upper_tooth_") for n in names),
            "separate_lower_teeth":sum(n.startswith("lower_tooth_") for n in names),
            "glb_bytes":len(data)}
if __name__=="__main__":
    try: print(json.dumps(validate(sys.argv[1]),indent=2))
    except Exception as e: print(str(e),file=sys.stderr); raise
