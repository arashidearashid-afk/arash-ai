#!/usr/bin/env python3
"""ARASH text-to-animation story planner.

Turns a short Persian/English creative brief into a structured, editable
storyboard. This is the planning layer; it does not pretend to generate
finished character animation or cinematic footage.
"""
from __future__ import annotations
import argparse
import json
import os
import re
from pathlib import Path

PROFILES = {
    "anime": {"look": "ANIME_2D", "visual_language": "expressive anime faces, clean linework, controlled cel shading, designed backgrounds"},
    "cartoon": {"look": "CARTOON_3D", "visual_language": "appealing stylized shapes, elastic timing, readable silhouettes, expressive poses"},
    "animation": {"look": "ANIMATION_3D", "visual_language": "feature-animation 3D, dimensional characters, detailed materials, cinematic lighting"},
    "cinematic": {"look": "ANIMATION_3D", "visual_language": "cinematic stylized 3D, motivated camera, detailed environments, expressive acting"},
}
TOKENS = {
    "anime": ("انیمه", "anime", "ژاپنی"),
    "cartoon": ("کارتون", "cartoon", "تام و جری", "لوک خوش شانس"),
    "animation": ("انیمیشن", "animation", "animated"),
}
SETTINGS = {
    "desert": ("صحرا", "کویر", "بیابان", "desert"),
    "school": ("مدرسه", "کلاس", "معلم", "school", "classroom"),
    "city": ("شهر", "خیابان", "بازار", "city", "street", "town"),
    "forest": ("جنگل", "forest"),
}
CHARACTERS = {
    "girl": ("دختر", "دختری", "girl", "young woman"),
    "boy": ("پسر", "پسری", "boy", "young man"),
    "mouse": ("موش", "mouse"),
    "cat": ("گربه", "گربه‌ای", "cat"),
    "dog": ("سگ", "توله سگ", "puppy", "dog"),
}
def contains_any(text, words):
    return any(w in text for w in words)

def choose(mapping, text, default):
    for key, words in mapping.items():
        if contains_any(text, words):
            return key
    return default

def infer_profile(prompt, requested="auto"):
    if requested in PROFILES:
        return requested
    return choose(TOKENS, prompt, "cinematic")

def infer_setting(prompt):
    return choose(SETTINGS, prompt, "city")

def infer_characters(prompt):
    found = [key for key, words in CHARACTERS.items() if contains_any(prompt, words)]
    return found or ["protagonist"]

def build_storyboard(prompt, duration=30, aspect_ratio="16:9", requested_style="auto"):
    prompt = re.sub(r"\s+", " ", prompt).strip()
    if not prompt:
        raise ValueError("A non-empty story prompt is required.")
    duration = max(10, min(180, int(duration)))
    profile = infer_profile(prompt, requested_style)
    setting = infer_setting(prompt)
    characters = infer_characters(prompt)
    visual = PROFILES[profile]
    # A short film is divided into purposeful shots, not one static camera view.
    beats = [
        ("establishing", "نمای معرفی محیط", "wide", "آرام و سینمایی", "Introduce the world, time of day and atmosphere."),
        ("character_intro", "معرفی شخصیت", "medium", "حرکت نرم دوربین", "Reveal the protagonist with a readable silhouette and expression."),
        ("inciting_event", "شروع اتفاق", "close_up", "تغییر ریتم و واکنش چهره", "A clear event interrupts the ordinary moment."),
        ("action", "کنش اصلی", "tracking", "حرکت پویا و قابل‌خواندن", "Show a motivated action with full-body movement and spatial continuity."),
        ("payoff", "اوج و نتیجه", "dramatic_wide", "نورپردازی و قاب‌بندی تأکیدی", "Resolve the central conflict or deliver the emotional/comedic payoff."),
        ("ending", "پایان", "close_or_wide", "حرکت آرام و مکث نهایی", "End on a memorable image that closes the story."),
    ]
    weights = [0.12, 0.14, 0.16, 0.28, 0.18, 0.12]
    shots = []
    start = 0.0
    for i, (kind, label, camera, motion, action) in enumerate(beats):
        length = round(duration * weights[i], 2)
        if i == len(beats)-1:
            length = round(duration - start, 2)
        shots.append({
            "shot": i+1, "beat": kind, "label_fa": label,
            "start_seconds": round(start, 2), "duration_seconds": length,
            "camera": camera, "camera_direction": motion,
            "action": action, "action_fa": action,
            "continuity": "Keep character identity, costume, screen direction and environment consistent across cuts."
        })
        start += length
    return {
        "engine": "ARASH STORY ENGINE",
        "planner_version": "0.1.0",
        "status": "storyboard_ready_not_rendered",
        "prompt": prompt,
        "style": profile,
        "character_look": visual["look"],
        "visual_language": visual["visual_language"],
        "setting": setting,
        "characters": characters,
        "duration_seconds": duration,
        "aspect_ratio": aspect_ratio if aspect_ratio in ("16:9", "9:16", "1:1") else "16:9",
        "production_requirements": [
            "consistent character model and identity across all shots",
            "facial rig with eye aim, eyelids, brows, jaw and phoneme shapes",
            "deformation-tested body rig and articulated hands",
            "authored body acting and foot contact, not only idle loops",
            "designed hair/fur and clothing with secondary motion",
            "environment assets, lighting, shadows and atmospheric effects",
            "shot-specific cameras, continuity and editorial transitions",
            "dialogue, voice, sound effects and music where appropriate"
        ],
        "shots": shots,
        "limitations": [
            "This file is a structured storyboard plan, not a rendered animation.",
            "Character assets, animation performance, audio and cinematic review must pass their own production tests."
        ]
    }

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--prompt", default=os.environ.get("ARASH_PROMPT", ""))
    parser.add_argument("--duration", type=int, default=int(os.environ.get("ARASH_DURATION", "30")))
    parser.add_argument("--ratio", default=os.environ.get("ARASH_RATIO", "16:9"))
    parser.add_argument("--style", default=os.environ.get("ARASH_STYLE", "auto"))
    parser.add_argument("--output", default="arash-storyboard.json")
    args = parser.parse_args()
    plan = build_storyboard(args.prompt, args.duration, args.ratio, args.style)
    Path(args.output).write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")
    print("ARASH_STORYBOARD_STATUS=" + plan["status"])
    print("ARASH_STORYBOARD_SHOTS=" + str(len(plan["shots"])))
    print("ARASH_STORYBOARD=" + os.path.abspath(args.output))

if __name__ == "__main__":
    main()
