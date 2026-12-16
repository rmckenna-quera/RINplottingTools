# RIN survey tooling — experiment template

Overlay, rank and publish relative-intensity-noise (RIN) spectra exported by
the Thorlabs PNA1 RIN GUI (or `pna1_rin_logger.py`). One folder = one
experiment: clone this template, drop CSVs into `data/`, run the generators.

Clone it with the helper at the repo root rather than by hand — it fills in the
`EXPERIMENT` block for you:

```bash
python tools/new_experiment.py g60m-qual \
    --title "RIN TESTING - G60M qualification as EC111 replacement" \
    --subtitle "open loop, 200 MHz tone" --source "RF drive into AOM" \
    --unit Source --slide-title "RIN vs RF Source" --ymin -155 --ymax -75
# -> ./rin-g60m-qual/
```

## Control and background traces

A file whose label starts with `CONTROL` or `BACKGROUND` is treated as a
reference: it is drawn in a reserved neutral (near-black for the control, grey
for the background) instead of consuming one of the eight categorical colours,
which is what lets eight candidates plus two references share one set of axes.
`BACKGROUND` is also held out of the ranking and shown as a floor row.

## Layout

```
rin-<experiment>/
├── data/                       one CSV per unit, exported from the RIN GUI
├── outputs/                    generated PNG / PDF / CSV / HTML / PPTX (safe to delete)
├── rin_common.py               EXPERIMENT block, axis config, loader, log-binning, integration
├── make_plot.py                the overlay chart (PNG + PDF), or small multiples
├── make_table.py               the ranked integrated-RIN table (console + CSV)
├── make_interactive.py         the interactive explorer (single HTML file)
├── make_report.py              the full record: explorer + table + findings + source
├── make_slide.py               16:9 slide images (panels / overlay) and an optional .pptx
├── explorer_template.html      markup/CSS/JS the explorer is built from
├── report_sections.html        the extra sections make_report.py adds (findings prose lives here)
└── README.md
```

## Adding a unit

1. Drop its CSV into `data/`. **The file name becomes the legend label**, so
   name it the way you want it read: underscores become spaces and a double
   underscore becomes " - ". `Keysight_E36313A.csv` → `Keysight E36313A`;
   `CONTROL__Acopian_Linear.csv` → `CONTROL - Acopian Linear`.
2. Re-run the generators. Nothing else needs editing.

```bash
python make_plot.py           # outputs/RIN_spectra_comparison.png + .pdf
python make_table.py          # outputs/RIN_integrated_summary.csv
python make_interactive.py    # outputs/RIN_explorer.html
python make_report.py         # outputs/RIN_report.html
python make_slide.py --all --pptx   # outputs/RIN_slide_panels.png, RIN_slide_overlay.png, RIN_slides.pptx
```

Any file whose label starts with `CONTROL` sorts to the front of the legend;
everything else is alphabetical. Colors follow legend position, so **adding a
unit that sorts early will recolor the ones after it** — worth knowing if you
are comparing against a previously published figure. To pin a unit's color,
prefix the file name so its sort position is stable.

Requires Python 3 with `numpy` and `matplotlib`; `python-pptx` for the deck
(`pip install -r ../requirements.txt`).

## Common tweaks

All in `rin_common.py` unless noted:

| What | Where |
|---|---|
| Titles, source, load, unit noun, slide title | `EXPERIMENT` dict |
| Axis limits | `FMIN`/`FMAX` (10 Hz – 3 MHz), `YMIN`/`YMAX` |
| Integration band (ranking, legend values, slides) | `BAND_LO`/`BAND_HI` (100 Hz – 3 MHz) |
| Smoothing amount | `BINS_PER_DECADE` — 48 is heavy, 160 is default, 250 is light. Also `--bins` on the command line. `--bins 0` on `make_plot.py` / `make_slide.py` = raw. |
| Where smoothing starts | `SMOOTH_ABOVE` (default 1 kHz) |
| Title / subtitle per run | `--title` / `--subtitle` on any generator. `--subtitle ""` removes it. |
| Ranking band, sub-bands | `RANK_BAND`, `BANDS` in `make_table.py` (and `BANDS` in `make_report.py`) |
| Findings prose, conditions strip | `report_sections.html` |

