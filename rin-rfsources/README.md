> **Recovered folder.** Scripts, findings and this README were rebuilt on
> 16 Dec 2026 from the published "RF Source RIN Survey" artifact (see
> `../RECOVERY_NOTES.md`). `data/` is empty — the CSV exports were not in the
> page. `make_slide.py` is a later addition.

# RIN TESTING — RF source configurations driving AOM

Overlay and rank relative-intensity-noise spectra for the RF drive chain into
the AOM: EC111 against the G60M RF SOM, comparing output channel (out0/out4),
output level, the 10–2500 MHz low-pass filter, and fan state. The detector is
the AOM servo's own (in-loop) photodiode — see the reading notes. Built 2026-09-30
from eight scans taken 29 Sep 2026.

Sibling projects: `rin-project/` (EAM-30 amplifier supply survey) and
`rin-24v-psu/` (24 V supplies for these same RF chains). Same scripts, different
data and axis windows.

## Control and background traces

A file whose label starts with `CONTROL` or `BACKGROUND` is treated as a
reference: it is drawn in a reserved neutral (near-black for the control, grey
for the background) instead of consuming one of the eight categorical colours,
which is what lets eight candidates plus two references share one set of axes.
`BACKGROUND` is also held out of the ranking and shown as a floor row.

## Layout

```
rin-project/
├── data/                       one CSV per supply, exported from the RIN GUI
├── outputs/                    generated PNG / PDF / CSV (safe to delete)
├── rin_common.py               loader, log-binning, integration, plot config
├── make_plot.py                the overlay chart (PNG + PDF)
├── make_table.py               the ranked integrated-RIN table
├── make_interactive.py         the interactive explorer (single HTML file)
├── make_report.py              the full record: explorer + table + source
├── explorer_template.html      markup/CSS/JS the explorer is built from
├── report_sections.html        the extra sections make_report.py adds
└── README.md
```

## Adding a supply

1. Drop its CSV into `data/`. **The file name becomes the legend label**, so
   name it the way you want it read: underscores become spaces and a double
   underscore becomes " - ". `Keysight_E36313A.csv` → `Keysight E36313A`;
   `CONTROL__Acopian_Linear.csv` → `CONTROL - Acopian Linear`.
2. Re-run both scripts. Nothing else needs editing.

```bash
python3 make_plot.py          # outputs/RIN_spectra_comparison.png + .pdf
python3 make_table.py         # outputs/RIN_integrated_summary.csv
python3 make_interactive.py   # outputs/RIN_explorer.html
python3 make_report.py        # outputs/RIN_report.html
```

Any file whose label starts with `CONTROL` sorts to the front of the legend;
everything else is alphabetical. Colors follow legend position, so **adding a
supply that sorts early will recolor the ones after it** — worth knowing if
you are comparing against a previously published figure. To pin a supply's
color, prefix the file name so its sort position is stable.

Requires Python 3 with `numpy` and `matplotlib` (`pip install numpy matplotlib`).

## Common tweaks

All in `rin_common.py` unless noted:

| What | Where |
|---|---|
| Axis limits | `FMIN`/`FMAX` (10 Hz – 3 MHz), `YMIN`/`YMAX` |
| Integration band (ranking, legend values, slides) | `BAND_LO`/`BAND_HI` (100 Hz – 3 MHz) |
| Smoothing amount | `BINS_PER_DECADE` — 48 is heavy, 160 is current, 250 is light. Also `--bins` on the command line. |
| Where smoothing starts | `SMOOTH_ABOVE` (default 1 kHz) |
| Title / subtitle | `--title` / `--subtitle` on `make_plot.py`, or the `DEFAULT_*` constants in it. `--subtitle ""` removes it. |
| Ranking band, sub-bands | `RANK_BAND`, `BANDS` in `make_table.py` |

```bash
python3 make_plot.py --bins 250 --subtitle "EAM-30, 50% power"
python3 make_plot.py --stem RIN_50pct     # write to a different file name
```

## The interactive explorer

`make_interactive.py` writes one self-contained `outputs/RIN_explorer.html` —
no server, no network, nothing installed. Double-click it, or keep it open in a
tab while you measure.

- **Click a trace in the legend** to isolate it: it comes forward at full weight
  and colour while everything else drops to a light grey backdrop. Click again
  to release. Hovering a legend entry previews the same thing.
- **Cmd/Ctrl-click** hides a trace outright; **Show all** clears everything.
- **Hover the chart** for a crosshair and every visible trace's value at that
  frequency, sorted high to low, with the nearest one bolded.
- **Smoothing slider**, 24–400 bins/decade above 1 kHz, recomputed live from the
  raw data — the same binning `make_plot.py` does, so what you settle on with the
  slider is what to pass to `--bins`.
