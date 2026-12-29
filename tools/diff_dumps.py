#!/usr/bin/env python3
"""Compare the static region of every RAM dump, byte by byte.

For each group of bytes that differs between dumps in the *code* area, print
the distinct values and which dumps hold them. This is how we found that the
other dumps carry newserv client patches and that `pso-ram.bin` is the clean
one (docs/01-source-image.md, table "Patched sites").

Usage: python3 tools/diff_dumps.py [DUMP_DIR] [LO HI]
       LO/HI are RAM addresses (default 0x8C010000 0x8C2F0000).
Requires numpy.
"""

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
RAM_BASE = 0x8C000000


def main():
    dump_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "dumps"
    lo = int(sys.argv[2], 16) if len(sys.argv) > 2 else 0x8C010000
    hi = int(sys.argv[3], 16) if len(sys.argv) > 3 else 0x8C2F0000
    files = sorted(dump_dir.glob("*.bin"))
    files = [f for f in files if f.stat().st_size == 0x1000000]
    if not files:
        sys.exit(f"no 16 MiB RAM dump in {dump_dir}: not distributed (README.md, « Fichiers à fournir »)")
    for i, f in enumerate(files):
        print(f"[{i:2}] {f.name}")
    S = np.stack([np.fromfile(f, dtype=np.uint8)[lo - RAM_BASE: hi - RAM_BASE] for f in files])
    diff = np.nonzero(~(S == S[0]).all(axis=0))[0]
    if len(diff) == 0:
        print("no difference")
        return
    groups, s, p = [], diff[0], diff[0]
    for d in diff[1:]:
        if d - p <= 4:
            p = d
        else:
            groups.append((s, p))
            s = p = d
    groups.append((s, p))
    for a, b in groups:
        variants = {}
        for i in range(len(files)):
            variants.setdefault(bytes(S[i, a:b + 1]).hex(), []).append(i)
        print(f"{lo + a:08X} len {b - a + 1:3}")
        for v, who in variants.items():
            print(f"    {v[:48]}{'...' if len(v) > 48 else ''}  <- {who}")


if __name__ == "__main__":
    main()
