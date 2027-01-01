# Stage 15 neural ASR adapter
Source adapter: training/character/neural_speech_recognition.py
Pretrained checkpoint: openai/whisper-small (downloaded only at inference time).
This repository stores no model weights in this stage.
CI validates the adapter contract with a mock; it does not validate model accuracy.
