#!/usr/bin/env python3
"""Bodies of the proved functions: code reached from the entry vs symbols/functions.csv (phase 114,
docs/218).

For every function recompiled byte-identically (a `MATCH` line of the verbose output of
tools/run_proofs.sh -v: address, size of the recompiled object = code, literal pools, jump tables and
padding up to the next function of the object), two checks:

  tronque  the code reached from the entry, inside the proved extent [entry, entry + size), is larger
           than the Ghidra body of symbols/functions.csv (number of addresses of the body, code only).
           Reached code: linear flow, both ways of bt/bf (delay slot of bt.s/bf.s), bra targets,
           return from calls (bsr, bsrf, jsr), the cases of the switch jumps of
           symbols/jump-tables.csv, and the far jumps whose target is a constant inside the extent
           (`mov.l lit,rN ; jmp @rN`, or `mov.w/mov.l lit,rN ; braf rN`); every delay slot counts.
           A jmp/braf/rts/rte ends the path; a jump or a branch out of the extent is a tail call.
  debut    a function start of symbols/functions.csv strictly inside a proved extent that is not
           itself a proved start: a false start, which cuts the body of the proved function
           (8C04A718 in 8C048F80, phase 114).

Comparison by number of bytes: functions.csv has the size of the body, not its address ranges. A
body larger than the reached code (Ghidra keeps a delay slot or a data word, or the body overlaps)
is counted, not reported.

Admitted remainders: symbols/body-exceptions.csv (function,kind,value,provenance,confidence,note;
value = missing bytes for `tronque`, start address for `debut`). --check fails on a finding that is
not listed, on a listed one whose value differs, and on a listed one that is gone (the list stays
exact).

Inputs: build/baserom.bin, symbols/memory-map.csv, symbols/functions.csv, symbols/jump-tables.csv,
the proofs log (default build/logs/00-proofs.log, written by tools/rebuild.sh with run_proofs.sh -v).
Without sizes in the log (proofs skipped: no mwshc), nothing is checked and the exit status is 0.
Deterministic, no Ghidra, a few seconds.

Usage: tools/check_bodies.py [--proofs-log LOG] [--functions CSV] [-v]   report
       tools/check_bodies.py --check [...]                              exit 1 on an unlisted finding
"""
import argparse
import bisect
import csv
import re
import struct
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
B = 0x8C000000
EXCEPTIONS = ROOT / "symbols" / "body-exceptions.csv"
EXC_FIELDS = ["function", "kind", "value", "provenance", "confidence", "note"]
MATCH = re.compile(r"^\s+([0-9A-F]{8}) (\S+)\s+(\d+) bytes .*\bMATCH$")

rom = (ROOT / "build" / "baserom.bin").read_bytes()


def u16(a):
    return struct.unpack_from("<H", rom, a - B)[0]


def u32(a):
    return struct.unpack_from("<I", rom, a - B)[0]


def s16(a):
    return struct.unpack_from("<h", rom, a - B)[0]


def disp8(op):
    d = op & 0xFF
    return d - 0x100 if d & 0x80 else d


def disp12(op):
    d = op & 0xFFF
    return d - 0x1000 if d & 0x800 else d


def proved_extents(log):
    """{entry: (size, symbol)} of the MATCH lines of a verbose proofs log (largest size kept)."""
    out = {}
    if not log.exists():
        return out
    for line in log.read_text(errors="replace").splitlines():
        m = MATCH.match(line)
        if m:
            a, size = int(m.group(1), 16), int(m.group(3))
            if a not in out or size > out[a][0]:
                out[a] = (size, m.group(2))
    return out


def load_functions(path):
    with Path(path).open() as f:
        return {int(r["address"], 16): (int(r["size"]), r["name"]) for r in csv.DictReader(f)}


def load_jump_tables():
    p = ROOT / "symbols" / "jump-tables.csv"
    with p.open() as f:
        return {int(r["jump"], 16): sorted({int(t, 16) for t in r["targets"].split()})
                for r in csv.DictReader(f)}


def constant_before(x, reg, lo):
    """Value loaded into reg by a PC-relative load or mov #imm at most 4 instructions before x
    (reg not written in between by the forms checked), or None."""
    for k in range(1, 5):
        a = x - 2 * k
        if a < lo:
            return None
        o = u16(a)
        h, n = o >> 12, (o >> 8) & 0xF
        if n != reg:
            continue
        if h == 0xD:
            return u32((a & ~3) + 4 + (o & 0xFF) * 4)
        if h == 0x9:
            return s16(a + 4 + (o & 0xFF) * 2)
        if h == 0xE:
            return disp8(o)
        if h in (0x5, 0x6, 0x7, 0x8, 0xC) or (h in (0x0, 0x2, 0x3, 0x4) and n == reg):
            return None
    return None


