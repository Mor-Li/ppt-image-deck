---
name: ppt-image-deck
description: Create presentations from a script and real assets by rendering whole slides, inspecting details, restoring original images and building PowerPoint and PDF files with speaker notes. Use for talks, academic defenses, pitch decks or optional parallel reconstruction as native editable PowerPoint slides.
---

# Build a presentation from a script

Deliver a reviewed image-based deck by default. For editable text, charts or shapes, plan both stages. Explain that native reconstruction takes additional layout and review work. For a data-heavy presentation, keep the original data and build tables and charts natively. Never infer missing numbers from generated pixels.

## Stage A · Render and verify the image deck

### 1. Start with the story

Resolve the skill root as the folder containing this file. Create a separate deck directory outside the installed skill. Run the following from the skill root, then work from the deck root with its Python environment active.

```sh
python3 init_deck.py "$HOME/talk" --name talk --title "A line through the city" \
  --footer "Route study" --accent-name "Deep Indigo" --accent-hex "#3B2F80"
cd "$HOME/talk"
uv sync
source .venv/bin/activate
```

`--assets-from PATH` links an existing asset directory. Treat linked originals as read-only. Use a normal local assets folder for derivatives. Add `--no-editable` to omit Stage B or run initialization again without that flag to add it later. Existing files, including deck.json, are preserved.

Make `design.md` the source of truth for audience, timing, argument, exact copy, evidence, layouts and decisions. Replace the example pages. Give every slide one claim and a clear reason to follow the previous slide. Resolve uncertainties with the presenter before a costly batch. Keep slide IDs consecutive from `v01` in the design, prompts, notes and filenames.

### 2. Prepare real material

- Select originals with permission to use and upload them. Crop the relevant figure, table, photograph or screenshot at high resolution. Keep context such as units, axes, legends and attribution.
- Apply precise annotations and irreversible redactions in code. Flatten the result, remove metadata and inspect the exported derivative before upload. Keep sensitive originals out of all reference lists.
- In `scripts/render_pages.py`, each entry holds a prompt and an ordered list such as `["@assets/map.png", "@assets/key.png"]`. Place the files under `assets/`. Describe where each image goes, how much space it needs and what must remain legible. Never rely on generated spelling or values.

### 3. Probe the cover

Read [style presets](references/style-presets.md). Translate the design into `STYLE` and `PAGES` at the top of the renderer. Keep the user's wording intact. State exact visible text, composition, hierarchy, line breaks and margins. Keep numbering out of the image. Set the common footer in `deck.json` if needed.

```sh
python scripts/render_pages.py --dry-run
python scripts/render_pages.py v01 --preview
```

The first command prints the prompts and paths offline. The second prints the inputs and generates one proof under `archive/`. It requires `OPENAI_API_KEY`. Check the configured endpoint before sending any material. The default API root is `https://api.openai.com/v1`. Use `OPENAI_BASE_URL` only for a trusted alternative. For direct OpenAI calls set `PPT_IMAGE_MODEL` to an available image model first. The compatibility default `gpt-image-1` has been retired on the official service. For a chosen proof, copy the approved file to `renders/v01.png` after backing up any previous cover, or render there directly with `python scripts/render_pages.py v01`. Show the presenter where to edit the prompt and resolve style choices before continuing.

### 4. Render the rest

The approved cover becomes reference 1 on interior pages. The first listed asset becomes reference 2. On the cover itself, the first listed asset is reference 1. For example, use this entry inside `PAGES` after preparing the asset.

```python
"v02": ("Title: Where the route bends. Place image 2 at right, half the page wide. "
        "Leave room at left for the words ‘Follow the river’.", ["@assets/map.png"]),
```

```sh
python scripts/render_pages.py
python scripts/render_pages.py v02 --force
```

The first command skips existing files and renders missing pages in parallel. The second archives the previous image before replacement. Set `WORKERS`, `MODEL` and `SIZE` to match the endpoint. Keep a consistent aspect ratio. Back up the entire render set before major style changes. Review any partial failure and rerun only affected pages. Replacing the cover does not refresh existing interiors.

### 5. Check each page at full resolution

```sh
python scripts/zoom_check.py v02
python scripts/zoom_check.py v02 720 160 1490 840 --bbox
python scripts/check_squish.py --verbose
python scripts/paste_back.py v02 assets/map.png --dst 740 180 1470 820 --fit contain
```

Inspect all six tiles under `archive/zoom/` per page. Compare words, punctuation, names, labels and numbers with approved originals. Check small text, distorted faces, edge clipping, horizontal compression and slide-to-slide consistency. The stroke heuristic can miss problems. Reroll spelling errors, then restore fragile details with measured patches. Replace the example coordinates with actual pixel bounds. Recheck every patch and repeat it after any rerender. See [pitfalls](references/pitfalls.md).

### 6. Assemble and export

Write spoken narration under one `## vNN` heading per page in `narration.md`. Rehearse for timing. Before rebuilding, preserve manual PowerPoint edits and reconcile any notes changed in the presentation with `python scripts/sync_notes_from_pptx.py --dry`. Remove `--dry` only when importing the displayed changes. Confirm slide order first.

```sh
python scripts/s1_rebuild_pptx.py
bash scripts/s2_deck_to_pdf.sh
```

Page numbers are native text in the lower left. Set `"page_numbers": false` in `deck.json` to disable them. Inspect the assembled deck and exported PDF for page count, visual alignment, numbering and legibility. Check notes in PowerPoint separately. Report the output paths, outstanding uncertainties and any unavailable export engine.

## Stage B · Recreate slides as native editable PowerPoint objects

Use the [dispatch playbook](references/editable-conversion.md) and the scaffold's `editable/README.md`. Assign one subagent per slide in bounded waves when the host supports delegation. Otherwise follow the same process sequentially. Freeze shared code and design decisions before dispatch.

1. Give each worker its approved PNG, script, original assets and exclusive page module. Initialize with `python editable/tools/render.py v01 --init --pptx-only`.
2. Measure the PNG in pixels. In `editable/pages/v01.py`, implement `build(slide)` using `python-pptx` and `editable/lib.py`. Replace the starter layout. Use native text, tables, geometric shapes and connectors. Preserve photographs and screenshots as separate images. Never hide the full-page render behind text.
3. Run `python editable/tools/render.py v01`. Inspect the Office-rendered slide side by side with the reference, the overlay and the difference image. Use `--crop LEFT TOP RIGHT BOTTOM` for details. Iterate until visually indistinguishable at presentation size and at zoom. Disclose any residual differences.
4. After a fresh full comparison and visual review, record `python editable/tools/sync.py stamp v01`. Revisit changed inputs. Run `python editable/tools/sync.py check` then `python editable/tools/render.py --build` once all pages pass.
5. Open the final file and exercise selection of text and shapes. Check numbering, fonts, notes and transitions between pages. Export with `bash scripts/s2_deck_to_pdf.sh talk-editable.pptx talk-editable.pdf` if requested. Preserve both versions and describe which parts remain raster images.
