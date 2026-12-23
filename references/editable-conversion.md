# Parallel conversion to editable PowerPoint

## Before dispatch

Freeze the approved renders, design, narration, shared library, fonts and deck settings. The coordinator owns shared files and final assembly. Assign one subagent per slide, in waves up to the available worker limit. A single agent can run the same instructions in order. Use the same Office engine and fonts throughout.

## Worker brief

Replace `v02` with the assigned slide ID. Run commands from the deck root in the active Python environment.

> Rebuild `renders/v02.png` as an editable slide. Read the corresponding design and script, then inspect the original assets. Write only `editable/pages/v02.py` and `editable/assets/v02/` plus tool-generated previews and the review stamp for this page. Leave shared files and other pages alone. Return the preview paths and any unresolved differences.

1. Run `python editable/tools/render.py v02 --init --pptx-only`. Replace the example in `build(slide)`. Measure x, y, width, height and font sizes in source pixels. Use `lib.text`, `card`, `banner`, `line`, `rect` and `image`. Convert raw lengths with `lib.px` for native tables or charts.
2. Rebuild labels, values, connectors and diagrams as selectable objects. Retain real photos and screenshots as separate images. Copy the required sources into the page asset folder so review fingerprints include them. Never flatten a text-heavy region or the entire page. Omit generated slide numbers and shared progress bars from the page code.
3. Run `python editable/tools/render.py v02`. Compare `side-by-side.png`, `overlay.png` and `diff.png` in `editable/qa/v02/`. Check geometry first, then text wrapping, weights, colors and tiny labels. Inspect fine details with `--crop 100 80 820 260`. Double edges indicate drift. A low mean difference can conceal an incorrect digit.
4. Refine and repeat until visually identical, allowing for renderer antialiasing. If an effect cannot be matched, report it and leave the slide unstamped pending review. After inspecting the latest full comparison, run `python editable/tools/sync.py stamp v02`.

## Coordinator review

Check the set for consistency across adjacent slides. Run `python editable/tools/sync.py check`. Missing, changed or unreviewed pages require attention. Redispatch affected slides after any edits. Fingerprints cover inputs, not perceived quality. Font or engine changes require a fresh review.

Run `python editable/tools/render.py --build`. Verify slide order, object selection, overlap, notes and native page numbers in the assembled file. Use `--build --draft` for internal review before all pages are approved. Keep draft and reviewed deliverables separate.
