"""Small layered vector model with two backends: SVG source and CMYK PDF.

Coordinates are millimetres with the origin at the top-left corner (SVG style);
the PDF backend flips Y. Every item belongs to a named layer, and the PDF
backend emits a real optional-content group (OCG) per layer, so a printer can
toggle "cut" / "fold" / "bleed" / "insert" / "diecut" independently.
"""
from __future__ import annotations

import fitz

from brand import CMYK, FONT_BOLD, FONT_REG

MM = 72.0 / 25.4  # points per millimetre


def num(v: float) -> str:
    return ("%.2f" % v).rstrip("0").rstrip(".")


class Item:
    __slots__ = ("kind", "layer", "a")

    def __init__(self, kind: str, layer: str, **a):
        self.kind = kind
        self.layer = layer
        self.a = a


class Drawing:
    def __init__(self, w: float, h: float, title: str, layers: list[str] | None = None):
        self.w = w
        self.h = h
        self.title = title
        self.layers = layers or ["bleed", "art", "cut", "fold", "crease", "insert", "diecut", "annot"]
        self.items: list[Item] = []

    # -- primitives ---------------------------------------------------------
    def circle(self, cx, cy, r, layer, stroke=None, fill=None, width=0.3, dash=None):
        self.items.append(Item("circle", layer, cx=cx, cy=cy, r=r, stroke=stroke,
                               fill=fill, width=width, dash=dash))

    def oval(self, cx, cy, rx, ry, layer, stroke=None, fill=None, width=0.3, dash=None):
        self.items.append(Item("oval", layer, cx=cx, cy=cy, rx=rx, ry=ry, stroke=stroke,
                               fill=fill, width=width, dash=dash))

    def rect(self, x, y, w, h, layer, stroke=None, fill=None, width=0.3, dash=None):
        self.items.append(Item("rect", layer, x=x, y=y, w=w, h=h, stroke=stroke,
                               fill=fill, width=width, dash=dash))

    def line(self, x1, y1, x2, y2, layer, stroke="#000000", width=0.3, dash=None):
        self.items.append(Item("line", layer, x1=x1, y1=y1, x2=x2, y2=y2,
                               stroke=stroke, width=width, dash=dash))

    def poly(self, pts, layer, stroke=None, fill=None, width=0.3, dash=None, closed=False):
        self.items.append(Item("poly", layer, pts=pts, stroke=stroke, fill=fill,
                               width=width, dash=dash, closed=closed))

    def path(self, d, layer, stroke=None, fill=None, width=0.3, dash=None, bbox=None):
        self.items.append(Item("path", layer, d=d, stroke=stroke, fill=fill,
                               width=width, dash=dash, bbox=bbox))

    def text(self, x, y, s, size, layer, color="#000000", align="left", bold=False):
        self.items.append(Item("text", layer, x=x, y=y, s=s, size=size, color=color,
                               align=align, bold=bold))

    # -- measurement --------------------------------------------------------
    def text_width(self, s, size, bold=False):
        f = fitz.Font(fontfile=FONT_BOLD if bold else FONT_REG)
        return f.text_length(s, fontsize=size * MM) / MM  # mm

    # -- SVG ----------------------------------------------------------------
    def svg(self, extra_defs: str = "", extra_body: str = "") -> str:
        out = [
            '<?xml version="1.0" encoding="UTF-8"?>',
            '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink"'
            ' width="%smm" height="%smm" viewBox="0 0 %s %s">'
            % (num(self.w), num(self.h), num(self.w), num(self.h)),
            "<title>%s</title>" % self.title,
            '<desc>Vector source, millimetre units. Layers: %s.</desc>'
            % ", ".join(sorted({i.layer for i in self.items})),
            "<defs>%s</defs>" % extra_defs,
            '<g id="page" fill="none" stroke-linecap="round" stroke-linejoin="round"'
            ' font-family="Noto Sans SC, Source Han Sans SC, sans-serif">',
        ]
        for layer in self.layers:
            items = [i for i in self.items if i.layer == layer]
            if not items:
                continue
            out.append('<g id="%s">' % layer)
            for it in items:
                out.append(self._svg_item(it))
            out.append("</g>")
        out.append(extra_body)
        out.append("</g></svg>")
        return "\n".join(x for x in out if x)

    def _svg_item(self, it: Item) -> str:
        a = it.a
        style = []
        if a.get("fill"):
            style.append('fill="%s"' % a["fill"])
        else:
            style.append('fill="none"')
        if a.get("stroke"):
            style.append('stroke="%s"' % a["stroke"])
            style.append('stroke-width="%s"' % num(a.get("width", 0.3)))
        else:
            style.append('stroke="none"')
        if a.get("dash"):
            style.append('stroke-dasharray="%s"' % a["dash"])
        st = " ".join(style)
        if it.kind == "circle":
            return '<circle cx="%s" cy="%s" r="%s" %s/>' % (num(a["cx"]), num(a["cy"]), num(a["r"]), st)
        if it.kind == "oval":
            return '<ellipse cx="%s" cy="%s" rx="%s" ry="%s" %s/>' % (
                num(a["cx"]), num(a["cy"]), num(a["rx"]), num(a["ry"]), st)
        if it.kind == "rect":
            return '<rect x="%s" y="%s" width="%s" height="%s" %s/>' % (
                num(a["x"]), num(a["y"]), num(a["w"]), num(a["h"]), st)
        if it.kind == "line":
            return '<line x1="%s" y1="%s" x2="%s" y2="%s" %s/>' % (
                num(a["x1"]), num(a["y1"]), num(a["x2"]), num(a["y2"]), st)
        if it.kind == "poly":
            pts = " ".join("%s,%s" % (num(x), num(y)) for x, y in a["pts"])
            tag = "polygon" if a.get("closed") else "polyline"
            return '<%s points="%s" %s/>' % (tag, pts, st)
        if it.kind == "path":
            return '<path d="%s" %s/>' % (a["d"], st)
        if it.kind == "text":
            anchor = {"left": "start", "center": "middle", "right": "end"}[a.get("align", "left")]
            weight = ' font-weight="700"' if a.get("bold") else ""
            return ('<text x="%s" y="%s" font-size="%s" fill="%s" text-anchor="%s"%s'
                    ' xml:space="preserve">%s</text>' % (
                        num(a["x"]), num(a["y"]), num(a["size"]), a["color"], anchor, weight, a["s"]))
        return ""

    # -- PDF ----------------------------------------------------------------
    def page_into(self, doc, page, trim: tuple | None = None) -> dict:
        """Draw this Drawing onto an existing page; return the layer -> OCG map."""
        ocgs = {}
        for layer in self.layers:
            if any(i.layer == layer for i in self.items):
                ocgs[layer] = doc.add_ocg(layer, on=True)

        def oc(layer):
            return ocgs.get(layer, 0)

        for it in self.items:
            self._pdf_item(page, it, oc(it.layer))

        if trim:
            x, y, w, h = trim
            if not (x < 0.01 and y < 0.01 and abs(w - self.w) < 0.01 and abs(h - self.h) < 0.01):
                page.set_trimbox(fitz.Rect(x * MM, y * MM, (x + w) * MM, (y + h) * MM))
        return ocgs

    def _pdf_item(self, page, it: Item, oc):
        a = it.a
        stroke = CMYK.get(a.get("stroke") or "", None)
        fill = CMYK.get(a.get("fill") or "", None)
        width = a.get("width", 0.3) * MM
        dash = None
        if a.get("dash"):
            parts = [float(v) for v in str(a["dash"]).replace(",", " ").split()]
            dash = "[%s] 0" % " ".join("%.2f" % (p * MM) for p in parts)
        if it.kind == "circle":
            page.draw_circle(fitz.Point(a["cx"] * MM, a["cy"] * MM), a["r"] * MM,
                             color=stroke, fill=fill, width=width, dashes=dash, oc=oc)
        elif it.kind == "oval":
            page.draw_oval(fitz.Rect((a["cx"] - a["rx"]) * MM, (a["cy"] - a["ry"]) * MM,
                                     (a["cx"] + a["rx"]) * MM, (a["cy"] + a["ry"]) * MM),
                           color=stroke, fill=fill, width=width, dashes=dash, oc=oc)
        elif it.kind == "rect":
            page.draw_rect(fitz.Rect(a["x"] * MM, a["y"] * MM,
                                     (a["x"] + a["w"]) * MM, (a["y"] + a["h"]) * MM),
                           color=stroke, fill=fill, width=width, dashes=dash, oc=oc)
        elif it.kind == "line":
            page.draw_line(fitz.Point(a["x1"] * MM, a["y1"] * MM),
                           fitz.Point(a["x2"] * MM, a["y2"] * MM),
                           color=stroke, width=width, dashes=dash, oc=oc)
        elif it.kind == "poly":
            pts = [fitz.Point(x * MM, y * MM) for x, y in a["pts"]]
            page.draw_polyline(pts, color=stroke, fill=fill, width=width, dashes=dash,
                               closePath=a.get("closed", False), oc=oc)
        elif it.kind == "text":
            f = fitz.Font(fontfile=FONT_BOLD if a.get("bold") else FONT_REG)
            size = a["size"] * MM
            w = f.text_length(a["s"], fontsize=size)
            x = a["x"] * MM
            if a.get("align") == "center":
                x -= w / 2
            elif a.get("align") == "right":
                x -= w
            page.insert_text(fitz.Point(x, a["y"] * MM), a["s"],
                             fontname="noto-bold" if a.get("bold") else "noto",
                             fontfile=FONT_BOLD if a.get("bold") else FONT_REG,
                             fontsize=size, color=CMYK.get(a["color"], (0, 0, 0, 1)),
                             oc=oc)

    def pdf(self, path: str, trim: tuple | None = None, title: str | None = None,
            subject: str = "", fixed_date: str = "D:20260101000000Z") -> None:
        render_pages([(self, trim)], path, title or self.title, subject, fixed_date)


