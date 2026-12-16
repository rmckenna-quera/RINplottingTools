#!/usr/bin/env python3
"""Render presentation-ready 16:9 slide images (and optionally a .pptx deck)
from every RIN CSV in ./data.

    python3 make_slide.py                   # outputs/RIN_slide_panels.png
    python3 make_slide.py --layout overlay  # outputs/RIN_slide_overlay.png
    python3 make_slide.py --all             # both layouts
    python3 make_slide.py --all --pptx      # ...plus outputs/RIN_slides.pptx

Slides follow the house conventions: raw (unbinned) spectra by default, white
background, thin solid lines, one colour per trace, x log 100 Hz – 3 MHz, y in
dBc/Hz with 10 dB gridlines. The panels layout gives one panel per trace with
the integrated RIN over the plot band in bold under each panel title; the
overlay layout puts everything on one set of axes with the integrated RIN
appended to each legend entry. `--bins N` applies the same log-binning that
make_plot.py uses if a smoothed slide is wanted.

The .pptx export needs python-pptx (`pip install python-pptx`); without it the
PNGs are still written and the deck step is skipped with a note.
"""
from __future__ import annotations

import argparse
import math

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

import make_plot as mp
import rin_common as rc

SLIDE_W, SLIDE_H = 13.333, 7.5          # inches, 16:9 (PowerPoint widescreen)
DPI = 150
DEFAULT_TITLE = rc.EXPERIMENT.get("slide_title", rc.EXPERIMENT["title"])
DEFAULT_SUBTITLE = rc.EXPERIMENT.get("subtitle", "")


def integrated_pct(series):
    """label -> integrated RIN over the plot band, in % RMS (unbinned data)."""
    return {label: rc.integrate(freq, rin, rc.FMIN, rc.FMAX) * 100
            for label, freq, rin, _ in series}


def slide_frame(title, subtitle):
    fig = plt.figure(figsize=(SLIDE_W, SLIDE_H), dpi=DPI)
    fig.patch.set_facecolor("white")
    fig.text(0.04, 0.945, title, fontsize=22, fontweight="semibold",
             color=rc.INK, ha="left", va="top")
    if subtitle:
        fig.text(0.04, 0.885, subtitle, fontsize=13, color=rc.MUTED,
                 ha="left", va="top")
    return fig


def overlay_slide(traces, integ, title, subtitle):
    fig = slide_frame(title, subtitle)
    top = 0.80 if subtitle else 0.86
    ax = fig.add_axes([0.07, 0.11, 0.90, top - 0.11])
    ax.set_facecolor("white")
    colors = rc.assign_colors([t[0] for t in traces])
    ordered = sorted(traces, key=lambda t: 0 if rc.reference_kind(t[0]) else 1)
    for label, f, r in ordered:
        kind = rc.reference_kind(label)
        ax.plot(f, r, color=colors[label], lw=rc.REF_WIDTHS.get(kind, 0.9),
                solid_joinstyle="round", solid_capstyle="round",
                label=f"{label}  —  {integ[label]:.4f} %",
                zorder=2 if kind else 3)
    mp.style_axes(ax)
    handles = {t.get_label(): t for t in ax.get_lines()}
    order = [handles[f"{label}  —  {integ[label]:.4f} %"]
             for label, _, _ in traces]
    # upper right: RIN spectra settle onto their floor at high frequency, so
    # the top-right corner of the axes is the part of the plot that stays empty
    leg = ax.legend(handles=order, loc="upper right", frameon=True, fontsize=11,
                    ncol=2 if len(traces) > 4 else 1, handlelength=2.4,
                    borderpad=0.7, labelspacing=0.5, columnspacing=1.6,
                    title=f"Integrated RIN, {rc.FMIN:g} Hz – {rc.FMAX/1e6:g} MHz",
                    title_fontsize=10.5)
    leg.get_frame().set_facecolor("white")
    leg.get_frame().set_edgecolor("#c9c8c2")
    leg.get_frame().set_linewidth(0.8)
    for txt in leg.get_texts():
        txt.set_color(rc.INK)
    for line in leg.get_lines():
        line.set_linewidth(2.2)
    return fig


