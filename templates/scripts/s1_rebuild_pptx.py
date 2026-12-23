#!/usr/bin/env python3
"""Assemble checked renders in numerical order with notes and native numbers."""
from PIL import Image
from pptx import Presentation
from pptx.util import Inches

from deck import CONFIG, ROOT, finish_slide, notes, page_ids


def main():
    ids = page_ids()
    extra = set(notes()) - set(ids)
    if extra:
        raise SystemExit(f"Narration has slides without renders: {sorted(extra)}")
    prs = Presentation()
    prs.slide_width = Inches(40 / 3)
    for pid in ids:
        source = ROOT / "renders" / f"{pid}.png"
        with Image.open(source) as image:
            height = round(prs.slide_width * image.height / image.width)
        if pid == "v01":
            prs.slide_height = height
        if height != prs.slide_height:
            raise SystemExit(f"{pid}: aspect ratio differs from the cover")
        slide = prs.slides.add_slide(prs.slide_layouts[6])
        slide.shapes.add_picture(str(source), 0, 0, prs.slide_width, prs.slide_height)
        finish_slide(slide, pid)
    output = ROOT / f"{CONFIG['name']}.pptx"
    prs.save(output)
    print(output, len(ids), "slides")


if __name__ == "__main__":
    main()
