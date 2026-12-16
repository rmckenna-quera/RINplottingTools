# RINplottingTools

Scripts for turning a folder of RIN (relative intensity noise) CSV exports —
from the Thorlabs PNA1 GUI or `pna1_rin_logger.py` — into the standard set of
deliverables used in the supply, RF-source and G60M qualification surveys:

| Output | Generator | What it is |
|---|---|---|
| `RIN_spectra_comparison.png/.pdf` | `make_plot.py` | overlay chart; small multiples with `--facet` |
| `RIN_integrated_summary.csv` | `make_table.py` | ranked integrated RIN, 100 Hz – 3 MHz, with sub-bands |
| `RIN_explorer.html` | `make_interactive.py` | self-contained interactive explorer (click-to-isolate legend, smoothing slider, drag-and-drop CSVs) |
| `RIN_report.html` | `make_report.py` | the full bench record: explorer + conditions + ranked table + findings + the complete project source in a tabbed viewer — this is what gets published as the "… RIN Survey" artifact |
| `RIN_slide_*.png`, `RIN_slides.pptx` | `make_slide.py` | 16:9 slide images (panels / overlay) and a PowerPoint deck |

Conventions baked in: white background, thin solid lines, one colour per trace
from a fixed eight-hue palette, `CONTROL`/`BACKGROUND` traces in reserved
neutrals, x log 100 Hz – 3 MHz, y in dBc/Hz with 10 dB gridlines, raw spectrum
below 1 kHz and power-averaged log-binning above it (smoothing off by default
in the explorer and slides). Integrated RIN is always computed from the
unbinned data.

## Repo layout

```
RINplottingTools/
├── rin-template/        the tooling, ready to clone — one folder per experiment
├── rin-rfsources/       the "RF Source RIN Survey" experiment as recovered from its
│                        published artifact (scripts, README with results, findings prose;
│                        the CSV data itself is not in the repo)
├── tools/
│   ├── new_experiment.py      clone rin-template/ → rin-<slug>/ and fill in the EXPERIMENT block
│   └── make_synthetic_data.py write six synthetic CSVs for smoke-testing the tooling
├── requirements.txt
└── RECOVERY_NOTES.md    where these files came from and what changed on the way
```

## Quick start

```bash
pip install -r requirements.txt

# new experiment
python tools/new_experiment.py g60m-qual \
    --title "RIN TESTING - G60M qualification as EC111 replacement" \
    --subtitle "open loop, 200 MHz tone" --source "RF drive into AOM" \
    --unit Source --slide-title "RIN vs RF Source" --ymin -155 --ymax -75
cd rin-g60m-qual
#   copy the GUI CSV exports into data/  (file name = legend label; CONTROL__x.csv, BACKGROUND__y.csv are references)
python make_plot.py && python make_table.py && python make_interactive.py && python make_report.py
python make_slide.py --all --pptx
```

Smoke test without bench data:

```bash
python tools/new_experiment.py smoke --title "RIN TESTING - smoke test"
python tools/make_synthetic_data.py rin-smoke/data
cd rin-smoke && python make_report.py && python make_slide.py --all
```

See `rin-template/README.md` for the per-folder details (adding units, tweaks,
how binning and integration are done, the explorer's controls).

## Publishing

`make_report.py --artifact` and `make_interactive.py --artifact` emit body-only
fragments for publishing as Claude artifacts; without the flag they write
complete standalone HTML files. Each published survey page carries the
complete source in its "The project, in full" tab, so an experiment can be
rebuilt from the page alone — which is how this repo was reconstructed.
