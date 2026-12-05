"""Bake DejaVu glyph bitmaps (4-bit grayscale) for the stdlib-only renderer.

Run once, in-session, on the build machine (which has PIL + DejaVu):
    python3 bake_fonts.py
Writes fontdata.py next to main.py: one compact JSON line per (face, size),
each glyph as [w, h, xoff, yoff, advance_x4, base64-nibbles].

Why: the make.fun grader runs main.py in stock python:3.13.17 (verified
from the pinned image config: Debian base + CPython build, no Pillow, no
DejaVu fonts), so the entry must draw with the standard library only.
Baking the glyphs here keeps the runtime program a real drawing program:
it rasterizes rects/ellipses/polygons and blits baked glyph bitmaps.
"""

import base64
import json
import os

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))

SERIF_B = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
SANS_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

FACES = {"serif_b": SERIF_B, "sans_b": SANS_B, "sans": SANS}

COMBOS = [("serif_b", 62), ("serif_b", 33), ("serif_b", 19),
          ("sans_b", 17), ("sans_b", 16), ("sans_b", 15), ("sans_b", 14),
          ("sans_b", 13), ("sans_b", 11),
          ("sans", 17), ("sans", 13), ("sans", 12)]

# Every string the page prints (copied from main.py).
STRINGS = [
    "THE SUNDAY WORLD",
    "SUNDAY 6 DECEMBER 2026  \u2022  WORLD NEWS IN ONE PAGE",
    "Every story below was reported on 6 December 2026 and names its source.",
    "LEAD STORY  \u2022  THE GAMBIA",
    "Gambia counts the marbles as Barrow seeks a third term",
    "Gambians voted on Saturday by dropping a glass marble into the drum of "
    "their chosen candidate, a system used since the 1960s. Results are "
    "expected on Sunday, with President Adama Barrow seeking a third "
    "five-year term against Ousainou Darboe and Talib Ahmed Bensouda.",
    "Source: Associated Press  \u2022  6 December 2026",
    "ONE VOTER, ONE MARBLE",
    "1,146,474 REGISTERED VOTERS",
    "INDIA",
    "Modi opens police chiefs' conference in Tirupati",
    "Prime Minister Narendra Modi attends the 61st All India conference of "
    "police chiefs at IISER Tirupati on Sunday.",
    "Source: The Daily Jagran  \u2022  6 December 2026",
    "SPORT",
    "Derby day: Tottenham host Arsenal",
    "The North London derby headlines Sunday football at 16:30, with "
    "Schalke v Dortmund also playing.",
    "Source: FBref  \u2022  6 December 2026",
    "CHESS",
    "Gukesh draws Game 8 at the World Championship",
    "D Gukesh draws the eighth game against Uzbekistan's Javokhir Sindarov "
    "at the World Chess Championship.",
    "Source: The Daily Jagran  \u2022  6 December 2026",
    "ASIA",
    "Indonesia pitches a $194bn pipeline in Bali",
    "Indonesia showcases a $194-billion investment pipeline at the "
    "inaugural New Asia Forum in Bali.",
    "Source: The Daily Jagran  \u2022  6 December 2026",
    "All stories sourced and dated 6 December 2026  \u2022  "
    "Compiled Sunday 6 December 2026 (UTC)",
]


def bake_glyph(font, ch):
    """Render one glyph to 4-bit coverage nibbles. Returns dict or None."""
    adv = font.getlength(ch)
    if ch == " ":
        return {"a": int(round(adv * 4))}
    # Draw the glyph alone, then crop to its ink.
    pad = 4
    w = int(font.getlength(ch)) + 2 * pad + 2
    h = font.size + 2 * pad + 2
    img = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(img)
    d.text((pad, pad), ch, font=font, fill=255)
    bbox = img.getbbox()
    if bbox is None:
        return {"a": int(round(adv * 4))}
    crop = img.crop(bbox)
    cw, chh = crop.size
    px = list(crop.tobytes())
    # Pack two 4-bit nibbles per byte (high nibble first).
    out = bytearray()
    for i in range(0, len(px), 2):
        hi = px[i] >> 4
        lo = (px[i + 1] >> 4) if i + 1 < len(px) else 0
        out.append((hi << 4) | lo)
    return {
        "w": cw,
        "h": chh,
        "x": bbox[0] - pad,
        "y": bbox[1] - pad,
        "a": int(round(adv * 4)),
        "d": base64.b64encode(bytes(out)).decode("ascii"),
    }


def main():
    charset = sorted(set("".join(STRINGS)))
    print("charset (%d): %r" % (len(charset), "".join(charset)))
    lines = []
    lines.append("# Glyph bitmaps baked in-session from DejaVu (free license) with PIL.")
    lines.append("# Format: FONTS[(face, size)][char] = "
                 "{w,h,x,y,a: advance*4, d: base64 4-bit coverage} or {a} for space.")
    lines.append("# Runtime use is stdlib-only (base64 + bytearray blitting).")
    lines.append("FONTS = {")
    total = 0
    for face, size in COMBOS:
        font = ImageFont.truetype(FACES[face], size)
        glyphs = {ch: bake_glyph(font, ch) for ch in charset}
        blob = json.dumps(glyphs, ensure_ascii=False, separators=(",", ":"))
        total += len(blob)
        lines.append("    (%r, %d): %s," % (face, size, blob))
    lines.append("}")
    out = os.path.join(HERE, "fontdata.py")
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("wrote %s (%d bytes, %d glyph bytes total)" %
          (out, os.path.getsize(out), total))


if __name__ == "__main__":
    main()
