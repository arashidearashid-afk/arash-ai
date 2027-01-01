#!/usr/bin/env python3
import argparse,json,struct
from pathlib import Path
def validate(path,expected):
 raw=Path(path).read_bytes()
 if len(raw)<20:raise ValueError("GLB too small")
 magic,version,total=struct.unpack_from("<4sII",raw,0)
 if magic!=b"glTF" or version!=2 or total!=len(raw):raise ValueError("invalid GLB v2 header/length")
 off=12;doc=None
 while off+8<=len(raw):
  size,kind=struct.unpack_from("<I4s",raw,off);off+=8;chunk=raw[off:off+size]
  if len(chunk)!=size:raise ValueError("truncated GLB chunk")
  if kind==b"JSON":doc=json.loads(chunk.rstrip(b" \0"))
  off+=size
 if doc is None:raise ValueError("missing GLB JSON")
 found=set();prims=0
 for mesh in doc.get("meshes",[]):
  names=mesh.get("extras",{}).get("targetNames",[])
  for prim in mesh.get("primitives",[]):
   targets=prim.get("targets",[])
   if targets:prims+=1
   found.update(names[:len(targets)])
 missing=sorted(set(expected)-found)
 if missing:raise ValueError("missing morph targets: "+", ".join(missing))
 return {"status":"passed","bytes":len(raw),"mesh_count":len(doc.get("meshes",[])),"morph_target_count":len(found),"morph_target_names":sorted(found),"primitives_with_morph_targets":prims}
def main():
 p=argparse.ArgumentParser();p.add_argument("--input",required=True);p.add_argument("--report",required=True);a=p.parse_args()
 names=["jawOpen","mouthSmile_L","mouthSmile_R","mouthFrown_L","mouthFrown_R","mouthPucker","mouthWide","mouthFunnel","mouthClose","browRaise_L","browRaise_R","browDown_L","browDown_R","blink_L","blink_R","eyeWide_L","eyeWide_R","cheekRaise_L","cheekRaise_R","viseme_A","viseme_E","viseme_O","viseme_U","viseme_F","viseme_M"]
 result=validate(a.input,names);Path(a.report).parent.mkdir(parents=True,exist_ok=True);Path(a.report).write_text(json.dumps(result,indent=2)+"\n");print(json.dumps(result))
if __name__=="__main__":main()
