"""Sunday 6 December 2026 in one image.

A program that draws a single newspaper front page (1024x1024 PNG)
summing up the world news of Sunday 6 December 2026 (UTC): one lead
story plus four smaller stories. Every story on the page was reported
on 6 December 2026 and names its source and that date on the page.

Runs with no network and with the Python standard library only: the
grader runs this in stock python:3.13 (no Pillow, no system fonts), so
all drawing is done on a bytearray canvas (rects, ellipses, polygons,
baked glyph bitmaps) and the PNG is encoded by hand (zlib + struct).
The glyph bitmaps in fontdata.py were baked in-session from DejaVu
(see bake_fonts.py). All news text is embedded below.

Writes <MAKEFUN_OUTPUT_DIR or /output>/entry.png.
"""

import base64
import binascii
import math
import os
import struct
import sys
import zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fontdata import FONTS

W, H = 1024, 1024
MARGIN = 36
PAGE_W = W - 2 * MARGIN

CREAM = (247, 242, 231)
INK = (17, 17, 17)
RED = (163, 22, 33)
NAVY = (22, 50, 79)
TEAL = (18, 110, 105)
GOLD = (198, 141, 38)
GREY = (90, 86, 78)
LIGHT = (233, 226, 210)
WHITE = (255, 255, 255)


# ---------------------------------------------------------------- canvas

def new_canvas():
    buf = bytearray(W * H * 3)
    r, g, b = CREAM
    buf[0::3] = bytes([r]) * (W * H)
    buf[1::3] = bytes([g]) * (W * H)
    buf[2::3] = bytes([b]) * (W * H)
    return buf


def set_px(buf, x, y, color):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        buf[i], buf[i + 1], buf[i + 2] = color


def fill_rect(buf, x0, y0, x1, y1, color):
    x0 = max(0, x0)
    y0 = max(0, y0)
    x1 = min(W, x1)
    y1 = min(H, y1)
    if x1 <= x0 or y1 <= y0:
        return
    row = bytes(color) * (x1 - x0)
    for y in range(y0, y1):
        i = (y * W + x0) * 3
        buf[i:i + len(row)] = row


def border_rect(buf, x, y, w, h, color, width=2):
    fill_rect(buf, x, y, x + w, y + width, color)
    fill_rect(buf, x, y + h - width, x + w, y + h, color)
    fill_rect(buf, x, y, x + width, y + h, color)
    fill_rect(buf, x + w - width, y, x + w, y + h, color)


def fill_ellipse(buf, cx, cy, rx, ry, color):
    for dy in range(-ry, ry + 1):
        t = 1.0 - (dy * dy) / float(ry * ry)
        if t < 0:
            continue
        dx = int(rx * math.sqrt(t))
        fill_rect(buf, cx - dx, cy + dy, cx + dx + 1, cy + dy + 1, color)


def ellipse_ring(buf, cx, cy, rx, ry, width, color):
    for dy in range(-ry, ry + 1):
        t = 1.0 - (dy * dy) / float(ry * ry)
        if t < 0:
            continue
        ox = rx * math.sqrt(t)
        if abs(dy) <= ry - width and ry - width > 0:
            t2 = 1.0 - (dy * dy) / float((ry - width) * (ry - width))
            ix = (rx - width) * math.sqrt(max(t2, 0.0))
        else:
            ix = 0.0
        x0, x1 = int(math.ceil(cx - ox)), int(math.floor(cx - ix))
        fill_rect(buf, x0, cy + dy, x1 + 1, cy + dy + 1, color)
        x0, x1 = int(math.ceil(cx + ix)), int(math.floor(cx + ox))
        fill_rect(buf, x0, cy + dy, x1 + 1, cy + dy + 1, color)


