"""Sunday 6 December 2026 in one image.

A program that draws a single newspaper front page (1024x1024 PNG)
summing up the world news of Sunday 6 December 2026 (UTC): one lead
story plus four smaller stories. Every story on the page was reported
on 6 December 2026 and names its source and that date on the page.

Runs with no network. All news text is embedded below; the page is
drawn with PIL vector shapes and text only. Writes /output/entry.png.
"""

import os

from PIL import Image, ImageDraw, ImageFont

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

SERIF_B = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
SERIF = "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"
SANS_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


def font(path, size):
    try:
        return ImageFont.truetype(path, size)
    except OSError:
        return ImageFont.load_default()


def wrap(draw, text, fnt, max_w):
    """Greedy word wrap; returns a list of lines that fit max_w."""
    lines, cur = [], ""
    for word in text.split():
        trial = (cur + " " + word).strip()
        if draw.textlength(trial, font=fnt) <= max_w:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def para(draw, xy, text, fnt, max_w, leading, fill=INK):
    """Draw wrapped text; returns the y just below the last line."""
    x, y = xy
    for line in wrap(draw, text, fnt, max_w):
        draw.text((x, y), line, font=fnt, fill=fill)
        y += leading
    return y


def rule(draw, y, x0, x1, width=2, fill=INK):
    draw.line([(x0, y), (x1, y)], fill=fill, width=width)


def draw_masthead(draw):
    title = "THE SUNDAY WORLD"
    tf = font(SERIF_B, 62)
    tw = draw.textlength(title, font=tf)
    draw.text(((W - tw) / 2, 26), title, font=tf, fill=INK)
    rule(draw, 104, MARGIN, W - MARGIN, 3)
    sub = "SUNDAY 6 DECEMBER 2026  \u2022  WORLD NEWS IN ONE PAGE"
    sf = font(SANS_B, 17)
    sw = draw.textlength(sub, font=sf)
    draw.text(((W - sw) / 2, 116), sub, font=sf, fill=RED)
    rule(draw, 148, MARGIN, W - MARGIN, 2)
    tag = "Every story below was reported on 6 December 2026 and names its source."
    gf = font(SANS, 13)
    gw = draw.textlength(tag, font=gf)
    draw.text(((W - gw) / 2, 152), tag, font=gf, fill=GREY)


