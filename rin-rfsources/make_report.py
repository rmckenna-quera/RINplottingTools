#!/usr/bin/env python3
"""Build the full bench record: interactive chart + ranked table + source.

    python3 make_report.py             # -> outputs/RIN_report.html
    python3 make_report.py --artifact  # body-only fragment for publishing

One self-contained HTML file holding everything this project produces: the
measurement conditions, the interactive spectra, the ranked integrated-RIN
table regenerated from the data, the standing findings, and the full source of
every script so the project can be rebuilt from the page alone.
"""
from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import re

import numpy as np

import make_interactive as mi
import rin_common as rc

SECTIONS = rc.ROOT / "report_sections.html"
PAGE_NAME = "RF Source RIN Survey"
BANDS = [("100 Hz-1 kHz", 100.0, 1e3),
         ("1-10 kHz", 1e3, 1e4),
         ("10 kHz-3 MHz", 1e4, 3e6)]
SOURCE_FILES = ["README.md", "rin_common.py", "make_plot.py", "make_table.py",
                "make_interactive.py", "make_report.py", "make_slide.py",
                "explorer_template.html", "report_sections.html"]


def chunk(name: str, text: str) -> str:
    m = re.search(rf"<!--{name}-->(.*?)<!--/{name}-->", text, re.S)
    if not m:
        raise SystemExit(f"report_sections.html: missing <!--{name}--> block")
    return m.group(1)


def stats(series):
    """Ranked rows plus the header facts, straight from the loaded scans."""
    rows = []
    for label, freq, rin, meta in series:
        frac = rc.integrate(freq, rin, rc.BAND_LO, rc.BAND_HI)
        row = {"label": label, "pct": frac * 100, "db": 20 * np.log10(frac),
               "vrms": float(meta["V_RMS(V)"]),
               "scans": int(meta["Scans in Average"]),
               "date": meta["Timestamp"].split(":")[0]}
        for nm, lo, hi in BANDS:
            row[nm] = rc.integrate(freq, rin, lo, hi) * 100
        rows.append(row)
    rows.sort(key=lambda r: r["pct"])
    return rows


def render_rows(rows, colors):
    best = rows[0]["db"]
    worst = max(r["db"] - best for r in rows) or 1.0
    out = []
    for i, r in enumerate(rows, 1):
        d = r["db"] - best
        tied = " tied" if d < 0.6 else ""
        val = "ref" if i == 1 else f"+{d:.1f}"
        out.append(
            f'          <tr>\n'
            f'            <td class="l rank">{i}</td>\n'
            f'            <td class="l name"><span class="sw" style="background:'
            f'{colors[r["label"]]}"></span>{html.escape(r["label"])}</td>\n'
            f'            <td>{r["pct"]:.4f} %</td>\n'
            f'            <td>{r["db"]:.1f}</td>\n'
            f'            <td>{r["100 Hz-1 kHz"]:.4f} %</td>\n'
            f'            <td>{r["1-10 kHz"]:.4f} %</td>\n'
            f'            <td>{r["10 kHz-3 MHz"]:.4f} %</td>\n'
            f'            <td class="delta"><div class="deltabar">'
            f'<span class="track"><span class="fill" style="width:'
            f'{100 * d / worst:.0f}%"></span></span>'
            f'<span class="v{tied}">{val}</span></div></td>\n'
            f'          </tr>')
    return "\n".join(out)


def render_refs(refs, colors):
    """Background rows: shown for scale, never ranked against the supplies."""
    out = []
    for r in refs:
        out.append(
            f'          <tr>\n'
            f'            <td class="l rank">–</td>\n'
            f'            <td class="l name"><span class="sw" style="background:'
            f'{colors[r["label"]]}"></span>{html.escape(r["label"])}</td>\n'
            f'            <td>{r["pct"]:.4f} %</td>\n'
            f'            <td>{r["db"]:.1f}</td>\n'
            f'            <td>{r["100 Hz-1 kHz"]:.4f} %</td>\n'
            f'            <td>{r["1-10 kHz"]:.4f} %</td>\n'
            f'            <td>{r["10 kHz-3 MHz"]:.4f} %</td>\n'
            f'            <td class="delta"><div class="deltabar">'
            f'<span class="v">floor</span></div></td>\n'
            f'          </tr>')
    return ("\n" + "\n".join(out)) if out else ""


