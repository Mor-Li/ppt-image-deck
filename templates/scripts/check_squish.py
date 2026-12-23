#!/usr/bin/env python3
"""Flag lines with unusually narrow strokes compared to similarly sized text.

This is a visual review aid. It can miss uniformly compressed pages and confuse
different font weights, screenshots or textured backgrounds with squeezed text.
Exit 1 indicates suspect lines, 2 indicates an input or usage error.
"""

import argparse
import re
from pathlib import Path
from statistics import median
from typing import NamedTuple

import numpy as np
from PIL import Image
from scipy import ndimage

ROOT = Path(__file__).resolve().parents[1]


class Glyph(NamedTuple):
    y: float
    left: int
    right: int
    height: int
    stroke: float


class Line(NamedTuple):
    y: int
    left: int
    right: int
    count: int
    height: float
    index: float


def glyphs(mask):
    """Measure horizontal ink runs on each connected component."""
    labels, _ = ndimage.label(mask)
    for label, region in enumerate(ndimage.find_objects(labels), start=1):
        rows, cols = region
        h, w = rows.stop - rows.start, cols.stop - cols.start
        if not (9 <= h <= 160 and 2 <= w <= 2 * h):
            continue
        component = labels[region] == label
        # Pad both edges with zeros so each run has a paired start and end.
        transitions = np.diff(component.astype(np.int8), axis=1, prepend=0, append=0)
        starts = np.nonzero(transitions == 1)[1]
        ends = np.nonzero(transitions == -1)[1]
        stroke = float(np.median(ends - starts))
        yield Glyph(rows.start + h / 2, cols.start, cols.stop, h, stroke)


def chunks(items, key, max_gap):
    group = []
    for item in sorted(items, key=key):
        if group and key(item) - key(group[-1]) > max_gap:
            yield group
            group = []
        group.append(item)
    if group:
        yield group


def lines(mask):
    letters = list(glyphs(mask))
    if not letters:
        return
    gap = 0.6 * median(g.height for g in letters)
    for band in chunks(letters, lambda g: g.y, gap):
        # Separate columns before comparing strokes at the same vertical level.
        column_gap = 5 * median(g.height for g in band)
        for group in chunks(band, lambda g: g.left, column_gap):
            if len(group) < 8:
                continue
            heights = [g.height for g in group]
            if np.std(heights) > 0.35 * np.mean(heights):
                continue
            height = median(heights)
            index = median(g.stroke for g in group) / height
            yield Line(round(median(g.y for g in group)), group[0].left,
                       max(g.right for g in group), len(group), height, index)


def report(path, verbose):
    with Image.open(path) as image:
        dark = np.asarray(image.convert("L")) < 128
    suspects = comparable = total = 0
    for polarity, mask in (("dark", dark), ("light", ~dark)):
        rows = list(lines(mask))
        total += len(rows)
        for row in rows:
            peers = [p.index for p in rows if abs(p.height - row.height) <= 3]
            # Pixel rounding dominates stroke widths at small font sizes.
            relative = None
            if len(peers) >= 3 and row.height >= 18:
                comparable += 1
                relative = row.index / median(peers)
            flagged = relative is not None and relative < 0.78
            if flagged:
                suspects += 1
            if verbose or flagged:
                ratio = "insufficient data" if relative is None else f"{relative:.0%} of typical"
                print(f"  {path.name} {polarity} ink y={row.y} x={row.left}..{row.right} "
                      f"height={row.height:g} px, {ratio}" + (" [review]" if flagged else ""))
    print(f"{path.name}: {comparable}/{total} candidate lines compared, {suspects} flagged")
    return suspects


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pages", nargs="*", help="Page IDs or image paths, default all renders")
    parser.add_argument("-v", "--verbose", action="store_true", help="Show every candidate line")
    args = parser.parse_args()
    renders = ROOT / "renders"
    targets = [
        renders / f"{p}.png" if re.fullmatch(r"v[0-9]+", p) else Path(p)
        for p in args.pages
    ] or sorted(renders.glob("v[0-9]*.png"))
    if not targets:
        parser.error("No rendered slides found")
    try:
        hits = sum(report(path, args.verbose) for path in targets)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    return 1 if hits else 0


if __name__ == "__main__":
    raise SystemExit(main())
