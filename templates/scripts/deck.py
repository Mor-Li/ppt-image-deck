"""Shared paths, slide order and finishing touches for both presentations."""
import json
import re
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONFIG = json.loads((ROOT / "deck.json").read_text(encoding="utf-8"))
NARRATION = ROOT / "narration.md"
HEADING = re.compile(r"^## (v\d+)[ \t]*$", re.M)


def page_ids():
    found = {p.stem for p in (ROOT / "renders").glob("v*.png")}
    expected = [f"v{i:02d}" for i in range(1, len(found) + 1)]
    if not found or found != set(expected):
        raise SystemExit(f"Expected consecutive renders from v01.png. Found {sorted(found)}")
    return expected


@lru_cache
def notes():
    parts = HEADING.split(NARRATION.read_text(encoding="utf-8"))
    result = dict(zip(parts[1::2], (body.strip() for body in parts[2::2])))
    if len(result) != len(parts) // 2:
        raise SystemExit("Duplicate slide heading in narration.md")
    return result


def finish_slide(slide, pid):
    from pptx.dml.color import RGBColor
    from pptx.util import Inches, Pt

    if pid not in notes():
        print(f"Warning: missing narration for {pid}")
    slide.notes_slide.notes_text_frame.text = notes().get(pid, "")
    if CONFIG.get("page_numbers", True):
        prs = slide.part.package.presentation_part.presentation
        box = slide.shapes.add_textbox(Inches(.32), prs.slide_height - Inches(.36),
                                       Inches(1), Inches(.30))
        frame = box.text_frame
        frame.margin_top = frame.margin_bottom = frame.margin_left = frame.margin_right = 0
        run = frame.paragraphs[0].add_run()
        run.text = str(int(pid[1:]))
        run.font.name = "Arial"
        run.font.size = Pt(11)
        run.font.color.rgb = RGBColor.from_string("808080")
