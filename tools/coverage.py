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
  matched          game functions recompiled byte-identically with mwshc (phase 6,
                   docs/24-matching.md): distinct "// @addr" tags of the proof files
                   tests/mwshc/*.c|*.cpp, counter-proofs (@expect-fail) and runtime-library
                   comparisons (@library) excluded, restricted to the game functions of
                   tools/match_candidates.py (game text, no SDK match, no runtime/third-party
                   range). Computed without mwshc. The pipeline stops when a proof fails
                   (tools/rebuild.sh), and a file reported FAILED or ERROR by
                   build/logs/00-proofs.log, when that log exists, is not counted.
  matched_bytes_pct  bytes of those functions / bytes of all game functions (sizes of
                   symbols/functions.csv, i.e. Ghidra bodies without literal pools)
  units_complete   translation units of symbols/translation-units.csv (gaps and islands
                   excluded) whose every game function is proved (phase 7,
                   tools/match_units.py, docs/28-units.md); proof files are searched in
                   tests/mwshc/ and its subdirectories (units/)

New columns are appended at the end of symbols/coverage-history.csv; when the file has an
older header, it is rewritten once with the new header and empty cells in the old rows.

Usage: python3 tools/coverage.py [STEP_LABEL] [--no-append] [--history=PATH]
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


def matched_functions():
    """(count, bytes, game bytes, complete units) of the game functions proved by
    tests/mwshc (see above; tools/match_units.py)."""
    sys.path.insert(0, str(ROOT / "tools"))
    import match_candidates
    import match_units
    game = {a: size for a, size, _n, _s in match_candidates.game_functions()}
    units, tags = match_units.status()
    hits = [a for a in tags if a in game]
    complete = sum(1 for u in units if u[3] == u[2])
    return len(hits), sum(game[a] for a in hits), sum(game.values()), complete


def main():
    # phase 36 (docs/133): --help used to be taken as a step name and wrote into symbols/
    if any(a in ("-h", "--help") for a in sys.argv[1:]):
        print(__doc__)
        return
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
    n_matched, matched_bytes, game_bytes, complete = matched_functions()
    row["matched"] = n_matched
    row["matched_bytes_pct"] = f"{100 * matched_bytes / game_bytes:.2f}"
    row["units_complete"] = complete
    for k, v in row.items():
        print(f"{k:16} {v}")
    if "--no-append" not in sys.argv:
        hist = next((Path(a.split("=", 1)[1]) for a in sys.argv if a.startswith("--history=")),
                    SYM / "coverage-history.csv")
        if hist.exists():
            with hist.open() as f:
                header = next(csv.reader(f), [])
            if header != list(row):  # older header: new columns at the end, old cells empty
                with hist.open() as f:
                    old = list(csv.DictReader(f))
                fields = header + [k for k in row if k not in header]
                with hist.open("w", newline="") as f:
                    w = csv.DictWriter(f, fieldnames=fields, restval="")
                    w.writeheader()
                    w.writerows(old)
        else:
            header = []
        fields = (header + [k for k in row if k not in header]) if header else list(row)
        with hist.open("a", newline="") as f:
            w = csv.DictWriter(f, fieldnames=fields, restval="")
            if not header:
                w.writeheader()
            w.writerow(row)


if __name__ == "__main__":
    main()
