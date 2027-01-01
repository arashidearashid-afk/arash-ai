#!/usr/bin/env python3
"""Stage 9: synthetic oral-anatomy semantic segmentation baseline for ARASH."""
from __future__ import annotations
import argparse, json, random
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
import torch
from torch import nn
from torch.utils.data import DataLoader, TensorDataset

CLASSES = ["background","outer_lips","oral_cavity","upper_teeth","lower_teeth","tongue","gums","jaw_chin"]
SIZE = 64

def make_sample(seed: int):
    rng=random.Random(seed)
    image=Image.new("L",(SIZE,SIZE),rng.randint(25,55))
    mask=Image.new("L",(SIZE,SIZE),0)
    d=ImageDraw.Draw(image); m=ImageDraw.Draw(mask)
    cx=32+rng.randint(-3,3); cy=32+rng.randint(-2,2)
    w=rng.randint(20,27); h=rng.randint(10,15)
    # chin/jaw region
    d.ellipse((cx-w-4,cy-h-3,cx+w+4,cy+h+10),fill=rng.randint(75,105))
    m.ellipse((cx-w-4,cy-h-3,cx+w+4,cy+h+10),fill=7)
    # lips and oral cavity
    d.ellipse((cx-w,cy-h,cx+w,cy+h),fill=rng.randint(125,175))
    m.ellipse((cx-w,cy-h,cx+w,cy+h),fill=1)
    ow=int(w*rng.uniform(.58,.78)); oh=max(3,int(h*rng.uniform(.45,.75)))
    d.ellipse((cx-ow,cy-oh,cx+ow,cy+oh),fill=rng.randint(5,22))
    m.ellipse((cx-ow,cy-oh,cx+ow,cy+oh),fill=2)
    # upper/lower gum and teeth strips
    tooth_h=max(2,int(oh*rng.uniform(.22,.34)))
    d.rectangle((cx-ow+2,cy-oh+1,cx+ow-2,cy-oh+tooth_h),fill=220)
    m.rectangle((cx-ow+2,cy-oh+1,cx+ow-2,cy-oh+tooth_h),fill=3)
    d.rectangle((cx-ow+3,cy+oh-tooth_h,cx+ow-3,cy+oh-1),fill=205)
    m.rectangle((cx-ow+3,cy+oh-tooth_h,cx+ow-3,cy+oh-1),fill=4)
    # tongue, sometimes visible
    if rng.random()>.18:
        tw=int(ow*rng.uniform(.35,.62)); th=max(2,int(oh*rng.uniform(.35,.7)))
        box=(cx-tw,cy-int(th*.15),cx+tw,cy+th)
        d.ellipse(box,fill=rng.randint(145,195)); m.ellipse(box,fill=5)
    # gums as thin bands
    if rng.random()>.35:
        gh=max(1,tooth_h//2)
        d.rectangle((cx-ow+3,cy-oh+tooth_h,cx+ow-3,cy-oh+tooth_h+gh),fill=160)
        m.rectangle((cx-ow+3,cy-oh+tooth_h,cx+ow-3,cy-oh+tooth_h+gh),fill=6)
    x=np.asarray(image,dtype=np.float32)[None]/255.0
    y=np.asarray(mask,dtype=np.int64)
    return x,y

class OralSegmenter(nn.Module):
    def __init__(self):
        super().__init__()
        self.net=nn.Sequential(nn.Conv2d(1,16,3,padding=1),nn.ReLU(),
          nn.Conv2d(16,24,3,padding=1),nn.ReLU(),
          nn.Conv2d(24,24,3,padding=1),nn.ReLU(),
          nn.Conv2d(24,len(CLASSES),1))
    def forward(self,x): return self.net(x)

def build_data(n,seed):
    pairs=[make_sample(seed+i) for i in range(n)]
    x=torch.tensor(np.stack([p[0] for p in pairs]),dtype=torch.float32)
    y=torch.tensor(np.stack([p[1] for p in pairs]),dtype=torch.long)
    return x,y

def train(output_dir, samples=1600, epochs=10, seed=20270101):
    random.seed(seed); np.random.seed(seed); torch.manual_seed(seed)
    x,y=build_data(samples,seed); split=max(1,int(len(x)*.8))
    train_loader=DataLoader(TensorDataset(x[:split],y[:split]),batch_size=32,shuffle=True)
    model=OralSegmenter(); opt=torch.optim.Adam(model.parameters(),lr=.001)
    loss_fn=nn.CrossEntropyLoss(); history=[]
    for epoch in range(1,epochs+1):
        model.train()
        for xb,yb in train_loader:
            opt.zero_grad(); loss=loss_fn(model(xb),yb); loss.backward(); opt.step()
        model.eval()
        with torch.no_grad():
            logits=model(x[split:]); pred=logits.argmax(1); target=y[split:]
            ious=[]
            for k in range(1,len(CLASSES)):
                inter=((pred==k)&(target==k)).sum().item()
                union=((pred==k)|(target==k)).sum().item()
                ious.append(inter/union if union else 0.0)
            val=float(loss_fn(logits,target))
        history.append({"epoch":epoch,"heldout_loss":val,"mean_foreground_iou":float(np.mean(ious)),
          "class_iou":{CLASSES[k+1]:ious[k] for k in range(len(ious))}})
    out=Path(output_dir); out.mkdir(parents=True,exist_ok=True)
    torch.save({"architecture":"OralSegmenter","state_dict":model.state_dict(),
      "classes":CLASSES,"image_size":[SIZE,SIZE]},out/"arash-oral-anatomy-segmentation.pt")
    metrics={"stage":9,"task":"2D oral-part semantic segmentation","trained_from_scratch":True,
      "device":"cpu","dataset":{"kind":"locally generated synthetic mouth illustrations","samples":samples,
      "train":split,"heldout":len(x)-split,"license":"CC0-1.0 generated locally"},
      "classes":CLASSES,"epochs":epochs,"history":history,
      "limitations":["Synthetic 2D grayscale-style samples only; not validated on real photos or scans.",
      "Does not create 3D teeth, gums, tongue, lips, jaw meshes or facial blendshapes.",
      "Does not learn speech audio alignment or lip-sync; separate viseme/audio stages are required."]}
    (out/"training-metrics.json").write_text(json.dumps(metrics,indent=2)+"\n",encoding="utf-8")
    return metrics

def main():
    p=argparse.ArgumentParser(); p.add_argument("--output-dir",required=True)
    p.add_argument("--samples",type=int,default=1600); p.add_argument("--epochs",type=int,default=10)
    a=p.parse_args(); print(json.dumps(train(a.output_dir,a.samples,a.epochs),indent=2))
if __name__=="__main__": main()
