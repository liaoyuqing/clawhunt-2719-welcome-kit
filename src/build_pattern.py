"""Seamless pattern: SVG source, vector CMYK tile, seam proofs and two press sheets.

The press sheets (press/pattern-2x2.pdf and press/pattern-wrap.pdf) carry 3 mm
of pattern on every side beyond the finished size: the tile origin is shifted
by the bleed so the TrimBox shows exactly the finished 2x2 / 6x6 tiling and the
surrounding bleed band continues the same periodic pattern.
"""
from __future__ import annotations

import os

from PIL import Image

import vec
from brand import PALETTE
from pattern_model import MOTIFS, TILE, copies
from vec import Drawing

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NAVY, SAND, ORANGE = PALETTE["navy"], PALETTE["sand"], PALETTE["orange"]
BLEED = 3.0       # mm of pattern on every side of the two press sheets

STYLE = {
    "navy": ("#1F2A44", 1.0),
    "sand": ("#E8DCC8", 1.0),
    "orange": ("#E4572E", 1.0),
}


def _emit_svg_motif(m, ox, oy):
    kind = m[0]
    g = m[1]
    stroke, width = STYLE[m[2]]
    if kind == "line":
        x1, y1, x2, y2 = g
        return ('<line x1="%.2f" y1="%.2f" x2="%.2f" y2="%.2f" stroke="%s" stroke-width="%.2f"/>'
                % (x1 + ox, y1 + oy, x2 + ox, y2 + oy, stroke, m[3]))
    if kind in ("ring", "disc"):
        cx, cy, r = g
        if kind == "ring":
            return ('<circle cx="%.2f" cy="%.2f" r="%.2f" fill="none" stroke="%s" stroke-width="%.2f"/>'
                    % (cx + ox, cy + oy, r, stroke, m[3]))
        return '<circle cx="%.2f" cy="%.2f" r="%.2f" fill="%s"/>' % (cx + ox, cy + oy, r, stroke)
    if kind == "diamond":
        cx, cy, r = g
        pts = " ".join("%.2f,%.2f" % (cx + ox + dx, cy + oy + dy)
                       for dx, dy in ((0, -r), (r, 0), (0, r), (-r, 0)))
        return '<polygon points="%s" fill="%s"/>' % (pts, stroke)
    raise ValueError(kind)


def tile_svg(path, wraps=True):
    body = []
    if wraps:
        for m, dx, dy in copies():
            body.append(_emit_svg_motif(m, dx, dy))
    else:
        for m, dx, dy in copies(wrap=False):
            body.append(_emit_svg_motif(m, dx, dy))
    if wraps:
        inner = ('<defs><g id="motifs">%s</g>'
                 '<clipPath id="tile-clip"><rect x="0" y="0" width="100" height="100"/></clipPath></defs>'
                 % "".join(body))
        uses = "".join('<use xlink:href="#motifs" x="%d" y="%d"/>' % (dx, dy)
                       for dx in (-100, 0, 100) for dy in (-100, 0, 100))
        doc = ('<?xml version="1.0" encoding="UTF-8"?>'
               '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink"'
               ' width="100mm" height="100mm" viewBox="0 0 100 100">'
               '<title>seamless pattern tile 100x100 mm</title>'
               '<desc>Nine wrap copies of the motif group, clipped to the tile.</desc>'
               '%s<g id="tile" clip-path="url(#tile-clip)">%s</g></svg>' % (inner, uses))
    else:
        doc = ('<?xml version="1.0" encoding="UTF-8"?>'
               '<svg xmlns="http://www.w3.org/2000/svg" width="100mm" height="100mm" viewBox="0 0 100 100">'
               '<title>control: pattern drawn without wrap copies</title>'
               '<g id="tile">%s</g></svg>' % "".join(body))
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(doc)


