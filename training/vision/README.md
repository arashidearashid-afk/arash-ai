# ARASH Visual Learning — free, owner-controlled starter

This is a **local/Colab training pipeline**, not an always-on cloud service. It uses no paid API, no Cloudflare Neurons, no external generation service, and no automatic upload of private pictures.

## What it does
- Learns pixel-level semantic segmentation from image + hand-labeled mask pairs.
- Fine-tunes TorchVision DeepLabV3-MobileNetV3-Large.
- Exports a local PyTorch checkpoint and reports held-out mean IoU.
- Starts from published TorchVision COCO/VOC weights by default (transfer learning); use `--from-scratch` to avoid downloading pretrained weights, but expect substantially more data and training.

TorchVision documents this model and its segmentation weights here:
https://docs.pytorch.org/vision/main/models/generated/torchvision.models.segmentation.deeplabv3_mobilenet_v3_large.html
https://docs.pytorch.org/vision/main/models.html

**License caution:** TorchVision explicitly notes that pretrained weights may carry terms derived from their training datasets. Review those terms for your use before commercial use. The model code itself does not make your custom images public.

## Dataset format
Prepare a folder with:
```
dataset/
  classes.json
  images/
    sample-001.jpg
  masks/
    sample-001.png
```
Masks are grayscale PNGs. Every pixel is a class ID, not RGB colors. Example:
```json
{"background":0,"person":1,"hair":2,"clothing":3,"animal":4,"vehicle":5}
```
Image and mask filenames (without extension) must match, and dimensions must match. Use nearest-neighbour resizing for masks. Do not include images unless you own them or have permission to train on them. Do not use private chat images automatically.

## Training gate
The trainer requires at least 100 paired images, 10 held-out evaluation images, and each non-background class in at least 20 masks. This is only a minimum technical gate, not a guarantee of production quality. More varied, accurately labeled examples are better.

## Run in a free Colab runtime
Open `notebooks/arash-free-vision-learning.ipynb` from the repository in Google Colab. Select a free GPU runtime if available; free GPU availability is not guaranteed. The notebook runs on CPU if no GPU is assigned, but training will be slower. No paid runtime should be selected.

## Important limitations
This is semantic segmentation only. It does not infer hidden sides, estimate reliable depth, reconstruct watertight 3D meshes, rig characters, or create animation. Those require separate multi-view/depth/3D datasets and models. The trained checkpoint is not deployed to ARASH Worker automatically; a compatible inference runtime and an explicit deployment review are still needed.
