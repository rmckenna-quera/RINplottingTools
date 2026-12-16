#!/usr/bin/env python3
"""Overlay every RIN spectrum in ./data onto one plot.

    python3 make_plot.py                     # overlay, default settings
    python3 make_plot.py --bins 250          # lighter smoothing above 1 kHz
    python3 make_plot.py --title "New title"
    python3 make_plot.py --facet             # small multiples (auto past 8)

Outputs land in ./outputs as PNG (200 dpi) and PDF (vector).
"""
from __future__ import annotations

import argparse
import math

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import LogLocator, MultipleLocator, NullFormatter

import rin_common as rc

DEFAULT_TITLE = rc.EXPERIMENT["title"]
DEFAULT_SUBTITLE = rc.EXPERIMENT["subtitle"]


def draw_title(fig, ax, title, subtitle):
    """Left-aligned title with a smaller, recessive subtitle beneath it."""
    pad = 30 if subtitle else 14
    ax.set_title(title, fontsize=14.5, color=rc.INK, loc="left", pad=pad)
    if subtitle:
        ax.text(0.0, 1.012, subtitle, transform=ax.transAxes, ha="left",
                va="bottom", fontsize=11.5, color=rc.MUTED)


def fmt_hz(x, _pos):
    if x >= 1e6:
        return f"{x/1e6:g} MHz"
    if x >= 1e3:
        return f"{x/1e3:g} kHz"
    return f"{x:g} Hz"


def style_axes(ax, xlabel=True, ylabel=True):
    ax.set_xscale("log")
    ax.set_xlim(rc.FMIN, rc.FMAX)
    ax.set_ylim(rc.YMIN, rc.YMAX)
    ax.yaxis.set_major_locator(MultipleLocator(10))
    ax.xaxis.set_major_locator(LogLocator(base=10.0))
    ax.xaxis.set_minor_locator(
        LogLocator(base=10.0, subs=tuple(np.arange(2, 10) * 0.1)))
    ax.xaxis.set_minor_formatter(NullFormatter())
    ax.xaxis.set_major_formatter(plt.FuncFormatter(fmt_hz))
    ax.grid(True, axis="y", which="major", color=rc.GRID, lw=0.8, zorder=0)
    ax.grid(True, axis="x", which="major", color=rc.GRID, lw=0.6, alpha=0.7,
            zorder=0)
    ax.set_axisbelow(True)
    ax.tick_params(axis="both", which="major", labelsize=10.5, colors=rc.MUTED,
                   length=4, width=0.8)
    ax.tick_params(axis="x", which="minor", length=2, width=0.6, colors=rc.AXIS)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(rc.AXIS)
        ax.spines[side].set_linewidth(0.9)
    if xlabel:
        ax.set_xlabel("Frequency, Hz", fontsize=12, color=rc.INK, labelpad=9)
    if ylabel:
        ax.set_ylabel("RIN, dBc/Hz", fontsize=12, color=rc.INK, labelpad=9)


def prepared(series, bins):
    """[(label, f, rin)] clipped to the plot window.

    `bins` is log bins per decade above SMOOTH_ABOVE; pass 0 (or less) for the
    raw spectrum with no binning at all.
    """
    out = []
    for label, freq, rin, _ in series:
        m = (freq >= rc.FMIN * 0.5) & (freq <= rc.FMAX) & np.isfinite(rin)
        if bins and bins > 0:
            f, r = rc.logbin(freq[m], rin[m], rc.SMOOTH_ABOVE, bins)
        else:
            f, r = freq[m], rin[m]
        out.append((label, f, r))
    return out


