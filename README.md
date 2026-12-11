# Electrification and Equity — CSE 163 Final Project

Income, secondary markets, and policy thresholds in Washington State electric vehicle adoption.

## What is here

| Path | Purpose |
| --- | --- |
| `src/download.py` | Downloads the three source CSVs and checks their size and row count against the report's snapshot |
| `src/data.py` | Loaders, ZIP normalisation, aggregation, income quartiles, RQ3/RQ4 samples |
| `src/eda_report.py` | Computes every EDA statistic and writes the first fourteen figures (`fig01`–`fig14`) |
| `src/analysis.py` | Runs the four final analyses (RQ1–RQ4), writes `fig15`–`fig17` and `notes/results.json` |
| `tests/test_data.py`, `tests/test_eda_report.py`, `tests/test_analysis.py` | Unit tests on hand-built frames |
| `tests/test_cross_check.py` | Recomputes key aggregates from the raw CSVs with the `csv` module (skipped without `data/`) |
| `figures/` | Generated plots referenced by the reports |
| `notes/eda_stats.json` | Every EDA number quoted in `eda.pdf`, as computed |
| `notes/results.json` | Every result quoted in `report.pdf`, as computed |
| `report.md`, `style_report.css`, `build_report_pdf.sh` | Final report source and its build script |
| `report.pdf` | The final report (Part 3) |
| `slides.md`, `style_slides.css`, `build_slides_pdf.sh`, `slides.pdf` | Presentation slides (Part 4) and their build |
| `eda_report.md`, `style_eda.css`, `build_eda_pdf.sh`, `eda.pdf` | The Part 2 EDA report and its build, kept for provenance |

## Reproducing the analysis

Run every command from the project root.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

python src/download.py          # ~1.2 GB of CSVs into data/
MPLCONFIGDIR=.mplcache python src/eda_report.py   # EDA: fig01-fig14, notes/eda_stats.json
MPLCONFIGDIR=.mplcache python src/analysis.py     # final: fig15-fig17, notes/results.json
```

Expected run time on a laptop: `download.py` depends on your connection,
`eda_report.py` and `analysis.py` take about 15 seconds each.

`src/eda_report.py` regenerates the EDA figures and `notes/eda_stats.json`;
`src/analysis.py` regenerates the final figures and `notes/results.json`.
Both reports quote those JSON files directly, so prose and computation cannot
diverge. `src/analysis.py` takes about 15 seconds and ends by printing a
one-line summary per research question.

The report was computed from data downloaded on **2026-11-18**. The two DOL
datasets are live and refreshed monthly, so a later download will differ
slightly; `src/download.py` prints `CHANGED` when it does.

### Where each report figure comes from

Report figures are numbered in order of appearance, so their numbers differ
from the file names:

| Report figure | File | Written by |
| --- | --- | --- |
| Figure 1 | `figures/fig09_ev_density_vs_income.png` | `src/eda_report.py` |
| Figure 2 | `figures/fig10_ev_density_by_quartile.png` | `src/eda_report.py` |
| Figure 3 | `figures/fig15_rq1_bootstrap.png` | `src/analysis.py` |
| Figure 4 | `figures/fig11_used_share_by_quartile.png` | `src/eda_report.py` |
| Figure 5 | `figures/fig12_acquisitions_by_quartile.png` | `src/eda_report.py` |
| Figure 6 | `figures/fig06_king_share_new_titles.png` | `src/eda_report.py` |
| Figure 7 | `figures/fig14_price_by_range.png` | `src/eda_report.py` |
| Figure 8 | `figures/fig16_rq4_segmented_fit.png` | `src/analysis.py` |
| Figure 9 | `figures/fig17_rq4_coefficients.png` | `src/analysis.py` |
| Figure 10 | `figures/fig13_range_vs_d1_label.png` | `src/eda_report.py` |

## Tests and style

```bash
MPLCONFIGDIR=.mplcache python -m pytest tests/ -q   # 41 tests, about 20 s with data/ present
python -m flake8 src/ tests/
```

## Rebuilding the PDFs

`./build_report_pdf.sh` (final report), `./build_slides_pdf.sh` (slides) and
`./build_eda_pdf.sh` (Part 2 EDA) all convert their Markdown source to HTML
with pandoc, print it with headless Microsoft Edge, and stamp page numbers with `pypdf` and `reportlab` (both in
`requirements.txt`). The build scripts are optional: the PDFs are committed,
and reproducing the numbers does not require rebuilding them.

## Notes on the environment

The analysis runs on Python 3.9.6, which every pinned package supports;
`requirements.txt` records the exact versions used to produce the report.

## Data sources

- WA Dept. of Licensing, [Electric Vehicle Population Data](https://data.wa.gov/api/views/f6w7-q2d2/rows.csv?accessType=DOWNLOAD)
- WA Dept. of Licensing, [EV Title and Registration Activity](https://data.wa.gov/api/views/rpr4-cgyd/rows.csv?accessType=DOWNLOAD)
- IRS Statistics of Income, [ZIP Code Data TY2022](https://www.irs.gov/pub/irs-soi/22zpallagi.csv)

All three are public and need no account or API key. Raw data is gitignored
because of its size; `src/download.py` fetches it.
