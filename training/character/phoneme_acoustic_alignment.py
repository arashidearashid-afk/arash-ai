#!/usr/bin/env python3
"""Stage 18: CTC acoustic alignment of an expected IPA phoneme sequence.

This uses a pretrained multilingual phoneme-recognition CTC model as an acoustic
frame scorer, then Viterbi-aligns an eSpeak NG pronunciation to those frames.
It is an inference pipeline, not model training. Language/model coverage and
boundary accuracy must be validated on real recordings before production use.
"""
from __future__ import annotations
import argparse, json
from pathlib import Path
from typing import Any

DEFAULT_MODEL = "facebook/wav2vec2-lv-60-espeak-cv-ft"
ESPEAK_LANG = {"fa": "fa", "en": "en-us"}

def ctc_viterbi_align(log_probs, token_ids, blank_id: int):
    import torch
    if log_probs.ndim != 2 or not token_ids:
        raise ValueError("expected [frames,vocab] log_probs and non-empty phoneme ids")
    frames = int(log_probs.shape[0])
    if frames < len(token_ids):
        raise ValueError("audio is too short for the phoneme sequence")
    states = [blank_id]
    for token in token_ids:
        states.extend([int(token), blank_id])
    n = len(states)
    dp = torch.full((frames, n), float("-inf"), device=log_probs.device)
    back = torch.full((frames, n), -1, dtype=torch.int32, device=log_probs.device)
    dp[0, 0] = log_probs[0, blank_id]
    dp[0, 1] = log_probs[0, states[1]]
    for t in range(1, frames):
        for s, label in enumerate(states):
            candidates = [(dp[t-1, s], s)]
            if s > 0: candidates.append((dp[t-1, s-1], s-1))
            if s > 1 and label != blank_id and label != states[s-2]:
                candidates.append((dp[t-1, s-2], s-2))
            score, prev = max(candidates, key=lambda x: float(x[0]))
            dp[t, s] = score + log_probs[t, label]
            back[t, s] = prev
    end = n-1 if float(dp[-1,n-1]) >= float(dp[-1,n-2]) else n-2
    if not torch.isfinite(dp[-1,end]): raise ValueError("phoneme sequence cannot be aligned")
    path=[end]
    for t in range(frames-1,0,-1):
        prev=int(back[t,path[-1]])
        if prev < 0: raise ValueError("CTC backtrace failed")
        path.append(prev)
    path.reverse()
    spans=[]
    for i in range(len(token_ids)):
        pos=[t for t,s in enumerate(path) if s==2*i+1]
        if not pos: raise ValueError(f"phoneme {i} received no acoustic frames")
        spans.append((pos[0],pos[-1]+1))
    return spans

def align(audio_path: str, transcript: str, language: str, model_id: str=DEFAULT_MODEL) -> dict[str, Any]:
    if language not in ESPEAK_LANG: raise ValueError("language must be fa or en")
    try:
        import numpy as np
        import soundfile as sf
        import torch
        import librosa
        from phonemizer import phonemize
        from phonemizer.separator import Separator
        from transformers import AutoProcessor, AutoModelForCTC
    except ImportError as exc:
        raise RuntimeError("Install torch transformers soundfile librosa phonemizer") from exc
    audio, sr=sf.read(audio_path,dtype="float32")
    if audio.ndim==2: audio=audio.mean(axis=1)
    if sr != 16000: audio=librosa.resample(audio,orig_sr=sr,target_sr=16000); sr=16000
    if audio.size == 0: raise ValueError("empty audio")
    audio=np.asarray(audio,dtype=np.float32)
    phones_text=phonemize([transcript],language=ESPEAK_LANG[language],backend="espeak",
        separator=Separator(phone=" ",word=" | ",syllable=""),strip=True,
        preserve_punctuation=False,with_stress=False,njobs=1,
        language_switch="remove-flags",words_mismatch="ignore")[0]
    phones=[p for p in phones_text.split() if p != "|"]
    if not phones: raise ValueError("G2P produced no phonemes")
    processor=AutoProcessor.from_pretrained(model_id)
    model=AutoModelForCTC.from_pretrained(model_id).eval()
    inputs=processor(audio,sampling_rate=sr,return_tensors="pt")
    with torch.inference_mode(): logits=model(inputs.input_values).logits[0]
    tokenizer=processor.tokenizer
    ids=[]
    vocab=tokenizer.get_vocab()
    for phone in phones:
        # Tokenize each eSpeak IPA phone independently; reject any lossy/unknown mapping.
        encoded=tokenizer(phone,add_special_tokens=False).input_ids
        if len(encoded)!=1 or (tokenizer.unk_token_id is not None and encoded[0]==tokenizer.unk_token_id):
            raise ValueError(f"eSpeak phone {phone!r} is not represented as one model token; language/model phone-set mismatch")
        ids.append(int(encoded[0]))
    blank=tokenizer.pad_token_id
    if blank is None: raise ValueError("phoneme model has no CTC blank/pad token")
    spans=ctc_viterbi_align(torch.log_softmax(logits,dim=-1),ids,int(blank))
    seconds=float(audio.shape[0]/sr/logits.shape[0])
    aligned=[{"phoneme":ph,"start":round(a*seconds,4),"end":round(b*seconds,4)}
             for ph,(a,b) in zip(phones,spans)]
    return {"schema":"arash.phoneme-acoustic-alignment.v1","language":language,
      "model":model_id,"transcript":transcript,"phoneme_source":"eSpeak NG",
      "phonemes":aligned,"sample_rate":sr,"timestamp_unit":"seconds",
      "timing_is_estimated":False,"method":"phoneme-CTC acoustic frame Viterbi",
      "real_audio_accuracy_validated":False,
      "validation_note":"CTC acoustic boundaries are model estimates; evaluate against manually annotated recordings."}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--audio",required=True); p.add_argument("--transcript",required=True)
    p.add_argument("--language",choices=["fa","en"],required=True)
    p.add_argument("--model",default=DEFAULT_MODEL); p.add_argument("--output",required=True)
    a=p.parse_args(); result=align(a.audio,a.transcript,a.language,a.model)
    out=Path(a.output); out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"status":"passed","phonemes":len(result["phonemes"]),
      "timing_is_estimated":False,"real_audio_accuracy_validated":False}))
if __name__=="__main__": main()
