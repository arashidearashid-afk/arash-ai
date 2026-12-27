#!/usr/bin/env python3
"""Single-command ARASH character assembly -> fit QA -> rig -> skin -> validation pipeline.

Inputs are existing 3D body and component GLBs. This runner does not create source
geometry from a 2D photograph; it orchestrates the current Blender stages.
"""
import argparse, json, os, subprocess, sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
FIT=ROOT/"tools/blender/fit_character_assets.py"
RIG=ROOT/"tools/blender/rig_imported_humanoid.py"
VALIDATE=ROOT/"tools/blender/validate_rigged_scene.py"

def run(cmd):
    print("ARASH_ENGINE_STEP:", " ".join(map(str,cmd)), flush=True)
    subprocess.run(list(map(str,cmd)),check=True)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--blender",default="blender")
    p.add_argument("--body",required=True)
    p.add_argument("--assets-dir",required=True)
    p.add_argument("--output-dir",required=True)
    p.add_argument("--name",default="ARASH_CHARACTER")
    a=p.parse_args()
    out=Path(a.output_dir).resolve(); out.mkdir(parents=True,exist_ok=True)
    assembled=out/(a.name+"_FITTED.glb")
    fit_report=out/"fit-report.json"
    run([a.blender,"--background","--python",FIT,"--","--body",Path(a.body).resolve(),
         "--assets-dir",Path(a.assets_dir).resolve(),"--output",assembled,"--report",fit_report])
    with fit_report.open(encoding="utf-8") as f: fit=json.load(f)
    if not fit.get("ready"): raise RuntimeError("Fit quality gate blocked; rigging will not start.")
    rig_dir=out/"rigged"
    run([a.blender,"--background","--python",RIG,"--","--input",assembled,
         "--output-dir",rig_dir,"--name",a.name])
    blend=rig_dir/(a.name+"_RIGGED.blend")
    run([a.blender,"--background",str(blend),"--python",VALIDATE])
    report={"engine":"ARASH AI Character Engine","status":"rigged-and-validated",
      "fitQualityGate":fit.get("qualityGate"),"fitAssets":fit.get("assets"),
      "riggedGlb":str(rig_dir/(a.name+"_RIGGED.glb")),
      "blendFile":str(blend),"limitations":["Component geometry must already exist as GLB files.",
      "Fit checks currently validate bounding envelopes, not surface contact or collisions.",
      "Automatic weights require visual deformation review."]}
    with (out/"character-engine-report.json").open("w",encoding="utf-8") as f:
        json.dump(report,f,ensure_ascii=False,indent=2)
    print("ARASH_CHARACTER_ENGINE_RESULT="+json.dumps(report,ensure_ascii=False))

if __name__=="__main__": main()