def main():
    ap = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--title", default=mi.DEFAULT_TITLE)
    ap.add_argument("--subtitle", default=mi.DEFAULT_SUBTITLE)
    ap.add_argument("--name", default=PAGE_NAME)
    ap.add_argument("--out", default="RIN_report.html")
    ap.add_argument("--artifact", action="store_true",
                    help="emit a body-only fragment for publishing")
    args = ap.parse_args()

    series = rc.load_all()
    data = mi.build_payload()
    colors = rc.assign_colors([s[0] for s in series])
    rows = stats(series)
    refs = [r for r in rows if rc.reference_kind(r["label"]) == "BACKGROUND"]
    rows = [r for r in rows if r not in refs]

    sec = SECTIONS.read_text()
    extra_css = chunk("EXTRA_CSS", sec)
    header_extra = chunk("HEADER_EXTRA", sec)
    sections = chunk("SECTIONS", sec)
    extra_js = chunk("SCRIPT", sec)

    vs = [r["vrms"] for r in rows]
    scans = [r["scans"] for r in rows]
    dates = sorted({r["date"] for r in rows})
    band = rc.BAND_LABEL                                   # integration band
    span = f"{rc.FMIN:g} Hz – {rc.FMAX/1e6:g} MHz"        # plotted axis window

    header_extra = (header_extra
                    .replace("__VRANGE__", f"{min(vs):.3f} – {max(vs):.3f} V")
                    .replace("__SCANS__", f"{min(scans)} – {max(scans)}")
                    .replace("__SPAN__", span)
                    .replace("__DATES__", " / ".join(dates))
                    .replace("__SOURCE__", rc.EXPERIMENT["source"])
                    .replace("__LOAD__", rc.EXPERIMENT["load"]))

    tabs, panes, meta = [], [], []
    for i, name in enumerate(SOURCE_FILES):
        path = rc.ROOT / name
        if not path.exists():
            continue
        body = path.read_text()
        tabs.append(f'        <button type="button" role="tab" '
                    f'aria-selected="{"true" if not tabs else "false"}">'
                    f'{html.escape(name)}</button>')
        panes.append(f'        <pre{"" if not panes else " hidden"}><code>'
                     f'{html.escape(body)}</code></pre>')
        meta.append(f'      <span>{html.escape(name)} · '
                    f'{len(body.splitlines())} lines</span>')

    sections = (sections
                .replace("100 Hz – 3 MHz", band)
                .replace("__UNIT__", rc.EXPERIMENT.get("unit_noun", "Supply"))
                .replace("__ROWS__", render_rows(rows, colors)
                         + render_refs(refs, colors))
                .replace("__TABS__", "\n".join(tabs))
                .replace("__META__", "\n".join(meta))
                .replace("__N__", str(len(rows)))
                .replace("__NFREQ__", f'{len(data["freq"]):,}')
                .replace("__DATE__", dt.date.today().strftime("%d %b %Y"))
                .replace("__SOURCE__", rc.EXPERIMENT["source"]))

    unit = rc.plural(rc.EXPERIMENT.get('unit_noun', 'Supply')).lower()
    page = mi.TEMPLATE.read_text()
    page = (page
            .replace("/*__EXTRA_CSS__*/", extra_css)
            .replace("<!--__HEADER_EXTRA__-->", header_extra)
            .replace("<!--__EXTRA_SECTIONS__-->", sections)
            .replace("RF Source RIN Survey", args.name)
            .replace("Bench record · 8 configurations", f"Bench record · {len(rows)} {unit}")
            .replace("RIN TESTING - RF source configurations driving AOM", args.title)
            .replace("EC111 vs G60M RF source, comparing output channel, output level, LP filtering and fan state · in-loop detector, servo closed", args.subtitle)
            .replace("100 Hz – 3 MHz", band)
            .replace("__RIN_DATA_JSON__", json.dumps(data, separators=(",", ":")))
            .replace("</script>", "</script>\n<script>" + extra_js + "</script>", 1)
            # The escaped source panes go in LAST, after every other substitution,
            # so that placeholder names appearing inside the embedded scripts are
            # never rewritten (that is how the original published page ended up
            # with the data JSON spliced into its own make_interactive.py copy).
            .replace("__PANES__", "\n".join(panes)))

    if not args.artifact:
        marker = '<div class="wrap">'
        head, _, body = page.partition(marker)
        page = ('<!doctype html>\n<html lang="en">\n<head>\n'
                '<meta charset="utf-8">\n'
                '<meta name="viewport" content="width=device-width,'
                'initial-scale=1">\n<style>body{margin:0}</style>\n'
                f'{head}</head>\n<body>\n{marker}{body}\n</body>\n</html>\n')

    rc.OUT.mkdir(exist_ok=True)
    path = rc.OUT / args.out
    path.write_text(page)
    print(f"wrote {path} ({len(rows)} traces, {len(page)/1024:.0f} KB)")


def mi_color(i):
    palette = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100",
               "#e87ba4", "#008300", "#4a3aa7", "#e34948"]
    return palette[i % len(palette)]


if __name__ == "__main__":
    main()
