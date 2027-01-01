# Stage 14 — Timestamped phoneme-to-facial-animation bridge

This CPU-only stage connects the Stage 10 phoneme/viseme concept to the 25 actual facial shape keys exported in Stage 13. It accepts ordered, timestamped phonemes in ARPABET (English) or common IPA spellings (Persian/English), validates timing, applies a small coarticulation envelope, and emits 30-fps curves for all 25 shape-key channels.

## Input contract
JSON with `language` equal to `fa` or `en`, and `phonemes` as a non-empty ordered array of `{phoneme,start,end}` records. Times are seconds. Example:
```json
{"language":"fa","phonemes":[{"phoneme":"m","start":0.0,"end":0.08},{"phoneme":"ɑ","start":0.08,"end":0.22},{"phoneme":"u","start":0.22,"end":0.36}]}
```

## Evidence boundary
This is a deterministic animation bridge, not neural training, speech recognition, or a forced aligner. It does not infer phonemes or their timestamps from raw audio. The timestamps must come from an upstream recognizer/aligner or a manually prepared transcript. The output's `timing_is_estimated` flag preserves whether upstream timing was estimated. The generated curves are starter weights, not final animator-approved facial acting.

## Next requirements
A separate offline ASR/forced-alignment component is still needed for raw audio in Persian and English, followed by Blender integration and visual lip-sync QA. No paid APIs, GPU, main branch, website or Worker changes.
