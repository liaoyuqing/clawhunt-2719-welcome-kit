"""Eight die-cut stickers, each with its own die-cut layer and 3 mm art bleed.

Sources: stickers/diecut-01.svg .. diecut-08.svg (layers: art + diecut)
Print:   press/sticker-01.pdf .. sticker-08.pdf (CMYK, OCG layer per file,
         3 mm bleed on every side: page = die-cut size + 6 mm)
Proof:   stickers/diecut-only.pdf (8 closed cut paths, no fill)
"""
from __future__ import annotations

import os

import vec
from brand import PALETTE
from vec import Drawing

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NAVY, SAND, ORANGE, WHITE = PALETTE["navy"], PALETTE["sand"], PALETTE["orange"], PALETTE["white"]
CUT = "#E4007F"

R = 30.0          # die-cut radius (60 mm sticker)
BLEED = 3.0       # art bleed outside the cut line (mm, every side)

# name, label, disc colour, ink colour, decoration
DESIGNS = [
    ("01", "开放", NAVY, SAND, "ring"),
    ("02", "务实", SAND, NAVY, "rule"),
    ("03", "开放日", WHITE, NAVY, "events"),
    ("04", "闭门会", NAVY, SAND, "events"),
    ("05", "路演", ORANGE, WHITE, "events"),
    ("06", "", NAVY, SAND, "rings"),
    ("07", "", SAND, NAVY, "chevron"),
]
OVAL = ("08", "", NAVY, SAND, "grid")


def _circle_sticker(name, label, bg, ink, deco):
    W = (R + BLEED) * 2
    c = W / 2
    dr = Drawing(W, W, "sticker %s %s" % (name, label or deco), layers=["art", "diecut"])
    dr.circle(c, c, R + BLEED, "art", fill=bg)
    if bg == WHITE:
        # White ground prints as paper white, which would leave the 3 mm bleed
        # visually blank. Carry the existing ink into a ring that sits wholly
        # between the cut line (r = R) and the bleed line (r = R + BLEED, +0.1
        # to overfill the page edge). It is trimmed away with the waste, so the
        # finished face of the sticker is unchanged.
        ring_w = 3.1
        dr.circle(c, c, R + BLEED + 0.1 - ring_w / 2.0, "art", stroke=ink, width=ring_w)
    if deco == "ring":
        dr.circle(c, c, R - 4, "art", stroke=ink, width=0.8)
    elif deco == "rule":
        dr.line(c - 16, c + 12, c + 16, c + 12, "art", ORANGE, 1.6)
    elif deco == "events":
        dr.circle(c, c, R - 3.5, "art", stroke=ink, width=0.7, dash="2 1.6")
    elif deco == "rings":
        dr.circle(c, c, 21, "art", stroke=SAND, width=1.1)
        dr.circle(c, c, 14, "art", stroke=ORANGE, width=1.1)
        dr.circle(c, c, 7, "art", stroke=SAND, width=1.1)
    elif deco == "chevron":
        for i in range(3):
            x = c - 12 + i * 12
            dr.poly([(x, c - 10), (x + 8, c), (x, c + 10)], "art", stroke=NAVY, width=2.0)
    if label:
        dr.text(c, c + 5.0, label, 13.0, "art", ink, align="center")
    # cut line: closed circle on its own layer
    dr.circle(c, c, R, "diecut", stroke=CUT, width=0.35)
    return dr


def _oval_sticker(name, bg, ink):
    W, H = 90.0 + 2 * BLEED, 50.0 + 2 * BLEED
    dr = Drawing(W, H, "sticker %s grid oval" % name, layers=["art", "diecut"])
    dr.oval(W / 2, H / 2, W / 2, H / 2, "art", fill=bg)
    for i in range(5):
        for j in range(3):
            dr.circle(W / 2 - 32 + i * 16, H / 2 - 13 + j * 13, 1.7, "art",
                      fill=SAND if (i + j) % 2 == 0 else ORANGE)
    dr.oval(W / 2, H / 2, 45, 25, "diecut", stroke=CUT, width=0.35)
    return dr


def build():
    drawings = []
    for (name, label, bg, ink, deco) in DESIGNS:
        drawings.append((name, _circle_sticker(name, label, bg, ink, deco)))
    drawings.append((OVAL[0], _oval_sticker(OVAL[0], OVAL[2], OVAL[3])))

    for name, dr in drawings:
        with open(os.path.join(HERE, "stickers", "diecut-%s.svg" % name), "w", encoding="utf-8") as fh:
            fh.write(dr.svg())
        trim = (BLEED, BLEED, dr.w - 2 * BLEED, dr.h - 2 * BLEED)
        dr.pdf(os.path.join(HERE, "press", "sticker-%s.pdf" % name), trim=trim,
               title="sticker %s (CMYK, die-cut layer)" % name,
               subject="die-cut sticker, art bleed 3 mm, CMYK")

    # die-cut only proof sheet: 8 closed paths, no fill
    sheet = Drawing(640.0, 90.0, "die-cut paths only", layers=["diecut"])
    for i in range(7):
        sheet.circle(38 + i * 72, 45, R, "diecut", stroke=CUT, width=0.35)
    sheet.oval(38 + 7 * 72, 45, 45, 25, "diecut", stroke=CUT, width=0.35)
    for i in range(8):
        sheet.text(38 + i * 72, 84, "diecut-%02d" % (i + 1), 4.0, "diecut", CUT, align="center")
    sheet.pdf(os.path.join(HERE, "stickers", "diecut-only.pdf"),
              title="die-cut paths only (8 closed paths, no fill)")
    return drawings


if __name__ == "__main__":
    build()
    print("stickers: 8 sources + 8 press PDFs + diecut-only proof")
