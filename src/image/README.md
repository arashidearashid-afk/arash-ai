# ARASH IMAGE

The image engine validates text-to-image and image-edit requests (image-to-image, inpaint, outpaint), including source-image requirement, aspect ratio, quality, edit strength, composition preservation, and identity preservation.

Current state: request builder only. No inference provider is connected and no image file is produced. The intended zero-license-cost route is a self-hosted ComfyUI or local Diffusers service using open model weights, subject to hardware, model-license, storage, and hosting constraints. Do not expose a private inference endpoint or credentials in browser code.
