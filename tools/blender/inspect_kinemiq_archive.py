#!/usr/bin/env python3
"""Inspect pinned KinemIQ CC0 animation archive and create a reproducible manifest."""
import json, sys, zipfile
from pathlib import Path
archive = Path(sys.argv[1] if len(sys.argv)>1 else "KinemIQ_Free_Animations_CC0_GLB.zip")
out = Path(sys.argv[2] if len(sys.argv)>2 else "kinemiq-intake")
out.mkdir(parents=True, exist_ok=True)
if not archive.is_file() or archive.stat().st_size < 1000:
    raise SystemExit(f"Animation archive missing or suspiciously small: {archive}")
with zipfile.ZipFile(archive) as zf:
    bad = zf.testzip()
    if bad: raise SystemExit(f"Corrupt archive member: {bad}")
    entries=[]
    for info in zf.infolist():
        if info.is_dir(): continue
        suffix=Path(info.filename).suffix.lower()
        entries.append({"path":info.filename,"extension":suffix,"bytes":info.file_size,
          "candidate_3d_asset":suffix in {".glb",".gltf",".fbx",".blend"},
          "candidate_document":suffix in {".md",".txt",".json",".pdf",".license"}})
assets=[x for x in entries if x["candidate_3d_asset"]]
docs=[x for x in entries if x["candidate_document"]]
manifest={"source":"KinemiQ/free-game-animations","release":"v1.0","archive":archive.name,
 "archive_bytes":archive.stat().st_size,"license_claim_from_source":"CC0 1.0; verify included license/readme before redistribution",
 "intake_status":"passed" if assets else "no-3d-assets-found","asset_count":len(assets),
 "document_count":len(docs),"assets":assets,"documents":docs,
 "next_gate":"Inspect skeleton/actions in Blender; map source bones to ARASH target rig; render and visually review a five-second clip.",
 "important_limit":"Archive inspection is not retargeting, rendering, visual approval, or neural model training."}
(out/"kinemiq-intake-manifest.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding="utf-8")
(out/"archive-files.txt").write_text("\n".join(x["path"] for x in entries)+"\n",encoding="utf-8")
print(json.dumps({k:manifest[k] for k in ("source","release","intake_status","asset_count","document_count","next_gate","important_limit")},ensure_ascii=False))
if not assets: raise SystemExit("No GLB/GLTF/FBX/BLEND assets found in pinned archive.")
