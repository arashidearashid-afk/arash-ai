# Stage 18 validation
Code uses a pretrained multilingual phoneme CTC checkpoint at inference time.
CI tests synthetic CTC alignment only; it does not validate language coverage
or boundary accuracy on real speech. No model weights are committed.
