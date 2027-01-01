#!/usr/bin/env python3
"""Build a conservative procedural facial blendshape prototype in Blender."""
import argparse,json,sys
from pathlib import Path
import bpy
SHAPES=["jawOpen","mouthSmile_L","mouthSmile_R","mouthFrown_L","mouthFrown_R","mouthPucker","mouthWide","mouthFunnel","mouthClose","browRaise_L","browRaise_R","browDown_L","browDown_R","blink_L","blink_R","eyeWide_L","eyeWide_R","cheekRaise_L","cheekRaise_R","viseme_A","viseme_E","viseme_O","viseme_U","viseme_F","viseme_M"]
def clamp(v): return max(0.0,min(1.0,v))
def smooth(a,b,x):
    t=clamp((x-a)/(b-a)) if b>a else float(x>=b)
    return t*t*(3-2*t)
def main():
    argv=sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
    p=argparse.ArgumentParser()
    p.add_argument("--input",required=True);p.add_argument("--output",required=True);p.add_argument("--report",required=True)
    a=p.parse_args(argv)
    bpy.ops.object.select_all(action="SELECT");bpy.ops.object.delete(use_global=False)
    bpy.ops.import_scene.gltf(filepath=a.input)
    meshes=[o for o in bpy.context.scene.objects if o.type=="MESH"]
    candidates=[]
    for o in meshes:
        g=next((g for g in o.vertex_groups if g.name.lower() in ("head","mixamorig:head")),None)
        if g:candidates.append((o,g))
    if not candidates:raise RuntimeError("No Head vertex group; refusing to guess facial vertices")
    reports=[]
    for obj,group in candidates:
        weights={}
        for v in obj.data.vertices:
            try:weights[v.index]=group.weight(v.index)
            except RuntimeError:weights[v.index]=0.0
        head=[v for v in obj.data.vertices if weights[v.index]>=0.08]
        if len(head)<30:raise RuntimeError(f"{obj.name}: insufficient Head-weighted vertices")
        xs=[v.co.x for v in head];ys=[v.co.y for v in head];zs=[v.co.z for v in head]
        xmin,xmax=min(xs),max(xs);ymin,ymax=min(ys),max(ys);zmin,zmax=min(zs),max(zs)
        w=max(xmax-xmin,1e-6);h=max(ymax-ymin,1e-6);d=max(zmax-zmin,1e-6);cx=(xmin+xmax)/2
        masks={}
        for v in head:
            nx=(v.co.x-cx)/(w/2);ny=(v.co.y-ymin)/h
            front=smooth(0.58,0.90,1-(v.co.z-zmin)/d)
            masks[v.index]=(clamp(1-abs(nx)*1.35)*front,nx,ny)
        mouth_n=sum(m>0.05 and 0.16<ny<0.53 for m,nx,ny in masks.values())
        eye_n=sum(m>0.05 and 0.47<ny<0.79 and abs(nx)>0.1 for m,nx,ny in masks.values())
        if mouth_n<8 or eye_n<8:raise RuntimeError(f"{obj.name}: face masks too small (mouth={mouth_n}, eyes={eye_n})")
        def region(nx,ny,xlo,xhi,ylo,yhi):
            return smooth(xlo,xlo+0.12,abs(nx))*(1-smooth(xhi-0.12,xhi,abs(nx)))*smooth(ylo,ylo+0.08,ny)*(1-smooth(yhi-0.08,yhi,ny))
        if obj.data.shape_keys is None:obj.shape_key_add(name="Basis",from_mix=False)
        for name in SHAPES:
            key=obj.shape_key_add(name=name,from_mix=False)
            for i,v in enumerate(obj.data.vertices):
                m,nx,ny=masks.get(i,(0,0,0))
                if m<=0.001:continue
                mouth=region(nx,ny,0,0.52,0.16,0.53)*m
                corner=region(nx,ny,0.28,0.98,0.24,0.53)*m
                eyes=region(nx,ny,0.10,0.78,0.47,0.79)*m
                brows=region(nx,ny,0.10,0.82,0.69,0.96)*m
                cheeks=region(nx,ny,0.25,0.95,0.32,0.65)*m
                dx=dy=dz=0.0;side=1 if nx>=0 else -1
                if name=="jawOpen":dy=-0.032*mouth
                elif name.startswith("mouthSmile"):dy=0.018*corner;dx=side*0.008*corner
                elif name.startswith("mouthFrown"):dy=-0.014*corner;dx=-side*0.004*corner
                elif name=="mouthPucker":dz=-0.018*mouth;dx=-nx*0.006*mouth
                elif name=="mouthWide":dx=side*0.014*mouth
                elif name=="mouthFunnel":dz=-0.012*mouth;dx=-nx*0.010*mouth
                elif name=="mouthClose":dy=(0.010 if ny<0.35 else -0.010)*mouth
                elif name.startswith("browRaise"):dy=0.018*brows
                elif name.startswith("browDown"):dy=-0.012*brows
                elif name.startswith("blink"):dy=(0.63-ny)*0.42*eyes
                elif name.startswith("eyeWide"):dy=(ny-0.63)*0.24*eyes
                elif name.startswith("cheekRaise"):dy=0.012*cheeks
                elif name=="viseme_A":dy=(-0.026 if ny<0.34 else 0.012)*mouth
                elif name=="viseme_E":dx=side*0.010*mouth;dy=0.006*mouth
                elif name=="viseme_O":dz=-0.016*mouth;dx=-nx*0.006*mouth
                elif name=="viseme_U":dz=-0.012*mouth;dx=-nx*0.009*mouth
                elif name=="viseme_F":dy=-0.006*mouth;dz=-0.006*mouth
                elif name=="viseme_M":dy=(0.008 if ny>0.34 else -0.008)*mouth
                key.data[i].co.x=v.co.x+dx;key.data[i].co.y=v.co.y+dy;key.data[i].co.z=v.co.z+dz
        reports.append({"object":obj.name,"head_vertices":len(head),"mouth_mask_vertices":mouth_n,"eye_mask_vertices":eye_n,"shape_key_count":len(SHAPES)})
    bpy.ops.object.select_all(action="DESELECT")
    for o in meshes:o.select_set(True)
    bpy.context.view_layer.objects.active=meshes[0]
    Path(a.output).parent.mkdir(parents=True,exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=a.output,export_format="GLB",export_morph=True,export_skins=True,export_animations=True)
    report={"status":"passed","stage":13,"method":"procedural_region_masked_blendshape_prototype","neural_training":False,"shape_names":SHAPES,"shape_count":len(SHAPES),"objects":reports,"limitations":["Spatial heuristic masks, not hand-sculpted anatomy.","Only the sample character is covered; per-character calibration required.","Structural export validation does not prove visual quality.","No audio transcription or live lip-sync."]}
    Path(a.report).parent.mkdir(parents=True,exist_ok=True);Path(a.report).write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report))
if __name__=="__main__":main()
