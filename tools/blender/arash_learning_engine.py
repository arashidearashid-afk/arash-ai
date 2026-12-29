"""ARASH learning loop: conservative, auditable fit-policy learning.

This is NOT a text-to-3D foundation model. It learns bounded fit corrections
only from explicitly human-approved fit examples. Unreviewed runs never become
positive training labels.
"""
import json, math, os
from collections import defaultdict

ROOT=os.path.dirname(os.path.abspath(__file__))
DATA=os.path.join(ROOT,"ARASH_FIT_EXPERIENCE.json")
MODEL=os.path.join(ROOT,"ARASH_FIT_POLICY_MODEL.json")
REPORT=os.path.join(ROOT,"ARASH_LEARNING_REPORT.json")

def load_json(path, default):
    try:
        with open(path,encoding="utf-8") as f: return json.load(f)
    except (OSError,ValueError,TypeError): return default

def train(examples):
    buckets=defaultdict(list)
    rejected=0
    for row in examples:
        if row.get("human_approved") is not True:
            rejected+=1; continue
        region=str(row.get("region","")).strip().lower()
        scales=row.get("scale_xyz")
        correction=row.get("correction_xyz",[1.0,1.0,1.0])
        if not region or not isinstance(scales,list) or len(scales)!=3 or not isinstance(correction,list) or len(correction)!=3:
            continue
        if not all(isinstance(x,(int,float)) and math.isfinite(x) and x>0 for x in scales+correction):
            continue
        buckets[region].append([float(x) for x in correction])
    policies={}
    for region,rows in buckets.items():
        # Geometric mean is appropriate for multiplicative scale corrections.
        avg=[math.exp(sum(math.log(r[i]) for r in rows)/len(rows)) for i in range(3)]
        policies[region]={"correction_xyz":[round(x,6) for x in avg],"approved_samples":len(rows),
                          "confidence":"low" if len(rows)<5 else "medium" if len(rows)<20 else "high"}
    return {"model":"ARASH Fit Policy Learner","version":"1.0.0",
            "type":"small supervised multiplicative correction model",
            "policies":policies,"approved_examples":sum(len(v) for v in buckets.values()),
            "ignored_unapproved_examples":rejected}

def predict(model,region):
    p=model.get("policies",{}).get(str(region).lower())
    if not p or p.get("approved_samples",0)<3: return [1.0,1.0,1.0], "insufficient_approved_history"
    corr=p["correction_xyz"]
    # Guard against a bad/overfit label causing destructive geometry changes.
    return [max(.85,min(1.15,float(x))) for x in corr], "learned_from_approved_history"

def main():
    dataset=load_json(DATA,{"examples":[]})
    examples=dataset.get("examples",[]) if isinstance(dataset,dict) else []
    model=train(examples)
    with open(MODEL,"w",encoding="utf-8") as f: json.dump(model,f,ensure_ascii=False,indent=2)
    report={"status":"trained" if model["approved_examples"] else "waiting_for_human_approved_examples",
            "model_file":os.path.basename(MODEL),"approved_examples":model["approved_examples"],
            "ignored_unapproved_examples":model["ignored_unapproved_examples"],
            "learned_regions":sorted(model["policies"]),
            "text_to_3d_model_trained":False,
            "next_requirement":"Add human-approved fit examples with measured XYZ corrections; a separate pretrained text-to-3D model/runtime and substantial training data/compute are required for prompt-to-character generation."}
    with open(REPORT,"w",encoding="utf-8") as f: json.dump(report,f,ensure_ascii=False,indent=2)
    print("ARASH_LEARNING_STATUS="+report["status"])
    print("ARASH_LEARNING_REPORT="+json.dumps(report,ensure_ascii=False))
    return model

if __name__=="__main__": main()
