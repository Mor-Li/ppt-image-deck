#!/usr/bin/env python3
"""Create a self-contained slide workspace, preserving existing files."""
import argparse
import json
import re
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
TEMPLATES = HERE / "templates"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--name", default="deck", help="Output filename stem")
    parser.add_argument("--title", default="A line through the city")
    parser.add_argument("--footer", default="")
    parser.add_argument("--accent-name", default="Deep Indigo")
    parser.add_argument("--accent-hex", default="#3B2F80")
    parser.add_argument("--assets-from", type=Path, help="Link an existing asset folder")
    parser.add_argument("--editable", action=argparse.BooleanOptionalAction, default=True)
    args = parser.parse_args()
    root = args.directory.expanduser().resolve()
    if root == HERE or root.is_relative_to(TEMPLATES):
        parser.error("Choose a workspace outside the templates and separate from the skill root.")
    if not re.fullmatch(r'[^\\/:*?"<>|\x00-\x1f]+', args.name) or not args.name.strip(". "):
        parser.error("--name must be a single filename stem")
    if not re.fullmatch(r"#[0-9a-fA-F]{6}", args.accent_hex):
        parser.error("Use a six-digit color such as '#3B2F80'")
    source = args.assets_from.expanduser().resolve() if args.assets_from else None
    if source and (not source.is_dir() or root.is_relative_to(source)):
        parser.error("--assets-from must be a separate, existing directory")
    for folder in ["scripts", "renders", "archive/zoom", "archive/prev_renders"]:
        (root / folder).mkdir(parents=True, exist_ok=True)
    assets = root / "assets"
    if source and not assets.exists() and not assets.is_symlink():
        assets.symlink_to(source, target_is_directory=True)
    else:
        assets.mkdir(exist_ok=True)

    settings = dict(name=args.name, title=args.title, footer=args.footer, accent_name=args.accent_name,
                    accent_hex=args.accent_hex, page_numbers=True)
    config = root / "deck.json"
    if config.exists():
        settings = json.loads(config.read_text(encoding="utf-8"))
        print("Keeping existing deck.json")
    else:
        config.write_text(json.dumps(settings, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    files = ["design.md", "narration.md", "pyproject.toml"]
    files.extend(f"scripts/{p.name}" for p in sorted((TEMPLATES / "scripts").iterdir())
                 if p.suffix in (".py", ".sh"))
    files.append("scripts/gen_image.py")
    if args.editable:
        files.extend(["editable/lib.py", "editable/README.md", "editable/tools/render.py",
                      "editable/tools/sync.py"])
        for folder in ["editable/pages", "editable/assets", "editable/qa"]:
            (root / folder).mkdir(parents=True, exist_ok=True)
    for rel in files:
        dest = root / rel
        if dest.exists() or dest.is_symlink():
            print("Kept", rel)
            continue
        dest.parent.mkdir(parents=True, exist_ok=True)
        src = (HERE if rel == "scripts/gen_image.py" else TEMPLATES) / rel
        if rel in ("design.md", "narration.md"):
            text = re.sub(r"{{(\w+)}}", lambda m: settings[m[1]], src.read_text(encoding="utf-8"))
            dest.write_text(text, encoding="utf-8")
        else:
            shutil.copyfile(src, dest)
        if dest.suffix == ".sh":
            dest.chmod(0o755)
    print(f"Ready in {root}. Review design.md, narration.md and scripts/render_pages.py.")


if __name__ == "__main__":
    main()
