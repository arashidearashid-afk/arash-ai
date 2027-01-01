#!/usr/bin/env python3
"""Stage 17: grapheme-to-phoneme conversion and estimated phoneme timing.

Consumes Stage 16 token timestamps, obtains phoneme sequences from eSpeak NG via
phonemizer, and distributes each word's measured interval across its phonemes.
The resulting timings are explicitly estimated, not acoustic phoneme boundaries.
"""
from __future__ import annotations
import argparse, json
from pathlib import Path
from typing import Callable

def group_word_tokens(tokens):
    words=[]
    current=[]
    for item in tokens:
        token=str(item["token"])
        if token in {"|", "▁", " "}:
            if current:
                words.append(current); current=[]
            continue
        token=token.removeprefix("##").removeprefix("▁")
        if token:
            current.append({**item,"token":token})
    if current: words.append(current)
    return words

def default_g2p(word: str, language: str):
    try:
        from phonemizer import phonemize
        from phonemizer.separator import Separator
    except ImportError as exc:
        raise RuntimeError("Install phonemizer and eSpeak NG") from exc
    code={"fa":"fa","en":"en-us"}[language]
    result=phonemize([word], language=code, backend="espeak",
        separator=Separator(phone=" ", word=" | ", syllable=""),
        strip=True, preserve_punctuation=False, with_stress=False,
        njobs=1, language_switch="remove-flags", words_mismatch="ignore")
    phones=result[0].strip().split()
    if not phones:
        raise ValueError(f"No phonemes produced for word: {word}")
    return phones

def build_phoneme_timing(stage16: dict, g2p: Callable = default_g2p):
    language=stage16.get("language")
    if language not in {"fa","en"}: raise ValueError("language must be fa or en")
    if not stage16.get("tokens"): raise ValueError("Stage 16 tokens are missing")
    groups=group_word_tokens(stage16["tokens"])
    if not groups: raise ValueError("Could not recover words from Stage 16 tokens")
    output=[]
    words=[]
    for group in groups:
        start=float(group[0]["start"]); end=float(group[-1]["end"])
        if end <= start: raise ValueError("Invalid word interval from Stage 16")
        word="".join(x["token"] for x in group)
        phones=g2p(word,language)
        if not phones: raise ValueError(f"No phonemes for {word}")
        # Estimate boundaries by equal subdivision; no claim of acoustic precision.
        duration=end-start
        for i,phone in enumerate(phones):
            pstart=start+duration*i/len(phones)
            pend=start+duration*(i+1)/len(phones)
            output.append({"phoneme":phone,"start":round(pstart,4),"end":round(pend,4),"word":word})
        words.append({"word":word,"start":round(start,4),"end":round(end,4),"phoneme_count":len(phones)})
    return {"schema":"arash.phoneme-timing.estimated.v1","language":language,
      "source_model":stage16.get("model"),"source_schema":stage16.get("schema"),
      "timing_is_estimated":True,"acoustic_phoneme_boundaries_validated":False,
      "timing_method":"eSpeak NG G2P; equal subdivision of Stage 16 word intervals",
      "words":words,"phonemes":output,
      "stage14_input":{"language":language,"timing_is_estimated":True,
        "phonemes":[{"phoneme":p["phoneme"],"start":p["start"],"end":p["end"]} for p in output]}}

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--input",required=True); ap.add_argument("--output",required=True)
    args=ap.parse_args()
    data=json.loads(Path(args.input).read_text(encoding="utf-8"))
    result=build_phoneme_timing(data)
    out=Path(args.output); out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"status":"passed","words":len(result["words"]),
      "phonemes":len(result["phonemes"]),"timing_is_estimated":True}))
if __name__=="__main__": main()
