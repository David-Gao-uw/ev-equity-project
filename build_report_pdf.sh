#!/usr/bin/env bash
# Rebuild report.pdf from report.md (pandoc -> Edge print -> page numbers).
set -euo pipefail
cd "$(dirname "$0")"
EDGE="/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge"

pandoc report.md -f markdown -t html5 -s --css style_report.css \
  --metadata title-prefix="CSE 163 Report" -o report.html

"$EDGE" --headless=new --no-sandbox --disable-gpu \
  --disable-software-rasterizer --no-pdf-header-footer \
  --user-data-dir=/tmp/edge-pdf-report \
  --print-to-pdf="$PWD/report_raw.pdf" "file://$PWD/report.html" \
  2>&1 | grep -E "bytes written" || true

./.venv/bin/python - <<'PY'
from pypdf import PdfReader, PdfWriter
from reportlab.pdfgen import canvas
import io

reader = PdfReader("report_raw.pdf")
total = len(reader.pages)
writer = PdfWriter()
for index, page in enumerate(reader.pages, start=1):
    width = float(page.mediabox.width)
    height = float(page.mediabox.height)
    buffer = io.BytesIO()
    overlay = canvas.Canvas(buffer, pagesize=(width, height))
    overlay.setFont("Times-Roman", 10)
    overlay.drawCentredString(width / 2, 0.42 * 72, f"Page {index} of {total}")
    overlay.save()
    buffer.seek(0)
    page.merge_page(PdfReader(buffer).pages[0])
    writer.add_page(page)
with open("report.pdf", "wb") as out:
    writer.write(out)
print(f"report.pdf written: {total} pages")
PY
rm -f report_raw.pdf report.html
