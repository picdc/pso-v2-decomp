#!/usr/bin/env python3
"""Recover C++ classes (name string <-> vtable) for PSO DC v2.

Method (details and history in docs/03-classes-rtti.md):

  * Every TObject-derived object stores a pointer to its class name at +0x00
    and its vtable at +0x18 (layout shared with the GameCube decomp pso-gc).
  * A vtable starts with two zero words followed by code pointers.
  * The RAM dumps contain thousands of live objects in the heap. For every
    word that points to a "TXxx" class-name string, we read the word at +0x18;
    if it looks like a vtable, we count the pair (class, vtable).
  * Several vtables can be seen for one class name: freed objects keep a
    *base class* vtable, because C++ destructors reset the vtable to the
    parent class before calling the parent destructor. A derived vtable has
    at least as many slots as its base, so we pick the candidate with the most
    methods; on ties, the vtable seen under the fewest distinct class names
    (an ancestor such as TObject shows up under dozens of names), then the
    majority. The others are kept in `stale_vtables` as
    hierarchy hints (they are ancestors of the class).

A first, purely static attempt (pairing name and vtable literals loaded close
to each other in constructors) found only 2 classes: constructors receive the
name from their caller and pass it to the base constructor, so the two
literals are not in the same function. It was replaced by this approach.

Output: symbols/classes.csv
    class,name_addr,vtable,n_methods,hits,stale_vtables

Usage: python3 tools/find_classes.py [DUMP_DIR]
"""

import csv
import re
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
B = 0x8C000000
GAME_TEXT = (0x8C010000, 0x8C26C140)
SDK_TEXT = (0x8C34D000, 0x8C400000)

d = (ROOT / "build" / "baserom.bin").read_bytes()


def u32(a):
    return struct.unpack_from("<I", d, a - B)[0]


def is_code_ptr(v):
    return v % 2 == 0 and (GAME_TEXT[0] <= v < GAME_TEXT[1] or SDK_TEXT[0] <= v < SDK_TEXT[1])


def vtable_len(v):
    """Number of method pointers if v looks like a vtable, else 0."""
    if v % 4 or not (B <= v < B + len(d) - 12) or u32(v) or u32(v + 4):
        return 0
    n = 0
    while v + 8 + 4 * n < B + len(d) and is_code_ptr(u32(v + 8 + 4 * n)):
        n += 1
    return n


def class_names():
    names = {}
    for m in re.finditer(rb"T[A-Z][A-Za-z0-9_]{2,63}\x00", d):
        names[B + m.start()] = m.group()[:-1].decode()
    return names


def main():
    dump_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "tools" / "external" / "pso-solo-enhancement" / "dumps"
    names = class_names()
    keys = np.array(sorted(names), dtype=np.uint32)
    pairs = defaultdict(Counter)
    name_addr = defaultdict(set)
    dumps = sorted(p for p in dump_dir.glob("*.bin") if p.stat().st_size == 0x1000000)
    for p in dumps:
        w = np.fromfile(p, dtype="<u4")
        for i in np.nonzero(np.isin(w, keys))[0]:
            if i + 6 >= len(w):
                continue
            vt = int(w[i + 6])
            if vtable_len(vt) >= 3:
                n = names[int(w[i])]
                pairs[n][vt] += 1
                name_addr[n].add(int(w[i]))

    spread = Counter(vt for c in pairs.values() for vt in c)
    rows = []
    for n in sorted(pairs):
        ranked = sorted(pairs[n].items(), key=lambda kv: (-vtable_len(kv[0]), spread[kv[0]], -kv[1]))
        (vt, hits), *rest = ranked
        rows.append({
            "class": n,
            "name_addr": " ".join(f"{a:08X}" for a in sorted(name_addr[n])),
            "vtable": f"{vt:08X}",
            "n_methods": vtable_len(vt),
            "hits": hits,
            "stale_vtables": " ".join(f"{v:08X}:{c}" for v, c in rest),
        })
    out = ROOT / "symbols" / "classes.csv"
    with out.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"{len(dumps)} dumps, {len(names)} class-name strings, {len(rows)} classes paired with a vtable")
    print(f"wrote {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
