#!/usr/bin/env python3
"""Shared loading / binning helpers for the PSU RIN comparison.

Reads the CSV exports produced by the RIN measurement GUI. Each file has a
short key,value preamble followed by a `Frequency (Hz),...` header row and the
spectrum itself. Column 0 is frequency, column 3 is RIN in dBc/Hz.
"""
from __future__ import annotations

import re
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
OUT = ROOT / "outputs"

# --- experiment identity ----------------------------------------------------
# Shown on the plot, explorer, report and slides; edit for a new experiment.
# (tools/new_experiment.py fills this in when it clones the template.)
EXPERIMENT = {
    "title": "RIN TESTING - <what is being compared>",
    "subtitle": "<device under test, operating point, detector arrangement>",
    "source": "<light source / signal path>",      # "Source" in the conditions strip
    "load": "10 kΩ",                                # detector termination
    "unit_noun": "Supply",                          # table column header: Supply / Configuration / Source
    "slide_title": "RIN vs <variable>",             # make_slide.py title
}

# --- plot configuration -----------------------------------------------------
FMIN, FMAX = 10.0, 3.0e6       # x-axis limits, Hz
# Integration band for the ranking, legend values and slides. Kept separate
# from the axis window so widening the plot does not change the numbers.
BAND_LO, BAND_HI = 100.0, 3.0e6
BAND_LABEL = f"{BAND_LO:g} Hz – {BAND_HI/1e6:g} MHz"
YMIN, YMAX = -155.0, -75.0     # y-axis limits, dBc/Hz
SMOOTH_ABOVE = 1.0e3           # raw spectrum below this, log-binned above
BINS_PER_DECADE = 160          # lower = smoother. 48 is heavy, 250 is light.

# Validated categorical palette (dataviz skill, light surface, adjacent pairs).
# Slots are assigned in fixed order and NEVER cycled - see README if you have
# more than 8 supplies to compare.
COLORS = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100",
          "#e87ba4", "#008300", "#4a3aa7", "#e34948"]
MAX_OVERLAY = len(COLORS)

# Reference traces are not candidates being compared against each other, so
# they are drawn in reserved neutrals and never consume a categorical slot:
# the control is the thing everything is measured against, and the background
# is the noise floor. That also keeps eight slots free for eight candidates.
REFERENCE_PREFIXES = ("CONTROL", "BACKGROUND")
REF_COLORS = {"CONTROL": "#111511", "BACKGROUND": "#9aa197"}
REF_WIDTHS = {"CONTROL": 1.5, "BACKGROUND": 0.8}


def plural(noun: str) -> str:
    """Supply -> Supplies, Configuration -> Configurations, Source -> Sources."""
    if noun.endswith("y") and noun[-2:-1].lower() not in "aeiou":
        return noun[:-1] + "ies"
    return noun + ("es" if noun.endswith(("s", "x", "ch", "sh")) else "s")


def reference_kind(label):
    """'CONTROL', 'BACKGROUND', or None for an ordinary candidate."""
    up = label.upper()
    for pre in REFERENCE_PREFIXES:
        if up.startswith(pre):
            return pre
    return None


def assign_colors(labels):
    """Map each label to a colour: references reserved, candidates in slot order."""
    out, slot = {}, 0
    for label in labels:
        kind = reference_kind(label)
        if kind:
            out[label] = REF_COLORS[kind]
        else:
            out[label] = COLORS[slot % len(COLORS)]
            slot += 1
    return out

INK, MUTED, GRID, AXIS = "#0b0b0b", "#52514e", "#d8d7d0", "#8f8d87"
CONTEXT = "#d9d8d2"            # gray backdrop traces in small-multiples mode


def pretty_label(stem: str) -> str:
    """Turn a data file name into a legend label.

    `Keysight_N5765A`            -> `Keysight N5765A`
    `CONTROL__Acopian_Linear`    -> `CONTROL - Acopian Linear`
    A leading 8-hex-char upload prefix, if present, is stripped.
    """
    stem = re.sub(r"^[0-9a-f]{8}-", "", stem)
    label = stem.replace("_", " ")
    return re.sub(r"\s{2,}", " - ", label).strip()


def load(path: Path):
    """Return (label, freq, rin_dBc_per_Hz, preamble_dict) for one CSV."""
    lines = path.read_text().splitlines(keepends=True)
    header_idx, meta = None, {}
    for i, line in enumerate(lines):
        if line.startswith("Frequency (Hz)"):
            header_idx = i
            break
        key, _, val = line.partition(",")
        meta[key.strip()] = val.strip()
    if header_idx is None:
        raise ValueError(f"{path.name}: no 'Frequency (Hz)' header row found")
    arr = np.genfromtxt(lines[header_idx + 1:], delimiter=",")
    return pretty_label(path.stem), arr[:, 0], arr[:, 3], meta


def load_all(data_dir: Path = DATA):
    """Load every CSV in `data_dir`: control first, candidates, background last."""
    files = sorted(Path(data_dir).glob("*.csv"))
    if not files:
        raise SystemExit(f"no CSVs found in {data_dir}")
    series = [load(p) for p in files]
    rank = {"CONTROL": 0, None: 1, "BACKGROUND": 2}
    series.sort(key=lambda s: (rank[reference_kind(s[0])], s[0].lower()))
    return series


def logbin(freq, rin, f_start=SMOOTH_ABOVE, per_decade=BINS_PER_DECADE):
    """Raw points below `f_start`; power-averaged log bins above it.

    Averaging happens in linear power (not dB), so binning preserves the
    integrated noise in each bin and narrow spurs survive as real peaks
    rather than being pulled down by neighbouring bins.
    """
    lo = freq < f_start
    f_out, r_out = [freq[lo]], [rin[lo]]
    fh, rh = freq[~lo], rin[~lo]
    if fh.size:
        n = max(1, int(np.ceil(np.log10(fh.max() / f_start) * per_decade)))
        edges = np.logspace(np.log10(f_start), np.log10(fh.max() * 1.0001), n + 1)
        idx = np.digitize(fh, edges) - 1
        lin = 10 ** (rh / 10.0)
        for b in range(n):
            m = idx == b
            if m.any():
                f_out.append(np.array([np.exp(np.log(fh[m]).mean())]))
                r_out.append(np.array([10 * np.log10(lin[m].mean())]))
    return np.concatenate(f_out), np.concatenate(r_out)


def integrate(freq, rin, lo, hi):
    """Integrated RIN over [lo, hi] as fractional RMS (multiply by 100 for %)."""
    m = np.isfinite(rin) & (freq >= lo) & (freq <= hi)
    return float(np.sqrt(np.trapezoid(10 ** (rin[m] / 10.0), freq[m])))