```bash
python make_plot.py --bins 250 --subtitle "EAM-30, 50% power"
python make_plot.py --stem RIN_50pct     # write to a different file name
python make_plot.py --facet              # small multiples (automatic past 8 candidates)
```

## The interactive explorer

`make_interactive.py` writes one self-contained `outputs/RIN_explorer.html` —
no server, no network, nothing installed. Double-click it, or keep it open in a
tab while you measure. `--artifact` emits a body-only fragment for publishing
as a Claude artifact.

- **Click a trace in the legend** to isolate it: it comes forward at full weight
  and colour while everything else drops to a light grey backdrop. Click again
  to release. Hovering a legend entry previews the same thing.
- **Cmd/Ctrl-click** hides a trace outright; **Show all** clears everything.
- **Hover the chart** for a crosshair and every visible trace's value at that
  frequency, sorted high to low, with the nearest one bolded.
- **Smoothing slider** runs heavy → light → off; the top stop (the default) is
  the raw, unbinned spectrum. Below it, 24–400 bins/decade above 1 kHz,
  recomputed live from the raw data — the same binning `make_plot.py` does, so
  what you settle on with the slider is what to pass to `--bins`.
- **Drag CSVs onto the chart** to add scans without re-running anything. That is
  the quick look; dropping them in `data/` and regenerating is what makes them
  part of the record.

Each legend entry also shows that unit's integrated RIN over the plotted band.

The export assumes every scan shares one FFT grid (same span and resolution),
which lets the file store the frequency axis once — it is what keeps an
eight-trace page under half a megabyte. If a new export uses a different grid
the script stops and says which file, rather than silently misaligning it.

## The full record

`make_report.py` writes `outputs/RIN_report.html` — the same interactive chart
plus the measurement conditions, the ranked table regenerated from the current
data, the standing findings, and the complete source of every file in this
folder in a tabbed viewer. One file, openable anywhere, from which the whole
project can be rebuilt if the folder is ever lost (this repo was recovered that
way — see `RECOVERY_NOTES.md` at the repo root). Regenerate it whenever you add
a unit; the conditions strip and the table follow the data, the findings prose
is edited in `report_sections.html`.

## Slides

`make_slide.py` renders 16:9 (13.33 × 7.5 in, 150 dpi) slide images with the
house conventions: raw spectra by default, white background, thin lines. The
`panels` layout (default) gives one panel per trace, the others in grey behind
it, with the integrated RIN in bold under each panel title; `overlay` puts
everything on one set of axes with the integrated RIN in the legend. `--all`
renders both, `--pptx` wraps the images into `outputs/RIN_slides.pptx` (one
image per slide, full bleed) when `python-pptx` is installed.

## How the scripts treat the data

**Plot.** Raw spectrum below 1 kHz; above it, points are averaged into
log-spaced bins. The averaging happens in linear power, not in dB, so each bin
keeps the noise power it contains and narrow spurs stay at their real height
instead of being pulled down by quiet neighbours. This is cosmetic only — the
table, legend and slides always integrate the raw data.

**Table.** Integrated RIN is `sqrt(∫ PSD df)` over a band, reported as %RMS.
Ranking uses 100 Hz – 3 MHz to match the plot window. The `full-band` column is
the instrument's own RMS figure from the CSV preamble, which includes
everything below 100 Hz and so is always larger.

**CSV format expected.** A `key,value` preamble (the loader needs
`RMS_Noise %`, `V_RMS(V)`, `Scans in Average`, `Timestamp`), then a header row
beginning `Frequency (Hz)`, then four columns; column 0 is frequency and
column 3 is RIN in dBc/Hz.

## Colors

The palette is a validated categorical set — eight hues, fixed order, checked
for colorblind separation against a white background. Slots are never cycled,
so past **eight candidates** `make_plot.py` switches automatically to small
multiples (one panel per unit, the rest in gray behind it). Force that layout
any time with `--facet`. If you need a ninth trace on one set of axes, the
honest options are faceting or dropping a unit — not a ninth hue.