def draw_ballot_drum(draw, x, y, w, h):
    """Gambia's marble ballot: a sealed drum, marbles dropping in."""
    draw.rectangle([x, y, x + w, y + h], fill=NAVY)
    draw.rectangle([x, y, x + w, y + 26], fill=RED)
    draw.rectangle([x, y + h - 18, x + w, y + h], fill=GOLD)
    # drum rim and bell ring
    draw.ellipse([x + w // 2 - 30, y + 40, x + w // 2 + 30, y + 70],
                 outline=WHITE, width=4)
    # marbles resting at the bottom of the drum
    for cx, cy, col in [(x + 52, y + 168, RED),
                        (x + 118, y + 152, GOLD),
                        (x + 188, y + 168, TEAL),
                        (x + 252, y + 152, WHITE)]:
        draw.ellipse([cx - 15, cy - 15, cx + 15, cy + 15],
                     fill=col, outline=INK, width=2)
    draw.text((x + 18, y + h - 64), "ONE VOTER, ONE MARBLE",
              font=font(SANS_B, 15), fill=WHITE)
    draw.text((x + 18, y + h - 44), "1,146,474 REGISTERED VOTERS",
              font=font(SANS, 13), fill=(220, 220, 220))


def draw_lead(draw):
    x0, y0 = MARGIN, 178
    x1, y1 = W - MARGIN, 528
    draw.rectangle([x0, y0, x1, y1], outline=INK, width=3)
    draw.rectangle([x0, y0, x1, y0 + 34], fill=RED)
    draw.text((x0 + 14, y0 + 7), "LEAD STORY  \u2022  THE GAMBIA",
              font=font(SANS_B, 16), fill=WHITE)
    tx = x0 + 22
    ty = y0 + 52
    tw = 520
    head = "Gambia counts the marbles as Barrow seeks a third term"
    y = para(draw, (tx, ty), head, font(SERIF_B, 33), tw, 40)
    body = ("Gambians voted on Saturday by dropping a glass marble "
            "into the drum of their chosen candidate, a system used "
            "since the 1960s. Results are expected on Sunday, with "
            "President Adama Barrow seeking a third five-year term "
            "against Ousainou Darboe and Talib Ahmed Bensouda.")
    y = para(draw, (tx, y + 12), body, font(SANS, 17), tw, 24)
    src = "Source: Associated Press  \u2022  6 December 2026"
    draw.text((tx, y + 14), src, font=font(SANS_B, 14), fill=RED)
    draw_ballot_drum(draw, x0 + 566, y0 + 52, 330, 264)


def scene_india(draw, x, y, w, h):
    draw.rectangle([x, y, x + w, y + h], fill=(214, 226, 238))
    cx = x + w // 2
    draw.polygon([(cx, y + 4), (cx - 34, y + 34),
                  (cx + 34, y + 34)], fill=RED)
    draw.rectangle([cx - 26, y + 34, cx + 26, y + h - 4], fill=NAVY)
    draw.rectangle([x + 18, y + h - 12, x + w - 18, y + h - 4], fill=GOLD)
    draw.ellipse([cx - 6, y + 16, cx + 6, y + 28], fill=GOLD, outline=INK, width=2)


def scene_football(draw, x, y, w, h):
    draw.rectangle([x, y, x + w, y + h], fill=(24, 120, 70))
    draw.line([(x, y + h // 2), (x + w, y + h // 2)], fill=WHITE, width=2)
    draw.ellipse([x + w // 2 - 22, y + h // 2 - 22,
                  x + w // 2 + 22, y + h // 2 + 22],
                 outline=WHITE, width=3)
    draw.ellipse([x + 26, y + 12, x + 52, y + 38], fill=WHITE, outline=INK, width=2)
    draw.ellipse([x + w - 52, y + h - 38, x + w - 26, y + h - 12],
                 fill=WHITE, outline=INK, width=2)


def scene_chess(draw, x, y, w, h):
    draw.rectangle([x, y, x + w, y + h], fill=(238, 228, 205))
    # one row of eight board squares across the band
    sq = (w - 40) // 8
    bx = x + 20
    by = y + (h - sq) // 2
    for c in range(8):
        if c % 2 == 0:
            draw.rectangle([bx + c * sq, by, bx + (c + 1) * sq, by + sq],
                           fill=INK)
    draw.ellipse([bx + 2 * sq + 4, by - 6, bx + 3 * sq - 4, by + sq + 6],
                 fill=WHITE, outline=INK, width=3)
    draw.ellipse([bx + 5 * sq + 4, by - 6, bx + 6 * sq - 4, by + sq + 6],
                 fill=RED, outline=INK, width=2)


def scene_bali(draw, x, y, w, h):
    draw.rectangle([x, y, x + w, y + h], fill=(250, 232, 190))
    base = y + h - 6
    for i, bh in enumerate([14, 22, 30, 38]):
        bx = x + 24 + i * 52
        draw.rectangle([bx, base - bh, bx + 34, base], fill=TEAL)
    draw.ellipse([x + w - 52, y + 8, x + w - 22, y + 38],
                 fill=RED, outline=INK, width=2)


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


def draw_card(draw, x, y, w, h, kicker, scene, headline, body, source):
    draw.rectangle([x, y, x + w, y + h], outline=INK, width=2)
    scene(draw, x + 2, y + 2, w - 4, 58)
    ty = y + 68
    draw.text((x + 14, ty), kicker, font=font(SANS_B, 13), fill=RED)
    ty = para(draw, (x + 14, ty + 19), headline, font(SERIF_B, 19),
              w - 28, 23)
    ty = para(draw, (x + 14, ty + 5), body, font(SANS, 13), w - 28, 17)
    draw.text((x + 14, y + h - 22), source, font=font(SANS_B, 11), fill=RED)


def build():
    img = Image.new("RGB", (W, H), CREAM)
    draw = ImageDraw.Draw(img)
    draw_masthead(draw)
    draw_lead(draw)
    cw = (PAGE_W - 16) // 2
    ch = 204
    positions = [(MARGIN, 544), (MARGIN + cw + 16, 544),
                 (MARGIN, 764), (MARGIN + cw + 16, 764)]
    for (kicker, scene, headline, body, source), (cx, cy) in zip(CARDS, positions):
        draw_card(draw, cx, cy, cw, ch, kicker, scene, headline, body, source)
    foot = ("All stories sourced and dated 6 December 2026  \u2022  "
            "Compiled Sunday 6 December 2026 (UTC)")
    ff = font(SANS, 12)
    fw = draw.textlength(foot, font=ff)
    draw.text(((W - fw) / 2, 972), foot, font=ff, fill=GREY)
    return img


def main():
    os.makedirs("/output", exist_ok=True)
    img = build()
    img.save("/output/entry.png", "PNG", optimize=True)
    print("wrote /output/entry.png", img.size)


if __name__ == "__main__":
    main()
