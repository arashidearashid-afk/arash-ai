#!/usr/bin/env python3
"""Fine-tune a small semantic-segmentation model on owner-approved ARASH masks.

Dataset layout:
  dataset/images/<id>.jpg|png|webp
  dataset/masks/<id>.png   (8-bit class IDs, nearest-neighbour labels)
  dataset/classes.json     (background: 0 plus contiguous foreground IDs)
"""
import argparse, hashlib, json, random
from pathlib import Path
import numpy as np
from PIL import Image
import torch
from torch import nn
from torch.utils.data import Dataset, DataLoader
from torchvision.models.segmentation import deeplabv3_mobilenet_v3_large, DeepLabV3_MobileNet_V3_Large_Weights
from validate_vision_dataset import load_classes

SIZE = 512
SEED = 42

def split_for(stem):
    return "evaluation" if int(hashlib.sha256(stem.encode()).hexdigest()[:8], 16) % 5 == 0 else "train"

class MaskDataset(Dataset):
    def __init__(self, root, split):
        self.root = Path(root)
        self.classes = load_classes(self.root / "classes.json")
        self.items = []
        for p in sorted((self.root / "images").iterdir()):
            if p.suffix.lower() not in {".jpg", ".jpeg", ".png", ".webp"}:
                continue
            if split_for(p.stem) == split:
                self.items.append((p, self.root / "masks" / (p.stem + ".png")))
        if not self.items:
            raise ValueError(f"No samples in {split} split")
    def __len__(self): return len(self.items)
    def __getitem__(self, index):
        image_path, mask_path = self.items[index]
        image = Image.open(image_path).convert("RGB").resize((SIZE, SIZE), Image.Resampling.BILINEAR)
        mask = Image.open(mask_path).convert("L").resize((SIZE, SIZE), Image.Resampling.NEAREST)
        x = np.asarray(image, dtype=np.float32) / 255.0
        x = (x - np.array([0.485,0.456,0.406],dtype=np.float32)) / np.array([0.229,0.224,0.225],dtype=np.float32)
        y = np.asarray(mask, dtype=np.int64)
        return torch.from_numpy(x.transpose(2,0,1).copy()), torch.from_numpy(y.copy())

def make_model(num_classes, pretrained=True):
    weights = DeepLabV3_MobileNet_V3_Large_Weights.COCO_WITH_VOC_LABELS_V1 if pretrained else None
    model = deeplabv3_mobilenet_v3_large(weights=weights, aux_loss=True)
    in_ch = model.classifier[4].in_channels
    model.classifier[4] = nn.Conv2d(in_ch, num_classes, kernel_size=1)
    if model.aux_classifier is not None:
        aux_ch = model.aux_classifier[4].in_channels
        model.aux_classifier[4] = nn.Conv2d(aux_ch, num_classes, kernel_size=1)
    return model

@torch.no_grad()
def evaluate(model, loader, classes, device):
    model.eval()
    cm = torch.zeros((classes, classes), dtype=torch.int64)
    for images, masks in loader:
        images, masks = images.to(device), masks.to(device)
        pred = model(images)["out"].argmax(1)
        valid = (masks >= 0) & (masks < classes)
        bins = torch.bincount(classes * masks[valid] + pred[valid], minlength=classes*classes)
        cm += bins.reshape(classes, classes).cpu()
    iou = cm.diag().float() / (cm.sum(0) + cm.sum(1) - cm.diag()).clamp_min(1)
    return float(iou.mean()), [round(float(x), 4) for x in iou]

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--dataset", default="dataset")
    p.add_argument("--epochs", type=int, default=5)
    p.add_argument("--batch-size", type=int, default=2)
    p.add_argument("--output", default="arash-vision-segmentation.pt")
    p.add_argument("--onnx-output", default="arash-vision-segmentation.onnx")
    p.add_argument("--metrics-output", default="training-metrics.json")
    p.add_argument("--from-scratch", action="store_true", help="Do not download pretrained weights")
    args = p.parse_args()
    if not 1 <= args.epochs <= 30: raise ValueError("epochs must be between 1 and 30")
    random.seed(SEED); np.random.seed(SEED); torch.manual_seed(SEED)
    root = Path(args.dataset)
    classes = load_classes(root / "classes.json")
    n = len(classes)
    train_ds, eval_ds = MaskDataset(root, "train"), MaskDataset(root, "evaluation")
    if len(train_ds) + len(eval_ds) < 100 or len(eval_ds) < 10:
        raise ValueError("Training gate: need at least 100 paired images and 10 held-out evaluation images.")
    for name, class_id in classes.items():
        appearances = 0
        for _, mask_path in train_ds.items + eval_ds.items:
            arr = np.asarray(Image.open(mask_path).convert("L"))
            appearances += int((arr == class_id).any())
        if class_id != 0 and appearances < 20:
            raise ValueError(f"Training gate: class '{name}' must appear in at least 20 masks.")
    if len(train_ds) < args.batch_size:
        raise ValueError(f"Training split has {len(train_ds)} samples; batch size {args.batch_size} requires at least that many.")
    # DeepLabV3 MobileNetV3 has BatchNorm layers that fail on a final
    # singleton batch (1x1 feature maps). Drop only that incomplete batch.
    train_loader = DataLoader(train_ds, batch_size=args.batch_size, shuffle=True, num_workers=2, drop_last=True)
    eval_loader = DataLoader(eval_ds, batch_size=args.batch_size, shuffle=False, num_workers=2)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model = make_model(n, pretrained=not args.from_scratch).to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=2e-4, weight_decay=1e-4)
    for epoch in range(args.epochs):
        model.train(); running = 0.0
        for images, masks in train_loader:
            images, masks = images.to(device), masks.to(device)
            optimizer.zero_grad(set_to_none=True)
            out = model(images)
            loss = nn.functional.cross_entropy(out["out"], masks)
            if "aux" in out and out["aux"] is not None:
                loss = loss + 0.4 * nn.functional.cross_entropy(out["aux"], masks)
            loss.backward(); optimizer.step()
            running += float(loss.detach())
        miou, per_class = evaluate(model, eval_loader, n, device)
        print(json.dumps({"epoch": epoch+1, "loss": round(running/max(1,len(train_loader)),4), "validation_mIoU": round(miou,4), "per_class_IoU": per_class, "device": str(device)}))
    model = model.cpu().eval()
    torch.save({"state_dict": model.state_dict(), "classes": classes, "architecture": "deeplabv3_mobilenet_v3_large", "input_size": SIZE, "training_epochs": args.epochs, "validation_mIoU": miou}, args.output)
    class OutputOnly(nn.Module):
        def __init__(self, wrapped): super().__init__(); self.wrapped = wrapped
        def forward(self, images): return self.wrapped(images)["out"]
    torch.onnx.export(
        OutputOnly(model), torch.zeros(1, 3, SIZE, SIZE), args.onnx_output,
        input_names=["image"], output_names=["logits"], opset_version=17,
        dynamic_axes={"image": {0: "batch"}, "logits": {0: "batch"}},
        external_data=False
    )
    metrics = {"architecture": "deeplabv3_mobilenet_v3_large", "classes": classes,
               "training_examples": len(train_ds), "evaluation_examples": len(eval_ds),
               "training_epochs": args.epochs, "validation_mIoU": miou,
               "per_class_IoU": per_class, "device": str(device),
               "checkpoint": args.output, "onnx": args.onnx_output}
    Path(args.metrics_output).write_text(json.dumps(metrics, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"saved": args.output, "onnx": args.onnx_output, **metrics, "weights_updated": True}))

if __name__ == "__main__": main()
