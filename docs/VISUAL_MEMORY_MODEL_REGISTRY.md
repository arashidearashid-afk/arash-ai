# Visual memory and model registry rollout

Migration `0002_visual_memory_model_registry.sql` defines D1 metadata for:
- owner-approved image/mask pairs, hashes, dimensions, license provenance and train/evaluation split;
- versioned model artifacts, dataset manifest hashes, evaluation metrics, runtime adapter and approval status.

## Storage boundary
D1 stores metadata only. Image, mask and model bytes must be stored in a private Cloudflare Cloudflare KV namespace. The current `wrangler.toml` has no R2 binding, so this migration does not pretend image upload or checkpoint storage is live. Before enabling upload, add a private Cloudflare KV namespace binding and owner-authenticated upload/download routes. Never expose object keys or public bucket URLs.

## Training and evaluation
The existing PyTorch segmentation trainer remains the training implementation. It requires at least 100 valid licensed image/mask pairs, a held-out evaluation split and a compatible compute runtime. No training job is launched by this migration. Store the resulting checkpoint in private R2, compute SHA-256, record mean-IoU and dataset manifest hash, then mark it `evaluated`. A separate owner approval is required to mark it `approved`.

## Inference and 3D handoff
Production inference must load only an approved model through a configured runtime adapter. The current Cloudflare Clef 2 route provides structured classification, not segmentation masks, depth or geometry. Therefore it cannot yet feed a true image-to-3D pipeline. The downstream Blender/animation handoff should consume validated segmentation masks and geometry/depth outputs from specialist models, not fabricated data.

## Required next configuration
1. Create a private Cloudflare KV namespace and bind it as `VISION_ASSETS`.
2. Add owner-authenticated routes for image/mask upload, review, and retrieval.
3. Add manifest export and dataset validator integration.
4. Run segmentation training on an available free compute runtime; availability and quota are not guaranteed.
5. Add checkpoint upload, checksum verification, metrics review and owner approval.
6. Add an inference adapter and tests before connecting outputs to Blender.

No paid provider, paid GPU, public object storage, automatic training or automatic deployment is enabled.
