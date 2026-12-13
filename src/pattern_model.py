"""Seamless pattern model, shared by the SVG source, the CMYK tile and the proofs.

Every motif is drawn nine times at offsets (-100, 0, +100) mm on both axes and
clipped to the 100 x 100 mm tile, so an element that crosses one edge continues
on the opposite edge. That wrap is what makes a 2x2 paste seamless; the
"control" variant below deliberately drops the wrap copies.
"""
from __future__ import annotations

TILE = 100.0

# kind, geometry, colour, width
MOTIFS = [
    ("line", (0, 0, 100, 100), "navy", 0.55),
    ("line", (100, 0, 0, 100), "navy", 0.55),
    ("ring", (50, 50, 16.0), "sand", 2.2),
    ("ring", (50, 50, 10.5), "navy", 0.7),
    ("disc", (50, 50, 4.6), "navy", 0),
    ("ring", (25, 25, 10.0), "navy", 0.9),
    ("disc", (25, 25, 4.4), "orange", 0),
    ("ring", (75, 75, 10.0), "navy", 0.9),
    ("disc", (75, 75, 4.4), "orange", 0),
    ("ring", (75, 25, 13.0), "orange", 1.0),
    ("disc", (75, 25, 3.0), "navy", 0),
    ("ring", (25, 75, 13.0), "orange", 1.0),
    ("disc", (25, 75, 3.0), "navy", 0),
    ("disc", (50, 0, 2.8), "navy", 0),
    ("disc", (50, 100, 2.8), "navy", 0),
    ("disc", (0, 50, 2.8), "navy", 0),
    ("disc", (100, 50, 2.8), "navy", 0),
    ("disc", (0, 0, 2.0), "orange", 0),
    ("disc", (100, 100, 2.0), "orange", 0),
]

OFFSETS = [-TILE, 0.0, TILE]


def copies(wrap: bool = True, tile: float = TILE):
    """Yield (motif, dx, dy) with the nine wrap copies (one when wrap is False)."""
    if not wrap:
        for m in MOTIFS:
            yield m, 0.0, 0.0
        return
    for m in MOTIFS:
        for dx in (OFFSETS if tile == TILE else (-tile, 0.0, tile)):
            for dy in (OFFSETS if tile == TILE else (-tile, 0.0, tile)):
                yield m, dx, dy