- **Drag CSVs onto the chart** to add scans without re-running anything. That is
  the quick look; dropping them in `data/` and regenerating is what makes them
  part of the record.

Each legend entry also shows that supply's integrated RIN over the plotted band.

The export assumes every scan shares one FFT grid (same span and resolution),
which lets the file store the frequency axis once — it is what keeps a
six-supply page under half a megabyte. If a new export uses a different grid the
script stops and says which file, rather than silently misaligning it.

## The full record

`make_report.py` writes `outputs/RIN_report.html` — the same interactive chart
plus the measurement conditions, the ranked table regenerated from the current
data, the standing findings, and the complete source of every file in this
project in a tabbed viewer. One file, openable anywhere, from which the whole
project can be retyped if the folder is ever lost. Regenerate it whenever you
add a supply; the conditions strip and the table follow the data, the findings
prose is edited in `report_sections.html`.

## How the scripts treat the data

**Plot.** Raw spectrum below 1 kHz; above it, points are averaged into
log-spaced bins. The averaging happens in linear power, not in dB, so each bin
keeps the noise power it contains and narrow spurs stay at their real height
instead of being pulled down by quiet neighbours. This is cosmetic only — the
table always integrates the raw data.

**Table.** Integrated RIN is `sqrt(∫ PSD df)` over a band, reported as %RMS.
Ranking uses 100 Hz – 3 MHz to match the plot window. The `full-band` column is
the instrument's own RMS figure from the CSV preamble, which includes
everything below 100 Hz and so is always larger.

## Colors

The palette is a validated categorical set — eight hues, fixed order, checked
for colorblind separation against a white background. Slots are never cycled,
so past **eight supplies** `make_plot.py` switches automatically to small
multiples (one panel per supply, the rest in gray behind it). Force that layout
any time with `--facet`. If you need a ninth trace on one set of axes, the
honest options are faceting or dropping a supply — not a ninth hue.

## Results as of 2026-09-30 (eight configurations)

Integrated RIN, 100 Hz – 3 MHz, best to worst:

| # | Configuration | 100 Hz–3 MHz | dBc |
|---|---|---|---|
| 1 | EC111 out0 | 0.1412 % | −57.0 |
| 2 | G60M out0 full power | 0.1452 % | −56.8 |
| 3 | G60M out4 full power | 0.1468 % | −56.7 |
| 4 | G60M out0 no fan | 0.1492 % | −56.5 |
| 5 | G60M out0 no filter | 0.1539 % | −56.3 |
| 6 | G60M out4 no fan | 0.1639 % | −55.7 |
| 7 | G60M out4 | 0.1646 % | −55.7 |
| 8 | G60M out0 LP filter 10–2500 MHz | 0.2212 % | −53.1 |

Reading notes (revised 2026-10-07):

- **In-loop measurement.** The same PD drives the AOM intensity servo and
  records RIN. Below the loop bandwidth the trace is suppressed while the servo
  writes the detector's own noise onto the beam; well above crossover in-loop
  and out-of-loop converge. The quiet, identical traces below ~60 kHz are not
  beam RIN.
- **The servo is oscillating.** A harmonic comb with fundamental F moving with
  configuration (256–261 kHz G60M out0, 280–288 kHz out4, ~293 kHz EC111),
  harmonics to 10F plus an F/2 cluster, carries ~99 % of the integrated power.
  Spurs removed, every configuration is 13–16 m% — the same as the August 24 V
  supply survey. Implied loop delay τ ≈ 0.85–1 µs (f ≈ 1/4τ).
- **The ranking measures servo phase margin, not source noise.** LP filter adds
  phase lag (worst); full power lowers AOM slope and loop gain (hump, not line);
  out0/out4 differ in output level; fan off turns smeared humps into sharp
  lines without changing the integral. EC111 vs G60M is not comparable here.
- **Not the supplies.** August survey: DP832 with cap 15.8 m%, GW Instek
  PSU3050 (now the servo's ±15 V supply) 15.4 m%, no comb in either.
- **G60M clock family** at n × 195.3125 kHz (25 MHz/128), every G60M run, absent
  with EC111; 5–7 m%, i.e. 10–20 % of the clean baseline power.
- **Fixed lines.** 321.2 kHz (+642.4, 963 kHz) present since August, including
  the AOM-bypassed background — seed/detection chain or ambient; ~8 dB stronger
  now. 206.5 kHz, 499 kHz, 2.27 MHz new since August. Together ~12 m%.
- **Next:** out-of-loop PD; loop transfer function per configuration; open-loop
  and reduced-gain runs; repeat the source comparison out of loop at matched
  diffraction efficiency.
- One scan per configuration (29 Sep 2026); DC level 2.46–2.49 V vs 2.91–2.94 V
  in August; matrix incomplete.
