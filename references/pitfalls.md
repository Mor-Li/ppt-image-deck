# Inspecting and repairing slides

## Text and numbers

Inspect the six zoom tiles for every slide. Read labels and numbers against the approved script or data, including units, decimals and punctuation. For a typo, reroll the page once with the same prompt. Repeating the misspelled word or adding emphatic instructions can reinforce the error. If it persists, shorten the copy with approval, restore an original label or use native text.

Horizontal compression often starts with a long line in a narrow column. Split the sentence, widen the column or move detail to the narration. Compare letter proportions across lines at similar sizes. Run `python scripts/check_squish.py --verbose`. It compares horizontal stroke widths on lines of similar height. A warning exits with code 1. Different weights, photographs and very small or uniformly compressed text can fool the check. A page with zero comparable lines still needs review.

## Real assets and redaction

Crop to the smallest useful region before sending a reference. Keep the legend and scale. Draw arrows, underlines and opaque redaction rectangles in code on a separate derivative. Flatten to pixels, strip metadata and inspect the saved file. Blurring, cropping in PowerPoint or hiding an original behind another shape may expose private details.

For distorted portraits or fine print, measure the actual placeholder in source pixels. Use left, top, right and bottom edges. For a light background, for example, run these commands from the deck root.

```sh
python scripts/zoom_check.py v02 600 120 1500 900 --bbox --background '#ffffff'
python scripts/paste_back.py v02 assets/chart.png --dst 700 180 1440 800 --fit contain
python scripts/zoom_check.py v02 600 120 1500 900
```

`contain` pads excess space. Set `--background` to match the panel. The default `cover` center-crops to fill, so use it only when losing edges is safe. For a portrait add `--src-box 12 20 212 220 --circle` with a square destination. Neither mode stretches the source. After rerendering, remeasure and reapply patches. Recover earlier images from `archive/prev_renders/`.

## Assembly and export

- Keep all slides at one aspect ratio. To move from 3:2 to 16:9, extend the canvas consistently or deliberately crop safe areas. Check placement again after resizing.
- Leave the lower left clear for native numbers. Change the number placement in `scripts/deck.py` or disable it in `deck.json` if it collides with a footer.
- Save and back up any manual edits first. Import speaker notes by position only after confirming slide order. Run `python scripts/sync_notes_from_pptx.py --dry`, inspect the diff and remove `--dry` to import. Pass an editable presentation path to import from that version. The script backs up narration. Manual changes to shapes need separate reconciliation.
- PowerPoint can export stale in-memory content. Save first. The exporter opens a uniquely named copy and closes only that copy. On macOS the app may request access to `archive/office/`. In unattended environments use `PPT_RENDERER=libreoffice bash scripts/s2_deck_to_pdf.sh` with LibreOffice installed. Verify the PDF against the latest edited slide and inspect the final page.
