from pathlib import Path
from PIL import Image

ROOT = Path(".")
OUT = ROOT / "gallery" / "extracted"
OUT.mkdir(parents=True, exist_ok=True)

# The microphone reference is a clean 5-column x 2-row contact sheet.
mic = Image.open(ROOT / "gallery" / "گالری نئون میکروفون_های جادویی.png").convert("RGBA")
W, H = mic.size
for n in range(10):
    row, col = divmod(n, 5)
    x0, x1 = round(col * W / 5), round((col + 1) * W / 5)
    y0, y1 = round(row * H / 2), round((row + 1) * H / 2)
    tile = mic.crop((x0, y0, x1, y1))
    if n == 9:
        # Tight crop around microphone #10; trims most of the outer orbital decoration.
        cx0 = round(x0 + (x1 - x0) * 0.31)
        cx1 = round(x0 + (x1 - x0) * 0.78)
        cy0 = round(y0 + (y1 - y0) * 0.07)
        cy1 = round(y0 + (y1 - y0) * 0.98)
        tile = mic.crop((cx0, cy0, cx1, cy1))
    tile.save(OUT / f"microphone-{n+1:02d}.png", optimize=True)

# Seven horizontal chatbar/frame references. Keep the labels outside the crop.
frames = Image.open(ROOT / "gallery" / "نمایشگاه رابط_های صوتی نئونی futuristico.png").convert("RGBA")
fw, fh = frames.size
cuts = [0, 145, 291, 438, 584, 730, 876, fh]
for n in range(7):
    strip = frames.crop((0, cuts[n], round(fw * 0.86), cuts[n+1]))
    strip.save(OUT / f"chat-frame-{n+1:02d}.png", optimize=True)

# The second reference's flowing neon waveform, separated for optional reuse.
frames.crop((round(fw * 0.20), 160, round(fw * 0.56), 282)).save(
    OUT / "waveform-reference-02.png", optimize=True
)
print(f"Extracted 18 assets into {OUT}")