def overlay(traces, title, subtitle):
    fig, ax = plt.subplots(figsize=(15, 8.0), dpi=200)
    fig.patch.set_facecolor("white")
    ax.set_facecolor("white")
    colors = rc.assign_colors([t[0] for t in traces])
    # references underneath, candidates on top
    ordered = sorted(traces, key=lambda t: 0 if rc.reference_kind(t[0]) else 1)
    for label, f, r in ordered:
        kind = rc.reference_kind(label)
        ax.plot(f, r, color=colors[label], lw=rc.REF_WIDTHS.get(kind, 0.9),
                ls="-", solid_joinstyle="round", solid_capstyle="round",
                label=label, antialiased=True, zorder=2 if kind else 3)
    style_axes(ax)
    draw_title(fig, ax, title, subtitle)
    handles = {t.get_label(): t for t in ax.get_lines()}
    order = [handles[label] for label, _, _ in traces if label in handles]
    leg = ax.legend(handles=order, loc="lower left", frameon=True, fontsize=10.5,
                    ncol=2 if len(traces) > 3 else 1, handlelength=2.4,
                    borderpad=0.7, labelspacing=0.5, columnspacing=1.6)
    leg.get_frame().set_facecolor("white")
    leg.get_frame().set_edgecolor("#c9c8c2")
    leg.get_frame().set_linewidth(0.8)
    for txt in leg.get_texts():
        txt.set_color(rc.INK)
    for line in leg.get_lines():
        line.set_linewidth(2.2)
    fig.tight_layout()
    return fig


def facet(traces, title, subtitle):
    """Small multiples: one panel per supply, all others as gray context."""
    n = len(traces)
    ncol = min(3, n)
    nrow = math.ceil(n / ncol)
    # every panel carries its own x axis, so no panel has to be read by
    # tracing a tick line up from the bottom row
    fig, axes = plt.subplots(nrow, ncol, figsize=(5.6 * ncol, 3.9 * nrow),
                             dpi=200, sharex=False, sharey=True, squeeze=False)
    fig.patch.set_facecolor("white")
    colors = rc.assign_colors([t[0] for t in traces])
    for k, (label, f, r) in enumerate(traces):
        ax = axes[k // ncol][k % ncol]
        ax.set_facecolor("white")
        for j, (_, fo, ro) in enumerate(traces):
            if j != k:
                ax.plot(fo, ro, color=rc.CONTEXT, lw=0.6, zorder=1)
        ax.plot(f, r, color=colors[label], lw=1.0, zorder=2)
        style_axes(ax, xlabel=True, ylabel=(k % ncol == 0))
        ax.tick_params(axis="x", which="both", labelbottom=True)
        ax.set_title(label, fontsize=11.5, color=rc.INK, loc="left", pad=6)
    for k in range(n, nrow * ncol):
        axes[k // ncol][k % ncol].axis("off")
    head = title if not subtitle else f"{title}\n{subtitle}"
    fig.suptitle(head, fontsize=13.5, color=rc.INK, x=0.01, ha="left", y=0.998)
    fig.tight_layout(rect=(0, 0, 1, 0.95 if subtitle else 0.97))
    return fig


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--bins", type=int, default=rc.BINS_PER_DECADE,
                    help="log bins per decade above 1 kHz (lower = smoother)")
    ap.add_argument("--title", default=DEFAULT_TITLE)
    ap.add_argument("--subtitle", default=DEFAULT_SUBTITLE,
                    help='second line under the title; pass "" for none')
    ap.add_argument("--facet", action="store_true",
                    help="force small multiples instead of one overlay")
    ap.add_argument("--stem", default="RIN_spectra_comparison",
                    help="output file name stem")
    args = ap.parse_args()

    series = rc.load_all()
    traces = prepared(series, args.bins)
    rc.OUT.mkdir(exist_ok=True)

    # references do not consume a categorical slot, so only candidates count
    n_slots = sum(1 for t in traces if not rc.reference_kind(t[0]))
    use_facet = args.facet or n_slots > rc.MAX_OVERLAY
    if n_slots > rc.MAX_OVERLAY and not args.facet:
        print(f"note: {n_slots} candidate supplies exceeds the {rc.MAX_OVERLAY} "
              "distinguishable colors — switching to small multiples. "
              "Overlaying more would mean reusing hues, which makes the "
              "legend unreadable.")
    fig = (facet if use_facet else overlay)(traces, args.title, args.subtitle)

    png = rc.OUT / f"{args.stem}.png"
    fig.savefig(png, facecolor="white", bbox_inches="tight")
    fig.savefig(rc.OUT / f"{args.stem}.pdf", facecolor="white",
                bbox_inches="tight")
    print(f"wrote {png} and {png.with_suffix('.pdf')} "
          f"({len(traces)} traces, {args.bins} bins/decade)")


if __name__ == "__main__":
    main()
