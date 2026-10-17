#!/usr/bin/env python3
"""Target lists for `pso-trace` (docs/51-flycast-scenarios.md), from symbols/functions.csv.

  python3 tools/dyn/targets.py --unnamed --range 8C1B0000-8C1C0000   # FUN_ of an address range
  python3 tools/dyn/targets.py --prefix vt8C26D23C_ --prefix TBoss4  # functions by name prefix
  python3 tools/dyn/targets.py --structural                          # Class_vNN slot names
  python3 tools/dyn/targets.py --file build/dyn/my.txt ...           # write instead of print

Options combine with OR; --limit N keeps the N largest functions (default 400; the GDB server
slows the game down with many breakpoints).
"""
import argparse
import csv
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--unnamed", action="store_true")
    ap.add_argument("--structural", action="store_true")
    ap.add_argument("--prefix", action="append", default=[])
    ap.add_argument("--range", action="append", default=[])
    ap.add_argument("--limit", type=int, default=400)
    ap.add_argument("--file")
    a = ap.parse_args()
    ranges = [tuple(int(x, 16) for x in r.split("-")) for r in a.range]
    rows = list(csv.DictReader(open(ROOT / "symbols/functions.csv")))
    sel = []
    for r in rows:
        addr, name = int(r["address"], 16), r["name"]
        if ranges and not any(lo <= addr < hi for lo, hi in ranges):
            continue
        hit = (a.unnamed and r["source"] == "DEFAULT") \
            or (a.structural and re.search(r"_v\d+$", name)) \
            or any(name.startswith(p) for p in a.prefix) \
            or (ranges and not (a.unnamed or a.structural or a.prefix))
        if hit:
            sel.append((int(r["size"]), addr, name))
    sel = sorted(sel, reverse=True)[:a.limit]
    out = "".join(f"{addr:08X}  # {name} ({size} o)\n" for size, addr, name in sorted(sel, key=lambda s: s[1]))
    if a.file:
        Path(a.file).parent.mkdir(parents=True, exist_ok=True)
        Path(a.file).write_text(out)
        print(f"{len(sel)} targets -> {a.file}")
    else:
        print(out, end="")


if __name__ == "__main__":
    main()
