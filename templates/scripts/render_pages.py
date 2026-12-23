#!/usr/bin/env python3
"""Render missing slides. Use --force for replacements or --preview for a separate proof."""
import argparse
import shutil
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

from deck import CONFIG, ROOT
from gen_image import DEFAULT_MODEL, DEFAULT_SIZE, generate, save_png

WORKERS = 3
MODEL = DEFAULT_MODEL
SIZE = DEFAULT_SIZE
STYLE = (
    f"One full-bleed presentation slide. Warm white, {CONFIG['accent_name']} "
    f"({CONFIG['accent_hex']}), simple geometric forms, generous margins. "
    "Use normal-width lettering. Break long lines instead of squeezing text. "
    "Leave the bottom left clear for numbering. No mockup, frame or page number."
)
if CONFIG["footer"]:
    STYLE += f" Set this small footer at bottom right: {CONFIG['footer']}"

# Each tuple contains the page brief and an ordered list of @assets paths.
# On interior slides image 1 is automatically the cover. Assets start at image 2.
PAGES = {
    "v01": (f"Title only: “{CONFIG['title']}”. Place it to the left of a winding route line.", []),
    "v02": ("Title: “Where the route bends”. Draw a simple river crossing. "
            "Use one accent line for the route and pale gray for the streets. No labels.", []),
}


def asset(token):
    if not token.startswith("@assets/"):
        raise ValueError(f"Expected @assets/filename, got {token}")
    folder = (ROOT / "assets").resolve()
    path = (ROOT / token[1:]).resolve()
    if not path.is_relative_to(folder) or not path.is_file():
        raise ValueError(f"Invalid or missing asset: {token}")
    return path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pages", nargs="*")
    parser.add_argument("--force", action="store_true", help="Re-render selected pages")
    parser.add_argument("--preview", action="store_true", help="One fresh proof in archive/ only")
    parser.add_argument("--dry-run", action="store_true", help="Print prompts and inputs offline")
    args = parser.parse_args()
    if set(PAGES) != {f"v{i:02d}" for i in range(1, len(PAGES) + 1)} or not PAGES:
        parser.error("PAGES must run consecutively from v01")
    ids = args.pages or list(PAGES)
    if len(set(ids)) != len(ids) or set(ids) - PAGES.keys():
        parser.error("Use distinct slide IDs from PAGES")
    if args.preview and len(ids) != 1:
        parser.error("Choose one slide for --preview")
    renders = ROOT / "renders"
    cover = renders / "v01.png"
    jobs = {}
    for pid in ids:
        brief, tokens = PAGES[pid]
        try:
            refs = [asset(token) for token in tokens]
        except ValueError as exc:
            parser.error(str(exc))
        if pid != "v01":
            if not cover.exists() and "v01" not in ids and not args.dry_run:
                parser.error("Render v01 before using it as a reference")
            refs.insert(0, cover)
            brief = "Use image 1 for styling only. Replace its content. " + brief
        prompt = STYLE + "\n" + brief
        if args.dry_run or args.preview:
            print(pid, MODEL, SIZE, prompt, "References:", *refs, sep="\n")
        out = renders / f"{pid}.png"
        if args.preview:
            out = ROOT / "archive" / f"proof-{pid}-{time.time_ns()}.png"
        if not args.dry_run and (args.force or not out.exists()):
            jobs[pid] = (prompt, refs, out)
    if not jobs:
        return

    def render(pid):
        prompt, refs, out = jobs[pid]
        raw = generate(prompt, refs, model=MODEL, size=SIZE)
        if out.exists():
            shutil.copyfile(out, ROOT / "archive/prev_renders" / f"{pid}-{time.time_ns()}.png")
        save_png(out, raw)
        print("Saved", out, flush=True)

    if "v01" in jobs:
        try:
            render("v01")
        except Exception as exc:
            parser.error(f"v01: {exc}")
        del jobs["v01"]
    failures = []
    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        pending = {pool.submit(render, pid): pid for pid in jobs}
        for future in as_completed(pending):
            if error := future.exception():
                failures.append(f"{pending[future]}: {error}")
    if failures:
        raise SystemExit("\n".join(failures))


if __name__ == "__main__":
    main()
