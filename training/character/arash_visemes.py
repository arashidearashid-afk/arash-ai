#!/usr/bin/env python3
"""Deterministic phoneme-to-viseme curves with coarticulation and keyframe reduction."""
import argparse, json
from pathlib import Path

VISEMES = ("sil","PP","FF","TH","DD","kk","CH","SS","nn","RR","aa","E","I","O","U")
PHONE_TO_VISEME = {
"SIL":"sil","SP":"sil","PAU":"sil","P":"PP","B":"PP","M":"PP","F":"FF","V":"FF",
"TH":"TH","DH":"TH","T":"DD","D":"DD","N":"nn","L":"nn","K":"kk","G":"kk","NG":"kk",
"CH":"CH","JH":"CH","SH":"CH","ZH":"CH","S":"SS","Z":"SS","R":"RR","ER":"RR",
"AA":"aa","AE":"aa","AH":"aa","AW":"aa","EH":"E","EY":"E","IH":"I","IY":"I","AY":"I",
"AO":"O","OW":"O","UH":"U","UW":"U","OY":"O"}

def load_phonemes(payload):
    items=payload.get("phonemes")
    if not isinstance(items,list) or not items: raise ValueError("phonemes must be a non-empty list")
    result=[]; last_end=0.0
    for item in items:
        phone=str(item["phoneme"]).upper(); start=float(item["start"]); end=float(item["end"])
        if phone not in PHONE_TO_VISEME: raise ValueError(f"unsupported phoneme: {phone}")
        if start<0 or end<=start or start<last_end-1e-9: raise ValueError("phoneme times must be positive, ordered and non-overlapping")
        result.append({"phoneme":phone,"viseme":PHONE_TO_VISEME[phone],"start":start,"end":end})
        last_end=end
    return result

def sample_curves(phonemes,fps=30,lead=0.035,trail=0.045):
    if fps<=0: raise ValueError("fps must be positive")
    count=int((phonemes[-1]["end"]+trail)*fps)+1; frames=[]
    for i in range(count):
        t=i/fps; weights={v:0.0 for v in VISEMES}; weights["sil"]=1.0; active=[]
        for p in phonemes:
            a=p["start"]-lead; b=p["end"]+trail
            if a<=t<=b:
                attack=min(1.0,max(0.0,(t-a)/max(lead,1e-6)))
                release=min(1.0,max(0.0,(b-t)/max(trail,1e-6)))
                active.append((p["viseme"],min(attack,release)))
        if active:
            weights={v:0.0 for v in VISEMES}
            for v,strength in active: weights[v]=max(weights[v],strength)
            total=sum(weights.values())
            if total>1.0: weights={k:v/total for k,v in weights.items()}
            weights["sil"]=max(0.0,1.0-sum(v for k,v in weights.items() if k!="sil"))
        frames.append({"time":round(t,6),"weights":{k:round(v,5) for k,v in weights.items()}})
    return frames

def reduce_keyframes(frames,epsilon=0.015):
    if len(frames)<=2: return frames
    kept=[frames[0]]
    for i in range(1,len(frames)-1):
        prev,cur,nxt=frames[i-1]["weights"],frames[i]["weights"],frames[i+1]["weights"]
        if max(abs(cur[k]-prev[k]) for k in VISEMES)>=epsilon or max(abs(nxt[k]-cur[k]) for k in VISEMES)>=epsilon:
            kept.append(frames[i])
    kept.append(frames[-1]); return kept

def build(payload,fps=30):
    phones=load_phonemes(payload); frames=sample_curves(phones,fps); reduced=reduce_keyframes(frames)
    return {"stage":10,"kind":"deterministic_phoneme_to_viseme_curves","fps":fps,"visemes":list(VISEMES),
      "phoneme_count":len(phones),"frame_count":len(frames),"reduced_keyframe_count":len(reduced),
      "phonemes":phones,"frames":reduced,"limitations":[
      "Requires phoneme timestamps from an offline aligner; it does not transcribe audio.",
      "ARPABET mapping is language-dependent and needs validation per language.",
      "Curves must be retargeted to each character's actual blendshapes.",
      "No neural audio-to-face model is trained in this stage."]}

def main():
    p=argparse.ArgumentParser(); p.add_argument("--input",required=True); p.add_argument("--output",required=True); p.add_argument("--fps",type=int,default=30); a=p.parse_args()
    result=build(json.loads(Path(a.input).read_text()),a.fps); Path(a.output).parent.mkdir(parents=True,exist_ok=True)
    Path(a.output).write_text(json.dumps(result,indent=2))
    print(json.dumps({"stage":10,"frames":result["frame_count"],"reduced":result["reduced_keyframe_count"]}))
if __name__=="__main__": main()
