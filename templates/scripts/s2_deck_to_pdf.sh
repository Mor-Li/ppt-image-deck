#!/usr/bin/env bash
# Export a fresh, uniquely named copy so an open document cannot shadow the build.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
if [[ $# -eq 0 ]]; then
    name=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1], encoding="utf8"))["name"])' "$root/deck.json")
    src="$root/$name.pptx"
    dest="$root/$name.pdf"
elif [[ $# -eq 2 ]]; then
    src=$1
    dest=$2
else
    echo "Usage: $0 [input.pptx output.pdf]" >&2
    exit 2
fi
[[ -f "$src" && "$dest" == *.pdf ]] || { echo "Check input file and PDF destination." >&2; exit 2; }
engine=${PPT_RENDERER:-auto}
if [[ $engine == auto ]]; then
    engine=libreoffice
    if [[ $(uname) == Darwin && -d "/Applications/Microsoft PowerPoint.app" ]]; then
        engine=powerpoint
    fi
fi
mkdir -p "$root/archive" "$(dirname "$dest")"
if [[ $engine == powerpoint ]]; then
    # Open the target .pptx in place (after quitting PowerPoint to avoid stale cache)
    # so macOS PowerPoint does not repeatedly prompt for access to new random temp files.
    osascript -e 'tell application "Microsoft PowerPoint" to quit saving no' 2>/dev/null || true
    sleep 2
    python3 -c '
import fcntl, os, sys
lock = open(sys.argv[1], "a")
fcntl.flock(lock, fcntl.LOCK_EX)
os.set_inheritable(lock.fileno(), True)
os.execvp("osascript", ["osascript", "-", *sys.argv[2:]])
' "$root/archive/powerpoint.lock" "$src" "$dest" <<'APPLESCRIPT'
on run argv
    set inFile to POSIX file (item 1 of argv)
    set outFile to POSIX file (item 2 of argv)
    with timeout of 600 seconds
        tell application "Microsoft PowerPoint"
            open inFile
            set doc to active presentation
            try
                save doc in outFile as save as PDF
            on error errText number errNum
                close doc saving no
                error errText number errNum
            end try
            close doc saving no
        end tell
    end timeout
end run
APPLESCRIPT
elif [[ $engine == libreoffice ]]; then
    work=$(mktemp -d "$root/archive/export.XXXXXXXX")
    base="$work/${work##*/}"
    cleanup() { rm -rf "$work"; }
    trap cleanup EXIT
    cp "$src" "$base.pptx"
    office=$(command -v soffice || command -v libreoffice || echo /Applications/LibreOffice.app/Contents/MacOS/soffice)
    [[ -x "$office" ]] || { echo "Install LibreOffice or select PowerPoint on macOS." >&2; exit 1; }
    profile=$(python3 -c 'import pathlib,sys; print(pathlib.Path(sys.argv[1]).as_uri())' "$work/profile")
    "$office" "-env:UserInstallation=$profile" --headless --convert-to pdf --outdir "$work" "$base.pptx"
    [[ -s "$base.pdf" ]] || { echo "No PDF produced." >&2; exit 1; }
    mv -f "$base.pdf" "$dest"
else
    echo "PPT_RENDERER must be auto, libreoffice or powerpoint." >&2
    exit 2
fi
[[ -s "$dest" ]] || { echo "No PDF produced." >&2; exit 1; }
echo "$dest"
