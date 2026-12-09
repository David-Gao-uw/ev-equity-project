#!/usr/bin/env bash
# Rebuild slides.pdf from slides.md (pandoc -> headless Edge, 16:9 landscape).
set -euo pipefail
cd "$(dirname "$0")"
EDGE="/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge"

pandoc slides.md -f markdown -t html5 -s --css style_slides.css \
  --metadata title-prefix="CSE 163 slides" -o slides.html

"$EDGE" --headless=new --no-sandbox --disable-gpu \
  --disable-software-rasterizer --no-pdf-header-footer \
  --user-data-dir=/tmp/edge-pdf-slides \
  --print-to-pdf="$PWD/slides.pdf" "file://$PWD/slides.html" \
  2>&1 | grep -E "bytes written" || true

rm -f slides.html
