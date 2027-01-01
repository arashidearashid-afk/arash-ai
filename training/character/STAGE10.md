# Stage 10 — Phoneme-to-viseme speech animation

This stage adds a deterministic CPU-only animation algorithm. It maps timestamped ARPABET phonemes to 15 reusable viseme channels, creates smooth attack/release curves for coarticulation, and reduces redundant keyframes.

This is not neural training: the correct foundation here is a tested phoneme/viseme mapping and curve-generation pipeline. A later audio stage must provide accurate phoneme timestamps using an offline aligner or supported recognizer.

Run:
\`\`\`bash
python training/character/arash_visemes.py --input phonemes.json --output visemes.json --fps 30
python -m unittest discover -s training/character -p 'test_arash_visemes.py'
\`\`\`

Input:
\`\`\`json
{"phonemes":[{"phoneme":"M","start":0.0,"end":0.12},{"phoneme":"AA","start":0.12,"end":0.30}]}
\`\`\`

Channels: sil, PP, FF, TH, DD, kk, CH, SS, nn, RR, aa, E, I, O and U.

Limitations:
- No audio transcription or forced alignment is performed here.
- ARPABET mapping is language-dependent; Persian and multilingual phoneme inventories need separate validation.
- Curves are not automatically connected to the existing character's blendshapes.
- Generic visemes do not guarantee realistic lip motion; character-specific retargeting and visual QA remain required.