def fill_polygon(buf, points, color):
    # Scanline fill (even-odd) for a simple polygon.
    ys = [p[1] for p in points]
    for y in range(min(ys), max(ys) + 1):
        xs = []
        n = len(points)
        for i in range(n):
            x0, y0 = points[i]
            x1, y1 = points[(i + 1) % n]
            if (y0 <= y < y1) or (y1 <= y < y0):
                xs.append(x0 + (y - y0) * (x1 - x0) / float(y1 - y0))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            fill_rect(buf, int(math.ceil(xs[i])), y,
                      int(math.floor(xs[i + 1])) + 1, y + 1, color)


# ------------------------------------------------------------------- text

def textlen(text, face, size):
    glyphs = FONTS[(face, size)]
    total = 0
    for ch in text:
        g = glyphs.get(ch)
        if g is not None:
            total += g["a"]
    return total / 4.0


def draw_text(buf, x, y, text, face, size, color):
    glyphs = FONTS[(face, size)]
    pen = x
    r, g, b = color
    for ch in text:
        gl = glyphs.get(ch)
        if gl is None:
            continue
        adv = gl["a"] / 4.0
        if "d" in gl:
            raw = base64.b64decode(gl["d"])
            gw, gh = gl["w"], gl["h"]
            gx0, gy0 = int(round(pen)) + gl["x"], y + gl["y"]
            for py in range(gh):
                for px in range(gw):
                    idx = py * gw + px
                    byte = raw[idx // 2]
                    cov = (byte >> 4) if idx % 2 == 0 else (byte & 0x0F)
                    if cov == 0:
                        continue
                    xx, yy = gx0 + px, gy0 + py
                    if 0 <= xx < W and 0 <= yy < H:
                        i = (yy * W + xx) * 3
                        inv = 15 - cov
                        buf[i] = (r * cov + buf[i] * inv) // 15
                        buf[i + 1] = (g * cov + buf[i + 1] * inv) // 15
                        buf[i + 2] = (b * cov + buf[i + 2] * inv) // 15
        pen += adv


def wrap(text, face, size, max_w):
    """Greedy word wrap; returns a list of lines that fit max_w."""
    lines, cur = [], ""
    for word in text.split():
        trial = (cur + " " + word).strip()
        if textlen(trial, face, size) <= max_w:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def para(buf, xy, text, face, size, max_w, leading, fill=INK):
    """Draw wrapped text; returns the y just below the last line."""
    x, y = xy
    for line in wrap(text, face, size, max_w):
        draw_text(buf, x, y, line, face, size, fill)
        y += leading
    return y


# ------------------------------------------------------------------ scenes

def draw_masthead(buf):
    title = "THE SUNDAY WORLD"
    tw = textlen(title, "serif_b", 62)
    draw_text(buf, int((W - tw) / 2), 26, title, "serif_b", 62, INK)
    fill_rect(buf, MARGIN, 104, W - MARGIN, 107, INK)
    sub = "SUNDAY 6 DECEMBER 2026  \u2022  WORLD NEWS IN ONE PAGE"
    sw = textlen(sub, "sans_b", 17)
    draw_text(buf, int((W - sw) / 2), 116, sub, "sans_b", 17, RED)
    fill_rect(buf, MARGIN, 148, W - MARGIN, 150, INK)
    tag = "Every story below was reported on 6 December 2026 and names its source."
    gw = textlen(tag, "sans", 13)
    draw_text(buf, int((W - gw) / 2), 152, tag, "sans", 13, GREY)


def draw_ballot_drum(buf, x, y, w, h):
    """Gambia's marble ballot: a sealed drum, marbles dropping in."""
    fill_rect(buf, x, y, x + w, y + h, NAVY)
    fill_rect(buf, x, y, x + w, y + 26, RED)
    fill_rect(buf, x, y + h - 18, x + w, y + h, GOLD)
    # drum rim and bell ring
    ellipse_ring(buf, x + w // 2, y + 55, 30, 15, 4, WHITE)
    # marbles resting at the bottom of the drum
    for cx, cy, col in [(x + 52, y + 168, RED),
                        (x + 118, y + 152, GOLD),
                        (x + 188, y + 168, TEAL),
                        (x + 252, y + 152, WHITE)]:
        fill_ellipse(buf, cx, cy, 15, 15, col)
        ellipse_ring(buf, cx, cy, 15, 15, 2, INK)
    draw_text(buf, x + 18, y + h - 64, "ONE VOTER, ONE MARBLE",
              "sans_b", 15, WHITE)
    draw_text(buf, x + 18, y + h - 44, "1,146,474 REGISTERED VOTERS",
              "sans", 13, (220, 220, 220))


def draw_lead(buf):
    x0, y0 = MARGIN, 178
    x1, y1 = W - MARGIN, 528
    border_rect(buf, x0, y0, x1 - x0, y1 - y0, INK, 3)
    fill_rect(buf, x0, y0, x1, y0 + 34, RED)
    draw_text(buf, x0 + 14, y0 + 7, "LEAD STORY  \u2022  THE GAMBIA",
              "sans_b", 16, WHITE)
    tx = x0 + 22
    ty = y0 + 52
    tw = 520
    head = "Gambia counts the marbles as Barrow seeks a third term"
    y = para(buf, (tx, ty), head, "serif_b", 33, tw, 40)
    body = ("Gambians voted on Saturday by dropping a glass marble "
            "into the drum of their chosen candidate, a system used "
            "since the 1960s. Results are expected on Sunday, with "
            "President Adama Barrow seeking a third five-year term "
            "against Ousainou Darboe and Talib Ahmed Bensouda.")
    y = para(buf, (tx, y + 12), body, "sans", 17, tw, 24)
    src = "Source: Associated Press  \u2022  6 December 2026"
    draw_text(buf, tx, y + 14, src, "sans_b", 14, RED)
    draw_ballot_drum(buf, x0 + 566, y0 + 52, 330, 264)


def scene_india(buf, x, y, w, h):
    fill_rect(buf, x, y, x + w, y + h, (214, 226, 238))
    cx = x + w // 2
    fill_polygon(buf, [(cx, y + 4), (cx - 34, y + 34),
                       (cx + 34, y + 34)], RED)
    fill_rect(buf, cx - 26, y + 34, cx + 26, y + h - 4, NAVY)
    fill_rect(buf, x + 18, y + h - 12, x + w - 18, y + h - 4, GOLD)
    fill_ellipse(buf, cx, y + 22, 6, 6, GOLD)
    ellipse_ring(buf, cx, y + 22, 6, 6, 2, INK)


def scene_football(buf, x, y, w, h):
    fill_rect(buf, x, y, x + w, y + h, (24, 120, 70))
    fill_rect(buf, x, y + h // 2, x + w, y + h // 2 + 2, WHITE)
    ellipse_ring(buf, x + w // 2, y + h // 2, 22, 22, 3, WHITE)
    fill_ellipse(buf, x + 39, y + 25, 13, 13, WHITE)
    ellipse_ring(buf, x + 39, y + 25, 13, 13, 2, INK)
    fill_ellipse(buf, x + w - 39, y + h - 25, 13, 13, WHITE)
    ellipse_ring(buf, x + w - 39, y + h - 25, 13, 13, 2, INK)


def scene_chess(buf, x, y, w, h):
    fill_rect(buf, x, y, x + w, y + h, (238, 228, 205))
    # one row of eight board squares across the band
    sq = (w - 40) // 8
    bx = x + 20
    by = y + (h - sq) // 2
    for c in range(8):
        if c % 2 == 0:
            fill_rect(buf, bx + c * sq, by, bx + (c + 1) * sq, by + sq, INK)
    fill_ellipse(buf, bx + 2 * sq + sq // 2, by + sq // 2, sq // 2 - 2,
                 sq // 2 + 2, WHITE)
    ellipse_ring(buf, bx + 2 * sq + sq // 2, by + sq // 2, sq // 2 - 2,
                 sq // 2 + 2, 3, INK)
    fill_ellipse(buf, bx + 5 * sq + sq // 2, by + sq // 2, sq // 2 - 3,
                 sq // 2 + 2, RED)
    ellipse_ring(buf, bx + 5 * sq + sq // 2, by + sq // 2, sq // 2 - 3,
                 sq // 2 + 2, 2, INK)


def scene_bali(buf, x, y, w, h):
    fill_rect(buf, x, y, x + w, y + h, (250, 232, 190))
    base = y + h - 6
    for i, bh in enumerate([14, 22, 30, 38]):
        bx = x + 24 + i * 52
        fill_rect(buf, bx, base - bh, bx + 34, base, TEAL)
    fill_ellipse(buf, x + w - 37, y + 23, 15, 15, RED)
    ellipse_ring(buf, x + w - 37, y + 23, 15, 15, 2, INK)


CARDS = [
    ("INDIA", scene_india,
     "Modi opens police chiefs' conference in Tirupati",
     "Prime Minister Narendra Modi attends the 61st All India "
     "conference of police chiefs at IISER Tirupati on Sunday.",
     "Source: The Daily Jagran  \u2022  6 December 2026"),
    ("SPORT", scene_football,
     "Derby day: Tottenham host Arsenal",
     "The North London derby headlines Sunday football at 16:30, "
     "with Schalke v Dortmund also playing.",
     "Source: FBref  \u2022  6 December 2026"),
    ("CHESS", scene_chess,
     "Gukesh draws Game 8 at the World Championship",
     "D Gukesh draws the eighth game against Uzbekistan's "
     "Javokhir Sindarov at the World Chess Championship.",
     "Source: The Daily Jagran  \u2022  6 December 2026"),
    ("ASIA", scene_bali,
     "Indonesia pitches a $194bn pipeline in Bali",
     "Indonesia showcases a $194-billion investment pipeline at "
     "the inaugural New Asia Forum in Bali.",
     "Source: The Daily Jagran  \u2022  6 December 2026"),
]


def draw_card(buf, x, y, w, h, kicker, scene, headline, body, source):
    border_rect(buf, x, y, w, h, INK, 2)
    scene(buf, x + 2, y + 2, w - 4, 58)
    ty = y + 68
    draw_text(buf, x + 14, ty, kicker, "sans_b", 13, RED)
    ty = para(buf, (x + 14, ty + 19), headline, "serif_b", 19, w - 28, 23)
    ty = para(buf, (x + 14, ty + 5), body, "sans", 13, w - 28, 17)
    draw_text(buf, x + 14, y + h - 22, source, "sans_b", 11, RED)


def build():
    buf = new_canvas()
    draw_masthead(buf)
    draw_lead(buf)
    cw = (PAGE_W - 16) // 2
    ch = 204
    positions = [(MARGIN, 544), (MARGIN + cw + 16, 544),
                 (MARGIN, 764), (MARGIN + cw + 16, 764)]
    for (kicker, scene, headline, body, source), (cx, cy) in zip(CARDS, positions):
        draw_card(buf, cx, cy, cw, ch, kicker, scene, headline, body, source)
    foot = ("All stories sourced and dated 6 December 2026  \u2022  "
            "Compiled Sunday 6 December 2026 (UTC)")
    fw = textlen(foot, "sans", 12)
    draw_text(buf, int((W - fw) / 2), 972, foot, "sans", 12, GREY)
    return buf


# --------------------------------------------------------------------- png

def write_png(path, buf):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        raw += buf[y * W * 3:(y + 1) * W * 3]
    comp = zlib.compress(bytes(raw), 9)

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", binascii.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    data = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
            chunk(b"IDAT", comp) + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(data)
    return len(data)


def main():
    outdir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(outdir, exist_ok=True)
    buf = build()
    path = os.path.join(outdir, "entry.png")
    n = write_png(path, buf)
    print("wrote %s (%d bytes, %dx%d)" % (path, n, W, H))


if __name__ == "__main__":
    main()