def tile_drawing(wraps=True, size=TILE, bleed=0.0):
    """Pattern of finished size `size`; the page adds `bleed` mm on every side."""
    dr = Drawing(size + 2 * bleed, size + 2 * bleed, "pattern tile %.0fmm" % size, layers=["art"])
    reps = []
    if wraps:
        n = int(round(size / TILE))
        for i in range(-1, n + 1):
            for j in range(-1, n + 1):
                reps.append((i * TILE + bleed, j * TILE + bleed))
    else:
        reps.append((0.0, 0.0))
    for m, _, _ in copies(wrap=False):
        for ox, oy in reps:
            kind = m[0]
            g = m[1]
            color = STYLE[m[2]][0]
            if kind == "line":
                dr.line(g[0] + ox, g[1] + oy, g[2] + ox, g[3] + oy, "art", color, m[3])
            elif kind == "ring":
                dr.circle(g[0] + ox, g[1] + oy, g[2], "art", stroke=color, width=m[3])
            elif kind == "disc":
                dr.circle(g[0] + ox, g[1] + oy, g[2], "art", fill=color)
            elif kind == "diamond":
                cx, cy, r = g
                dr.poly([(cx + ox, cy + oy - r), (cx + ox + r, cy + oy),
                         (cx + ox, cy + oy + r), (cx + ox - r, cy + oy)],
                        "art", fill=color, closed=True)
    return dr


def png_from_pdf(pdf_path, dpi, out_path):
    import fitz
    doc = fitz.open(pdf_path)
    pix = doc[0].get_pixmap(dpi=dpi, colorspace=fitz.csRGB, alpha=False)
    pix.save(out_path)
    doc.close()


def tile_2x2(src_png, out_path, cols=2, rows=2):
    img = Image.open(src_png).convert("RGB")
    w, h = img.size
    out = Image.new("RGB", (w * cols, h * rows))
    for i in range(cols):
        for j in range(rows):
            out.paste(img, (i * w, j * h))
    out.save(out_path)


def build():
    tile_svg(os.path.join(HERE, "pattern", "pattern-unit.svg"), wraps=True)
    tile_svg(os.path.join(HERE, "pattern", "control-unwrapped.svg"), wraps=False)

    draw = tile_drawing(wraps=True, size=TILE)
    draw.pdf(os.path.join(HERE, "pattern", "pattern-unit.pdf"), trim=(0, 0, TILE, TILE),
             title="seamless pattern tile 100x100 mm (CMYK)")

    tile_drawing(wraps=True, size=TILE * 2, bleed=BLEED).pdf(
        os.path.join(HERE, "press", "pattern-2x2.pdf"),
        trim=(BLEED, BLEED, 200, 200),
        title="seamless pattern 2x2 (200x200 mm + 3 mm bleed, CMYK)")
    tile_drawing(wraps=True, size=TILE * 3).pdf(
        os.path.join(HERE, "pattern", "pattern-tile-test.pdf"), trim=(0, 0, 300, 300),
        title="seamless pattern 3x3 tile test (300x300 mm, CMYK)")
    tile_drawing(wraps=True, size=TILE * 6, bleed=BLEED).pdf(
        os.path.join(HERE, "press", "pattern-wrap.pdf"),
        trim=(BLEED, BLEED, 600, 600),
        title="wrapping paper sheet 600x600 mm + 3 mm bleed, 6x6 tiles (CMYK)")

    # render the 100 mm tile at 300 dpi for the seam metric; 150 dpi for the proofs
    png_from_pdf(os.path.join(HERE, "pattern", "pattern-unit.pdf"), 150,
                 os.path.join(HERE, "pattern", "pattern-unit.png"))
    tile_2x2(os.path.join(HERE, "pattern", "pattern-unit.png"),
             os.path.join(HERE, "pattern", "pattern-2x2.png"))
    # negative control: the same motifs drawn without the wrap copies
    tile_drawing(wraps=False, size=TILE).pdf(
        os.path.join(HERE, "pattern", "control-unwrapped.pdf"), trim=(0, 0, TILE, TILE),
        title="control: unwrapped pattern tile (not a deliverable)")
    png_from_pdf(os.path.join(HERE, "pattern", "control-unwrapped.pdf"), 150,
                 os.path.join(HERE, "pattern", "control-unwrapped.png"))
    return True


if __name__ == "__main__":
    build()
    print("pattern: unit svg/pdf, 2x2 png, 3x3 pdf, wrap sheet, control")
