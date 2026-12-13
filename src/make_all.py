"""Rebuild every deliverable from source. Deterministic: no timestamps, fixed seed."""
from __future__ import annotations

import build_box
import build_notebook
import build_pattern
import build_renders
import build_stickers
import build_tote


def main():
    build_box.build()
    build_stickers.build()
    build_tote.build()
    build_notebook.build()
    build_pattern.build()
    build_renders.build()
    print("make_all: 27 artifacts rebuilt")


if __name__ == "__main__":
    main()
