#!/usr/bin/env python3
"""Build a small, standards-compliant GLB blockout of separable oral anatomy.

Pure Python/stdlib; produces editable mesh objects for lips, oral cavity,
upper/lower teeth, gums, tongue and jaw/chin. This is a geometric blockout,
not a photorealistic dental asset or a learned model.
"""
import argparse, json, math, struct
from pathlib import Path

def ellipsoid(name, center, scale, rings=10, segments=16):
    verts=[]; faces=[]
    for r in range(rings+1):
        phi=math.pi*r/rings
        for s in range(segments):
            theta=2*math.pi*s/segments
            x=math.sin(phi)*math.cos(theta)
            y=math.cos(phi)
            z=math.sin(phi)*math.sin(theta)
            verts.append([center[0]+scale[0]*x, center[1]+scale[1]*y, center[2]+scale[2]*z])
    for r in range(rings):
        for s in range(segments):
            a=r*segments+s; b=r*segments+(s+1)%segments
            c=(r+1)*segments+(s+1)%segments; d=(r+1)*segments+s
            faces.extend([[a,d,b],[b,d,c]])
    return {"name":name,"positions":verts,"indices":[i for f in faces for i in f]}

def lip_tube(name, upper=True, steps=32, sides=8):
    verts=[]; indices=[]
    for i in range(steps):
        t=2*math.pi*i/steps
        x=0.78*math.cos(t)
        z=0.28*math.sin(t) + (0.07 if upper else -0.07)
        # Tube follows an oval in the front plane.
        for j in range(sides):
            a=2*math.pi*j/sides
            radius=0.075 if upper else 0.085
            verts.append([x+radius*math.cos(a)*math.cos(t),
                          -0.34+radius*math.sin(a),
                          z+radius*math.cos(a)*math.sin(t)])
    for i in range(steps):
        ni=(i+1)%steps
        for j in range(sides):
            nj=(j+1)%sides
            a=i*sides+j; b=ni*sides+j; c=ni*sides+nj; d=i*sides+nj
            indices.extend([a,b,d,b,c,d])
    return {"name":name,"positions":verts,"indices":indices}

def create_parts():
    parts=[
      ellipsoid("oral_cavity",(0,-0.12,0),(0.68,0.12,0.25)),
      lip_tube("upper_lip",True), lip_tube("lower_lip",False),
      ellipsoid("upper_gum",(0,-0.23,0.20),(0.59,0.12,0.105)),
      ellipsoid("lower_gum",(0,-0.23,-0.20),(0.56,0.11,0.09)),
      ellipsoid("tongue",(0,-0.39,-0.12),(0.38,0.105,0.075)),
      ellipsoid("jaw_chin",(0,-0.02,-0.43),(0.70,0.24,0.22))]
    # Separate upper and lower teeth for independent animation/rigging later.
    for row,z in (("upper",0.145),("lower",-0.145)):
        for i in range(8):
            x=(i-3.5)*0.135
            width=0.052 if i in (0,7) else 0.061
            height=0.095 if i in (3,4) else 0.075
            parts.append(ellipsoid(f"{row}_tooth_{i+1:02d}",(x,-0.355,z),(width,0.065,height),8,12))
    return parts

def build_glb(path):
    parts=create_parts(); blob=bytearray(); views=[]; accessors=[]; meshes=[]; nodes=[]
    def append_array(data, fmt):
        offset=len(blob); packed=struct.pack("<"+fmt*len(data),*data); blob.extend(packed)
        while len(blob)%4: blob.append(0)
        return offset,len(packed)
    for part in parts:
        pos=part["positions"]; flat=[v for p in pos for v in p]
        off,length=append_array(flat,"f")
        pview=len(views); views.append({"buffer":0,"byteOffset":off,"byteLength":length,"target":34962})
        mins=[min(p[k] for p in pos) for k in range(3)]; maxs=[max(p[k] for p in pos) for k in range(3)]
        pacc=len(accessors); accessors.append({"bufferView":pview,"componentType":5126,"count":len(pos),"type":"VEC3","min":mins,"max":maxs})
        ioff,ilength=append_array(part["indices"],"I")
        iview=len(views); views.append({"buffer":0,"byteOffset":ioff,"byteLength":ilength,"target":34963})
        iacc=len(accessors); accessors.append({"bufferView":iview,"componentType":5125,"count":len(part["indices"]),"type":"SCALAR"})
        mi=len(meshes); meshes.append({"name":part["name"],"primitives":[{"attributes":{"POSITION":pacc},"indices":iacc,"mode":4}]})
        nodes.append({"name":part["name"],"mesh":mi})
    gltf={"asset":{"version":"2.0","generator":"ARASH Stage 11 procedural oral anatomy blockout"},
      "scene":0,"scenes":[{"nodes":list(range(len(nodes)))}],"nodes":nodes,"meshes":meshes,
      "accessors":accessors,"bufferViews":views,"buffers":[{"byteLength":len(blob)}]}
    js=json.dumps(gltf,separators=(",",":")).encode("utf-8")
    while len(js)%4: js+=b" "
    while len(blob)%4: blob.append(0)
    total=12+8+len(js)+8+len(blob)
    data=struct.pack("<4sII",b"glTF",2,total)+struct.pack("<I4s",len(js),b"JSON")+js+struct.pack("<I4s",len(blob),b"BIN\x00")+blob
    Path(path).parent.mkdir(parents=True,exist_ok=True); Path(path).write_bytes(data)
    return {"status":"passed","format":"glTF 2.0 GLB","parts":[p["name"] for p in parts],
      "mesh_count":len(meshes),"vertex_count":sum(a["count"] for a in accessors if a["type"]=="VEC3"),
      "triangle_count":sum(a["count"]//3 for a in accessors if a["type"]=="SCALAR"),
      "bytes":len(data),"limitations":["Procedural low-poly blockout, not production dental anatomy.",
      "No UVs, textures, mouth rig, skinning, blendshapes or speech animation.",
      "Requires Blender/human visual review before production use."]}

def main():
    p=argparse.ArgumentParser(); p.add_argument("--output",required=True); p.add_argument("--report",required=True); a=p.parse_args()
    report=build_glb(a.output); Path(a.report).parent.mkdir(parents=True,exist_ok=True); Path(a.report).write_text(json.dumps(report,indent=2))
    print(json.dumps({"status":report["status"],"meshes":report["mesh_count"],"triangles":report["triangle_count"],"bytes":report["bytes"]}))
if __name__=="__main__": main()
