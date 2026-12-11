#!/usr/bin/env python3
"""List every vtable of the image, named or not.

A vtable candidate is a 4-aligned address V such that:
  * words V and V+4 are zero (the two header words of SH-4 vtables here),
  * it is followed by at least 2 pointers into a code area,
  * some code loads V as a PC-relative literal (`mov.l @(disp,PC),Rn`):
    that is how constructors and destructors install it. This filter removes
    zero-prefixed function-pointer tables that are not vtables,
  * no code writes through V (phase 16, docs/75-open-points.md section 1): a vtable is
    read-only, its address is stored INTO objects (`mov.l Rn,@(24,Rm)`), never used as the
    base of a store (`mov.l Rm,@Rn`, `mov.x Rm,@(d,Rn)`) within the 5 instructions after the
    load, Rn unchanged. Removes three SDK variables that are zero in the image and followed
    by code pointers: 8C386530 (SSR saved by syFbrDelayedSwitchToFiber2, followed by the
    literals 8C38630C/8C38631C/8C3864CA of sg_syf2_.obj), 8C40BFA4 (gdCi error object,
    before the cvFs interface table 8C40BFAC) and 8C40CCB0 (njloadtextureln_ variable).

For each vtable we record the instructions that load it ("installers": in
practice the constructor(s) and the destructor of the class) and the class
name when tools/find_classes.py paired it from the RAM dumps.

Phase 139 (docs/242-cloture-lot1.md): symbols/vtable-class-fixes.csv (hand-written,
one row per vtable with its static evidence) replaces that name. The dumps pairing picks
the vtable with the most slots, so a residual m_name left in the heap can stick to the
wrong vtable (8C26D6EC got THunterGuildSeqOnlineTask, whose real vtable is 8C283640;
`class_hierarchy.py --validate` reports them as DESACCORD nom residuel). Abstract bases
never seen alone in the dumps (8C26D23C TObjAction, 8C26C4FC TObjEnemy) get their name
there too. The fix must agree with symbols/class-hierarchy.csv (checked here).

Output: symbols/vtables.csv
    vtable,n_methods,class,installers

Usage: python3 tools/find_vtables.py
"""

import csv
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


def vtable_len(v):
    if v % 4 or not (B <= v < END - 12) or u32(v) or u32(v + 4):
        return 0
    n = 0
    while v + 8 + 4 * n < END and is_code_ptr(u32(v + 8 + 4 * n)):
        n += 1
    return n


def writes_through(pc):
    """Address of a store whose base is the register loaded at pc, or None (phase 16)."""
    n = (u16(pc) >> 8) & 0xF
    for k in range(1, 6):
        op = u16(pc + 2 * k)
        hi, rn, lo = op >> 12, (op >> 8) & 0xF, op & 0xF
        if hi == 2 and rn == n and lo in (0, 1, 2):        # mov.b/w/l Rm,@Rn
            return pc + 2 * k
        if hi == 1 and rn == n:                             # mov.l Rm,@(disp,Rn)
            return pc + 2 * k
        if op >> 8 in (0x80, 0x81) and (op >> 4) & 0xF == n:  # mov.b/w R0,@(disp,Rn)
            return pc + 2 * k
        if rn == n and hi in (0x6, 0x7, 0x9, 0xD, 0xE):    # Rn redefined or moved
            return None
    return None


def main():
    loaders = defaultdict(list)  # literal value -> instruction addresses
    for lo, hi in (GAME_TEXT, SDK_TEXT):
        for pc in range(lo, hi, 2):
            op = u16(pc)
            if op & 0xF000 == 0xD000:
                lit = (pc & ~3) + 4 + (op & 0xFF) * 4
                if lit < END:
                    loaders[u32(lit)].append(pc)
    known = {}
    with (ROOT / "symbols" / "classes.csv").open() as f:
        for r in csv.DictReader(f):
            known.setdefault(int(r["vtable"], 16), []).append(r["class"])
    fixes = {}
    fp = ROOT / "symbols" / "vtable-class-fixes.csv"
    if fp.exists():
        with fp.open() as f:
            for r in csv.DictReader(f):
                fixes[int(r["vtable"], 16)] = r["class"]
    hp = ROOT / "symbols" / "class-hierarchy.csv"
    if hp.exists():
        with hp.open() as f:
            hier = {int(r["vtable"], 16): r["class"] for r in csv.DictReader(f)}
        bad = [f"{v:08X}" for v, c in fixes.items() if hier.get(v, c) != c]
        if bad:
            raise SystemExit(f"vtable-class-fixes.csv disagrees with class-hierarchy.csv: {' '.join(bad)}")
    known.update((v, [c]) for v, c in fixes.items())
    rows = []
    for v, pcs in sorted(loaders.items()):
        n = vtable_len(v)
        if n < 2:
            continue
        if any(writes_through(p) for p in pcs):
            continue  # a variable, not a vtable (phase 16)
        rows.append({
            "vtable": f"{v:08X}",
            "n_methods": n,
            "class": " ".join(known.get(v, [])),
            "installers": " ".join(f"{p:08X}" for p in sorted(set(pcs))),
        })
    out = ROOT / "symbols" / "vtables.csv"
    with out.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    named = sum(1 for r in rows if r["class"])
    print(f"{len(rows)} vtables, {named} with a class name from the dumps "
          f"({len(fixes)} fixed by symbols/vtable-class-fixes.csv)")
    print(f"wrote {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
