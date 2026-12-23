#!/usr/bin/env python3
"""Compare a native slide with its source, or assemble the editable presentation."""
import argparse
import runpy
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageStat

import sync

ED = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ED))
import lib
from deck import CONFIG, ROOT, finish_slide, page_ids

STARTER = '''"""Replace the example with measured native elements."""
from lib import ACCENT, CONFIG, H, W, line, text


def build(slide):
    text(slide, W * .08, H * .34, W * .84, H * .24, CONFIG["title"],
         size=H * .075, color=ACCENT, bold=True, anchor="middle")
    line(slide, W * .08, H * .60, W * .50, H * .60, ACCENT, H * .006)
'''


def add_page(prs, pid, total, *, init=False, final=False):
    lib.canvas(pid)
    if abs(prs.slide_height - lib.px(lib.H)) > 1:
        raise SystemExit(f"{pid} has a different aspect ratio from the first slide.")
    path = ED / "pages" / f"{pid}.py"
    if not path.exists():
        if not init:
            raise SystemExit(f"Create {path} or use {pid} --init.")
        path.parent.mkdir(exist_ok=True)
        with path.open("x", encoding="utf-8") as out:
            out.write(STARTER)
        (ED / "assets" / pid).mkdir(parents=True, exist_ok=True)
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    runpy.run_path(str(path))["build"](slide)
    if CONFIG.get("progress_bar", False):
        lib.progress(slide, int(pid[1:]), total)
    if final:
        finish_slide(slide, pid)


def compare(pid, directory, crop):
    import pymupdf

    pptx, pdf = directory / "slide.pptx", directory / "slide.pdf"
    subprocess.run(["bash", str(ROOT / "scripts" / "s2_deck_to_pdf.sh"),
                    str(pptx), str(pdf)], check=True)
    with Image.open(ROOT / "renders" / f"{pid}.png") as source:
        reference = source.convert("RGB")
    with pymupdf.open(pdf) as doc:
        if len(doc) != 1:
            raise SystemExit("Expected a one-slide PDF.")
        page = doc[0]
        scale = reference.width / page.rect.width
        pix = page.get_pixmap(matrix=pymupdf.Matrix(scale, scale), alpha=False)
        native = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
    if any(abs(a - b) > 1 for a, b in zip(native.size, reference.size)):
        raise SystemExit("Unexpected PDF dimensions. Check export settings.")
    native = native.crop((0, 0, *reference.size))
    native.save(directory / "native.png")
    if crop:
        x0, y0, x1, y1 = crop
        if not (0 <= x0 < x1 <= reference.width and 0 <= y0 < y1 <= reference.height):
            raise SystemExit("Crop must be inside the slide.")
        reference, native = reference.crop(crop), native.crop(crop)
        directory = directory / "crop"
        directory.mkdir(exist_ok=True)
    pair = Image.new("RGB", (2 * reference.width + 4, reference.height), "#888888")
    pair.paste(reference, (0, 0))
    pair.paste(native, (reference.width + 4, 0))
    pair.save(directory / "side-by-side.png")
    Image.blend(reference, native, 0.5).save(directory / "overlay.png")
    diff = ImageChops.difference(reference, native)
    diff.save(directory / "diff.png")
    error = sum(ImageStat.Stat(diff).mean) / 3
    print(f"{directory} (mean absolute channel difference {error:.2f} / 255)")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("pid", nargs="?", help="Slide ID, e.g. v01")
    mode.add_argument("--build", action="store_true", help="Assemble all reviewed pages")
    parser.add_argument("--draft", action="store_true", help="Build without review checks")
    parser.add_argument("--init", action="store_true", help="Create a missing page module")
    parser.add_argument("--pptx-only", action="store_true", help="Skip the Office preview")
    parser.add_argument("--crop", nargs=4, type=int, metavar=("LEFT", "TOP", "RIGHT", "BOTTOM"))
    args = parser.parse_args()
    ids = page_ids()
    if args.build:
        if args.init or args.pptx_only or args.crop:
            parser.error("Only --draft can be used with --build")
        if not args.draft:
            sync.check()
        prs = lib.new_deck(ids[0])
        for pid in ids:
            add_page(prs, pid, len(ids), final=True)
        suffix = "-editable-draft" if args.draft else "-editable"
        output = ROOT / f"{CONFIG['name']}{suffix}.pptx"
        prs.save(output)
        print(output)
        return

    pid = args.pid
    if pid not in ids or args.draft or (args.crop and args.pptx_only):
        parser.error("Choose an existing slide and compatible preview options")
    directory = ED / "qa" / pid
    directory.mkdir(parents=True, exist_ok=True)
    prs = lib.new_deck(pid)
    add_page(prs, pid, len(ids), init=args.init)
    pptx = directory / "slide.pptx"
    prs.save(pptx)
    print(pptx)
    if not args.pptx_only:
        digest = sync.fingerprint(pid)
        compare(pid, directory, args.crop)
        if not args.crop:
            (directory / "rendered.sha256").write_text(digest + "\n", encoding="ascii")


if __name__ == "__main__":
    main()
