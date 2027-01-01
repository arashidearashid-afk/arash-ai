#!/usr/bin/env python3
"""Stage 5: synthetic facial-part semantic segmentation baseline.

Learns 2D labels for face, hair, eyes, brows, nose, mouth and ears from
procedurally generated drawings. This is a controlled teaching experiment,
not a real-photo recognizer or a 3D face generator.
"""
from __future__ import annotations
import argparse, json, random
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
import torch
from torch import nn
from torch.utils.data import DataLoader, TensorDataset

CLASSES = ["background", "face", "hair", "eyes", "eyebrows", "nose", "mouth", "ears"]
COLORS = {1:170, 2:95, 3:240, 4:210, 5:200, 6:255, 7:145}

def sample(seed: int):
    r=random.Random(seed); w=h=64; cx=32+r.randint(-4,4); cy=34+r.randint(-3,3)
    rx=r.randint(18,22); ry=r.randint(22,26)
    img=Image.new("L",(w,h),0); mask=Image.new("L",(w,h),0)
    di=ImageDraw.Draw(img); dm=ImageDraw.Draw(mask)
    # Face silhouette, then hair cap, ears and independently labelled features.
    di.ellipse((cx-rx,cy-ry,cx+rx,cy+ry),fill=170)
    dm.ellipse((cx-rx,cy-ry,cx+rx,cy+ry),fill=1)
    hair_top=cy-ry-r.randint(0,5); hair_bottom=cy-r.randint(5,10)
    di.pieslice((cx-rx-2,hair_top,cx+rx+2,cy+ry),180,360,fill=95)
    dm.pieslice((cx-rx-2,hair_top,cx+rx+2,cy+ry),180,360,fill=2)
    eye_y=cy-r.randint(5,9); dx=r.randint(7,10); er=r.randint(2,3)
    for ex in (cx-dx,cx+dx):
        di.ellipse((ex-er,eye_y-er,ex+er,eye_y+er),fill=255)
        dm.ellipse((ex-er-1,eye_y-er-1,ex+er+1,eye_y+er+1),fill=3)
        by=eye_y-r.randint(4,6)
        brow_slope=r.randint(-1,1)
        di.line((ex-4,by,ex+4,by+brow_slope),fill=210,width=2)
        dm.line((ex-4,by,ex+4,by+brow_slope),fill=4,width=3)
    nx=cx+r.randint(-2,2); ny=cy+r.randint(1,7)
    di.ellipse((nx-2,ny-3,nx+2,ny+3),fill=200)
    dm.ellipse((nx-2,ny-3,nx+2,ny+3),fill=5)
    my=cy+r.randint(11,15); mdx=r.randint(4,7)
    di.arc((cx-mdx,my-2,cx+mdx,my+4),0,180,fill=255,width=2)
    dm.line((cx-mdx,my,cx+mdx,my+1),fill=6,width=3)
    ey=cy+r.randint(-1,4)
    for ex in (cx-rx-2,cx+rx+2):
        di.ellipse((ex-2,ey-4,ex+2,ey+4),fill=145)
        dm.ellipse((ex-3,ey-5,ex+3,ey+5),fill=7)
    # Hairline variations add shape diversity without changing label semantics.
    if r.random()<.5:
        di.polygon([(cx-rx,cy-ry+4),(cx-r.randint(2,8),hair_bottom),(cx+rx,cy-ry+4)],fill=95)
        dm.polygon([(cx-rx,cy-ry+4),(cx-r.randint(2,8),hair_bottom),(cx+rx,cy-ry+4)],fill=2)
    x=np.asarray(img,dtype=np.float32)[None]/255.0
    y=np.asarray(mask,dtype=np.int64)
    return x,y

class TinySegmenter(nn.Module):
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
    p.add_argument("--output-dir",default="arash-face-parts-model")
    p.add_argument("--samples",type=int,default=1400)
    p.add_argument("--epochs",type=int,default=10)
    a=p.parse_args()
    if not 400<=a.samples<=5000 or not 2<=a.epochs<=20: raise ValueError("bounded samples/epochs exceeded")
    rows=[sample(9000+i) for i in range(a.samples)]
    x=torch.tensor(np.stack([z[0] for z in rows]),dtype=torch.float32)
    y=torch.tensor(np.stack([z[1] for z in rows]),dtype=torch.long)
    split=int(len(x)*.8); torch.manual_seed(41); torch.set_num_threads(2)
    model=TinySegmenter(); opt=torch.optim.AdamW(model.parameters(),lr=.001)
    weights=torch.tensor([.15,.7,1.0,2.0,2.0,2.0,2.0,1.5])
    loss_fn=nn.CrossEntropyLoss(weight=weights)
    loader=DataLoader(TensorDataset(x[:split],y[:split]),batch_size=32,shuffle=True)
    history=[]
    for ep in range(1,a.epochs+1):
        model.train()
        for bx,by in loader:
            opt.zero_grad(set_to_none=True); loss=loss_fn(model(bx),by); loss.backward(); opt.step()
        model.eval()
        with torch.no_grad():
            pred=model(x[split:]).argmax(1); target=y[split:]
            ious=[]
            for k in range(1,len(CLASSES)):
                inter=((pred==k)&(target==k)).sum().item()
                union=((pred==k)|(target==k)).sum().item()
                ious.append(inter/union if union else 0.0)
            history.append({"epoch":ep,"heldout_loss":float(loss_fn(model(x[split:]),target)),
                            "heldout_mean_iou_foreground":float(np.mean(ious)),
                            "class_iou":{CLASSES[k+1]:ious[k] for k in range(len(ious))}})
    out=Path(a.output_dir); out.mkdir(parents=True,exist_ok=True)
    torch.save({"architecture":"TinySegmenter","state_dict":model.state_dict(),
                "classes":CLASSES,"image_size":[64,64]},out/"arash-face-parts-segmentation.pt")
    metrics={"stage":5,"task":"2D facial-part semantic segmentation","trained_from_scratch":True,
      "device":"cpu","dataset":{"kind":"procedurally-generated grayscale face drawings",
      "samples":a.samples,"train":split,"heldout":len(x)-split,"license":"CC0-1.0 (generated locally)",
      "limitations":"Synthetic drawings only; not evaluated on photographs or demographic variation."},
      "classes":CLASSES,"epochs":a.epochs,"history":history,
      "limitations":["Learns only the synthetic drawing domain.","Does not produce 3D geometry, textures, teeth meshes, hair strands or facial expressions.",
      "Needs licensed real-image segmentation data and human-reviewed evaluation before real-photo claims."]}
    (out/"training-metrics.json").write_text(json.dumps(metrics,indent=2),encoding="utf-8")
    print(json.dumps(metrics,indent=2))
if __name__=="__main__": main()
