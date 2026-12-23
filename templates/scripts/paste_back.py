#!/usr/bin/env python3
"""Restore a real asset on top of a render. All boxes use left, top, right, bottom."""

import argparse
import re
import shutil
import tempfile
import time
from pathlib import Path

from PIL import Image, ImageDraw, ImageOps

ROOT = Path(__file__).resolve().parents[1]


def validate_box(box, image, name):
    left, top, right, bottom = box
    if not (0 <= left < right <= image.width and 0 <= top < bottom <= image.height):
        raise ValueError(f"Invalid {name} for {image.width}x{image.height} image")


def restore(args):
    target = ROOT / "renders" / f"{args.page}.png"
    with Image.open(target) as original:
        slide = original.convert("RGBA")
    with Image.open(ROOT / args.src) as asset:
        source = ImageOps.exif_transpose(asset).convert("RGBA")
    if args.src_box:
        validate_box(args.src_box, source, "--src-box")
        source = source.crop(tuple(args.src_box))
    validate_box(args.dst, slide, "--dst")
    x0, y0, x1, y1 = args.dst
    w, h = x1 - x0, y1 - y0
    if args.circle and w != h:
        raise ValueError("--circle requires a square destination")

    if args.fit == "cover":
        patch = ImageOps.fit(source, (w, h), Image.Resampling.LANCZOS)
    else:
        patch = ImageOps.contain(source, (w, h), Image.Resampling.LANCZOS)
    # Cover the old content even under transparent areas of the source.
    frame = Image.new("RGBA", (w, h), args.background)
    frame.alpha_composite(patch, ((w - patch.width) // 2, (h - patch.height) // 2))
    mask = None
    if args.circle:
        mask = Image.new("L", (4 * w, 4 * h), 0)
        ImageDraw.Draw(mask).ellipse((0, 0, mask.width - 1, mask.height - 1), fill=255)
        mask = mask.resize((w, h), Image.Resampling.LANCZOS)
    slide.paste(frame, (x0, y0), mask)

    archive = ROOT / "archive" / "prev_renders"
    archive.mkdir(parents=True, exist_ok=True)
    backup = archive / f"{args.page}_{time.time_ns()}_before_patch.png"
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        updated = Path(tmp) / target.name
        slide.save(updated)
        shutil.copy2(target, backup)
        updated.replace(target)
    print(f"Updated {target.name}, original saved to {backup}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("page", help="Page ID, e.g. v01")
    parser.add_argument("src", type=Path, help="Absolute path or path relative to deck root")
    coords = ("X0", "Y0", "X1", "Y1")
    parser.add_argument("--dst", required=True, nargs=4, type=int, metavar=coords)
    parser.add_argument("--src-box", nargs=4, type=int, metavar=coords)
    parser.add_argument("--fit", choices=("cover", "contain"), default="cover",
                        help="Center crop to fill the box or pad to keep the whole asset")
    parser.add_argument("--background", default="white", help="Fill for padding and transparency")
    parser.add_argument("--circle", action="store_true", help="Clip to a circular portrait")
    args = parser.parse_args()
    if not re.fullmatch(r"v[0-9]+", args.page):
        parser.error("Expected a page ID such as v01")
    try:
        restore(args)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