def _meta(doc, title, subject, date):
    doc.set_metadata({
        "title": title,
        "author": "ClawForge",
        "subject": subject,
        "creator": "vec.py (2719 welcome kit)",
        "producer": "PyMuPDF",
        "creationDate": date,
        "modDate": date,
    })


def render_pages(pages, path: str, title: str, subject: str = "",
                 fixed_date: str = "D:20260101000000Z") -> None:
    """Render [(Drawing, trim_or_None), ...] as one multi-page PDF with OCG layers."""
    doc = fitz.open()
    for drawing, trim in pages:
        page = doc.new_page(width=drawing.w * MM, height=drawing.h * MM)
        drawing.page_into(doc, page, trim)
    _meta(doc, title, subject, fixed_date)
    try:
        doc.subset_fonts(verbose=False)
    except Exception:
        pass
    doc.save(path, garbage=4, deflate=True, clean=True)
    doc.close()


def art_bbox(items):
    """Axis-aligned bbox (mm) of the drawn content of every non-annotation item."""
    xs, ys = [], []
    for it in items:
        a = it.a
        if it.kind == "circle":
            xs += [a["cx"] - a["r"], a["cx"] + a["r"]]
            ys += [a["cy"] - a["r"], a["cy"] + a["r"]]
        elif it.kind == "oval":
            xs += [a["cx"] - a["rx"], a["cx"] + a["rx"]]
            ys += [a["cy"] - a["ry"], a["cy"] + a["ry"]]
        elif it.kind == "rect":
            xs += [a["x"], a["x"] + a["w"]]
            ys += [a["y"], a["y"] + a["h"]]
        elif it.kind == "line":
            xs += [a["x1"], a["x2"]]
            ys += [a["y1"], a["y2"]]
        elif it.kind == "poly":
            xs += [p[0] for p in a["pts"]]
            ys += [p[1] for p in a["pts"]]
    return (min(xs), min(ys), max(xs), max(ys)) if xs else None