# Stage 7 — Body anatomy and articulated parts

This stage adds a small PyTorch CPU segmentation experiment for 2D articulated
front-view figures. It labels head, neck, torso, upper arm, forearm, hand,
thigh, shin and foot. Training examples are generated locally with geometric
drawings and explicit pixel labels; the source samples are CC0-1.0.

## Reproducible run

\`python -m unittest -v test_train_body_parts.py\`

\`python training/character/train_body_parts.py --output-dir arash-body-anatomy-model --samples 1400 --epochs 8\`

The GitHub Actions workflow runs tests, trains from scratch, uploads a 30-day
artifact and, on a push to the isolated learning branch, commits the checkpoint,
metrics and provenance into \`models/animation/body-anatomy/\`.

## Evidence boundary

A passing run proves only that this synthetic 2D classifier trained and scored
on a held-out synthetic split. It does not generate realistic anatomy, a 3D
body mesh, hands/fingers topology, skin weights, or deformation. The next
substage must use properly licensed real 3D human assets and validate body
proportions, mesh topology and deformation through Blender. No paid APIs,
paid GPU, website, Worker or deployment are used.
