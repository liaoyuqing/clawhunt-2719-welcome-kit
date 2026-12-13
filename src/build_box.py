"""Gift box (two-piece, 300x220x60 mm): 1:1 dieline, face art, inner-lid print.

Deliverables
  box/dieline.svg        1:1 flattened dieline, layers cut/fold/bleed/insert
  box/dieline-face.svg   300x220 face frame with 3 mm bleed + dimension labels
  box/lid-face.svg       lid top artwork (wordmark, bleed 3 mm)
  box/inner-lid.svg      inner lid welcome line (<= 30 characters)
  press/box-dieline.pdf  both dieline sheets as one 2-page CMYK PDF
  press/box-lid.pdf      lid face, CMYK, full bleed
  press/box-inner-lid.pdf inner lid, CMYK, full bleed
"""
from __future__ import annotations

import math
import os

import vec
from brand import BOX, PALETTE, WELCOME, WORDMARK
from vec import Drawing

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

NAVY, SAND, ORANGE, WHITE = (PALETTE["navy"], PALETTE["sand"],
                             PALETTE["orange"], PALETTE["white"])
CUT, FOLD, BLEED, SLOT, NOTE = "#000000", "#E4007F", "#00A0E9", "#F2A900", "#8C8C8C"


def plus_poly(x, y, w, d, arm):
    """Cross-shaped blank: face w x d plus four wall panels of depth arm."""
    return [
        (x + arm, y), (x + arm + w, y), (x + arm + w, y + arm), (x + arm + w + arm, y + arm),
        (x + arm + w + arm, y + arm + d), (x + arm + w, y + arm + d),
        (x + arm + w, y + arm + d + arm), (x + arm, y + arm + d + arm),
        (x + arm, y + arm + d), (x, y + arm + d), (x, y + arm), (x + arm, y + arm),
    ]


def _area(pts):
    n = len(pts)
    return sum(pts[i][0] * pts[(i + 1) % n][1] - pts[(i + 1) % n][0] * pts[i][1]
               for i in range(n)) / 2.0


def _offset(pts, t):
    """Offset an axis-aligned polygon outwards by t mm (mitred corners)."""
    n = len(pts)
    sign = 1.0 if _area(pts) > 0 else -1.0
    lines = []
    for i in range(n):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % n]
        dx, dy = x2 - x1, y2 - y1
        length = math.hypot(dx, dy)
        ux, uy = dx / length, dy / length
        nx, ny = uy * sign, -ux * sign
        lines.append(((x1 + t * nx, y1 + t * ny), (ux, uy)))
    out = []
    for i in range(n):
        (p1, d1) = lines[i - 1]
        (p2, d2) = lines[i]
        # p1 + s*d1 = p2 + u*d2  (2x2 solve)
        den = d1[0] * (-d2[1]) - d1[1] * (-d2[0])
        if abs(den) < 1e-9:
            out.append(p2)
            continue
        rx, ry = p2[0] - p1[0], p2[1] - p1[1]
        s = (rx * (-d2[1]) - ry * (-d2[0])) / den
        out.append((p1[0] + s * d1[0], p1[1] + s * d1[1]))
    return out


def dim_h(dr, x1, x2, y, label, size=6.0):
    dr.line(x1, y, x2, y, "annot", NOTE, 0.2)
    for x in (x1, x2):
        dr.line(x, y - 2.5, x, y + 2.5, "annot", NOTE, 0.25)
    dr.text((x1 + x2) / 2, y - 3.0, label, size, "annot", NOTE, align="center")


def dim_v(dr, y1, y2, x, label, size=6.0):
    dr.line(x, y1, x, y2, "annot", NOTE, 0.2)
    for y in (y1, y2):
        dr.line(x - 2.5, y, x + 2.5, y, "annot", NOTE, 0.25)
    dr.text(x - 3.0, (y1 + y2) / 2, label, size, "annot", NOTE, align="right")


