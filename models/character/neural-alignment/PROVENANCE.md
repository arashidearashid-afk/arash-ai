# Stage 16 neural forced alignment
Uses public pretrained wav2vec2 CTC models at inference time; weights are not stored here.
Requires a supplied verified transcript. CI tests Viterbi alignment on synthetic logits only.
Output token/character spans are not phoneme timestamps.
