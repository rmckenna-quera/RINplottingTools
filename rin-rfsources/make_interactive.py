#!/usr/bin/env python3
"""Build a self-contained interactive RIN explorer from every CSV in ./data.

    python3 make_interactive.py            # -> outputs/RIN_explorer.html
    python3 make_interactive.py --artifact # body-only fragment for publishing

Open the HTML file in any browser - no server, no network, nothing to install.
Click a trace in the legend to isolate it, Cmd/Ctrl-click to hide one, drag the
smoothing slider, or drop more CSVs straight onto the chart for a quick look
without re-running this script.
"""
from __future__ import annotations

import argparse
import json

import numpy as np

import rin_common as rc

TEMPLATE = rc.ROOT / "explorer_template.html"
DEFAULT_TITLE = rc.EXPERIMENT["title"]
DEFAULT_SUBTITLE = rc.EXPERIMENT["subtitle"]
PAGE_NAME = "RF Source RIN Explorer"


def build_payload():
    """Shared frequency axis + one RIN array per supply, in tenths of a dB."""
    series = rc.load_all()
    colors = rc.assign_colors([s[0] for s in series])
    ref_freq = None
    payload = []
    for label, freq, rin, _ in series:
        keep = np.isfinite(rin) & (freq >= rc.FMIN * 0.5) & (freq <= rc.FMAX)
        f, r = freq[keep], rin[keep]
        if ref_freq is None:
            ref_freq = f
        elif f.shape != ref_freq.shape or not np.allclose(f, ref_freq, rtol=1e-6):
            raise SystemExit(
                f"{label}: frequency axis differs from the first file. All scans "
                "must share one FFT grid for the compact export - re-export this "
                "one with the same span and resolution.")
        payload.append({"label": label, "color": colors[label],
                        "ref": rc.reference_kind(label),
                        "rin": np.rint(r * 10).astype(int).tolist()})

    return {
        "fmin": rc.FMIN, "fmax": rc.FMAX,
        "ymin": rc.YMIN, "ymax": rc.YMAX,
        "smoothAbove": rc.SMOOTH_ABOVE,
        "bandLo": rc.FMIN, "bandHi": rc.FMAX,
        "freq": [round(float(x), 3) for x in ref_freq],
        "series": payload,
    }


def main():
    ap = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--title", default=DEFAULT_TITLE)
    ap.add_argument("--subtitle", default=DEFAULT_SUBTITLE)
    ap.add_argument("--name", default=PAGE_NAME, help="browser tab / page name")
    ap.add_argument("--out", default="RIN_explorer.html")
    ap.add_argument("--artifact", action="store_true",
                    help="emit a body-only fragment (for publishing as an "
                         "Artifact) instead of a standalone document")
    args = ap.parse_args()

    data = build_payload()
    n = len(data["series"])
    unit = rc.plural(rc.EXPERIMENT.get('unit_noun', 'Supply')).lower()
    html = TEMPLATE.read_text()
    html = (html
            .replace("/*__EXTRA_CSS__*/", "")
            .replace("<!--__HEADER_EXTRA__-->", "")
            .replace("<!--__EXTRA_SECTIONS__-->", "")
            .replace("make_report.py", "make_interactive.py")
            .replace("RF Source RIN Survey", args.name)
            .replace("Bench record · 8 configurations", f"Interactive · {n} {unit}")
            .replace("RIN TESTING - RF source configurations driving AOM", args.title)
            .replace("EC111 vs G60M RF source, comparing output channel, output level, LP filtering and fan state · in-loop detector, servo closed", args.subtitle)
            .replace("100 Hz – 3 MHz", f"{rc.FMIN:g} Hz - {rc.FMAX/1e6:g} MHz")
            .replace("__RIN_DATA_JSON__",
                     json.dumps(data, separators=(",", ":"))))

    if not args.artifact:
        # The template is a fragment: title/link/style, then page markup. Split
        # at the first container div so each half lands in the right place.
        marker = '<div class="wrap">'
        head, _, body = html.partition(marker)
        html = ('<!doctype html>\n<html lang="en">\n<head>\n'
                '<meta charset="utf-8">\n'
                '<meta name="viewport" content="width=device-width,'
                'initial-scale=1">\n'
                '<style>body{margin:0}</style>\n'
                f'{head}</head>\n<body>\n{marker}{body}\n</body>\n</html>\n')

    rc.OUT.mkdir(exist_ok=True)
    path = rc.OUT / args.out
    path.write_text(html)
    print(f"wrote {path} ({n} traces, {len(html)/1024:.0f} KB)")


if __name__ == "__main__":
    main()