def dieline_sheet():
    ml, mt, mr, mb = 44.0, 26.0, 14.0, 30.0
    lid_w, lid_d, arm = 300.0, 220.0, BOX["lid_h"]
    base_w, base_d, base_arm = 297.0, 217.0, BOX["base_h"]
    gap = 40.0
    lx, ly = ml, mt
    bx, by = ml + lid_w + 2 * arm + gap, mt
    W = ml + (lid_w + 2 * arm) + gap + (base_w + 2 * base_arm) + mr
    H = mt + (lid_d + 2 * arm) + mb
    dr = Drawing(W, H, "gift-box dieline 1:1 (300x220x60)", layers=["bleed", "cut", "fold", "insert", "annot"])

    lid = plus_poly(lx, ly, lid_w, lid_d, arm)
    base = plus_poly(bx, by, base_w, base_d, base_arm)
    for poly in (lid, base):
        dr.poly(poly, "bleed", stroke=BLEED, width=0.25, dash="3 1.5 0.6 1.5", closed=True)
        dr.poly(_offset(poly, BOX["bleed"]), "bleed", stroke=BLEED, width=0.25,
                dash="3 1.5 0.6 1.5", closed=True)
        dr.poly(poly, "cut", stroke=CUT, width=0.25, closed=True)
    # fold lines: face boundary of each blank (dashed, separate layer)
    for (x, y, w, d, a) in ((lx, ly, lid_w, lid_d, arm), (bx, by, base_w, base_d, base_arm)):
        dr.line(x + a, y + a, x + a + w, y + a, "fold", FOLD, 0.35, dash="2 2")
        dr.line(x + a, y + a + d, x + a + w, y + a + d, "fold", FOLD, 0.35, dash="2 2")
        dr.line(x + a, y + a, x + a, y + a + d, "fold", FOLD, 0.35, dash="2 2")
        dr.line(x + a + w, y + a, x + a + w, y + a + d, "fold", FOLD, 0.35, dash="2 2")

    # six insert slots inside the base face (2 long edges x2, 2 short edges x1)
    fx, fy = bx + base_arm, by + base_arm
    slots = [
        (fx + 0.35 * base_w - 30, fy + 6, 60, 6, "insert-a"),
        (fx + 0.65 * base_w - 30, fy + 6, 60, 6, "insert-b"),
        (fx + 0.35 * base_w - 30, fy + base_d - 12, 60, 6, "insert-c"),
        (fx + 0.65 * base_w - 30, fy + base_d - 12, 60, 6, "insert-d"),
        (fx + 6, fy + 0.35 * base_d - 30, 6, 60, "insert-e"),
        (fx + base_w - 12, fy + 0.65 * base_d - 30, 6, 60, "insert-f"),
    ]
    for (sx, sy, sw, sh, name) in slots:
        dr.rect(sx, sy, sw, sh, "insert", stroke=SLOT, width=0.3)
        dr.text(sx + sw / 2, sy - 1.6, name, 3.2, "annot", SLOT, align="center")

    # dimensions and production notes (annotation layer only)
    dim_h(dr, lx + arm, lx + arm + lid_w, ly - 8, "300 mm")
    dim_v(dr, ly + arm, ly + arm + lid_d, lx - 6, "220 mm")
    dr.text(lx, ly - 16, "盖（lid）300 x 220 mm，四边折高 45 mm，1:1", 4.2, "annot", NOTE)
    dr.text(bx, by - 14, "底（base）297 x 217 mm，四边折高 28 mm，单边间隙 1.5 mm", 4.2, "annot", NOTE)
    dr.text(lx, ly + 2 * arm + lid_d + 8,
            "外尺寸 300 x 220 x 60 mm｜盖高 45 + 底高 28 - 搭接 13 = 60 mm", 5.2, "annot", NAVY)
    dr.text(lx, ly + 2 * arm + lid_d + 15,
            "出血 3 mm（青色点划线）｜折线 1 pt 虚线｜裁切 0.25 mm 实线｜全矢量 1:1", 4.2, "annot", NOTE)
    dr.text(bx, by + 2 * base_arm + base_d + 8,
            "内衬卡位 6 处（insert-a..f）：长边 2+2、短边 1+1，60 x 6 mm", 4.2, "annot", SLOT)
    dr.line(bx - 6, by + 2 * base_arm + base_d + 3, bx + 2 * base_arm + base_w + 6, by + 2 * base_arm + base_d + 3,
            "annot", NOTE, 0.2)
    dr.text(bx, by + 2 * base_arm + base_d + 21,
            "刀版图层：cut / fold / bleed / insert，可独立关闭；印刷面见 box-lid.pdf", 4.2, "annot", NOTE)
    dr.text(lx + arm + lid_w / 2, ly + arm + lid_d / 2 + 3,
            "盖面印刷区 300 x 220 mm（图案见 box-lid.pdf）", 7.0, "annot", NOTE, align="center")
    dr.text(bx + base_arm + base_w / 2, by + base_arm + base_d / 2 + 3,
            "底盒内衬区 297 x 217 mm（6 处卡位）", 7.0, "annot", NOTE, align="center")
    return dr, (lx, ly, (lid_w + 2 * arm) + gap + (base_w + 2 * base_arm), (lid_d + 2 * arm))


