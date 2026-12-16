#!/usr/bin/env python3
"""Rank every supply in ./data by integrated RIN, best to worst.

    python3 make_table.py

Prints a table and writes outputs/RIN_integrated_summary.csv.

Integrated RIN is the square root of the RIN PSD integrated over a band,
expressed as fractional RMS (x100 for %). The ranking band is rc.BAND_LO -
rc.BAND_HI (100 Hz - 3 MHz); the sub-bands show where each supply's contribution sits.
The rightmost column is the instrument's own full-band RMS figure straight
from the CSV preamble (it includes everything below 100 Hz, so it is always
larger).
"""
from __future__ import annotations

import csv

import numpy as np

import rin_common as rc

BANDS = [("100 Hz-1 kHz", 100.0, 1e3),
         ("1-10 kHz", 1e3, 1e4),
         ("10 kHz-3 MHz", 1e4, 3e6)]
RANK_BAND = (rc.BAND_LABEL, rc.BAND_LO, rc.BAND_HI)


def main():
    rows, refs = [], []
    for label, freq, rin, meta in rc.load_all():
        # RMS_Noise % in the CSV preamble is already a percentage
        row = {"label": label, "full_pct": float(meta["RMS_Noise %"])}
        frac = rc.integrate(freq, rin, RANK_BAND[1], RANK_BAND[2])
        row["rank_pct"] = frac * 100
        row["rank_db"] = 20 * np.log10(frac)
        for name, lo, hi in BANDS:
            row[name] = rc.integrate(freq, rin, lo, hi) * 100
        (refs if rc.reference_kind(label) == "BACKGROUND" else rows).append(row)
    rows.sort(key=lambda r: r["rank_pct"])

    w = max(len(r["label"]) for r in rows) + 2
    hdr = (f"{'#':>2} {'Supply':{w}s} {'100Hz-3MHz':>12s} {'dBc':>7s} "
           f"{'100Hz-1kHz':>11s} {'1-10kHz':>10s} {'10kHz-3MHz':>11s} "
           f"{'full-band':>10s}")
    print(hdr)
    print("-" * len(hdr))
    for i, r in enumerate(rows, 1):
        print(f"{i:>2} {r['label']:{w}s} {r['rank_pct']*1e3:9.3f} m% "
              f"{r['rank_db']:7.1f} {r['100 Hz-1 kHz']*1e3:8.3f} m% "
              f"{r['1-10 kHz']*1e3:7.3f} m% {r['10 kHz-3 MHz']*1e3:8.3f} m% "
              f"{r['full_pct']*1e3:7.3f} m%")

    for r in refs:
        print(f"{'--':>2} {r['label']:{w}s} {r['rank_pct']*1e3:9.3f} m% "
              f"{r['rank_db']:7.1f} {r['100 Hz-1 kHz']*1e3:8.3f} m% "
              f"{r['1-10 kHz']*1e3:7.3f} m% {r['10 kHz-3 MHz']*1e3:8.3f} m% "
              f"{r['full_pct']*1e3:7.3f} m%   (floor, not ranked)")

    rc.OUT.mkdir(exist_ok=True)
    path = rc.OUT / "RIN_integrated_summary.csv"
    with path.open("w", newline="") as fh:
        out = csv.writer(fh)
        out.writerow(["Rank", "Supply", "Integrated RIN 100Hz-3MHz (%RMS)",
                      "dBc", "100Hz-1kHz (%RMS)", "1-10kHz (%RMS)",
                      "10kHz-3MHz (%RMS)",
                      "Instrument full-band RMS noise (%)"])
        for i, r in enumerate(rows + refs, 1):
            i = i if i <= len(rows) else ""
            out.writerow([i, r["label"], f"{r['rank_pct']:.5f}",
                          f"{r['rank_db']:.1f}", f"{r['100 Hz-1 kHz']:.5f}",
                          f"{r['1-10 kHz']:.5f}", f"{r['10 kHz-3 MHz']:.5f}",
                          f"{r['full_pct']:.5f}"])
    print(f"\nwrote {path}")


if __name__ == "__main__":
    main()
