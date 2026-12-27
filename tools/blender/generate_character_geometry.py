#!/usr/bin/env python3
"""Generate starter stylized 3D character geometry in Blender (not photorealistic)."""
import argparse, os, sys, json, math
import bpy
from mathutils import Vector

def cli():
    av=sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
    p=argparse.ArgumentParser()
    p.add_argument("--output-dir",required=True); p.add_argument("--name",default="ARASH_GIRL")
    p.add_argument("--hair-style",choices=("ponytail","long","bob"),default="ponytail")
    for n,v in (("hair-color","#E8B94F"),("skin-color","#E9B99A"),("eye-color","#70452D"),("shirt-color","#F5F2EA"),("skirt-color","#3977B8"),("shoe-color","#E88CA7")): p.add_argument("--"+n,default=v)
    return p.parse_args(av)

def col(s):
    s=s.lstrip("#"); return tuple(int(s[i:i+2],16)/255 for i in (0,2,4))+(1,)
def mat(n,c):
    m=bpy.data.materials.new(n); m.diffuse_color=col(c); m.use_nodes=True
    m.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value=col(c)
    m.node_tree.nodes.get("Principled BSDF").inputs["Roughness"].default_value=.72
    return m
def smooth(o):
    if o.type=="MESH":
        for f in o.data.polygons:f.use_smooth=True
    return o
def ball(n,loc,scale,m,seg=32):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg,ring_count=20,location=loc)
    o=bpy.context.object; o.name=n; o.scale=scale
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    if m:o.data.materials.append(m)
    return smooth(o)
def tube(n,pts,r,m):
    c=bpy.data.curves.new(n,"CURVE"); c.dimensions="3D"; c.bevel_depth=r; c.bevel_resolution=4
    s=c.splines.new("BEZIER"); s.bezier_points.add(len(pts)-1)
    for b,p in zip(s.bezier_points,pts): b.co=p; b.handle_left_type="AUTO"; b.handle_right_type="AUTO"
    o=bpy.data.objects.new(n,c); bpy.context.collection.objects.link(o)
    if m:o.data.materials.append(m)
    return o
def rings(n,rows,m,seg=40):
    v=[]; f=[]
    for z,rx,ry in rows:
        for i in range(seg):
            a=2*math.pi*i/seg; v.append((rx*math.cos(a),ry*math.sin(a),z))
    for j in range(len(rows)-1):
        for i in range(seg):
            x=j*seg+i; y=j*seg+(i+1)%seg; f.append((x,y,y+seg,x+seg))
    f.extend([tuple(range(seg-1,-1,-1)),tuple((len(rows)-1)*seg+i for i in range(seg))])
    me=bpy.data.meshes.new(n); me.from_pydata(v,[],f); me.update()
    o=bpy.data.objects.new(n,me); bpy.context.collection.objects.link(o); o.data.materials.append(m); smooth(o)
    sub=o.modifiers.new("Smooth tailored surface","SUBSURF"); sub.levels=1; sub.render_levels=2
    return o
def join(objs,name):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:o.select_set(True)
    bpy.context.view_layer.objects.active=objs[0]
    # Convert bevelled curve details (brows, fringe, mouth) to meshes before joining.
    bpy.ops.object.convert(target="MESH")
    bpy.ops.object.join()
    o=bpy.context.object; o.name=name; return o
def export(objs,path):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:o.select_set(True)
    bpy.context.view_layer.objects.active=objs[0]
    bpy.ops.export_scene.gltf(filepath=path,export_format="GLB",use_selection=True)
def clear():
    bpy.ops.object.select_all(action="SELECT"); bpy.ops.object.delete(use_global=False)

def body(m):
    p=[rings("Torso",[(.98,.19,.12),(1.05,.24,.14),(1.28,.27,.15),(1.48,.22,.13),(1.58,.15,.11)],m["skin"]),
       ball("Neck",(0,0,1.61),(.085,.085,.13),m["skin"]),
       ball("Head",(0,-.005,1.79),(.19,.17,.225),m["skin"],40)]
    for s,k in ((1,"L"),(-1,"R")):
        p += [ball("Ear"+k,(s*.19,-.005,1.79),(.045,.045,.065),m["skin"]),
          ball("Shoulder"+k,(s*.245,0,1.48),(.115,.12,.13),m["skin"]),
          ball("UpperArm"+k,(s*.32,0,1.34),(.095,.095,.22),m["skin"]),
          ball("Forearm"+k,(s*.37,-.005,1.12),(.075,.078,.20),m["skin"]),
          ball("Palm"+k,(s*.385,-.015,.94),(.075,.055,.09),m["skin"]),
          ball("Thigh"+k,(s*.115,0,.70),(.115,.12,.28),m["skin"]),
          ball("Knee"+k,(s*.115,-.002,.47),(.085,.09,.09),m["skin"]),
          ball("Calf"+k,(s*.115,0,.26),(.075,.085,.22),m["skin"]),
          ball("Ankle"+k,(s*.115,-.005,.09),(.065,.07,.09),m["skin"]),
          ball("Foot"+k,(s*.115,-.095,.055),(.09,.17,.055),m["skin"])]
        for i in range(4): p.append(ball("Finger"+k+str(i),(s*(.345+i*.026),-.018,.855+(.012 if i in (1,2) else 0)),(.014,.018,.065),m["skin"],16))
        p.append(ball("Thumb"+k,(s*.31,-.04,.91),(.025,.022,.06),m["skin"],16))
    p += [ball("Nose",(0,-.166,1.77),(.026,.028,.045),m["skin"],20),
          tube("Mouth",[(-.045,-.166,1.70),(0,-.177,1.69),(.045,-.166,1.70)],.006,m["mouth"])]
    return join(p,"ARASH_Body")

