#!/usr/bin/env python3
"""Inspect actual GLB mesh topology, skin weights, morph targets and rig coverage."""
from __future__ import annotations
import argparse, json, re, struct
from pathlib import Path
import numpy as np

COMPONENTS = {5120:("b",1),5121:("B",1),5122:("h",2),5123:("H",2),5125:("I",4),5126:("f",4)}
WIDTHS = {"SCALAR":1,"VEC2":2,"VEC3":3,"VEC4":4,"MAT2":4,"MAT3":9,"MAT4":16}

def load_glb(path: Path):
    raw=path.read_bytes()
    if len(raw)<20: raise ValueError("GLB too small")
    magic,version,total=struct.unpack_from("<4sII",raw,0)
    if magic!=b"glTF" or version!=2 or total!=len(raw): raise ValueError("Invalid GLB v2 header/length")
    offset=12; doc=None; binary=b""
    while offset+8<=len(raw):
        size,kind=struct.unpack_from("<I4s",raw,offset); offset+=8
        chunk=raw[offset:offset+size]
        if len(chunk)!=size: raise ValueError("Truncated GLB chunk")
        if kind==b"JSON": doc=json.loads(chunk.rstrip(b" \0"))
        elif kind==b"BIN\x00": binary=chunk
        offset+=size
    if doc is None: raise ValueError("Missing GLB JSON chunk")
    return doc,binary

def accessor_array(doc,binary,index):
    a=doc["accessors"][index]
    if "bufferView" not in a: raise ValueError("Sparse/no-buffer accessor is not supported by this validator")
    view=doc["bufferViews"][a["bufferView"]]
    fmt,size=COMPONENTS[a["componentType"]]; width=WIDTHS[a["type"]]
    stride=view.get("byteStride",size*width)
    start=view.get("byteOffset",0)+a.get("byteOffset",0)
    count=a["count"]
    if stride==size*width:
        values=np.frombuffer(binary,dtype=np.dtype("<"+fmt),count=count*width,offset=start).copy().reshape(count,width)
    else:
        values=np.empty((count,width),dtype=np.dtype("<"+fmt))
        for i in range(count):
            values[i]=np.frombuffer(binary,dtype=np.dtype("<"+fmt),count=width,offset=start+i*stride)
    if a.get("normalized") and fmt in ("b","B","h","H"):
        if fmt=="b": values=np.maximum(values/127.0,-1.0)
        elif fmt=="B": values=values/255.0
        elif fmt=="h": values=np.maximum(values/32767.0,-1.0)
        else: values=values/65535.0
    return values

def classify_bones(names):
    groups={
      "head_face":r"head|neck|jaw|eye|brow|nose",
      "torso_pelvis":r"spine|chest|torso|pelvis|hip",
      "arms":r"arm|shoulder|elbow|forearm",
      "hands":r"hand|wrist",
      "fingers":r"finger|thumb|index|middle|ring|pinky|little",
      "legs":r"thigh|leg|knee|shin|calf",
      "feet":r"foot|ankle|toe"
    }
    return {k:[n for n in names if re.search(p,n,re.I)] for k,p in groups.items()}

