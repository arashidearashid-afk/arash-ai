#!/usr/bin/env python3
"""Stage 6: synthetic hair, clothing and footwear segmentation baseline.

This CPU experiment teaches a pixel classifier on generated 2D character
silhouettes. It is not a photo recognizer, garment generator, hair simulator,
or 3D fitting system.
"""
from __future__ import annotations
import argparse, json, random
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
import torch
from torch import nn
from torch.utils.data import DataLoader, TensorDataset

CLASSES = ["background", "skin", "hair", "upper_clothing", "trousers", "skirt", "shoes"]

def sample(seed: int):
    r = random.Random(seed)
    image = Image.new("L", (64, 64), 0)
    mask = Image.new("L", (64, 64), 0)
    di, dm = ImageDraw.Draw(image), ImageDraw.Draw(mask)
    cx = 32 + r.randint(-3, 3)
    head_y = 9 + r.randint(-1, 2)
    head_rx = r.randint(6, 8)
    head_ry = r.randint(7, 9)

    def shape(draw_fn, label, shade):
        draw_fn(di, shade)
        draw_fn(dm, label)

    shape(lambda d, c: d.ellipse((cx-head_rx, head_y-head_ry, cx+head_rx, head_y+head_ry), fill=c), 1, 180)
    # Hair cap and side locks, with varied parting and length.
    hair_bottom = head_y + r.randint(0, 6)
    shape(lambda d, c: d.pieslice((cx-head_rx-2, head_y-head_ry-3, cx+head_rx+2, hair_bottom+5), 180, 360, fill=c), 2, 75)
    if r.random() < .65:
        shape(lambda d, c: d.polygon([(cx-head_rx,head_y-1),(cx-head_rx-2,hair_bottom),(cx-head_rx+2,hair_bottom+3),(cx-2,head_y+1)], fill=c), 2, 75)
    if r.random() < .65:
        shape(lambda d, c: d.polygon([(cx+head_rx,head_y-1),(cx+head_rx+2,hair_bottom),(cx+head_rx-2,hair_bottom+3),(cx+2,head_y+1)], fill=c), 2, 75)
    # Neck and arms.
    shape(lambda d,c: d.rectangle((cx-3,head_y+head_ry-1,cx+3,25),fill=c), 1, 180)
    torso_top = 23 + r.randint(-1,1)
    torso_bottom = 42 + r.randint(-1,2)
    shoulder = r.randint(9,12)
    shape(lambda d,c: d.polygon([(cx-shoulder,torso_top),(cx+shoulder,torso_top),(cx+8,torso_bottom),(cx-8,torso_bottom)],fill=c), 3, 115)
    arm_w = r.randint(3,4)
    for side in (-1,1):
        pts=[(cx+side*(shoulder-1),torso_top+2),(cx+side*(shoulder+4),torso_top+5),(cx+side*(shoulder+7),39),(cx+side*(shoulder+4),41),(cx+side*(shoulder-1),torso_bottom-2)]
        shape(lambda d,c,pts=pts: d.polygon(pts,fill=c), 1, 180)
    # Bottom garment: trousers or skirt are separate semantic labels.
    if r.random() < .5:
        split_x = cx + r.randint(-2,2)
        shape(lambda d,c: d.polygon([(cx-8,torso_bottom-1),(cx+8,torso_bottom-1),(cx+7,55),(split_x+1,55),(cx,44),(split_x-1,55),(cx-7,55)],fill=c), 4, 145)
    else:
        skirt_w = r.randint(10,14)
        shape(lambda d,c: d.polygon([(cx-8,torso_bottom-1),(cx+8,torso_bottom-1),(cx+skirt_w,54),(cx-skirt_w,54)],fill=c), 5, 155)
        # exposed lower legs
        shape(lambda d,c: d.rectangle((cx-5,53,cx-2,59),fill=c), 1, 180)
        shape(lambda d,c: d.rectangle((cx+2,53,cx+5,59),fill=c), 1, 180)
    # Shoes: paired shapes at the bottom.
    for side in (-1,1):
        sx = cx + side*4
        shape(lambda d,c,sx=sx: d.rounded_rectangle((sx-4,57,sx+2,62),radius=2,fill=c), 6, 230)
    # Small sensor noise avoids a perfectly constant input while preserving labels.
    arr = np.asarray(image, dtype=np.float32)
    rng = np.random.default_rng(seed)
    arr = np.clip(arr + rng.normal(0, 3, arr.shape), 0, 255)
    return (arr[None] / 255.0).astype(np.float32), np.asarray(mask, dtype=np.int64)

class TinyWearableSegmenter(nn.Module):
    def __init__(self):
        super().__init__()
        self.net = nn.Sequential(
            nn.Conv2d(1,16,3,padding=1), nn.ReLU(),
            nn.Conv2d(16,32,3,padding=1), nn.ReLU(),
            nn.Conv2d(32,32,3,padding=1), nn.ReLU(),
            nn.Conv2d(32,len(CLASSES),1))
    def forward(self, x):
        return self.net(x)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--output-dir",default="arash-wearables-model")
    parser.add_argument("--samples",type=int,default=1600)
    parser.add_argument("--epochs",type=int,default=10)
    args=parser.parse_args()
    if not 400 <= args.samples <= 5000 or not 2 <= args.epochs <= 20:
        raise ValueError("bounded samples/epochs exceeded")
    rows=[sample(16000+i) for i in range(args.samples)]
    x=torch.tensor(np.stack([r[0] for r in rows]),dtype=torch.float32)
    y=torch.tensor(np.stack([r[1] for r in rows]),dtype=torch.long)
    split=int(len(x)*.8)
    torch.manual_seed(61); torch.set_num_threads(2)
    model=TinyWearableSegmenter()
    optimizer=torch.optim.AdamW(model.parameters(),lr=.001)
    weights=torch.tensor([.12,1.0,1.2,1.0,1.0,1.0,2.0])
    loss_fn=nn.CrossEntropyLoss(weight=weights)
    loader=DataLoader(TensorDataset(x[:split],y[:split]),batch_size=32,shuffle=True)
    history=[]
    for epoch in range(1,args.epochs+1):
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
    out=Path(args.output_dir); out.mkdir(parents=True,exist_ok=True)
    torch.save({"architecture":"TinyWearableSegmenter","state_dict":model.state_dict(),
                "classes":CLASSES,"image_size":[64,64]},out/"arash-wearables-segmentation.pt")
    metrics={"stage":6,"task":"2D hair/clothing/shoes semantic segmentation",
      "trained_from_scratch":True,"device":"cpu",
      "dataset":{"kind":"locally generated synthetic front-view character drawings",
       "samples":args.samples,"train":split,"heldout":len(x)-split,"license":"CC0-1.0 (generated locally)",
       "limitations":"Synthetic grayscale drawings only; not evaluated on real photographs."},
      "classes":CLASSES,"epochs":args.epochs,"history":history,
      "limitations":["Does not generate hair strands, garment patterns, shoes, or 3D meshes.",
       "Does not estimate body measurements, cloth fit, collisions, or physical simulation.",
       "Requires licensed real-image/3D garment data and human-reviewed evaluation before real-world claims."]}
    (out/"training-metrics.json").write_text(json.dumps(metrics,indent=2),encoding="utf-8")
    print(json.dumps(metrics,indent=2))

if __name__=="__main__":
    main()
