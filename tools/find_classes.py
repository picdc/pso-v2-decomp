#!/usr/bin/env python3
"""Recover C++ classes (name string <-> vtable <-> constructor) from the baserom.

How it works (details in docs/03-classes-rtti.md):

  * Every TObject-derived object stores a pointer to its class name at +0x00
    and its vtable at +0x18 (layout shared with the GameCube decomp pso-gc).
    Constructors therefore load *two* PC-relative literals close to each other:
    the address of the "TXxx" string and the address of the vtable.
  * SH-4 loads 32-bit constants with `mov.l @(disp,PC),Rn` (0xDndd). The
    literal lives at (pc & ~3) + 4 + disp*4. Scanning every such instruction
    gives a cheap "who loads this constant" index without Ghidra.
  * A vtable here starts with two zero words followed by code pointers.

Output: symbols/classes.csv
    class,name_addr,vtable,n_methods,ctor_sites
and a summary on stdout.

Usage: python3 tools/find_classes.py
"""

import csv
import re
import struct
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
B = 0x8C000000
GAME_TEXT = (0x8C010000, 0x8C26C140)
SDK_TEXT = (0x8C34D000, 0x8C400000)

d = (ROOT / "build" / "baserom.bin").read_bytes()
END = B + len(d)


def u32(a):
    return struct.unpack_from("<I", d, a - B)[0]


def u16(a):
    return struct.unpack_from("<H", d, a - B)[0]


def is_code_ptr(v):
    return v % 2 == 0 and (GAME_TEXT[0] <= v < GAME_TEXT[1] or SDK_TEXT[0] <= v < SDK_TEXT[1])


def literal_loads():
    """Map literal address -> list of instruction addresses loading it."""
    loads = defaultdict(list)
    for lo, hi in (GAME_TEXT, SDK_TEXT):
        for pc in range(lo, hi, 2):
            op = u16(pc)
            if op & 0xF000 == 0xD000:
                lit = (pc & ~3) + 4 + (op & 0xFF) * 4
                if lit < END:
                    loads[lit].append(pc)
    return loads


def vtable_len(v):
    """Number of method pointers if v looks like a vtable, else 0."""
    if v % 4 or not (B <= v < END - 12) or u32(v) or u32(v + 4):
        return 0
    n = 0
    while v + 8 + 4 * n < END and is_code_ptr(u32(v + 8 + 4 * n)):
        n += 1
    return n


def main():
    names = {}
    for m in re.finditer(rb"T[A-Z][A-Za-z0-9_]{2,63}\x00", d):
        a = B + m.start()
        if a % 4 == 0 or d[m.start() - 1] == 0:
            names[a] = m.group()[:-1].decode()
    loads = literal_loads()
    # literal value -> instruction sites
    by_value = defaultdict(list)
    for lit, pcs in loads.items():
        by_value[u32(lit)].extend(pcs)

    classes = defaultdict(lambda: {"name_addr": set(), "vtables": defaultdict(int)})
    for na, name in names.items():
        for pc in by_value.get(na, []):
            classes[name]["name_addr"].add(na)
            # vtable literal loaded within +-48 bytes of the name load
            for pc2 in range(pc - 48, pc + 48, 2):
                if not (B <= pc2 < END):
                    continue
                op = u16(pc2)
                if op & 0xF000 != 0xD000:
                    continue
                v = u32((pc2 & ~3) + 4 + (op & 0xFF) * 4)
                if vtable_len(v) >= 3:
                    classes[name]["vtables"][v] += 1

    rows = []
    for name, c in sorted(classes.items()):
        vts = sorted(c["vtables"].items(), key=lambda kv: -kv[1])
        vt = vts[0][0] if vts else None
        rows.append({
            "class": name,
            "name_addr": " ".join(f"{a:08X}" for a in sorted(c["name_addr"])),
            "vtable": f"{vt:08X}" if vt else "",
            "n_methods": vtable_len(vt) if vt else "",
            "other_vtables": " ".join(f"{v:08X}" for v, _ in vts[1:]),
        })
    out = ROOT / "symbols" / "classes.csv"
    with out.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    with_vt = sum(1 for r in rows if r["vtable"])
    print(f"class-name strings: {len(names)}; referenced by code: {len(rows)}; with vtable: {with_vt}")
    print(f"wrote {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
