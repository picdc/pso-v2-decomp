#!/usr/bin/env python3
"""Coverage snapshot (FR-009): how much of the image is named, and how well.

Reads symbols/functions.csv (exported by ExportFunctions.java) and the
phase-2 symbol files when they exist, prints the indicators and appends a row
to symbols/coverage-history.csv.

Indicators:
  functions        total functions
  named            functions whose name is not Ghidra's default (FUN_...)
  named_bytes_pct  share of code bytes covered by named functions
  structural       names that only encode a vtable position: <X>_vNN, vt<ADDR>_...
  semantic         named - structural
  vtables_named    vtables with a class name (class-hierarchy.csv if present, else vtables.csv)
  typed            entries of symbols/signatures.csv (if present)

Usage: python3 tools/coverage.py [STEP_LABEL] [--no-append]
"""

import csv
import datetime
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SYM = ROOT / "symbols"
STRUCTURAL = re.compile(r"(_v\d{2,3}(_[0-9a-fA-F]{8})?$)|(^vt[0-9A-F]{8}_)")


def read_csv(name):
    p = SYM / name
    if not p.exists():
        return None
    with p.open() as f:
        return list(csv.DictReader(f))


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    step = args[0] if args else "snapshot"
    funcs = read_csv("functions.csv")
    total = len(funcs)
    total_bytes = sum(int(r["size"]) for r in funcs)
    named = [r for r in funcs if r["source"] != "DEFAULT"]
    named_bytes = sum(int(r["size"]) for r in named)
    structural = sum(1 for r in named if STRUCTURAL.search(r["name"]))
    hier = read_csv("class-hierarchy.csv")
    if hier is not None:
        vt_total, vt_named = len(hier), sum(1 for r in hier if r["class"])
    else:
        vts = read_csv("vtables.csv")
        vt_total, vt_named = len(vts), sum(1 for r in vts if r["class"])
    sigs = read_csv("signatures.csv")
    typed = len(sigs) if sigs is not None else 0
    row = {
        "date": datetime.date.today().isoformat(),
        "step": step,
        "functions": total,
        "named": len(named),
        "named_pct": f"{100 * len(named) / total:.1f}",
        "named_bytes_pct": f"{100 * named_bytes / total_bytes:.1f}",
        "semantic": len(named) - structural,
        "structural": structural,
        "vtables_named": f"{vt_named}/{vt_total}",
        "typed": typed,
    }
    for k, v in row.items():
        print(f"{k:16} {v}")
    if "--no-append" not in sys.argv:
        hist = SYM / "coverage-history.csv"
        new = not hist.exists()
        with hist.open("a", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(row))
            if new:
                w.writeheader()
            w.writerow(row)


if __name__ == "__main__":
    main()
