#!/usr/bin/env python3
"""Single entry point: generate geometry -> fit -> rig -> validate."""
import argparse, json, subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
GEN=ROOT/"tools/blender/generate_character_geometry.py"
FIT=ROOT/"tools/blender/fit_character_assets.py"
RIG=ROOT/"tools/blender/rig_imported_humanoid.py"
VALIDATE=ROOT/"tools/blender/validate_rigged_scene.py"
def run(cmd):
    print("ARASH_ENGINE_STEP:", " ".join(map(str,cmd)), flush=True)
    subprocess.run(list(map(str,cmd)),check=True)
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--blender",default="blender"); p.add_argument("--body")
    p.add_argument("--assets-dir"); p.add_argument("--output-dir",required=True)
    p.add_argument("--name",default="ARASH_CHARACTER"); p.add_argument("--generate",action="store_true")
    p.add_argument("--hair-style",choices=("ponytail","long","bob"),default="ponytail")
    for n,v in (("hair-color","#E8B94F"),("skin-color","#E9B99A"),("eye-color","#70452D"),("shirt-color","#F5F2EA"),("skirt-color","#3977B8"),("shoe-color","#E88CA7")): p.add_argument("--"+n,default=v)
    a=p.parse_args(); out=Path(a.output_dir).resolve(); out.mkdir(parents=True,exist_ok=True)
    if a.generate:
        g=out/"generated"
        run([a.blender,"--background","--python",GEN,"--","--output-dir",g,"--name",a.name,
          "--hair-style",a.hair_style,"--hair-color",a.hair_color,"--skin-color",a.skin_color,
          "--eye-color",a.eye_color,"--shirt-color",a.shirt_color,"--skirt-color",a.skirt_color,"--shoe-color",a.shoe_color])
        body=g/"body.glb"; assets=g/"assets"
    else:
        if not a.body or not a.assets_dir: raise RuntimeError("Supply --body and --assets-dir, or use --generate.")
        body=Path(a.body).resolve(); assets=Path(a.assets_dir).resolve()
    assembled=out/(a.name+"_FITTED.glb"); fit_report=out/"fit-report.json"
    fit_cmd=[a.blender,"--background","--python",FIT,"--","--body",body,"--assets-dir",assets,"--output",assembled,"--report",fit_report]
    if a.generate: fit_cmd.append("--preserve-authored-placement")
    run(fit_cmd)
    with fit_report.open(encoding="utf-8") as f: fit=json.load(f)
    if not fit.get("ready"): raise RuntimeError("Fit quality gate blocked; rigging will not start.")
    rig_dir=out/"rigged"
    run([a.blender,"--background","--python",RIG,"--","--input",assembled,"--output-dir",rig_dir,"--name",a.name])
    blend=rig_dir/(a.name+"_RIGGED.blend")
    run([a.blender,"--background",str(blend),"--python",VALIDATE])
    report={"engine":"ARASH AI Character Engine","status":"rigged-and-validated",
      "geometrySource":"procedural" if a.generate else "provided-assets",
      "fitQualityGate":fit.get("qualityGate"),"fitAssets":fit.get("assets"),
      "riggedGlb":str(rig_dir/(a.name+"_RIGGED.glb")),"blendFile":str(blend),
      "limitations":["Procedural generation is starter stylized geometry, not a high-detail AI sculpt.",
      "Fit checks validate bounding envelopes, not surface contact or garment collisions.",
      "Automatic weights require visual deformation review."]}
    with (out/"character-engine-report.json").open("w",encoding="utf-8") as f: json.dump(report,f,ensure_ascii=False,indent=2)
    print("ARASH_CHARACTER_ENGINE_RESULT="+json.dumps(report,ensure_ascii=False))
if __name__=="__main__": main()
