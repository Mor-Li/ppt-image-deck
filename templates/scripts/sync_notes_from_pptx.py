#!/usr/bin/env python3
"""Import speaker notes by position after verifying that slide order is unchanged."""
import argparse
import difflib
import shutil
import time
from pathlib import Path

from pptx import Presentation

from deck import CONFIG, HEADING, NARRATION, ROOT, notes, page_ids


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", nargs="?", type=Path, default=ROOT / f"{CONFIG['name']}.pptx")
    parser.add_argument("--dry", "--dry-run", action="store_true")
    args = parser.parse_args()
    slides = Presentation(args.source).slides
    ids = page_ids()
    if len(slides) != len(ids) or list(notes()) != ids:
        parser.error("Align narration headings, slide count and renders before importing")
    text = NARRATION.read_text(encoding="utf-8")
    header = text[:HEADING.search(text).start()]
    sections = []
    for pid, slide in zip(ids, slides):
        body = slide.notes_slide.notes_text_frame.text.strip().replace("\v", "\n")
        if HEADING.search(body):
            parser.error(f"Reserved heading in notes for {pid}")
        sections.append(f"## {pid}\n{body}".rstrip())
    updated = header + "\n\n".join(sections) + "\n"
    if updated == text:
        print("Notes match.")
        return
    print("".join(difflib.unified_diff(text.splitlines(True), updated.splitlines(True),
                                       fromfile=NARRATION.name, tofile=args.source.name)))
    if not args.dry:
        backup = ROOT / "archive" / f"narration-{time.time_ns()}.md"
        shutil.copyfile(NARRATION, backup)
        NARRATION.write_text(updated, encoding="utf-8")
        print("Imported notes. Backup:", backup)


if __name__ == "__main__":
    main()
