#!/usr/bin/env python3
"""ARASH AI production story planner.

Creates a structured production brief for a multi-shot animation. This module
plans a film; it does not claim to render character animation or final footage.
"""
from __future__ import annotations
import argparse
import json
import os
import re
from pathlib import Path

PROFILES = {
    "anime": {
        "look": "ANIME_2D",
        "visual_language": "designed anime silhouettes, expressive eyes, clean linework, controlled cel shading, layered painted backgrounds",
        "acting": "clear readable poses, held emotional expressions, deliberate anticipation and follow-through",
    },
    "cartoon": {
        "look": "CARTOON_3D",
        "visual_language": "appealing stylized proportions, elastic timing, strong silhouettes, expressive poses, squash-and-stretch where appropriate",
        "acting": "exaggerated readable gestures, comic pauses, anticipation, overshoot and recovery",
    },
    "animation": {
        "look": "ANIMATION_3D",
        "visual_language": "feature-animation 3D, dimensional characters, detailed materials, cinematic lighting and designed environments",
        "acting": "weight-aware body mechanics, eye focus, facial acting and motivated gestures",
    },
    "cinematic": {
        "look": "ANIMATION_3D",
        "visual_language": "cinematic stylized 3D, motivated camera, detailed environments, expressive acting and atmospheric depth",
        "acting": "natural performance, clear eyelines, grounded movement and emotional pauses",
    },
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
SETTING_BIBLE = {
    "desert": {
        "environment": "vast layered dunes, wind-carved ridges, sparse dry plants, heat haze and a readable distant horizon",
        "lighting": "warm low-angle sun, long shadows, airborne sand and a cooler shaded fill",
        "soundscape": ["desert wind", "soft sand movement", "sparse cinematic score"],
    },
    "school": {
        "environment": "believable classroom with desks, windows, books, school bags, corridor and playground continuity",
        "lighting": "soft daylight through windows with motivated interior bounce",
        "soundscape": ["classroom ambience", "distant school bell", "subtle student chatter"],
    },
    "city": {
        "environment": "layered streetscape with sidewalks, shopfronts, street furniture, windows, signs and distant pedestrian silhouettes",
        "lighting": "motivated urban daylight or night lighting with practical shop and street sources",
        "soundscape": ["city traffic bed", "distant pedestrians", "street ambience"],
    },
    "forest": {
        "environment": "layered trees, undergrowth, a readable path, foreground leaves and atmospheric depth",
        "lighting": "broken canopy light, soft volumetric rays and natural bounce",
        "soundscape": ["forest birds", "leaves moving", "soft forest ambience"],
    },
}
CHARACTER_BIBLE = {
    "girl": {"role": "protagonist", "design": "distinct designed young female character; coherent face, hairstyle, costume palette and silhouette", "performance": "eye focus, brows, blink timing, facial emotion, hand gestures and grounded full-body acting"},
    "boy": {"role": "protagonist", "design": "distinct designed young male character; age-appropriate proportions, readable hairstyle, school-appropriate costume and silhouette", "performance": "curious eye focus, expressive brows, natural walk cycle, hand interaction and clear reactions"},
    "mouse": {"role": "comic_lead", "design": "small stylized mouse with coherent muzzle, ears, paws, tail, fur pattern and consistent proportions", "performance": "quick footwork, alert ear and eye reactions, readable anticipation and agile turns"},
    "cat": {"role": "comic_counterpart", "design": "stylized cat with coherent muzzle, ears, paws, tail, fur pattern and consistent proportions", "performance": "predatory eye focus, expressive ears, weighty pursuit, comic slips and recoveries"},
    "dog": {"role": "animal_lead", "design": "appealing dog with breed-consistent muzzle, ears, paws, tail and groomed fur silhouette", "performance": "ear and tail acting, eye focus, four-legged locomotion and believable weight shifts"},
    "protagonist": {"role": "protagonist", "design": "original character with a locked silhouette, face, costume and color palette", "performance": "readable expressions, clear gestures and grounded movement"},
}
STORY_ARCS = {
    ("girl", "desert"): [
        ("A lone girl crosses the dunes and notices an unusual glimmer beyond a ridge.", "The camera reveals her small silhouette against the immense desert."),
        ("She shields her eyes, studies the horizon and discovers a half-buried object.", "Her curiosity shifts into cautious determination."),
        ("A sudden gust builds into a sandstorm and threatens to hide the discovery.", "The wind changes the environment and forces an immediate reaction."),
        ("She braces, moves between the gusts and reaches the object.", "Show clear foot contact, balance, cloth and hair response to the wind."),
        ("The object reveals a surprising secret beneath the sand.", "Use a dramatic reveal and a close reaction shot."),
        ("The storm settles as she looks toward a new path across the dunes.", "End on a memorable wide image with the protagonist and horizon."),
    ],
    ("boy", "school"): [
        ("A school morning begins as the boy enters a busy classroom.", "Establish desks, classmates and the boy's route through the room."),
        ("He notices something unexpected on his desk.", "Use eye-line and a clear reaction before he touches it."),
        ("The teacher turns toward the class as the boy tries to hide his discovery.", "Build tension through glances, timing and small gestures."),
        ("The boy quietly asks a classmate for help.", "Show a two-character interaction with clear hand and eye contact."),
        ("The discovery causes a surprising but harmless classroom commotion.", "Use a wider shot to keep the action spatially readable."),
        ("The bell rings and the boy leaves with a new friend.", "Close on a warm expression and a clear sense of resolution."),
    ],
    ("mouse_cat", "city"): [
        ("A mouse slips through a lively city street carrying a tempting snack.", "Establish the street geography and the mouse's route."),
        ("A cat spots the mouse from a shopfront and locks eyes on the snack.", "Cut between matching eyelines to establish pursuit motivation."),
        ("The mouse darts between pedestrians and street furniture as the cat gives chase.", "Keep screen direction and landmarks consistent across the chase."),
        ("The cat overshoots a turn while the mouse uses a narrow shortcut.", "Use readable anticipation, comic timing and full-body movement."),
        ("A street obstacle triggers a harmless comic reversal and both characters react.", "Stage the gag in a wide shot, then use expressive reaction close-ups."),
        ("The mouse escapes with the snack while the cat pauses, baffled, in the busy street.", "Finish with a clear comic button and stable city geography."),
    ],
}
DEFAULT_ARC = [
    ("Introduce the location and the story's central character.", "Establish geography, time of day and atmosphere."),
    ("Reveal the character's goal through a clear visual action.", "Show a readable silhouette, eye-line and expression."),
    ("An event interrupts the ordinary moment.", "Use a motivated close-up and a distinct reaction."),
    ("The character takes action and the situation develops.", "Show full-body movement, contact and spatial continuity."),
    ("The central challenge reaches its emotional or comic payoff.", "Use a strong composition and a clear action result."),
    ("Resolve the moment with a memorable final image.", "End with a deliberate hold and emotional closure."),
]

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
    if "mouse" in found and "cat" in found:
        return ["mouse", "cat"]
    return found or ["protagonist"]

def choose_arc(characters, setting):
    if "mouse" in characters and "cat" in characters and setting == "city":
        return STORY_ARCS[("mouse_cat", "city")]
    if characters and (characters[0], setting) in STORY_ARCS:
        return STORY_ARCS[(characters[0], setting)]
    return DEFAULT_ARC

def build_storyboard(prompt, duration=30, aspect_ratio="16:9", requested_style="auto"):
    prompt = re.sub(r"\s+", " ", prompt).strip()
    if not prompt:
        raise ValueError("A non-empty story prompt is required.")
    duration = max(10, min(600, int(duration)))
    profile = infer_profile(prompt, requested_style)
    setting = infer_setting(prompt)
    characters = infer_characters(prompt)
    visual = PROFILES[profile]
    setting_data = SETTING_BIBLE[setting]
    arc = choose_arc(characters, setting)
    cameras = ["wide_establishing", "medium_character", "close_reaction", "tracking_action", "dramatic_wide", "final_close_or_wide"]
    camera_moves = ["slow_push_or_pan", "gentle_dolly_in", "subtle_reframe", "motivated_tracking", "controlled_dolly_or_crane", "slow_pullback_or_hold"]
    weights = [0.12, 0.14, 0.16, 0.28, 0.18, 0.12]
    shots, start = [], 0.0
    for i, (action, direction) in enumerate(arc):
        length = round(duration * weights[i], 2)
        if i == len(arc) - 1:
            length = round(duration - start, 2)
        shots.append({
            "shot": i + 1,
            "beat": ["establishing", "character_intro", "inciting_event", "action", "payoff", "ending"][i],
            "start_seconds": round(start, 2),
            "duration_seconds": length,
            "camera": cameras[i],
            "camera_move": camera_moves[i],
            "action": action,
            "staging": direction,
            "continuity": "Lock character model, face, costume, prop state, screen direction, lighting direction and set geography across cuts.",
            "audio_cue": setting_data["soundscape"][min(i % len(setting_data["soundscape"]), len(setting_data["soundscape"]) - 1)],
        })
        start += length
    cast = [{"id": name, **CHARACTER_BIBLE[name]} for name in characters]
    return {
        "engine": "ARASH AI ANIMATION PRODUCTION PLANNER",
        "planner_version": "0.2.0",
        "status": "production_plan_ready_render_not_started",
        "prompt": prompt,
        "style": profile,
        "character_look": visual["look"],
        "visual_language": visual["visual_language"],
        "acting_direction": visual["acting"],
        "setting": setting,
        "environment_design": setting_data["environment"],
        "lighting_direction": setting_data["lighting"],
        "characters": cast,
        "duration_seconds": duration,
        "aspect_ratio": aspect_ratio if aspect_ratio in ("16:9", "9:16", "1:1") else "16:9",
        "continuity_locks": ["character identity and proportions", "face, hair/fur and costume design", "prop state and screen direction", "environment geography and lighting direction"],
        "production_requirements": [
            "approved character model and style-specific materials",
            "deformation-tested body rig and articulated hands or paws",
            "facial rig with eye aim, eyelids, brows, jaw and phoneme shapes",
            "authored performance animation with contact, weight and foot/paw planting",
            "designed hair or fur and clothing with secondary motion",
            "modeled environment, props, lighting, shadows and atmospheric effects",
            "shot-specific cameras, continuity and editorial transitions",
            "dialogue, voice, sound effects and music where appropriate",
            "render review and automated technical quality checks",
        ],
        "shots": shots,
        "limitations": [
            "This is a production plan, not rendered animation footage.",
            "The current Blender character builder only supplies a prototype humanoid asset; animal character models and a complete cinematic shot renderer are not yet implemented.",
            "A shot is not production-ready until its required character, environment, animation and audio assets exist and pass visual review.",
        ],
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
