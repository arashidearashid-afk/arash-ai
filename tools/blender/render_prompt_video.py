#!/usr/bin/env python3
"""Fast, free ARASH prompt-video renderer using FFmpeg (kinetic typography).

This produces an animated text video, not AI-generated footage.
"""
import os
import shutil
import subprocess
import textwrap

prompt = os.environ.get("ARASH_PROMPT", "A new story begins").strip()[:240]
duration = max(5, min(15, int(os.environ.get("ARASH_DURATION", "8"))))
ratio = os.environ.get("ARASH_RATIO", "16:9")
if not prompt:
    raise RuntimeError("ARASH_PROMPT is required")

if ratio == "9:16":
    width, height, wrap_width, font_size = 360, 640, 22, 34
elif ratio == "1:1":
    width, height, wrap_width, font_size = 480, 480, 30, 34
else:
    width, height, wrap_width, font_size = 640, 360, 38, 30

ffmpeg = shutil.which("ffmpeg")
if not ffmpeg:
    raise RuntimeError("FFmpeg executable is required")
font = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
if not os.path.isfile(font):
    raise RuntimeError("DejaVu Sans font not found; install fonts-dejavu-core")

# A text file avoids filter escaping problems with arbitrary user prompts.
lines = textwrap.wrap(prompt, width=wrap_width)[:5] or ["A new story begins"]
with open("arash-prompt-title.txt", "w", encoding="utf-8") as handle:
    handle.write("\\n".join(lines))

# FFmpeg generates frames directly; no 3D scene or per-frame Blender render.
# Animated accent bars and a subtle moving glow make the title card dynamic.
title_filter = (
    f"drawtext=fontfile={font}:textfile=arash-prompt-title.txt:"
    f"fontcolor=white:fontsize={font_size}:line_spacing=12:"
    "x=(w-text_w)/2:y=(h-text_h)/2:"
    "shadowcolor=0x6B3DFFFF:shadowx=2:shadowy=2"
)
subtitle_filter = (
    f"drawtext=fontfile={font}:text='ARASH AI  |  FREE VIDEO':"
    "fontcolor=0x55DFFFFF:fontsize=14:"
    "x=(w-text_w)/2:y=h*0.82"
)
bar_top = "drawbox=x=mod(t*100\\,w):y=h*0.18:w=90:h=3:color=0x55DFFF@0.9:t=fill"
bar_bottom = "drawbox=x=mod(w-t*75\\,w):y=h*0.78:w=70:h=2:color=0x9B5CFF@0.9:t=fill"
vf = ",".join((bar_top, bar_bottom, title_filter, subtitle_filter))

output = os.path.abspath("arash-prompt-video.mp4")
subprocess.run([
    ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
    "-f", "lavfi", "-i", f"color=c=0x09051f:s={width}x{height}:r=15:d={duration}",
    "-vf", vf, "-an", "-c:v", "libx264", "-preset", "ultrafast",
    "-crf", "24", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
    output
], check=True)

if not os.path.isfile(output) or os.path.getsize(output) < 3000:
    raise RuntimeError("MP4 render did not produce a valid video")
probe = shutil.which("ffprobe")
if probe:
    subprocess.run([probe, "-v", "error", "-show_entries", "format=duration,size",
                    "-of", "default=noprint_wrappers=1", output], check=True)
print("ARASH_PROMPT_VIDEO=" + output)
print("ARASH_PROMPT_VIDEO_BYTES=" + str(os.path.getsize(output)))
