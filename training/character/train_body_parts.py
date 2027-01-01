#!/usr/bin/env python3
"""ARASH Stage 7: synthetic body-part segmentation baseline (CPU)."""
from __future__ import annotations
import argparse, json, random
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
import torch
from torch import nn
from torch.utils.data import DataLoader, TensorDataset

CLASSES = ["background", "head", "neck", "torso", "upper_arm", "forearm", "hand", "thigh", "shin", "foot"]

def make_sample(seed: int):
    r = random.Random(seed)
    img = Image.new("L", (64, 64), 0)
    mask = Image.new("L", (64, 64), 0)
    di, dm = ImageDraw.Draw(img), ImageDraw.Draw(mask)
    cx = 32 + r.randint(-3, 3)
    scale = r.uniform(.88, 1.08)
    shade = [0, 65, 95, 125, 150, 175, 205, 110, 145, 230]

    def ellipse(box, cls):
        di.ellipse(box, fill=shade[cls]); dm.ellipse(box, fill=cls)
    def polygon(points, cls):
        di.polygon(points, fill=shade[cls]); dm.polygon(points, fill=cls)
    def line(points, cls, width):
        di.line(points, fill=shade[cls], width=width)
        dm.line(points, fill=cls, width=width)

    # Head, neck, torso proportions vary independently within plausible bounds.
    head_w = int(r.randint(9, 12) * scale)
    head_h = int(r.randint(10, 13) * scale)
    hy = r.randint(5, 8)
    ellipse((cx-head_w//2, hy, cx+head_w//2, hy+head_h), 1)
    nw = r.randint(4, 6)
    line([(cx, hy+head_h-1), (cx, 25)], 2, nw)
    shoulder = r.randint(9, 13)
    waist = r.randint(6, 9)
    torso_bottom = r.randint(39, 43)
    polygon([(cx-shoulder,23),(cx+shoulder,23),(cx+waist,torso_bottom),(cx-waist,torso_bottom)],3)

    # Arms are articulated into upper arm, forearm and hand.
    for side in (-1, 1):
        sx = cx + side*shoulder
        elbow_x = sx + side*r.randint(3, 7)
        elbow_y = r.randint(31, 36)
        wrist_x = elbow_x + side*r.randint(-2, 3)
        wrist_y = r.randint(43, 49)
        line([(sx,25),(elbow_x,elbow_y)],4,r.randint(4,6))
        line([(elbow_x,elbow_y),(wrist_x,wrist_y)],5,r.randint(3,5))
        ellipse((wrist_x-2,wrist_y-2,wrist_x+2,wrist_y+3),6)

    # Legs have separate thigh/shin labels and variable stance.
    hip_y = torso_bottom-1
    for side in (-1,1):
        hip_x = cx + side*r.randint(3,6)
        knee_x = hip_x + side*r.randint(-2,4)
        knee_y = r.randint(49,53)
        ankle_x = knee_x + side*r.randint(-2,3)
        ankle_y = r.randint(58,60)
        line([(hip_x,hip_y),(knee_x,knee_y)],7,r.randint(5,7))
        line([(knee_x,knee_y),(ankle_x,ankle_y)],8,r.randint(4,6))
        line([(ankle_x,ankle_y),(ankle_x+side*3,62)],9,4)

    arr=np.asarray(img,dtype=np.float32)
    arr=np.clip(arr+np.random.default_rng(seed).normal(0,2.0,arr.shape),0,255)
    return (arr[None]/255.0).astype(np.float32), np.asarray(mask,dtype=np.int64)

class BodyPartSegmenter(nn.Module):
    def __init__(self):
        super().__init__()
        self.net=nn.Sequential(
            nn.Conv2d(1,16,3,padding=1),nn.ReLU(),
            nn.Conv2d(16,32,3,padding=1),nn.ReLU(),
            nn.Conv2d(32,32,3,padding=1),nn.ReLU(),
            nn.Conv2d(32,len(CLASSES),1))
    def forward(self,x): return self.net(x)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--output-dir",default="arash-body-anatomy-model")
    p.add_argument("--samples",type=int,default=1400)
    p.add_argument("--epochs",type=int,default=8)
    a=p.parse_args()
    if not 400<=a.samples<=4000 or not 2<=a.epochs<=16:
        raise ValueError("bounded sample/epoch limit exceeded")
    rows=[make_sample(27000+i) for i in range(a.samples)]
    x=torch.tensor(np.stack([z[0] for z in rows]),dtype=torch.float32)
    y=torch.tensor(np.stack([z[1] for z in rows]),dtype=torch.long)
    split=int(len(x)*.8)
    torch.manual_seed(707); torch.set_num_threads(2)
    model=BodyPartSegmenter()
    optimizer=torch.optim.AdamW(model.parameters(),lr=.001)
    weights=torch.tensor([.12,1.4,1.8,1.0,1.5,1.5,2.0,1.3,1.3,2.0])
    loss_fn=nn.CrossEntropyLoss(weight=weights)
    loader=DataLoader(TensorDataset(x[:split],y[:split]),batch_size=32,shuffle=True)
    history=[]
    for epoch in range(1,a.epochs+1):
        model.train()
        for bx,by in loader:
            optimizer.zero_grad(set_to_none=True)
            loss=loss_fn(model(bx),by); loss.backward(); optimizer.step()
        model.eval()
        with torch.no_grad():
            logits=model(x[split:]); pred=logits.argmax(1); target=y[split:]
            ious=[]
            for k in range(1,len(CLASSES)):
                inter=((pred==k)&(target==k)).sum().item()
                union=((pred==k)|(target==k)).sum().item()
                ious.append(inter/union if union else 0.0)
            history.append({"epoch":epoch,"heldout_loss":float(loss_fn(logits,target)),
              "heldout_mean_iou_foreground":float(np.mean(ious)),
              "class_iou":{CLASSES[k+1]:ious[k] for k in range(len(ious))}})
    out=Path(a.output_dir); out.mkdir(parents=True,exist_ok=True)
    torch.save({"architecture":"BodyPartSegmenter","state_dict":model.state_dict(),
      "classes":CLASSES,"image_size":[64,64]},out/"arash-body-parts-segmentation.pt")
    metrics={"stage":7,"task":"2D body-part semantic segmentation",
      "trained_from_scratch":True,"device":"cpu",
      "dataset":{"kind":"locally generated synthetic front-view articulated stick/silhouette figures",
        "samples":a.samples,"train":split,"heldout":len(x)-split,
        "license":"CC0-1.0 (generated locally)",
        "limitations":"Synthetic grayscale figures only; no real photographs or scanned anatomy."},
      "classes":CLASSES,"epochs":a.epochs,"history":history,
      "limitations":["This is a 2D part classifier, not a 3D body or mesh generator.",
        "It does not learn real anatomical muscle/bone geometry, hand/finger topology, or skin deformation.",
        "Synthetic held-out scores do not establish generalization to photos or production characters."]}
    (out/"training-metrics.json").write_text(json.dumps(metrics,indent=2),encoding="utf-8")
    print(json.dumps(metrics,indent=2))

if __name__=="__main__": main()
