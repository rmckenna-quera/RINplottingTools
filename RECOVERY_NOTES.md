# Recovery notes — 16 Dec 2026

The experiment folders were never committed anywhere; the only surviving copy
of the tooling was the source viewer embedded in the published
**RF Source RIN Survey** artifact (https://claude.ai/artifact/RBuCX16ep2Mi8SXp9H7egc,
version of 7 Oct 2026). This repo was rebuilt from that page.

## What was recovered verbatim

The eight files in the page's "The project, in full" tab, HTML-unescaped. The
page records its own line count for each file, which the extraction matched:

| File | recovered | page said | note |
|---|---|---|---|
| `rin_common.py` | 143 | 143 | exact |
| `make_plot.py` | 186 | 186 | exact |
| `make_table.py` | 78 | 78 | exact |
| `make_interactive.py` | 106 | 106 | exact |
| `explorer_template.html` | 680 | 680 | exact |
| `README.md` | 177 | 163 | the 7 Oct findings revision was edited into the page after the counts were written |
| `report_sections.html` | 340 | 311 | same revision, plus the 8-line substitution below |
| `make_report.py` | 213 → 209 | 206 | substitution below, then `make_slide.py` added to `SOURCE_FILES` |

## The substitution bug, and the fix

`make_report.py` escaped the project files into the page first and then ran
its text substitutions on the whole page. Every placeholder name that also
appeared inside the embedded scripts was therefore overwritten in the embedded
copies: the explorer's data placeholder was replaced by the full 580 kB data
JSON inside the embedded `make_interactive.py`, `make_report.py` and
`explorer_template.html`, and `__META__`, `__N__`, `__NFREQ__`, `__DATE__` and
`__SOURCE__` in the embedded `make_report.py`/`report_sections.html` were
replaced by their values (e.g. `.replace("8", str(len(rows)))`).

Repairs made during recovery:

- The data placeholder's original name was not recoverable; it is now
  `__RIN_DATA_JSON__` in `explorer_template.html`, `make_interactive.py` and
  `make_report.py`.
- `__META__`, `__N__`, `__NFREQ__`, `__DATE__`, `__SOURCE__` restored in
  `make_report.py` and `report_sections.html` (the footer and conditions strip).
- `make_report.py` now inserts the escaped source panes **last**, after every
  other substitution, so this cannot recur. A regenerated report keeps every
  placeholder intact in its embedded sources (verified).
- A no-op `.replace("make_report.py", "make_report.py")` was dropped.

In `rin-template/` the remaining literal substitution anchors (page name,
eyebrow, title, subtitle, band, generator name) were also turned into named
placeholders (`__PAGE_NAME__`, `__EYEBROW__`, `__TITLE__`, `__SUBTITLE__`,
`__BAND__`, `__GENERATOR__`) and the experiment-specific text was replaced with
neutral placeholders. `rin-rfsources/` keeps the recovered text as it was,
apart from the repairs above.

## Rebuilt, not recovered

- **`make_slide.py`** — existed by 7 Oct (`rin_common.py` already carried its
  `slide_title` key) but was not in the page's `SOURCE_FILES`, so it is a
  re-implementation from its description: 16:9 slide images, raw spectra, one
  panel per trace with the integrated RIN in bold under each panel title, plus
  an overlay layout, and `--pptx` to wrap the images into a deck with
  python-pptx. Visual details may differ from the original.
- **`tools/new_experiment.py`**, **`tools/make_synthetic_data.py`** — new.

## Not recovered

- The CSV data of any experiment. (The RF-source page carries the eight scans
  as 0.1 dB-quantised RIN arrays only — not the original exports.)
- The G60M qualification folder (`rin-g60m-qual/`, Nov 2026) — no artifact was
  published for it. Recreate it with `new_experiment.py` and its CSVs.
- The RIN-vs-time **waterfall** tools (`rin_timeseries.py`, `make_waterfall.py`,
  `make_waterfall_interactive.py`, `waterfall_template.html`, 1 Oct 2026). The
  "RIN Waterfall" artifact is a viewer-only demo with no embedded source; the
  scripts were delivered as `rin-waterfall-tools.zip` in the chat that built
  them. If that zip turns up, it belongs here as `rin-waterfall/`.
