# Style presets and cover proofs

Choose a direction based on the room, the audience and the evidence. Copy one passage into `STYLE` in the deck's `scripts/render_pages.py`. Keep instructions for margins, footer and numbering. Use the same palette in `deck.json` and the editable pass.

## Academic Defense

> Use a white canvas and an indigo heading aligned with the figure edge. Give the central result most of the page. Place one short finding above the figure and its source immediately below. Set labels in dark gray at a size legible from the back row. Preserve open space around axis labels.

Prefer a real figure or table. Keep units, sample sizes and uncertainty visible. Put qualifications in the talk where they can be explained.

## Dark Keynote

> Use a charcoal canvas with one bright cyan route line. Place one short, white headline on the left and a single large visual on the right. Keep the silhouette clear at thumbnail size. Use a flat background and generous margins.

Test the darkest image on a projector. Check contrast around small labels and choose a light number color if necessary.

## Pitch Deck

> Use a warm white background, dark navy headings and one orange highlight. Lead with the concrete customer outcome. Pair a large product view with a short caption. For a metric page use one prominent value, its unit and a small source line.

Avoid invented metrics or implied endorsements. Confirm the date range and denominator with the data owner.

## Choose the cover

Hold the wording constant. Vary a single feature per proof, such as title scale, alignment or illustration placement. Run `python scripts/render_pages.py v01 --preview` for each candidate. Inspect at thumbnail size and full resolution. Choose a readable title and a layout that can extend to a dense evidence page.

Copy the chosen proof into `renders/v01.png`, preserving any old cover first. Test one representative interior with `python scripts/render_pages.py v02 --preview`. Check for repeated cover text and artwork, then lock the style and render the rest.