def panels_slide(traces, integ, title, subtitle):
    """One panel per trace, the rest in grey behind it, integrated RIN in bold
    under each panel title."""
    n = len(traces)
    ncol = min(4, n) if n > 4 else min(3, n)
    nrow = math.ceil(n / ncol)
    fig = slide_frame(title, subtitle)
    top = 0.80 if subtitle else 0.86
    grid = fig.add_gridspec(nrow, ncol, left=0.06, right=0.985,
                            bottom=0.09, top=top, wspace=0.14, hspace=0.62)
    colors = rc.assign_colors([t[0] for t in traces])
    for k, (label, f, r) in enumerate(traces):
        ax = fig.add_subplot(grid[k // ncol, k % ncol])
        ax.set_facecolor("white")
        for j, (_, fo, ro) in enumerate(traces):
            if j != k:
                ax.plot(fo, ro, color=rc.CONTEXT, lw=0.5, zorder=1)
        ax.plot(f, r, color=colors[label], lw=0.9, zorder=2)
        mp.style_axes(ax, xlabel=(k // ncol == nrow - 1), ylabel=(k % ncol == 0))
        ax.tick_params(axis="both", which="major", labelsize=8.5)
        ax.set_title(label, fontsize=11, color=rc.INK, loc="left", pad=16)
        ax.text(0.0, 1.03, f"{integ[label]:.4f} % RMS", transform=ax.transAxes,
                ha="left", va="bottom", fontsize=10, fontweight="bold",
                color=colors[label])
    return fig


def write_pptx(pngs, out_path, title):
    try:
        from pptx import Presentation
        from pptx.util import Inches
    except ImportError:
        print("note: python-pptx not installed - skipping the .pptx deck "
              "(pip install python-pptx). The slide PNGs were written.")
        return None
    prs = Presentation()
    prs.slide_width = Inches(SLIDE_W)
    prs.slide_height = Inches(SLIDE_H)
    blank = prs.slide_layouts[6]
    for png in pngs:
        slide = prs.slides.add_slide(blank)
        slide.shapes.add_picture(str(png), 0, 0, width=prs.slide_width,
                                 height=prs.slide_height)
    prs.core_properties.title = title
    prs.save(str(out_path))
    return out_path


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--layout", choices=("panels", "overlay"), default="panels")
    ap.add_argument("--all", action="store_true",
                    help="render both layouts (panels first, then overlay)")
    ap.add_argument("--bins", type=int, default=0,
                    help="log bins per decade above 1 kHz; 0 (default) = raw spectrum")
    ap.add_argument("--title", default=DEFAULT_TITLE)
    ap.add_argument("--subtitle", default=DEFAULT_SUBTITLE,
                    help='second line under the title; pass "" for none')
    ap.add_argument("--stem", default="RIN_slide", help="output file name stem")
    ap.add_argument("--pptx", action="store_true",
                    help="also write outputs/<stem>s.pptx with one slide per image")
    args = ap.parse_args()

    series = rc.load_all()
    integ = integrated_pct(series)
    traces = mp.prepared(series, args.bins)
    rc.OUT.mkdir(exist_ok=True)

    layouts = ["panels", "overlay"] if args.all else [args.layout]
    pngs = []
    for layout in layouts:
        fig = (panels_slide if layout == "panels" else overlay_slide)(
            traces, integ, args.title, args.subtitle)
        png = rc.OUT / f"{args.stem}_{layout}.png"
        fig.savefig(png, facecolor="white", dpi=DPI)
        plt.close(fig)
        pngs.append(png)
        print(f"wrote {png} ({len(traces)} traces, "
              f"{'raw' if args.bins <= 0 else str(args.bins) + ' bins/decade'})")

    if args.pptx:
        deck = write_pptx(pngs, rc.OUT / f"{args.stem}s.pptx", args.title)
        if deck:
            print(f"wrote {deck} ({len(pngs)} slide{'s' if len(pngs) != 1 else ''})")


if __name__ == "__main__":
    main()
