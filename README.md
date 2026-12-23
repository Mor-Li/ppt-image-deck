# ppt-image-deck

English | [简体中文](README.zh-CN.md)

**`ppt-image-deck`** is a new image-generation-based way to craft sleek, visually cohesive PPT decks effortlessly. Write a slide-by-slide script, drop in real charts and photos, render each slide end-to-end, verify every detail at zoom, and assemble a PowerPoint file with slide numbers and speaker notes. Need native text boxes and shapes you can edit later? Dispatch parallel subagents (one per slide) to reconstruct the approved renders pixel-for-pixel in PowerPoint.

## Showcase

Both slides below were rendered end-to-end with `ppt-image-deck` from real data charts and a short storyboard prompt—consistent typography, spacing, and visual hierarchy across languages with zero manual layout fiddling:

| English | 简体中文 |
|---|---|
| ![English slide showcase](docs/showcase_en.jpg) | ![Chinese slide showcase](docs/showcase_zh.jpg) |

```text
Script + @assets → Cover proof → Full-slide image rendering
                                         ↓
                              Zoom QA + paste-back
                                         ↓
                              Image PPTX + PDF
                                         ↓ optional
                    One agent per slide → Native shapes and text
                                         ↓
                         Compare and refine → Editable PPTX
```

## Install

With Node.js and the skills CLI, select your agent in the installer.

```sh
npx skills add Mor-Li/ppt-image-deck
```

For a manual install, copy the directories below from the repository root into a **new** skill folder. Keep the folder structure intact. A standalone checkout works too.

```sh
mkdir -p ~/.agents/skills
dest="$HOME/.agents/skills/ppt-image-deck"
mkdir "$dest" && cp -R SKILL.md init_deck.py scripts templates references LICENSE "$dest/"
```

Ask Claude Code, Codex or Antigravity to use `ppt-image-deck` for a presentation. If the agent uses its own skills directory, choose that location in the installer or copy the folder there. The instructions live in [SKILL.md](SKILL.md).

## Configure

Use Python 3.10+ and [uv](https://docs.astral.sh/uv/). Only PDF export and editable visual comparison require Bash and either LibreOffice or Microsoft PowerPoint on macOS.

| Environment variable | Purpose | Default |
|---|---|---|
| `OPENAI_API_KEY` | API key from your shell or secret manager | Required for image requests |
| `OPENAI_BASE_URL` | Trusted Images API root, including version | `https://api.openai.com/v1` |
| `PPT_IMAGE_MODEL` | Image model | `gpt-image-1` |
| `PPT_RENDERER` | PDF engine, `powerpoint` or `libreoffice` | `auto` prefers PowerPoint on macOS |

**Direct OpenAI use requires a model override.** The default preserves compatibility with endpoints serving `gpt-image-1`. OpenAI has retired both [GPT Image 1](https://developers.openai.com/api/docs/models/gpt-image-1) and [GPT Image 1.5](https://developers.openai.com/api/docs/models/gpt-image-1.5). Choose an available Images API model from your account. The example below uses `gpt-image-2`, [scheduled for retirement](https://developers.openai.com/api/docs/deprecations) on February 10, 2027. Change it as needed.

```sh
# Set OPENAI_API_KEY via your secret manager first.
export OPENAI_BASE_URL="https://api.openai.com/v1"
export PPT_IMAGE_MODEL="gpt-image-2"
```

The endpoint receives your key, prompts and referenced images. Review the destination and redact assets before uploading. Live requests may incur charges. No key is needed for dry runs, local assembly or editable conversion.

## Quick start

From the repository or installed skill root, scaffold a separate two-slide example. The default accent is Deep Indigo. Repeating initialization fills missing files and keeps existing edits.

```sh
python3 init_deck.py "$HOME/route-demo" --name route --title "A line through the city" \
  --accent-name "Deep Indigo" --accent-hex "#3B2F80"
cd "$HOME/route-demo"
uv sync
source .venv/bin/activate
python scripts/render_pages.py --dry-run
```

Edit `design.md` and `narration.md`. Mirror the storyboard in `STYLE` and `PAGES` at the top of `scripts/render_pages.py`. Set `OPENAI_API_KEY` in the environment before the next step.

```sh
python scripts/render_pages.py v01       # inspect renders/v01.png before continuing
python scripts/render_pages.py           # render remaining pages in parallel
python scripts/zoom_check.py v01
python scripts/zoom_check.py v02
python scripts/check_squish.py
# Inspect archive/zoom and correct any mistakes first.
python scripts/s1_rebuild_pptx.py         # route.pptx
bash scripts/s2_deck_to_pdf.sh            # route.pdf
```

To use a real figure, put it in `assets/map.png` and replace the second entry in `PAGES` with this tuple. The cover occupies reference slot 1 on every interior slide.

```python
"v02": ("Title: Where the route bends. Place image 2 on the right.", ["@assets/map.png"]),
```

Use `python scripts/render_pages.py v02 --preview` for a fresh proof in `archive/`. Use `--force` for a replacement with an automatic backup. A `--force` run with no slide IDs replaces every page. Default output is 1536 × 1024 (3:2). The deck follows the source ratio. For widescreen, use a supported 16:9 size or compose every render onto the same 16:9 canvas before review.

## Standalone image client

The [Images API](https://developers.openai.com/api/docs/guides/image-generation) client uses Python's standard library. Without references it sends JSON to `/images/generations`. With references it sends ordered multipart `image[]` fields to `/images/edits`. Compatible endpoints must return PNG bytes encoded in `data[0].b64_json`.

```sh
python3 scripts/gen_image.py -p "An abstract river map" -o map.png
python3 scripts/gen_image.py -p "Use image 1 with the palette of image 2" \
  --ref map.png --ref renders/v01.png --model "$PPT_IMAGE_MODEL" -o study.png
```

## Editable pass

Start with `python editable/tools/render.py v01 --init --pptx-only`. This creates an example page module. An agent or author reconstructs each slide in Python. The tools render comparisons and check review status. They do not infer native objects from pixels automatically.

See the [parallel conversion playbook](references/editable-conversion.md), [editable toolkit](templates/editable/README.md), [style presets](references/style-presets.md) and [troubleshooting guide](references/pitfalls.md). Use `--no-editable` during initialization to skip the toolkit.

Run offline client tests from the repository root with `python3 -m unittest discover -s tests`. The code is available under the [MIT License](LICENSE).