def hair(m,style):
    p=[ball("HairCap",(0,.005,1.94),(.205,.185,.115),m,40)]
    if style in ("long","bob"):
        length=.48 if style=="long" else .23
        for s in (-1,1):
            p.append(ball("SideLock"+str(s),(s*.16,.025,1.82-length*.48),(.065,.10,length*.58),m))
            p.append(tube("Fringe"+str(s),[(s*.13,-.145,1.99),(s*.10,-.17,1.91),(s*.15,-.14,1.84)],.035,m))
    else:
        for s in (-1,1): p.append(ball("SideLock"+str(s),(s*.16,.02,1.82),(.06,.09,.16),m))
        p += [ball("PonytailBase",(0,.17,1.83),(.075,.09,.10),m),
          tube("Ponytail",[(0,.18,1.84),(.015,.29,1.76),(.025,.39,1.62),(.02,.43,1.48)],.065,m),
          tube("PonytailA",[(.01,.22,1.79),(.08,.31,1.69),(.09,.38,1.55)],.028,m),
          tube("PonytailB",[(-.01,.22,1.78),(-.07,.31,1.67),(-.06,.39,1.54)],.026,m),
          ball("HairTie",(0,.20,1.83),(.075,.035,.035),mat("PinkHairTie","#E78AA7"))]
    for s in (-1,1): p.append(tube("Bang"+str(s),[(s*.08,-.14,1.99),(s*.07,-.18,1.94),(s*.035,-.175,1.88)],.035,m))
    return join(p,"hair")
def eyes(m):
    p=[]
    for s,k in ((1,"L"),(-1,"R")):
        x=s*.073
        p += [ball("EyeWhite"+k,(x,-.158,1.805),(.052,.026,.067),m["white"]),
          ball("Iris"+k,(x,-.184,1.803),(.027,.012,.036),m["iris"],24),
          ball("Pupil"+k,(x,-.194,1.802),(.014,.008,.024),m["pupil"],20),
          ball("EyeGlint"+k,(x-.008,-.202,1.819),(.007,.004,.009),m["white"],12)]
    return join(p,"eyes")
def brows(m):
    return join([tube("BrowL",[(-.12,-.16,1.866),(-.075,-.178,1.884),(-.025,-.16,1.875)],.012,m),
      tube("BrowR",[(.12,-.16,1.866),(.075,-.178,1.884),(.025,-.16,1.875)],.012,m)],"brows")
def shirt(m):
    # Match the generated torso coordinates (roughly z=0.98..1.58).
    return join([rings("ShirtBody",[(1.05,.245,.145),(1.12,.265,.15),(1.38,.235,.135),(1.50,.19,.12),(1.57,.15,.105)],m["shirt"]),
      ball("SleeveL",(.27,0,1.43),(.13,.14,.16),m["shirt"]),
      ball("SleeveR",(-.27,0,1.43),(.13,.14,.16),m["shirt"])],"shirt")
def skirt(mat_skirt):
    # Waist sits below the torso; hem clears the upper legs.
    return rings("skirt",[(1.02,.18,.115),(.96,.205,.13),(.78,.29,.17),(.73,.32,.18)],mat_skirt,48)
def shoe(m,name,side):
    x=side*.115
    return join([ball("ShoeUpper",(x,-.095,.055),(.105,.18,.075),m["shoe"]),
      ball("ShoeSole",(x,-.09,.002),(.112,.185,.025),m["sole"])],name)
def main():
    a=cli(); out=os.path.abspath(a.output_dir); ad=os.path.join(out,"assets"); os.makedirs(ad,exist_ok=True); clear()
    m={"skin":mat("Skin",a.skin_color),"hair":mat("Hair",a.hair_color),"white":mat("EyeWhite","#FFF9F1"),
       "iris":mat("Iris",a.eye_color),"pupil":mat("Pupil","#211A18"),"shirt":mat("Shirt",a.shirt_color),
       "skirt":mat("Denim",a.skirt_color),"shoe":mat("Sneaker",a.shoe_color),"sole":mat("Sole","#F5F0E9"),
       "mouth":mat("Mouth","#9C5556")}
    b=body(m); export([b],os.path.join(out,"body.glb"))
    items=[(hair(m["hair"],a.hair_style),"hair"),(eyes(m),"eyes"),(brows(mat("Eyebrow",a.hair_color)),"brows"),
      (shirt(m),"shirt"),(skirt(m["skirt"]),"skirt"),(shoe(m,"shoe_l",1),"shoe_l"),(shoe(m,"shoe_r",-1),"shoe_r")]
    for o,k in items: export([o],os.path.join(ad,k+".glb"))
    manifest={"generator":"ARASH procedural stylized geometry","name":a.name,"hairStyle":a.hair_style,
      "generated":["body","hair","eyes","brows","shirt","skirt","shoe_l","shoe_r"],
      "quality":"starter stylized geometry; not photorealistic or production sculpting"}
    with open(os.path.join(out,"generation-manifest.json"),"w") as f: json.dump(manifest,f,indent=2)
    print("ARASH_GEOMETRY_GENERATED="+json.dumps(manifest))
if __name__=="__main__": main()