def validate(path: Path, min_vertices=1000, min_triangles=100):
    doc,binary=load_glb(path)
    nodes=doc.get("nodes",[]); skins=doc.get("skins",[]); meshes=doc.get("meshes",[])
    if not nodes or not skins or not meshes: raise ValueError("Missing nodes, skins or meshes")
    joint_names=[]
    for skin in skins:
        for idx in skin.get("joints",[]):
            if idx>=len(nodes): raise ValueError("Skin joint node index out of range")
            joint_names.append(nodes[idx].get("name",f"node_{idx}"))
    rig=classify_bones(joint_names)
    mesh_reports=[]; total_vertices=0; total_triangles=0; total_morphs=0
    total_degenerate=0; total_boundary=0; total_nonmanifold=0
    weight_stats=[]
    for mi,mesh in enumerate(meshes):
      for pi,prim in enumerate(mesh.get("primitives",[])):
        attrs=prim.get("attributes",{})
        if "POSITION" not in attrs: raise ValueError(f"Mesh {mi} primitive {pi} has no POSITION")
        pos=accessor_array(doc,binary,attrs["POSITION"]).astype(np.float64)
        if pos.shape[1]!=3 or not np.isfinite(pos).all(): raise ValueError("Invalid/non-finite vertex positions")
        n=len(pos); total_vertices+=n
        if "indices" in prim:
            idx=accessor_array(doc,binary,prim["indices"]).reshape(-1).astype(np.int64)
        else: idx=np.arange(n,dtype=np.int64)
        if idx.size%3: raise ValueError("Triangle index count is not divisible by 3")
        if idx.size and (idx.min()<0 or idx.max()>=n): raise ValueError("Index outside vertex range")
        tri=idx.reshape(-1,3); total_triangles+=len(tri)
        if len(tri):
            areas=np.linalg.norm(np.cross(pos[tri[:,1]]-pos[tri[:,0]],pos[tri[:,2]]-pos[tri[:,0]]),axis=1)*.5
            deg=int(np.count_nonzero(areas<1e-12)); total_degenerate+=deg
            edges=np.concatenate([tri[:,[0,1]],tri[:,[1,2]],tri[:,[2,0]]],axis=0)
            edges=np.sort(edges,axis=1)
            _,counts=np.unique(edges,axis=0,return_counts=True)
            boundary=int(np.count_nonzero(counts==1)); nonmanifold=int(np.count_nonzero(counts>2))
            total_boundary+=boundary; total_nonmanifold+=nonmanifold
        else: deg=boundary=nonmanifold=0
        if "JOINTS_0" not in attrs or "WEIGHTS_0" not in attrs:
            raise ValueError("Skinned primitive must contain JOINTS_0 and WEIGHTS_0")
        joints=accessor_array(doc,binary,attrs["JOINTS_0"])
        weights=accessor_array(doc,binary,attrs["WEIGHTS_0"]).astype(np.float64)
        if len(joints)!=n or len(weights)!=n: raise ValueError("Skin attribute count differs from vertex count")
        if not np.isfinite(weights).all() or np.any(weights < -1e-6): raise ValueError("Invalid skin weights")
        sums=weights.sum(axis=1)
        active=sums>1e-8
        if not active.any(): raise ValueError("No vertices have non-zero skin weights")
        weight_error=float(np.mean(np.abs(sums[active]-1.0)))
        if weight_error>0.02: raise ValueError(f"Skin weights are not normalized (mean error {weight_error:.4f})")
        morph=len(prim.get("targets",[])); total_morphs+=morph
        mesh_reports.append({"mesh_index":mi,"primitive_index":pi,"vertices":n,
          "triangles":len(tri),"degenerate_triangles":deg,"boundary_edges":boundary,
          "nonmanifold_edges":nonmanifold,"morph_targets":morph,
          "weighted_vertices":int(active.sum()),"mean_skin_weight_sum_error":weight_error,
          "bounds_min":pos.min(axis=0).tolist(),"bounds_max":pos.max(axis=0).tolist()})
        weight_stats.append(weight_error)
    if total_vertices<min_vertices: raise ValueError(f"Too few mesh vertices: {total_vertices} < {min_vertices}")
    if total_triangles<min_triangles: raise ValueError(f"Too few triangles for a character mesh: {total_triangles} < {min_triangles}")
    if not any(r["weighted_vertices"] for r in mesh_reports): raise ValueError("No skinned geometry")
    return {"status":"passed","scope":"static GLB geometry and skin-weight inspection",
      "file":path.name,"bytes":path.stat().st_size,"mesh_count":len(meshes),
      "vertex_count":total_vertices,"triangle_count":total_triangles,
      "degenerate_triangles":total_degenerate,"boundary_edges":total_boundary,
      "nonmanifold_edges":total_nonmanifold,"morph_target_count":total_morphs,
      "skin_count":len(skins),"joint_count":len(joint_names),
      "anatomical_rig_coverage":{k:{"count":len(v),"matched_names":v} for k,v in rig.items()},
      "mesh_primitives":mesh_reports,
      "limitations":["Static geometry QA only; no Blender deformation simulation or human visual review.",
        "Bone coverage is name-based and cannot prove correct anatomical placement.",
        "No neural text-to-3D model is trained by this validation step."]}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--input",required=True); p.add_argument("--output",required=True)
    p.add_argument("--min-vertices",type=int,default=1000)
    a=p.parse_args()
    report=validate(Path(a.input),a.min_vertices)
    Path(a.output).parent.mkdir(parents=True,exist_ok=True)
    Path(a.output).write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(report,indent=2))
if __name__=="__main__": main()
