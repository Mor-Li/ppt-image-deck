#!/usr/bin/env python3
"""Enlarge a slide or measure content against a solid background in source pixels."""

import argparse
import re
from pathlib import Path

from PIL import Image, ImageChops

ROOT = Path(__file__).resolve().parents[1]


def measure(image, box, background):
    region = image.crop(box)
    color = Image.new("RGB", region.size, background)
    difference = ImageChops.difference(region, color)
    # Ignore small variations in the nominally solid background.
    mask = difference.point([255 if n > 15 else 0 for n in range(256)] * 3)
    bounds = mask.getbbox()
    if bounds is None:
        print("No foreground detected")
    else:
        left, top, right, bottom = bounds
        print("Content bounds (left top right bottom):",
              left + box[0], top + box[1], right + box[0], bottom + box[1])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("page", help="Page ID, e.g. v01")
    parser.add_argument("box", type=int, nargs="*", help="Optional left top right bottom")
    parser.add_argument("--bbox", action="store_true", help="Print bounds instead of saving crops")
    parser.add_argument("--background", default="white", help="Background color for --bbox")
    parser.add_argument("--scale", type=int, choices=range(1, 9), default=2)
    args = parser.parse_args()
    if not re.fullmatch(r"v[0-9]+", args.page):
        parser.error("Expected a page ID such as v01")
    try:
        with Image.open(ROOT / "renders" / f"{args.page}.png") as source:
            image = source.convert("RGB")
        w, h = image.size
        if args.box:
            if len(args.box) != 4:
                parser.error("A crop needs four coordinates: left top right bottom")
            x0, y0, x1, y1 = args.box
            if not (0 <= x0 < x1 <= w and 0 <= y0 < y1 <= h):
                parser.error(f"Invalid crop for {w}x{h} slide")
        if args.bbox:
            measure(image, tuple(args.box or (0, 0, w, h)), args.background)
            return

        out = ROOT / "archive" / "zoom"
        out.mkdir(parents=True, exist_ok=True)
        boxes = [tuple(args.box)] if args.box else [
            (col * w // 2, row * h // 3, (col + 1) * w // 2, (row + 1) * h // 3)
            for row in range(3) for col in range(2)
        ]
        for box in boxes:
            crop = image.crop(box)
            size = (crop.width * args.scale, crop.height * args.scale)
            label = "_".join(map(str, box))
            path = out / f"{args.page}_{label}.png"
            crop.resize(size, Image.Resampling.LANCZOS).save(path)
            print(path)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