def reached(entry, end, tables):
    """(set of reached 2-byte addresses, Counter of flags) from entry inside [entry, end)."""
    seen, work, flags = set(), [entry], Counter()

    def slot(x):
        if entry <= x < end:
            seen.add(x)

    while work:
        x = work.pop()
        if x in seen:
            continue
        if not entry <= x < end:
            flags["sortie"] += 1
            continue
        op = u16(x)
        seen.add(x)
        hi8 = op >> 8
        if hi8 in (0x89, 0x8B):                     # bt, bf
            work += [x + 4 + 2 * disp8(op), x + 2]
        elif hi8 in (0x8D, 0x8F):                   # bt.s, bf.s
            slot(x + 2)
            work += [x + 4 + 2 * disp8(op), x + 4]
        elif op >> 12 == 0xA:                       # bra
            slot(x + 2)
            work.append(x + 4 + 2 * disp12(op))
        elif op & 0xF0FF in (0x402B, 0x0023):       # jmp @rN, braf rN
            slot(x + 2)
            if x in tables:
                work += tables[x]
                flags["switch"] += 1
                continue
            v = constant_before(x, (op >> 8) & 0xF, entry)
            if v is not None:
                t = (v & 0xFFFFFFFF) if op & 0xF0FF == 0x402B else x + 4 + v
                if entry < t < end:
                    work.append(t)
                    flags["saut long"] += 1
        elif op in (0x000B, 0x002B):                # rts, rte
            slot(x + 2)
        elif op >> 12 == 0xB or op & 0xF0FF in (0x400B, 0x0003):   # bsr, jsr, bsrf
            slot(x + 2)
            work.append(x + 4)
        else:
            work.append(x + 2)
    return seen, flags


def findings(extents, funcs, tables):
    """([(function, kind, value)], stats)."""
    starts = sorted(funcs)
    out, st = [], Counter()
    for a in sorted(extents):
        size, _ = extents[a]
        if a not in funcs:
            st["prouvees absentes de functions.csv"] += 1
            out.append((a, "absente", 0))
            continue
        st["prouvees"] += 1
        code, flags = reached(a, a + size, tables)
        n = 2 * len(code)
        body = funcs[a][0]
        if n > body:
            out.append((a, "tronque", n - body))
        elif n < body:
            st["corps plus grands que le code atteint"] += 1
        for k in ("switch", "saut long"):
            if flags[k]:
                st["avec " + k] += 1
        i = bisect.bisect_right(starts, a)
        while i < len(starts) and starts[i] < a + size:
            s = starts[i]
            if s not in extents:
                out.append((a, "debut", s))
            i += 1
    return out, st


def exc_key(a, kind, value):
    """Key of a finding: the missing bytes may change (tronque), the start may not (debut)."""
    return (a, kind, value) if kind == "debut" else (a, kind)


def read_exceptions():
    """{key: row} of symbols/body-exceptions.csv."""
    if not EXCEPTIONS.exists():
        return {}
    with EXCEPTIONS.open() as f:
        rd = csv.DictReader(f)
        if rd.fieldnames != EXC_FIELDS:
            sys.exit("check_bodies: %s: columns %s expected" % (EXCEPTIONS, ",".join(EXC_FIELDS)))
        return {exc_key(int(r["function"], 16), r["kind"], r["value"]): r for r in rd}


def value_text(kind, v):
    return "%08X" % v if kind == "debut" else str(v)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--proofs-log", default=str(ROOT / "build" / "logs" / "00-proofs.log"))
    ap.add_argument("--functions", default=str(ROOT / "symbols" / "functions.csv"))
    ap.add_argument("-v", action="store_true", help="print every finding")
    args = ap.parse_args()
    extents = proved_extents(Path(args.proofs_log))
    if not extents:
        print("check_bodies: no proved size in %s (run_proofs.sh -v skipped?): nothing checked"
              % args.proofs_log)
        return 0
    funcs = load_functions(args.functions)
    out, st = findings(extents, funcs, load_jump_tables())
    exc = read_exceptions()
    errors, found = [], set()
    for a, kind, v in out:
        key = exc_key(a, kind, value_text(kind, v))
        found.add(key)
        line = "%08X %-8s %-9s %s" % (a, kind, value_text(kind, v), funcs.get(a, (0, extents[a][1]))[1])
        e = exc.get(key)
        if e is None or e["value"] != value_text(kind, v):
            errors.append("non admis: " + line)
        elif args.v:
            print("  admis: %s (%s)" % (line, e["note"]))
    for key, e in sorted(exc.items()):
        if key not in found:
            errors.append("reste admis disparu (a retirer de %s): %s %s %s"
                          % (EXCEPTIONS.relative_to(ROOT), e["function"], e["kind"], e["value"]))
    c = Counter(k for _, k, _ in out)
    print("check_bodies: %d fonctions prouvees ; tronquees %d (%d octets) ; debuts non prouves dans une "
          "etendue %d ; absentes %d ; admis %d ; %s" % (
              st["prouvees"], c["tronque"], sum(v for _, k, v in out if k == "tronque"), c["debut"],
              c["absente"], len(exc), ", ".join("%s %d" % kv for kv in sorted(st.items())
                                                if kv[0] != "prouvees")))
    for e in errors:
        print("  " + e)
    if args.check:
        print("check_bodies --check: %s" % ("OK" if not errors else "ECHEC (%d)" % len(errors)))
        return 1 if errors else 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
