# ARASH unified learning architecture

This layer connects the existing visual-brain, learning-data, neural-training,
model-review, inference, and Blender asset-production concepts through one
read-only architecture contract.

## API actions

- `learning-architecture-status`: returns a no-model diagnostic describing
  current configuration and explicit blockers.
- `learning-pipeline-plan`: returns a plan-only sequence for a supported
  modality (`vision`, `characters`, `rigging`, `motion`, `materials`,
  or `animation`).

Both actions are called through the existing `POST /api` endpoint. They do not
invoke AI, consume Cloudflare Neurons, store images, start training, or deploy
models.

## Honest current boundaries

- The Cloudflare Clef 2 visual path is structured classification only and stays
  disabled until the owner explicitly confirms the free plan and enables it.
- The current D1 learning loop stores approved text examples; it is not an
  image/mask store.
- The segmentation trainer is a separate PyTorch/TorchVision training script.
  It needs at least 100 licensed image/mask pairs and an accessible compute
  runtime. No training is started by this architecture layer.
- A checkpoint still needs held-out evaluation, owner approval, versioned
  registration, and a compatible inference runtime before production use.
- Blender and Game Development Studio support asset production and QA. They
  are not neural image-to-3D generators or model-training systems.

## Next integration milestones

1. Add a licensed image/mask dataset intake and provenance manifest.
2. Run and evaluate segmentation training in an accessible free compute
   environment; do not assume free GPU availability.
3. Add an owner-approved checkpoint registry with metrics and hashes.
4. Add an explicitly configured inference adapter and integration tests.
5. Connect segmentation outputs to a separately validated 3D/rigging pipeline.

No paid provider, paid GPU, external credential, or automatic model deployment
is enabled by this change.
