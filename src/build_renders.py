"""Flat proofs (PNG) rendered from the press PDFs, plus a kit contact sheet."""
from __future__ import annotations

import os

import fitz
from PIL import Image, ImageDraw, ImageFont

import vec
from brand import FONT_BOLD, FONT_REG, PALETTE

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NAVY, SAND, ORANGE, WHITE = PALETTE["navy"], PALETTE["sand"], PALETTE["orange"], PALETTE["white"]

JOBS = [
    ("press/box-lid.pdf", "renders/box-lid.png", 200),
    ("press/box-inner-lid.pdf", "renders/box-inner-lid.png", 200),
    ("press/tote-front.pdf", "renders/tote-front.png", 150),
    ("press/tote-back.pdf", "renders/tote-back.png", 150),
    ("press/notebook-cover.pdf", "renders/notebook-cover.png", 200),
    ("press/notebook-inside.pdf", "renders/notebook-inside.png", 200),
    ("pattern/pattern-tile-test.pdf", "renders/pattern-tile-test.png", 120),
]


def render_one(src, dst, dpi):
    doc = fitz.open(os.path.join(HERE, src))
    pix = doc[0].get_pixmap(dpi=dpi, colorspace=fitz.csRGB, alpha=False)
    pix.save(os.path.join(HERE, dst))
    doc.close()
    return Image.open(os.path.join(HERE, dst)).convert("RGB")


def sticker_sheet():
    imgs = []
    for i in range(1, 9):
        doc = fitz.open(os.path.join(HERE, "press", "sticker-%02d.pdf" % i))
        pix = doc[0].get_pixmap(dpi=200, colorspace=fitz.csRGB, alpha=False)
        path = os.path.join(HERE, "renders", "sticker-%02d.png" % i)
        pix.save(path)
        doc.close()
        imgs.append(Image.open(path).convert("RGB"))
    cell_w = max(i.width for i in imgs) + 40
    cell_h = max(i.height for i in imgs) + 40
    sheet = Image.new("RGB", (cell_w * 4 + 40, cell_h * 2 + 40), WHITE)
    for idx, im in enumerate(imgs):
        x = 40 + (idx % 4) * cell_w
        y = 40 + (idx // 4) * cell_h
        sheet.paste(im, (x + (cell_w - im.width) // 2, y + (cell_h - im.height) // 2))
    sheet.save(os.path.join(HERE, "renders", "sticker-sheet.png"))
    return sheet


def contact_sheet(panels):
    W, H = 2200, 1500
    sheet = Image.new("RGB", (W, H), SAND)
    dr = ImageDraw.Draw(sheet)
    title = ImageFont.truetype(FONT_BOLD, 54)
    label = ImageFont.truetype(FONT_REG, 30)
    dr.text((70, 50), "会员空间平台 · 新会员欢迎礼盒", font=title, fill=NAVY)
    dr.text((70, 120), "平面版式效果图（由 press/ 印刷文件直接渲染，非 3D 实拍）", font=label, fill=NAVY)
    boxes = [(70, 200, 900, 830), (960, 200, 2130, 830), (70, 890, 1000, 1430), (1060, 890, 2130, 1430)]
    captions = ["礼盒盖面 300×220 mm", "8 枚模切贴纸（60 mm 圆 / 90×50 mm 椭圆）",
                "帆布袋正面 380×420 mm（单色丝印）", "A5 笔记本封面 / 扉页与无缝图案"]
    for (box, im, cap) in zip(boxes, panels, captions):
        x0, y0, x1, y1 = box
        dr.rectangle([x0 - 2, y0 - 2, x1 + 2, y1 + 2], outline=NAVY, width=2)
        scale = min((x1 - x0) / im.width, (y1 - y0 - 44) / im.height)
        im2 = im.resize((int(im.width * scale), int(im.height * scale)), Image.LANCZOS)
        sheet.paste(im2, (x0 + ((x1 - x0) - im2.width) // 2, y0 + 8))
        dr.text((x0 + 10, y1 - 34), cap, font=label, fill=NAVY)
    sheet.save(os.path.join(HERE, "renders", "kit-contact-sheet.png"))
    return sheet


def build():
    for src, dst, dpi in JOBS:
        render_one(src, dst, dpi)
    sheet = sticker_sheet()
    lid = Image.open(os.path.join(HERE, "renders", "box-lid.png")).convert("RGB")
    tote = Image.open(os.path.join(HERE, "renders", "tote-front.png")).convert("RGB")
    book = Image.open(os.path.join(HERE, "renders", "notebook-inside.png")).convert("RGB")
    contact_sheet([lid, sheet, tote, book])
    return True


if __name__ == "__main__":
    build()
    print("renders: proofs + contact sheet")
