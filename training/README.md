# ARASH neural training — free LoRA

Selected base model: Qwen/Qwen2-0.5B-Instruct (Apache-2.0).
Model card: https://huggingface.co/Qwen/Qwen2-0.5B-Instruct

This first trainer updates a LoRA adapter for text behavior only. It is not a vision model, image generator, 3D reconstruction system, rigging model, or motion generator.

## Free Colab workflow
1. Open notebooks/arash-free-lora-training.ipynb in Google Colab.
2. Export approved JSONL from the ARASH learning-export endpoint and upload it in the notebook.
3. Run all cells. The script validates data, trains the LoRA adapter, evaluates on the held-out split, and downloads a ZIP.
4. Save the ZIP somewhere you control. Colab free GPU availability is variable and not guaranteed. No paid upgrade or API key is used.

## Data gates
- At least 100 examples total.
- At least 20 examples in every included domain.
- At least 10 held-out evaluation examples.
- Each row must include domain and source-license provenance.
- Only the final assistant answer contributes to training loss; system and user prompt tokens are masked.
- The trainer requires the final message in each record to be a non-empty assistant answer.
- Training stops if any requirement is unmet.

## Local execution
Install training/requirements.txt, then run:
python training/train_lora.py --dataset approved-learning.jsonl --output arash-qwen2-05b-lora

The current ARASH learning store is text-only. Image pixels, 3D meshes, rig weights, animation clips and video frames are not part of this trainer. Each of those requires a separate compatible model, dataset and evaluation pipeline. Training creates an adapter; it does not deploy the adapter to the production Worker.
