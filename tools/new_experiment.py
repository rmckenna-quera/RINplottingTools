#!/usr/bin/env python3
"""Clone rin-template/ into a new experiment folder and fill in its EXPERIMENT
block and axis window.

    python tools/new_experiment.py g60m-qual \
        --title "RIN TESTING - G60M qualification as EC111 replacement" \
        --subtitle "open loop, 200 MHz tone" \
        --source "RF drive into AOM" --unit Source \
        --slide-title "RIN vs RF Source" --ymin -155 --ymax -75

Creates ./rin-g60m-qual/ (next to rin-template/) with empty data/ and outputs/.
Then drop CSVs into data/ and run the generators from inside that folder.
"""
from __future__ import annotations

import argparse
import re
import shutil
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
TEMPLATE = REPO / "rin-template"
SKIP = {"outputs", "data", "__pycache__"}


def set_key(src: str, key: str, value: str) -> str:
    """Replace the value of one EXPERIMENT key, keeping its trailing comment."""
    pat = re.compile(rf'^(\s*"{key}":\s*)"(?:[^"\\]|\\.)*"(.*)$', re.M)
    if not pat.search(src):
        raise SystemExit(f"rin_common.py: EXPERIMENT key {key!r} not found")
    esc = value.replace("\\", "\\\\").replace('"', '\\"')
    return pat.sub(lambda m: f'{m.group(1)}"{esc}",{m.group(2).lstrip(",")}', src, count=1)


def set_const(src: str, name: str, value: str) -> str:
    pat = re.compile(rf"^({name}\s*=\s*)[^#\n]*?(\s*#.*)?$", re.M)
    if not pat.search(src):
        raise SystemExit(f"rin_common.py: constant {name} not found")
    return pat.sub(lambda m: f"{m.group(1)}{value}{m.group(2) or ''}", src, count=1)


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("slug", help="folder suffix: rin-<slug>/")
    ap.add_argument("--title", required=True, help='plot/report title, e.g. "RIN TESTING - ..."')
    ap.add_argument("--subtitle", default="", help="second line under the title")
    ap.add_argument("--source", default="", help='"Source" entry of the conditions strip')
    ap.add_argument("--load", default="10 kΩ", help="detector termination")
    ap.add_argument("--unit", default="Supply",
                    help="noun for one trace: Supply / Configuration / Source")
    ap.add_argument("--slide-title", default="", help="make_slide.py title (defaults to --title)")
    ap.add_argument("--ymin", type=float, default=None, help="y-axis floor, dBc/Hz")
    ap.add_argument("--ymax", type=float, default=None, help="y-axis ceiling, dBc/Hz")
    ap.add_argument("--page-name", default="", help="browser-tab / artifact name of the report")
    ap.add_argument("--force", action="store_true", help="overwrite an existing folder")
    args = ap.parse_args()

    dest = REPO / f"rin-{args.slug}"
    if dest.exists() and not args.force:
        raise SystemExit(f"{dest} already exists (use --force to overwrite its scripts)")
    dest.mkdir(exist_ok=True)
    for item in TEMPLATE.iterdir():
        if item.name in SKIP:
            continue
        shutil.copy2(item, dest / item.name)
    (dest / "data").mkdir(exist_ok=True)
    (dest / "outputs").mkdir(exist_ok=True)

    rc = dest / "rin_common.py"
    src = rc.read_text(encoding="utf-8")
    src = set_key(src, "title", args.title)
    src = set_key(src, "subtitle", args.subtitle)
    src = set_key(src, "source", args.source or "—")
    src = set_key(src, "load", args.load)
    src = set_key(src, "unit_noun", args.unit)
    src = set_key(src, "slide_title", args.slide_title or args.title)
    if args.ymin is not None or args.ymax is not None:
        cur = re.search(r"^YMIN, YMAX = ([-\d.]+), ([-\d.]+)", src, re.M)
        ymin = args.ymin if args.ymin is not None else float(cur.group(1))
        ymax = args.ymax if args.ymax is not None else float(cur.group(2))
        src = set_const(src, "YMIN, YMAX", f"{ymin:g}, {ymax:g}")
    rc.write_text(src, encoding="utf-8")

    if args.page_name:
        for name in ("make_report.py", "make_interactive.py"):
            p = dest / name
            s = p.read_text(encoding="utf-8")
            suffix = "Survey" if name == "make_report.py" else "Explorer"
            s = re.sub(r'^PAGE_NAME = ".*?"', f'PAGE_NAME = "{args.page_name} {suffix}"', s,
                       count=1, flags=re.M)
            p.write_text(s, encoding="utf-8")

    readme = dest / "README.md"
    text = readme.read_text(encoding="utf-8")
    text = text.replace("# RIN survey tooling — experiment template",
                        f"# {args.title}\n\n_{args.subtitle}_\n" if args.subtitle
                        else f"# {args.title}\n", 1)
    readme.write_text(text, encoding="utf-8")

    print(f"created {dest}")
    print("next: copy CSVs into", dest / "data", "then run the generators from that folder")


if __name__ == "__main__":
    main()
