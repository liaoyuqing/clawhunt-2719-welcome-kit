"""A5 notebook cover and inside page (148x210 mm, bleed 3 mm)."""
from __future__ import annotations

import os

import vec
from brand import PALETTE, WELCOME, WORDMARK
from vec import Drawing

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NAVY, SAND, ORANGE, WHITE = PALETTE["navy"], PALETTE["sand"], PALETTE["orange"], PALETTE["white"]
W, H = 154.0, 216.0
TRIM = (3.0, 3.0, 148.0, 210.0)


def cover():
    dr = Drawing(W, H, "A5 notebook cover", layers=["art"])
    dr.rect(0, 0, W, H, "art", fill=SAND)
    dr.rect(0, 0, W, 96, "art", fill=NAVY)
    dr.rect(0, 96, W, 3, "art", fill=ORANGE)
    dr.circle(114, 34, 12, "art", stroke=ORANGE, width=1.2)
    dr.circle(114, 34, 6, "art", stroke=SAND, width=1.2)
    dr.text(14, 40, WORDMARK, 15.0, "art", WHITE)
    dr.text(14, 56, "MEMBER  HANDBOOK", 5.6, "art", SAND)
    dr.text(14, 132, "会员手册", 20.0, "art", NAVY)
    dr.text(14, 150, "2026 年度 · 第 001 号", 7.0, "art", NAVY)
    dr.line(14, 162, 134, 162, "art", ORANGE, 1.4)
    dr.text(14, 182, "内部资料 · 请勿外传", 6.0, "art", NAVY)
    return dr


def inside():
    dr = Drawing(W, H, "A5 inside front page (fill-in fields)", layers=["art"])
    dr.rect(0, 0, W, H, "art", fill=WHITE)
    dr.rect(0, 0, 4, H, "art", fill=NAVY)
    dr.text(14, 22, "欢迎页", 6.0, "art", ORANGE)
    dr.text(14, 42, "欢迎加入会员空间，", 7.4, "art", NAVY)
    dr.text(14, 54, "从这里开始第一次对接", 7.4, "art", NAVY)
    dr.text(14, 70, "把这本手册留在手边：每一次对接、每一个日期，", 5.4, "art", NAVY)
    dr.text(14, 79, "都从这里开始记录。", 5.4, "art", NAVY)

    dr.text(14, 96, "入驻日期", 9.0, "art", NAVY)
    dr.text(14, 104, "YEAR / MONTH / DAY", 4.6, "art", NAVY)
    dr.line(14, 118, 134, 118, "art", NAVY, 0.5)
    for i in range(8):
        dr.line(14 + i * 17, 112, 14 + i * 17, 118, "art", NAVY, 0.3)

    dr.text(14, 140, "我的第一个对接需求", 9.0, "art", NAVY)
    dr.text(14, 148, "WHO / WHAT / WHEN", 4.6, "art", NAVY)
    for i in range(3):
        dr.line(14, 162 + i * 12, 134, 162 + i * 12, "art", NAVY, 0.4)

    dr.rect(14, 196, 120, 8, "art", fill=SAND)
    dr.text(18, 201.5, "会员空间平台 · 会员服务组", 5.2, "art", NAVY)
    return dr


def build():
    c, i = cover(), inside()
    for dr, name in ((c, "cover"), (i, "inside")):
        with open(os.path.join(HERE, "notebook", "%s.svg" % name), "w", encoding="utf-8") as fh:
            fh.write(dr.svg())
        dr.pdf(os.path.join(HERE, "press", "notebook-%s.pdf" % name), trim=TRIM,
               title="A5 notebook %s (CMYK)" % name,
               subject="148x210 mm, bleed 3 mm")
    return c, i


if __name__ == "__main__":
    build()
    print("notebook: cover + inside")