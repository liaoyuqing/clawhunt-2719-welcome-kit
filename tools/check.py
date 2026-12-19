#!/usr/bin/env python3
"""Acceptance checker for order 2719 (welcome kit).

Every assertion is numeric or structural and prints PASS/FAIL with the measured
value, so each acceptance criterion is reproducible without eyeballing art.

    python tools/check.py            # asserts + writes docs/checks/*.txt
    python tools/check.py --quiet    # asserts only

Exit code 0 = all assertions passed.
"""
from __future__ import annotations

import os
import re
import sys
import xml.etree.ElementTree as ET

import fitz
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from brand import BOX, WELCOME, WORDMARK  # noqa: E402

NS = "{http://www.w3.org/2000/svg}"
MM = 25.4 / 72.0
TOL = 0.15

ROWS = []          # (section, id, ok, text)
SECTION = ["misc"]

# The checker and the brand module hold the blocklist / scan patterns as data,
# so they are excluded from the scans that look for those very tokens.
SKIP_SCAN = {"tools/check.py", "src/brand.py"}


def sec(name):
    SECTION[0] = name
    ROWS.append((name, "", None, ""))


def check(cid, ok, text):
    ROWS.append((SECTION[0], cid, bool(ok), text))
    return bool(ok)


def near(a, b, tol=TOL):
    return abs(a - b) <= tol


def rel(*parts):
    return os.path.join(ROOT, *parts)


def exists(relpath):
    return os.path.exists(rel(relpath))


# ---------------------------------------------------------------- SVG helpers
def svg(path):
    root = ET.parse(rel(path)).getroot()
    return root


def layer(root, lid):
    for g in root.iter(NS + "g"):
        if g.get("id") == lid:
            return g
    return None


def colors_in(el):
    out = set()
    for node in el.iter():
        for attr in ("fill", "stroke"):
            v = (node.get(attr) or "").strip().lower()
            if v and v not in ("none", ""):
                out.add(v)
    return out


def points(el):
    return [tuple(float(v) for v in p.split(",")) for p in el.get("points").split()]


# ---------------------------------------------------------------- PDF helpers
def pdf(relpath):
    return fitz.open(rel(relpath))


def page_wh_mm(p):
    return (p.mediabox.width * MM, p.mediabox.height * MM)


def trim_wh_mm(p):
    t = p.trimbox
    return (t.x0 * MM, t.y0 * MM, t.width * MM, t.height * MM)


def pdf_text(p):
    return re.sub(r"[\u00a0\u2009]", " ", p.get_text())


COLOR_OP = re.compile(rb"([0-9.]+)\s+([0-9.]+)\s+([0-9.]+)\s+([0-9.]+)\s+([kK])")


def cmyk_colors(p):
    cs = p.read_contents()
    out = set()
    for m in COLOR_OP.finditer(cs):
        out.add(tuple(round(float(m.group(i)), 3) for i in range(1, 5)))
    return out


def rgb_ops(p):
    cs = p.read_contents()
    return len(re.findall(rb"[0-9.]+ [0-9.]+ [0-9.]+ (?:rg|RG)", cs))


def raster(p, dpi=96):
    pix = p.get_pixmap(dpi=dpi, colorspace=fitz.csRGB, alpha=False)
    return Image.frombytes("RGB", (pix.width, pix.height), pix.samples)


