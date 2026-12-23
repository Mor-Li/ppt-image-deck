# Editable slides

Use this second pass when the audience needs to edit titles, numbers, tables or diagrams in PowerPoint. Keep the approved PNG files as visual targets. Each page is a Python module that draws native shapes on a blank slide. A person or agent must implement the layout.

Run these commands from the **deck root**, one level above this file. Use the deck's Python environment. Previewing needs Bash and either PowerPoint on macOS or LibreOffice. Set `PPT_RENDERER` to `powerpoint` or `libreoffice` to select one.

## Rebuild a page

```sh
python editable/tools/render.py v01 --init --pptx-only
```

This creates `editable/pages/v01.py` if missing and saves a single-slide presentation in `editable/qa/v01/`. The example title and rule are starting points. Replace them with shapes measured against `renders/v01.png`. Use the exact wording in the approved script. Resolve discrepancies before review.

For parallel work, assign one agent to each page. Give each agent exclusive ownership of its page module and `editable/assets/vNN/`. Copy only the needed photos and graphics into that folder. Keep tables and diagram labels editable. Do not place the rendered page behind the shapes. Only execute page modules you trust.

```python
import lib


def build(slide):
    lib.text(slide, 72, 54, 1296, 88, "A shorter route", size=58, bold=True)
    lib.line(slide, 72, 170, 1464, 170, color=lib.ACCENT, stroke=3)
    lib.card(slide, 72, 234, 640, 430)
    lib.text(slide, 110, 276, 540, 96, "Walk to the station", size=34)
    lib.banner(slide, 72, 790, 1392, 96, "Start at the river.")
```

The example uses a 1536 × 1024 canvas. `lib.W` and `lib.H` follow the actual source dimensions. All positions start at the top left. Box arguments are x, y, width, height in pixels. Use `lib.px(value)` for lengths passed directly to native APIs such as `slide.shapes.add_table`. For a photo, `lib.image(slide, x, y, w, h, lib.ED / "assets/v01/photo.png")` centers the original inside the box, preserving its proportions.

Text defaults to Arial and Microsoft YaHei. Check availability on the target machine or specify installed equivalents via `font` and `east_asian`. The helpers disable automatic shrinking. Check for clipped lines after every copy change. Add `"progress_bar": true` to `deck.json` only if the reference includes a bottom bar. The final build adds speaker notes and configured page numbers separately.

## Compare, review and assemble

```sh
python editable/tools/render.py v01
python editable/tools/render.py v01 --crop 72 54 1368 142
```

Open the files in `editable/qa/v01/`. Cropped comparisons use the `crop/` subdirectory and take left, top, right and bottom coordinates.

- `side-by-side.png` puts the reference on the left and Office output on the right.
- `overlay.png` blends them equally. Double edges reveal shifted baselines and alignment errors.
- `diff.png` displays absolute channel differences. Black pixels match exactly. Check small text, punctuation, colors and line breaks even if the mean difference is low.

Repeat full previews after every change until the page matches visually. If a font or effect cannot be reproduced, report the difference. Only stamp a reviewed full-page preview.

```sh
python editable/tools/sync.py stamp v01
# Repeat for every remaining page before assembling.
python editable/tools/sync.py check
python editable/tools/render.py --build
```

The final file is `<name>-editable.pptx`. Save manual edits separately before rebuilding. Review numbers, notes and slide order in the assembled file. To inspect a complete set of modules before review, use `--build --draft` for a separate `<name>-editable-draft.pptx`.

Keep `editable/reviews/` with the page code. Each review records fingerprints for its PNG, Python module, local assets, library and deck configuration. A review records a human or agent decision. The tool cannot verify visual quality. Recheck after renderer or font changes, which are outside these fingerprints. Use `sync.py check` after changing any reference to locate stale pages. Missing or stale pages block the reviewed build.
