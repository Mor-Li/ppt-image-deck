#!/usr/bin/env python3
"""Record per-slide review fingerprints and find pages that require new checks."""
import argparse
import hashlib
import sys
from pathlib import Path

ED = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ED.parent / "scripts"))
from deck import CONFIG, ROOT, page_ids


def fingerprint(pid):
    """Include the visual target, module, shared styling and page-local assets."""
    page = ED / "pages" / f"{pid}.py"
    assets = ED / "assets" / pid
    paths = [ROOT / "renders" / f"{pid}.png", page, ED / "lib.py", ROOT / "deck.json"]
    paths.extend(sorted(p for p in assets.rglob("*") if p.is_file()))
    digest = hashlib.sha256()
    if CONFIG.get("progress_bar", False):
        digest.update(str(len(page_ids())).encode() + b"\0")
    for path in paths:
        digest.update(path.relative_to(ROOT).as_posix().encode() + b"\0")
        digest.update(hashlib.sha256(path.read_bytes()).digest())
    return digest.hexdigest()


def record(pid):
    return ED / "reviews" / f"{pid}.sha256"


def stamp(pid):
    proof = ED / "qa" / pid / "rendered.sha256"
    digest = fingerprint(pid)
    if not proof.is_file() or proof.read_text().strip() != digest:
        raise SystemExit(f"{pid} needs a fresh visual comparison before review.")
    target = record(pid)
    target.parent.mkdir(exist_ok=True)
    target.write_text(digest + "\n", encoding="ascii")
    print(f"{pid} reviewed ({digest[:12]})")


def check():
    ids = page_ids()
    problems = []
    for pid in ids:
        if not (ED / "pages" / f"{pid}.py").is_file():
            problems.append(f"{pid} missing")
        elif not record(pid).is_file():
            problems.append(f"{pid} unreviewed")
        elif record(pid).read_text().strip() != fingerprint(pid):
            problems.append(f"{pid} changed")
    for path in sorted((ED / "pages").glob("v[0-9]*.py")):
        if path.stem not in ids:
            problems.append(f"{path.stem} has no matching render")
    if problems:
        raise SystemExit("\n".join(problems))
    print(f"{len(ids)} reviewed pages match their inputs.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("check")
    commands.add_parser("stamp").add_argument("pages", nargs="+")
    args = parser.parse_args()
    if args.command == "check":
        check()
    else:
        ids = page_ids()
        for pid in args.pages:
            if pid not in ids:
                parser.error(f"Unknown slide {pid}")
            stamp(pid)


if __name__ == "__main__":
    main()
