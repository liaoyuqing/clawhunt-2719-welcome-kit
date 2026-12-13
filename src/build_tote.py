"""Tote bag 380x420 mm, one ink, front and back screens."""
from __future__ import annotations

import os

import vec
from brand import PALETTE, SLOGAN, WORDMARK
from vec import Drawing

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NAVY, SAND, ORANGE = PALETTE["navy"], PALETTE["sand"], PALETTE["orange"]
INK = NAVY  # the single screen-print ink
W, H = 386.0, 426.0
TRIM = (3.0, 3.0, 380.0, 420.0)


def front():
    dr = Drawing(W, H, "tote front screen (single ink)", layers=["art"])
    cx, cy = 193.0, 205.0
    dr.circle(cx, cy, 96, "art", stroke=INK, width=12.0)
    dr.circle(cx, cy, 78, "art", stroke=INK, width=2.0)
    dr.circle(cx, cy, 62, "art", stroke=INK, width=6.0)
    dr.text(cx, cy + 6, WORDMARK, 13.0, "art", INK, align="center")
    dr.text(cx, cy + 24, "MEMBER SPACE PLATFORM", 5.4, "art", INK, align="center")
    for i in range(3):
        dr.circle(cx - 8 + i * 8, cy + 40, 1.6, "art", fill=INK)
    return dr


def back():
    dr = Drawing(W, H, "tote back screen (single ink)", layers=["art"])
    cx, cy = 193.0, 250.0
    dr.text(cx, cy, SLOGAN, 16.0, "art", INK, align="center")
    dr.line(cx - 70, cy + 12, cx + 70, cy + 12, "art", INK, 2.0)
    for i in range(3):
        x = cx - 36 + i * 36
        dr.poly([(x, cy + 40), (x + 14, cy + 52), (x, cy + 64)], "art", stroke=INK, width=3.0)
    dr.text(cx, cy + 96, "第 001 号会员 · 入会礼", 7.0, "art", INK, align="center")
    return dr


def build():
    f, b = front(), back()
    for dr, name in ((f, "front"), (b, "back")):
        with open(os.path.join(HERE, "tote", "%s.svg" % name), "w", encoding="utf-8") as fh:
            fh.write(dr.svg())
        dr.pdf(os.path.join(HERE, "press", "tote-%s.pdf" % name), trim=TRIM,
               title="tote %s screen (one ink, CMYK)" % name,
               subject="380x420 mm, single ink, bleed 3 mm")
    return f, b


if __name__ == "__main__":
    build()
    print("tote: front + back")