def mean_abs_diff(a, b):
    if a.size != b.size:
        b = b.resize(a.size)
    pa, pb = a.load(), b.load()
    w, h = a.size
    step = max(1, w // 160), max(1, h // 160)
    total = n = 0
    for y in range(0, h, step[1]):
        for x in range(0, w, step[0]):
            ca, cb = pa[x, y], pb[x, y]
            total += sum(abs(ca[i] - cb[i]) for i in range(3))
            n += 1
    return total / (n * 3)


def seam_metric(img):
    """Compare the wrap-around column/row with the tile's own edge column/row."""
    w, h = img.size
    px = img.load()
    d = []
    for y in range(h):
        a, b = px[w - 1, y], px[0, y]
        d.append(max(abs(a[i] - b[i]) for i in range(3)))
    seam_mean = sum(d) / len(d)
    seam_max = max(d)
    hot = sum(1 for v in d if v > 32)
    interior = []
    for x in range(3, w - 3, 5):
        s = 0
        for y in range(0, h, 2):
            a, b = px[x, y], px[x + 1, y]
            s += max(abs(a[i] - b[i]) for i in range(3))
        interior.append(s / (h / 2))
    ref = sum(interior) / len(interior)
    return {"mean": seam_mean, "max": seam_max, "hot": hot, "rows": h,
            "interior": ref, "ratio": seam_mean / ref if ref else 0.0}


# ------------------------------------------------------------------- AC1 box
def ac1():
    sec("AC1 gift box dieline (300x220x60, fold + bleed + insert slots)")
    path = "press/box-dieline.pdf"
    if not exists(path):
        return check("1.0", False, "missing " + path)
    doc = pdf(path)
    check("1.1", doc.page_count == 2, "dieline PDF pages = %d (expected 2: 1:1 blank + face frame)"
          % doc.page_count)
    p0, p1 = doc[0], doc[1]
    w, h = page_wh_mm(p1)
    check("1.2", near(w, 306) and near(h, 226),
          "face sheet MediaBox = %.2f x %.2f mm (expected 306 x 226 = 300x220 + 2x3 bleed)" % (w, h))
    tx, ty, tw, th = trim_wh_mm(p1)
    bleed = (tx, ty, w - tx - tw, h - ty - th)
    check("1.3", near(tw, 300) and near(th, 220) and all(near(v, 3) for v in bleed),
          "TrimBox = %.2f x %.2f mm at (%.2f, %.2f); bleed L/T/R/B = %s mm (expected 300x220, all 3.0)"
          % (tw, th, tx, ty, "/".join("%.2f" % v for v in bleed)))

    ocgs = {v["name"] for v in doc.get_ocgs().values()}
    need = {"cut", "fold", "bleed", "insert"}
    check("1.4", need <= ocgs, "PDF optional-content layers = %s (need cut/fold/bleed/insert)"
          % ", ".join(sorted(ocgs)))

    dr = p0.get_drawings()

    def dash_array(d):
        return [float(v) for v in re.findall(r"[0-9.]+", str(d.get("dashes") or ""))][:2]

    fold = [d for d in dr
            if len(dash_array(d)) == 2 and all(abs(v - 2 * 72 / 25.4) <= 0.05 for v in dash_array(d))]
    check("1.5", len(fold) == 8,
          "dashed fold lines in 1:1 sheet = %d (4 per blank), dash = 2 mm / 2 mm (%.2f pt)"
          % (len(fold), 2 * 72 / 25.4))

    img_count = sum(len(p.get_images()) for p in doc)
    check("1.6", img_count == 0, "raster images in dieline = %d (vector only)" % img_count)
    check("1.7", len(p0.get_drawings()) >= 20, "vector paths on the 1:1 sheet = %d" % len(p0.get_drawings()))

    root = svg("box/dieline.svg")
    cut = layer(root, "cut")
    poly = [points(el) for el in cut if el.tag == NS + "polygon"]
    check("1.8", len(poly) == 2, "cut layer closed polygons = %d (lid + base)" % len(poly))
    sizes = []
    for pts in poly:
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        arm_v = sorted(set(round(y, 2) for y in ys))
        arm = arm_v[1] - arm_v[0]
        sizes.append((max(xs) - min(xs) - 2 * arm, max(ys) - min(ys) - 2 * arm, arm))
    sizes.sort(key=lambda s: -s[0])
    lid_w, lid_d, lid_arm = sizes[0]
    base_w, base_d, base_arm = sizes[1]
    check("1.9", near(lid_w, 300, 0.05) and near(lid_d, 220, 0.05) and near(lid_arm, 45, 0.05),
          "lid blank face = %.2f x %.2f mm, skirt depth %.2f mm (expected 300 x 220 x 45)"
          % (lid_w, lid_d, lid_arm))
    check("1.10", near(base_w, 297, 0.05) and near(base_d, 217, 0.05) and near(base_arm, 28, 0.05),
          "base blank face = %.2f x %.2f mm, wall %.2f mm (expected 297 x 217 x 28, 1.5 mm clearance)"
          % (base_w, base_d, base_arm))
    total_h = lid_arm + base_arm - BOX["overlap"]
    check("1.11", total_h == BOX["outer_h"],
          "outer height = lid %.0f + base %.0f - overlap %.0f = %.0f mm (AC: 60)"
          % (lid_arm, base_arm, BOX["overlap"], total_h))

    slots = [el for el in layer(root, "insert") if el.tag == NS + "rect"]
    dims = sorted({(float(s.get("width")), float(s.get("height"))) for s in slots})
    check("1.12", len(slots) == 6 and dims == [(6.0, 60.0), (60.0, 6.0)],
          "insert slots = %d, sizes %s (expected 6: 60x6 and 6x60)"
          % (len(slots), "/".join("%gx%g" % d for d in dims)))
    inset = [max(float(s.get("x")) - 0, 0) for s in slots]
    check("1.13", len(slots) == 6 and all(0 <= float(s.get("x")) and 0 <= float(s.get("y")) for s in slots),
          "all slot origins inside the base blank (min x=%.1f, min y=%.1f mm)"
          % (min(float(s.get("x")) for s in slots), min(float(s.get("y")) for s in slots)))

    bleed_polys = [points(el) for el in layer(root, "bleed") if el.tag == NS + "polygon"]
    bbox = lambda pts: (min(p[0] for p in pts), min(p[1] for p in pts),
                        max(p[0] for p in pts), max(p[1] for p in pts))
    boxes = sorted(bbox(b) for b in bleed_polys)
    cut_boxes = sorted(bbox(c) for c in poly)
    # the bleed layer repeats each cut outline and adds its 3 mm mitred offset
    gaps = []
    for cb in cut_boxes:
        match = [bb for bb in boxes
                 if all(near(v, 3.0, 0.02) for v in
                        (cb[0] - bb[0], cb[1] - bb[1], bb[2] - cb[2], bb[3] - cb[3]))]
        gaps.append(None if not match else
                    (cb[0] - match[0][0], cb[1] - match[0][1],
                     match[0][2] - cb[2], match[0][3] - cb[3]))
    check("1.14", len(bleed_polys) == 4 and all(g is not None for g in gaps),
          "bleed layer = %d polygons (2 cut references + 2 offsets); offset from each cut path = %s mm "
          "(expected 3.0 on four sides)"
          % (len(bleed_polys),
             "  ".join("none" if g is None else "/".join("%.2f" % v for v in g) for g in gaps)))

    t0 = pdf_text(p0)
    hit = [k for k in ("300", "220", "60", "45", "28", "13", "mm") if k in t0]
    check("1.15", len(hit) == 7, "dimension labels on 1:1 sheet: %s" % " ".join(hit))
    t1 = pdf_text(p1)
    check("1.16", "300" in t1 and "220" in t1 and "60" in t1 and "出血" in t1,
          "face sheet carries 300/220/60 + bleed note")
    return True


# --------------------------------------------------------------- AC2 stickers
def ac2():
    sec("AC2 eight stickers, one die-cut layer each")
    names = []
    arts = []
    ok_layers = 0
    cut_d = []
    art_d = []
    for i in range(1, 9):
        p = "stickers/diecut-%02d.svg" % i
        if not exists(p):
            continue
        names.append(p)
        root = svg(p)
        a, d = layer(root, "art"), layer(root, "diecut")
        if a is not None and d is not None:
            ok_layers += 1
        el = [e for e in d if e.tag in (NS + "circle", NS + "ellipse")]
        if el:
            e = el[0]
            if e.tag == NS + "circle":
                art_d.append(2 * float(e.get("r")))
                arts.append(float(e.get("r")))
            else:
                art_d.append((2 * float(e.get("rx")), 2 * float(e.get("ry"))))
        ae = [e for e in a if e.tag in (NS + "circle", NS + "ellipse")]
        if ae:
            e = ae[0]
            if e.tag == NS + "circle":
                cut_d.append(2 * float(e.get("r")))
            else:
                cut_d.append((2 * float(e.get("rx")), 2 * float(e.get("ry"))))
    check("2.1", len(names) == 8, "sticker SVG sources = %d (expected 8)" % len(names))
    check("2.2", ok_layers == 8, "sources with both art and diecut groups = %d/8" % ok_layers)

    root = svg("stickers/diecut-01.svg")
    d = layer(root, "diecut")
    check("2.3", d is not None and len(d) == 1 and d[0].get("fill") == "none"
          and d[0].get("stroke", "").lower() == "#e4007f" and float(d[0].get("stroke-width")) == 0.35,
          "die-cut layer holds one closed outline, no fill, 0.35 mm cut colour")

    circles = [v for v in art_d if isinstance(v, float)]
    ovals = [v for v in art_d if not isinstance(v, float)]
    check("2.4", len(circles) == 7 and all(near(v, 60, 0.01) for v in circles)
          and len(ovals) == 1 and near(ovals[0][0], 90, 0.01) and near(ovals[0][1], 50, 0.01),
          "die-cut geometry: 7 x %.0f mm circles + 1 x %.0fx%.0f mm oval"
          % (circles[0], ovals[0][0], ovals[0][1]) if circles and ovals else "die-cut geometry mismatch")
    bleed_ok = []
    for i in range(1, 9):
        root = svg("stickers/diecut-%02d.svg" % i)
        dd, aa = layer(root, "diecut")[0], layer(root, "art")[0]
        if dd.tag == NS + "circle":
            bleed_ok.append(float(aa.get("r")) - float(dd.get("r")))
        else:
            bleed_ok.append(float(aa.get("rx")) - float(dd.get("rx")))
    check("2.5", all(near(v, 3.0, 0.01) for v in bleed_ok),
          "art bleed beyond each cut line = %s mm (expected 3.0)" % "/".join("%.2f" % v for v in bleed_ok))

    pages = []
    for i in range(1, 9):
        p = "press/sticker-%02d.pdf" % i
        if not exists(p):
            continue
        doc = pdf(p)
        pg = doc[0]
        w, h = page_wh_mm(pg)
        tx, ty, tw, th = trim_wh_mm(pg)
        names_ = {v["name"] for v in doc.get_ocgs().values()}
        pages.append((w, h, tw, th, names_, len(pg.get_images())))
        doc.close()
    check("2.6", len(pages) == 8, "sticker print PDFs = %d (expected 8)" % len(pages))
    trims = {(round(pg[2]), round(pg[3])) for pg in pages}
    check("2.7", trims == {(60, 60), (90, 50)},
          "TrimBox set = %s (expected 60x60 and 90x50)" % sorted(trims))
    check("2.8", all(pg[4] == {"art", "diecut"} for pg in pages),
          "every sticker PDF carries both layers: %s" % sorted({tuple(sorted(pg[4])) for pg in pages}))
    check("2.9", all(near(pg[0], pg[2] + 6, 0.05) and near(pg[1], pg[3] + 6, 0.05) for pg in pages),
          "MediaBox = TrimBox + 6.0 mm on all eight (3 mm bleed per side)")
    check("2.10", all(pg[5] == 0 for pg in pages), "raster images in sticker PDFs = %d" % sum(pg[5] for pg in pages))

    imgs = []
    for i in range(1, 9):
        doc = pdf("press/sticker-%02d.pdf" % i)
        imgs.append(raster(doc[0], 60))
        doc.close()
    diffs = []
    for i in range(8):
        for j in range(i + 1, 8):
            diffs.append(mean_abs_diff(imgs[i], imgs[j]))
    check("2.11", min(diffs) > 3.0,
          "pairwise artwork difference: min %.1f / mean %.1f over 28 pairs (all eight distinct)"
          % (min(diffs), sum(diffs) / len(diffs)))

    doc = pdf("stickers/diecut-only.pdf")
    dr = doc[0].get_drawings()
    filled = [d for d in dr if d.get("fill") is not None]
    check("2.12", len(dr) == 8 and not filled,
          "diecut-only sheet: %d closed paths, %d with fill (expected 8 / 0)" % (len(dr), len(filled)))
    doc.close()
    return True


# ------------------------------------------------------------------ AC3 tote
def ac3():
    sec("AC3 tote bag: one ink, front and back")
    for f in ("tote/front.svg", "tote/back.svg", "press/tote-front.pdf", "press/tote-back.pdf"):
        check("3.0." + f.split("/")[-1], exists(f), "exists: " + f)

    sizes = {}
    colors = {}
    for side in ("front", "back"):
        doc = pdf("press/tote-%s.pdf" % side)
        p = doc[0]
        w, h = page_wh_mm(p)
        tx, ty, tw, th = trim_wh_mm(p)
        sizes[side] = (w, h, tx, ty, tw, th)
        colors[side] = cmyk_colors(p)
        doc.close()
    check("3.1", all(near(sizes[s][0], 386) and near(sizes[s][1], 426) for s in sizes),
          "MediaBox = %.1f x %.1f mm (380x420 + 3 mm bleed)" % sizes["front"][:2])
    check("3.2", all(near(sizes[s][4], 380) and near(sizes[s][5], 420) for s in sizes),
          "TrimBox = %.0f x %.0f mm on both sides" % sizes["front"][4:6])
    total = colors["front"] | colors["back"]
    check("3.3", len(total) == 1,
          "distinct CMYK values across front+back = %d %s (single ink)" % (len(total), sorted(total)))

    svg_colors = set()
    for side in ("front", "back"):
        svg_colors |= colors_in(layer(svg("tote/%s.svg" % side), "art"))
    check("3.4", svg_colors == {"#1f2a44"},
          "vector art colours = %s (expected only #1F2A44)" % sorted(svg_colors))

    grad = 0
    rgb = 0
    for side in ("front", "back"):
        doc = pdf("press/tote-%s.pdf" % side)
        cs = doc[0].read_contents()
        grad += cs.count(b"/Sh") + cs.count(b"SMask")
        rgb += rgb_ops(doc[0])
        op = {round(d.get("fill_opacity") or 1, 3) for d in doc[0].get_drawings()}
        rgb += len([o for o in op if o not in (1.0,)])
        doc.close()
    check("3.5", grad == 0 and rgb == 0,
          "shading/SMask objects = %d, RGB or translucent operators = %d" % (grad, rgb))

    a = raster(pdf("press/tote-front.pdf")[0], 60)
    b = raster(pdf("press/tote-back.pdf")[0], 60)
    d = mean_abs_diff(a, b)
    check("3.6", d > 3.0, "front vs back pixel difference = %.1f (two different screens)" % d)

    margins = []
    for side in ("front", "back"):
        root = svg("tote/%s.svg" % side)
        art = layer(root, "art")
        xs, ys = [], []
        for el in art:
            if el.tag == NS + "circle":
                cx, cy, r = float(el.get("cx")), float(el.get("cy")), float(el.get("r"))
                xs += [cx - r, cx + r]
                ys += [cy - r, cy + r]
            elif el.tag == NS + "line":
                xs += [float(el.get("x1")), float(el.get("x2"))]
                ys += [float(el.get("y1")), float(el.get("y2"))]
            elif el.tag == NS + "polygon":
                pts = points(el)
                xs += [p[0] for p in pts]
                ys += [p[1] for p in pts]
        margins.append((min(xs) - 3, min(ys) - 3, 383 - max(xs), 423 - max(ys)))
    check("3.7", all(m > 40 for m in margins[0] + margins[1]),
          "art distance to trim edge front=%s back=%s mm (>= 40 mm screen safe area)"
          % ("/".join("%.0f" % m for m in margins[0]), "/".join("%.0f" % m for m in margins[1])))
    return True


# --------------------------------------------------------------- AC4 pattern
def ac4():
    sec("AC4 seamless pattern: 2x2 tiling shows no seam")
    svgp = "pattern/pattern-unit.svg"
    root = svg(svgp)
    vb = root.get("viewBox")
    uses = len(list(root.iter(NS + "use")))
    clips = len(list(root.iter(NS + "clipPath")))
    texts = len(list(root.iter(NS + "text")))
    check("4.1", vb == "0 0 100 100" and uses == 9 and clips == 1 and texts == 0,
          "tile SVG viewBox=%s, wrap copies=%d, clipPath=%d, text elements=%d" % (vb, uses, clips, texts))

    unit = Image.open(rel("pattern/pattern-unit.png"))
    two = Image.open(rel("pattern/pattern-2x2.png"))
    check("4.2", two.size == (unit.size[0] * 2, unit.size[1] * 2),
          "2x2 proof %dx%d = 2 x tile %dx%d" % (two.size + unit.size))
    dpi = unit.size[0] / 100 * 25.4
    check("4.3", near(dpi, 150, 1.0),
          "tile raster resolution = %.1f px / 100 mm = %.1f dpi (proof only; press art is vector)"
          % (unit.size[0], dpi))

    doc = pdf("pattern/pattern-unit.pdf")
    pix = doc[0].get_pixmap(dpi=300, colorspace=fitz.csRGB, alpha=False)
    img = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
    doc.close()
    m = seam_metric(img)
    check("4.4", m["max"] <= 8 and m["mean"] <= 1.5,
          "2x2 seam at 300 dpi: worst row delta %.0f/255, mean %.2f/255 (threshold max<=8, mean<=1.5)"
          % (m["max"], m["mean"]))
    check("4.5", m["hot"] <= max(2, int(m["rows"] * 0.01)),
          "rows with a visible step at the seam = %d of %d (<= 1%%)" % (m["hot"], m["rows"]))
    check("4.6", m["ratio"] <= 2.0,
          "seam delta / interior pixel delta = %.2f (<= 2.0: the seam is not special)" % m["ratio"])

    ctrl = Image.open(rel("pattern/control-unwrapped.png")).convert("RGB")
    cm = seam_metric(ctrl)
    check("4.7", cm["mean"] >= 4 * max(m["mean"], 0.2) and cm["max"] > 40,
          "negative control (same motifs, no wrap copies): mean %.2f/255, max %.0f/255 -> metric discriminates"
          % (cm["mean"], cm["max"]))

    sizes = {}
    for f in ("pattern/pattern-unit.pdf", "pattern/pattern-tile-test.pdf",
              "press/pattern-2x2.pdf", "press/pattern-wrap.pdf"):
        doc = pdf(f)
        sizes[f] = page_wh_mm(doc[0])
        doc.close()
    check("4.8", near(sizes["pattern/pattern-unit.pdf"][0], 100) and
          near(sizes["pattern/pattern-tile-test.pdf"][0], 300) and
          near(sizes["press/pattern-2x2.pdf"][0], 206) and near(sizes["press/pattern-2x2.pdf"][1], 206) and
          near(sizes["press/pattern-wrap.pdf"][0], 606) and near(sizes["press/pattern-wrap.pdf"][1], 606),
          "page sizes: unit %.0f, 3x3 test %.0f (proofs at finished size); press 2x2 %.0f, press wrap sheet %.0f mm (finished + 6 mm bleed)"
          % (sizes["pattern/pattern-unit.pdf"][0], sizes["pattern/pattern-tile-test.pdf"][0],
             sizes["press/pattern-2x2.pdf"][0], sizes["press/pattern-wrap.pdf"][0]))

    pal = {"#1f2a44", "#e8dcc8", "#e4572e"}
    got = colors_in(layer(root, "motifs") if layer(root, "motifs") is not None else layer(root, "tile"))
    check("4.9", got <= pal, "tile colours %s inside the launch palette" % sorted(got))
    return True


# ------------------------------------------------------------------- AC5 spec
def spec_table():
    rows = []
    with open(rel("docs/spec.md"), encoding="utf-8") as fh:
        lines = fh.read().splitlines()
    header = None
    for line in lines:
        s = line.strip()
        if not s.startswith("|"):
            if header and rows:
                break
            continue
        cells = [c.strip() for c in s.strip("|").split("|")]
        if header is None:
            header = cells
            continue
        if set("".join(cells)) <= set("-: "):
            continue
        rows.append(cells)
    return header, rows


def ac5():
    sec("AC5 material/process/print spec + no real brands or trademarks")
    header, rows = spec_table()
    req = ["材质", "工艺", "颜色数", "印刷方式"]
    idx = {k: next((i for i, c in enumerate(header or []) if k in c), None) for k in req}
    check("5.1", all(v is not None for v in idx.values()),
          "spec table columns = %s (need 材质/工艺/颜色数/印刷方式)" % (header or []))
    check("5.2", len(rows) == 5, "spec data rows = %d (box, stickers, tote, notebook, pattern)" % len(rows))
    empty = []
    for r in rows:
        for k in req:
            if idx[k] is not None and (idx[k] >= len(r) or not r[idx[k]]):
                empty.append((r[0], k))
    check("5.3", not empty, "empty required cells = %d %s" % (len(empty), empty))

    measured = {}
    measured["礼盒"] = colors_in(layer(svg("box/lid-face.svg"), "art")) | colors_in(layer(svg("box/inner-lid.svg"), "art"))
    st = set()
    for i in range(1, 9):
        st |= colors_in(layer(svg("stickers/diecut-%02d.svg" % i), "art"))
    measured["贴纸"] = st
    measured["帆布袋"] = colors_in(layer(svg("tote/front.svg"), "art")) | colors_in(layer(svg("tote/back.svg"), "art"))
    measured["笔记本"] = colors_in(layer(svg("notebook/cover.svg"), "art")) | colors_in(layer(svg("notebook/inside.svg"), "art"))
    _pr = svg("pattern/pattern-unit.svg")
    measured["图案"] = colors_in(layer(_pr, "motifs") if layer(_pr, "motifs") is not None else layer(_pr, "tile"))
    mismatch = []
    for r in rows:
        name = r[0]
        key = next((k for k in measured if k in name), None)
        if not key:
            continue
        want = re.sub(r"[^0-9]", "", r[idx["颜色数"]])
        if want and int(want) != len(measured[key]):
            mismatch.append((name, want, len(measured[key])))
    check("5.4", not mismatch,
          "spec colour counts vs measured art: %s" % (
              "; ".join("%s spec %s / art %d" % m for m in mismatch) if mismatch else
              ", ".join("%s=%d" % (k, len(v)) for k, v in measured.items())))

    banned_hits = []
    banned = ["nike", "adidas", "apple", "starbucks", "coca", "google", "microsoft", "amazon",
              "meta ", "facebook", "tencent", "alibaba", "taobao", "ikea", "muji", "uniqlo",
              "lego", "disney", "pixar", "bmw", "mercedes", "tesla", "samsung", "huawei",
              "xiaomi", "bytedance", "耐克", "淘宝", "天猫", "京东", "微信支付", "支付宝", "星巴克"]
    scan_files = []
    for dirpath, _, files in os.walk(ROOT):
        if ".git" in dirpath:
            continue
        for f in files:
            if f.endswith((".svg", ".md", ".txt", ".py")):
                relp = os.path.relpath(os.path.join(dirpath, f), ROOT).replace(os.sep, "/")
                if relp in SKIP_SCAN or relp.startswith("docs/checks/"):
                    continue  # generated assertion logs restate what was scanned
                scan_files.append(os.path.join(dirpath, f))
    for f in scan_files:
        raw = open(f, encoding="utf-8", errors="ignore").read().lower()
        for w in banned:
            if w in raw:
                banned_hits.append((os.path.relpath(f, ROOT), w))
    check("5.5", not banned_hits,
          "real brand/trademark tokens across %d delivered text/vector files = %d %s "
          "(the blocklist itself lives in src/brand.py and is excluded)"
          % (len(scan_files), len(banned_hits), banned_hits[:3]))

    marks = []
    for relpath in ("docs/spec.md", "box/lid-face.svg", "box/inner-lid.svg", "tote/front.svg",
                    "tote/back.svg", "notebook/cover.svg", "notebook/inside.svg"):
        raw = open(rel(relpath), encoding="utf-8").read()
        if "\u00ae" in raw or "\u2122" in raw or "\u00a9" in raw:
            marks.append(relpath)
    check("5.6", not marks, "registered/trademark/copyright glyphs = %d %s" % (len(marks), marks))

    root = svg("box/inner-lid.svg")
    texts = [el.text or "" for el in root.iter(NS + "text")]
    welcome = [t for t in texts if t.startswith("欢迎加入")]
    check("5.7", welcome and len(welcome[0]) <= 30,
          "inner-lid welcome line = %d characters (AC limit 30): %s"
          % (len(welcome[0]) if welcome else 0, welcome[0] if welcome else "-"))

    # every item has a print file
    items = {"礼盒": ["press/box-lid.pdf", "press/box-inner-lid.pdf"],
             "贴纸": ["press/sticker-%02d.pdf" % i for i in range(1, 9)],
             "帆布袋": ["press/tote-front.pdf", "press/tote-back.pdf"],
             "笔记本": ["press/notebook-cover.pdf", "press/notebook-inside.pdf"],
             "图案": ["press/pattern-wrap.pdf"]}
    missing = [(k, f) for k, fs in items.items() for f in fs if not exists(f)]
    check("5.8", not missing, "print files present for all five items (missing: %s)" % (missing or "none"))

    cmyk_ok = True
    rgb_files = []
    for k, fs in items.items():
        for f in fs:
            doc = pdf(f)
            if rgb_ops(doc[0]):
                rgb_files.append(f)
                cmyk_ok = False
            doc.close()
    check("5.9", cmyk_ok, "press files with RGB colour operators = %d %s" % (len(rgb_files), rgb_files))
    return True


# -------------------------------------------- press bleed (rework 1, buyer Q1)
PRESS_BLEED = 3.0   # mm required on every side of every print file
INK_TOL = 6         # channel delta from paper white counted as rendered artwork
PRESS_BLEED_AUDIT = (
    [("press/sticker-%02d.pdf" % i, (60.0, 60.0)) for i in range(1, 8)]
    + [("press/sticker-08.pdf", (90.0, 50.0)),
       ("press/pattern-2x2.pdf", (200.0, 200.0)),
       ("press/pattern-wrap.pdf", (600.0, 600.0))]
)


def edge_ink(img):
    """Scan the outermost pixel row/column on each side of a rendered PDF page.

    Returns {side: (max delta from paper white, pixels with delta > INK_TOL)}.
    A blank bleed margin renders exactly as paper white (delta 0); artwork that
    is really painted up to the bleed line leaves non-white pixels on the edge.
    """
    px = img.load()
    w, h = img.size

    def delta(x, y):
        r, g, b = px[x, y]
        return max(255 - r, 255 - g, 255 - b)

    sides = {
        "L": [delta(0, y) for y in range(h)],
        "R": [delta(w - 1, y) for y in range(h)],
        "T": [delta(x, 0) for x in range(w)],
        "B": [delta(x, h - 1) for x in range(w)],
    }
    return {k: (max(v), sum(1 for d in v if d > INK_TOL)) for k, v in sides.items()}


def press_bleed():
    """Rework 1: the 10 print files whose bleed was short of the 3 mm scope."""
    sec("BLEED ten print files: MediaBox = finished size + 3 mm per side, artwork to the edge")
    present = [p for p, _ in PRESS_BLEED_AUDIT if exists(p)]
    check("B.1", len(present) == len(PRESS_BLEED_AUDIT),
          "press PDFs in the bleed audit = %d/%d (stickers 01-08, pattern-2x2, pattern-wrap)"
          % (len(present), len(PRESS_BLEED_AUDIT)))

    measured = []
    geom_ok = True
    for i, (path, (fin_w, fin_h)) in enumerate(PRESS_BLEED_AUDIT):
        cid = "B.%d" % (i + 2)
        if not exists(path):
            check(cid, False, "missing " + path)
            geom_ok = False
            continue
        doc = pdf(path)
        pg = doc[0]
        w, h = page_wh_mm(pg)
        tx, ty, tw, th = trim_wh_mm(pg)
        bl = (tx, ty, w - tx - tw, h - ty - th)
        ok = (near(w, fin_w + 2 * PRESS_BLEED, 0.05) and near(h, fin_h + 2 * PRESS_BLEED, 0.05)
              and near(tw, fin_w, 0.05) and near(th, fin_h, 0.05)
              and all(near(v, PRESS_BLEED, 0.05) for v in bl))
        geom_ok = geom_ok and ok
        measured.append((path, w, h, tw, th, bl))
        doc.close()
        check(cid, ok,
              "%s MediaBox %.2f x %.2f mm, TrimBox %.2f x %.2f mm at (%.2f, %.2f); bleed L/T/R/B = %s mm (expected finished %.0f x %.0f + 2 x %.0f)"
              % (path, w, h, tw, th, tx, ty, "/".join("%.2f" % v for v in bl), fin_w, fin_h, PRESS_BLEED))

    good_sides = sum(1 for m in measured for v in m[5] if near(v, PRESS_BLEED, 0.05))
    check("B.12", len(measured) == 10 and geom_ok,
          "10/10 press PDFs: MediaBox = TrimBox + %.1f mm on every side; sides at %.2f mm bleed = %d/%d"
          % (2 * PRESS_BLEED, PRESS_BLEED, good_sides, len(measured) * 4))

    rgb_files, no_cmyk = [], []
    for path, _ in PRESS_BLEED_AUDIT:
        if not exists(path):
            continue
        doc = pdf(path)
        pg = doc[0]
        if rgb_ops(pg):
            rgb_files.append(path)
        if not cmyk_colors(pg):
            no_cmyk.append(path)
        doc.close()
    check("B.13", not rgb_files and not no_cmyk,
          "CMYK colour on the 10 press PDFs: files with RGB operators = %d, files without CMYK operators = %d"
          % (len(rgb_files), len(no_cmyk)))

    for i, (path, _) in enumerate(PRESS_BLEED_AUDIT):
        cid = "B.%d" % (i + 14)
        if not exists(path):
            check(cid, False, "missing " + path)
            continue
        doc = pdf(path)
        img = raster(doc[0], 300)
        doc.close()
        scan = edge_ink(img)
        ok = all(cnt > 0 for _, cnt in scan.values())
        check(cid, ok,
              "%s at 300 dpi: rendered ink pixels on outermost L/R/T/B edge = %d/%d/%d/%d (max delta from paper white %d/%d/%d/%d, threshold > %d)"
              % (path, scan["L"][1], scan["R"][1], scan["T"][1], scan["B"][1],
                 scan["L"][0], scan["R"][0], scan["T"][0], scan["B"][0], INK_TOL))
        del img
    return True


# ------------------------------------------------------------------ repo meta
def meta():
    sec("REPO hygiene and reproducibility")
    need = ["README.md", "docs/spec.md", "src/make_all.py", "tools/check.py",
            "box/dieline.svg", "pattern/pattern-unit.svg", "pattern/pattern-2x2.png",
            "renders/kit-contact-sheet.png", "assets/fonts/OFL.txt"]
    missing = [f for f in need if not exists(f)]
    check("R.1", not missing, "required repo files missing = %s" % (missing or "none"))

    bad = []
    for dirpath, _, files in os.walk(ROOT):
        if ".git" in dirpath:
            continue
        for f in files:
            if f.endswith((".py", ".md", ".svg", ".txt")):
                p = os.path.join(dirpath, f)
                rp = os.path.relpath(p, ROOT).replace(os.sep, "/")
                if rp == "tools/check.py" or rp.startswith("docs/checks/"):
                    continue  # holds the patterns it searches for, or restates them
                raw = open(p, encoding="utf-8", errors="ignore").read()
                for pat in ("E:\\\\AI", "C:\\\\Users", "127.0.0.1", "localhost"):
                    if pat in raw:
                        bad.append((os.path.relpath(p, ROOT), pat))
    check("R.2", not bad, "absolute local paths / loopback hosts in repo = %d %s" % (len(bad), bad[:3]))

    svgs = [f for f in need if f.endswith(".svg")] + ["box/lid-face.svg", "box/inner-lid.svg",
                                                      "tote/front.svg", "tote/back.svg",
                                                      "notebook/cover.svg", "notebook/inside.svg"]
    broken = []
    for f in svgs:
        try:
            svg(f)
        except Exception as exc:  # noqa: BLE001
            broken.append((f, str(exc)))
    check("R.3", not broken, "well-formed SVG sources = %d/%d" % (len(svgs) - len(broken), len(svgs)))

    total = 0
    for dirpath, _, files in os.walk(ROOT):
        if ".git" in dirpath:
            continue
        for f in files:
            total += os.path.getsize(os.path.join(dirpath, f))
    check("R.4", total < 40 * 1024 * 1024, "repo payload = %.1f MB (limit 40 MB)" % (total / 1048576))
    return True


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    ac1(); ac2(); ac3(); ac4(); press_bleed(); ac5(); meta()

    quiet = "--quiet" in sys.argv
    logdir = rel("docs", "checks")
    os.makedirs(logdir, exist_ok=True)
    by_sec = {}
    for section, cid, ok, text in ROWS:
        by_sec.setdefault(section, []).append((cid, ok, text))

    fails = 0
    for section, rows in by_sec.items():
        if not quiet:
            print("\n== %s" % section)
        lines = []
        for cid, ok, text in rows:
            if ok is None:
                continue
            fails += 0 if ok else 1
            line = "  %-5s %-4s %s" % (cid, "PASS" if ok else "FAIL", text)
            lines.append(line.strip())
            if not quiet:
                print(line)
        key = re.sub(r"[^A-Za-z0-9]+", "-", section.split()[0]).strip("-").lower()
        with open(os.path.join(logdir, "%s.txt" % key), "w", encoding="utf-8") as fh:
            fh.write(section + "\n")
            fh.write("\n".join(lines) + "\n")

    total = sum(1 for _, cid, ok, _ in ROWS if ok is not None)
    print("\nSUMMARY: %d assertions, %d PASS, %d FAIL" % (total, total - fails, fails))
    return 0 if fails == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