def face_sheet():
    W, H = 306.0, 226.0
    dr = Drawing(W, H, "box face 300x220 with 3 mm bleed", layers=["bleed", "art", "annot"])
    dr.rect(0, 0, W, H, "bleed", fill=SAND)
    dr.rect(3, 3, 300, 220, "annot", stroke=BLEED, width=0.25, dash="3 1.5 0.6 1.5")
    dr.rect(3, 3, 300, 120, "art", fill=NAVY)
    dr.rect(3, 123, 300, 3, "art", fill=ORANGE)
    dr.text(153, 60, WORDMARK, 26, "art", WHITE, align="center")
    dr.text(153, 92, "会员欢迎礼盒 · 2026", 9, "art", SAND, align="center")
    dr.text(3, 250, "", 1, "annot", NOTE)
    dim_h(dr, 3, 303, 233, "300 mm", size=4.6)
    dim_v(dr, 3, 223, 309, "220 mm", size=4.6)
    dr.text(6, 214, "外尺寸 300 x 220 x 60 mm｜出血 3 mm｜CMYK｜标注页，不用于印刷", 3.4, "annot", NOTE)
    dr.text(6, 219, "裁剪框 TrimBox 300 x 220，介质框 MediaBox 306 x 226，四边各 3 mm", 3.4, "annot", NOTE)
    return dr, (3, 3, 300, 220)


def lid_art():
    W, H = 306.0, 226.0
    dr = Drawing(W, H, "box lid face artwork", layers=["art"])
    dr.rect(0, 0, W, H, "art", fill=SAND)
    dr.rect(0, 0, W, 132, "art", fill=NAVY)
    dr.rect(0, 132, W, 3.5, "art", fill=ORANGE)
    dr.circle(258, 66, 30, "art", stroke=SAND, width=0.8)
    dr.circle(258, 66, 18, "art", stroke=ORANGE, width=0.8)
    dr.text(28, 66, WORDMARK, 27, "art", WHITE)
    dr.text(29, 88, "MEMBER  SPACE  PLATFORM", 7.5, "art", SAND)
    dr.text(28, 172, "会员欢迎礼盒", 13, "art", NAVY)
    dr.text(28, 190, "欢迎加入，第一次对接从这只盒子开始。", 7.5, "art", NAVY)
    for i in range(3):
        dr.circle(28 + i * 8, 205, 1.8, "art", fill=ORANGE if i == 0 else NAVY)
    return dr


def inner_lid_art():
    W, H = 306.0, 226.0
    dr = Drawing(W, H, "box inner lid artwork", layers=["art"])
    dr.rect(0, 0, W, H, "art", fill=SAND)
    dr.rect(0, 0, 6, H, "art", fill=NAVY)
    dr.text(153, 92, WELCOME, 12.5, "art", NAVY, align="center")
    dr.line(83, 108, 223, 108, "art", ORANGE, 1.2)
    dr.text(153, 130, "会员空间平台", 8, "art", NAVY, align="center")
    dr.text(153, 143, "第 001 号会员", 7, "art", NAVY, align="center")
    return dr


def build():
    sheet, trim1 = dieline_sheet()
    face, trim2 = face_sheet()
    lid = lid_art()
    inner = inner_lid_art()

    def save_svg(dr, name):
        with open(os.path.join(HERE, name), "w", encoding="utf-8") as fh:
            fh.write(dr.svg())

    save_svg(sheet, "box/dieline.svg")
    save_svg(face, "box/dieline-face.svg")
    save_svg(lid, "box/lid-face.svg")
    save_svg(inner, "box/inner-lid.svg")

    vec.render_pages([(sheet, trim1), (face, trim2)],
                     os.path.join(HERE, "press", "box-dieline.pdf"),
                     "gift box dieline 1:1 + face frame (CMYK)")
    lid.pdf(os.path.join(HERE, "press", "box-lid.pdf"), trim=(3, 3, 300, 220),
            title="box lid face (CMYK)", subject="300x220 lid, bleed 3 mm")
    inner.pdf(os.path.join(HERE, "press", "box-inner-lid.pdf"), trim=(3, 3, 300, 220),
              title="box inner lid (CMYK)", subject="welcome line, bleed 3 mm")
    return {"dieline": sheet, "face": face, "lid": lid, "inner": inner}


if __name__ == "__main__":
    info = build()
    print("box: wrote", ", ".join(sorted(info)))