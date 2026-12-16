#!/usr/bin/env python3
"""Write a folder of synthetic RIN-GUI-style CSV exports for smoke-testing the
plotting tools without bench data.

    python3 make_synthetic_data.py [out_dir]

Six scans on the PNA1-like three-band FFT grid (5.96 / 95.4 / 1526 Hz bins up
to ~3 MHz): a CONTROL, four candidates with different floors and spurs, and a
BACKGROUND run. Values are invented; they only exercise the tooling.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "data")
OUT.mkdir(parents=True, exist_ok=True)

# three-band grid like the Thorlabs PNA1 export (band joins at 24.4 and 390.6 kHz)
f1 = np.arange(9, 4097) * 5.960464
f2 = np.arange(257, 4097) * 95.367432
f3 = np.arange(257, 1968) * 1525.878906
FREQ = np.concatenate([f1, f2, f3])

rng = np.random.default_rng(7)


def spectrum(floor_db, corner_hz, spurs, wobble=0.6):
    """1/f knee + white floor + a few Gaussian spurs, with measurement noise."""
    psd = 10 ** (floor_db / 10) * (1 + corner_hz / FREQ)
    for f0, height_db, width in spurs:
        psd *= 1 + (10 ** (height_db / 10) - 1) * np.exp(-0.5 * ((FREQ - f0) / width) ** 2)
    rin_db = 10 * np.log10(psd) + rng.normal(0, wobble, FREQ.size)
    return rin_db


SCANS = {
    "CONTROL__Linear_Supply": spectrum(-147, 800, [(321e3, 36, 400), (60, 20, 2)]),
    "BACKGROUND__Detector_only": spectrum(-152, 200, [(321e3, 28, 400)]),
    "Vendor_A_Model_1": spectrum(-146, 1500, [(321e3, 36, 400), (65e3, 25, 900), (130e3, 18, 1200)]),
    "Vendor_B_Model_2": spectrum(-145, 3000, [(321e3, 36, 400), (250e3, 40, 2500), (500e3, 30, 4000)]),
    "Vendor_C_Model_3": spectrum(-147, 900, [(321e3, 36, 400), (195.3e3, 22, 800), (390.6e3, 34, 1500)]),
    "Vendor_D_Model_4": spectrum(-144, 6000, [(321e3, 36, 400), (1.2e6, 24, 20000)]),
}

for i, (name, rin_db) in enumerate(SCANS.items(), 1):
    psd = 10 ** (rin_db / 10)
    band = (FREQ >= 100) & (FREQ <= 3e6)
    rms_pct = 100 * np.sqrt(np.trapezoid(psd, FREQ))     # full band incl. <100 Hz
    v_dc = 2.47
    lines = [
        f"Test Name,{name}",
        f"Timestamp,09.29.2026:14:{10 + i:02d}:05",
        "Scans in Average,100",
        f"V_DC(V),{v_dc:.4f}",
        f"V_RMS(V),{v_dc * rms_pct / 100:.6e}",
        f"RMS_Noise %,{rms_pct:.6f}",
        "Termination,10 kOhm",
        "Frequency (Hz),Mag^2 (V^2),PSD (V^2/Hz),RIN (dBc/Hz)",
    ]
    mag2 = psd * v_dc ** 2 * np.gradient(FREQ)
    for f, m, p, r in zip(FREQ, mag2, psd * v_dc ** 2, rin_db):
        lines.append(f"{f:.6f},{m:.6e},{p:.6e},{r:.4f}")
    (OUT / f"{name}.csv").write_text("\n".join(lines) + "\n")
    print(f"wrote {OUT / (name + '.csv')}  ({FREQ.size} points, {rms_pct:.4f} % RMS)")
