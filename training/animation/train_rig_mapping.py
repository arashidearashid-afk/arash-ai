#!/usr/bin/env python3
"""Stage 3 baseline: learn semantic bone-role names for rig compatibility.

This is deliberately narrow: it trains a character n-gram classifier on
source-skeleton names and controlled aliases. It does NOT learn mesh skinning,
deformation, or arbitrary rig retargeting.
"""
from __future__ import annotations
import argparse, hashlib, json, random, re
from pathlib import Path
import numpy as np
import torch
from torch import nn
from torch.utils.data import DataLoader, TensorDataset

ROLE_PATTERNS = {
    "root": [r"(^|[_ .:])root($|[_ .:])", r"hips", r"pelvis"],
    "spine": [r"spine", r"chest", r"torso"],
    "neck": [r"neck"],
    "head": [r"head", r"skull"],
    "upper_arm": [r"upper.?arm", r"arm.?up", r"shoulder", r"clavicle"],
    "forearm": [r"forearm", r"lower.?arm", r"elbow"],
    "hand": [r"hand", r"wrist", r"palm"],
    "thigh": [r"thigh", r"upper.?leg", r"upleg"],
    "shin": [r"shin", r"lower.?leg", r"calf", r"knee"],
    "foot": [r"foot", r"ankle", r"toe"],
}
ALIASES = {
    "root": ["hips", "pelvis", "root", "Hips", "mixamorig:Hips"],
    "spine": ["spine", "spine_01", "chest", "torso", "Spine1"],
    "neck": ["neck", "neck_01", "Neck"],
    "head": ["head", "Head", "skull"],
    "upper_arm": ["upperarm_l", "upper_arm.R", "LeftArm", "RightArm", "shoulder_l"],
    "forearm": ["forearm_l", "lowerarm_r", "LeftForeArm", "RightForeArm", "elbow_l"],
    "hand": ["hand_l", "wrist_r", "LeftHand", "RightHand"],
    "thigh": ["thigh_l", "upperleg_r", "LeftUpLeg", "RightUpLeg"],
    "shin": ["calf_l", "lowerleg_r", "LeftLeg", "RightLeg", "knee_l"],
    "foot": ["foot_l", "ankle_r", "LeftFoot", "RightFoot", "toe_l"],
}
ALPHABET = "abcdefghijklmnopqrstuvwxyz0123456789_:. -"

def role_for(name: str) -> str:
    value = name.lower()
    for role, patterns in ROLE_PATTERNS.items():
        if any(re.search(pattern, value) for pattern in patterns):
            return role
    return "other"

def vectorize(name: str, width: int = 512) -> np.ndarray:
    value = re.sub(r"[^a-z0-9_:. -]", "", name.lower())
    grams = [value[i:i+3] for i in range(max(1, len(value)-2))]
    result = np.zeros(width, dtype=np.float32)
    for gram in grams:
        index = int(hashlib.sha256(gram.encode()).hexdigest()[:8], 16) % width
        result[index] += 1.0
    norm = np.linalg.norm(result)
    return result / norm if norm else result

def build_examples(joint_names):
    examples = []
    for name in joint_names:
        role = role_for(name)
        if role == "other":
            continue
        variants = {name, name.lower(), name.replace(".", "_"), name.replace(":", "_")}
        variants.update(ALIASES[role])
        for variant in variants:
            examples.append((variant, role))
    if len(examples) < 20 or len({role for _, role in examples}) < 4:
        raise ValueError("Insufficient named bone-role coverage for stage-3 training")
    return examples

class BoneRoleNet(nn.Module):
    def __init__(self, classes: int):
        super().__init__()
        self.net = nn.Sequential(nn.Linear(512, 128), nn.ReLU(), nn.Dropout(0.1), nn.Linear(128, classes))
    def forward(self, x):
        return self.net(x)

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--dataset", default="training/animation/100style-dataset")
    p.add_argument("--output-dir", default="arash-rig-mapping-model")
    p.add_argument("--epochs", type=int, default=12)
    args = p.parse_args()
    if not 2 <= args.epochs <= 30: raise ValueError("epochs must be 2..30")
    manifest = json.loads((Path(args.dataset)/"manifest.json").read_text(encoding="utf-8"))
    joint_names = manifest["skeleton"]["joint_names"]
    examples = build_examples(joint_names)
    roles = sorted({role for _, role in examples})
    role_ids = {role:i for i,role in enumerate(roles)}
    random.Random(17).shuffle(examples)
    # Split by name examples; aliases remain synthetic and do not represent independent rigs.
    cut = max(1, int(len(examples)*0.8))
    train, evaluation = examples[:cut], examples[cut:]
    if not evaluation: evaluation = train[-1:]
    def tensors(items):
        x = torch.from_numpy(np.stack([vectorize(name) for name,_ in items]))
        y = torch.tensor([role_ids[role] for _,role in items], dtype=torch.long)
        return x,y
    xtr,ytr=tensors(train); xev,yev=tensors(evaluation)
    torch.manual_seed(17); torch.set_num_threads(2)
    model=BoneRoleNet(len(roles)); opt=torch.optim.AdamW(model.parameters(),lr=0.001)
    loader=DataLoader(TensorDataset(xtr,ytr),batch_size=16,shuffle=True)
    loss_fn=nn.CrossEntropyLoss(); history=[]
    for epoch in range(1,args.epochs+1):
        model.train(); total=0.0
        for bx,by in loader:
            opt.zero_grad(set_to_none=True); loss=loss_fn(model(bx),by); loss.backward(); opt.step(); total+=float(loss.item())*len(bx)
        model.eval()
        with torch.no_grad():
            logits=model(xev); ev_loss=float(loss_fn(logits,yev)); accuracy=float((logits.argmax(1)==yev).float().mean())
        history.append({"epoch":epoch,"train_loss":total/len(xtr),"evaluation_loss":ev_loss,"evaluation_accuracy":accuracy})
    out=Path(args.output_dir); out.mkdir(parents=True,exist_ok=True)
    torch.save({"architecture":"BoneRoleNet","model_state_dict":model.state_dict(),"roles":roles,"input_features":512,"source_joint_names":joint_names},out/"arash-rig-bone-role.pt")
    metrics={
      "model":"ARASH Rig Bone-Role Classifier","stage":3,"task":"semantic-bone-name-role-classification",
      "trained_from_scratch":True,"device":"cpu","source_joint_count":len(joint_names),
      "synthetic_alias_examples":len(examples),"train_examples":len(train),"evaluation_examples":len(evaluation),
      "roles":roles,"epochs":args.epochs,"final_evaluation_accuracy":history[-1]["evaluation_accuracy"],
      "metrics":history,
      "limitations":["Training examples are generated from source bone names and controlled aliases, not a diverse corpus of rigged meshes",
        "Does not learn skin weights, mesh deformation, IK solving, or arbitrary skeleton retargeting",
        "Requires licensed rigged-character pairs and Blender deformation review before production use"]
    }
    (out/"training-metrics.json").write_text(json.dumps(metrics,indent=2),encoding="utf-8")
    print(json.dumps(metrics,indent=2))

if __name__=="__main__": main()
