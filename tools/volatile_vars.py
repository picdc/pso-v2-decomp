#!/usr/bin/env python3
"""RAM variables polled by a busy-wait loop -> symbols/volatile.csv (phase 117,
specs/116-decomp-warnings-2 US1, docs/221 §2).

Why: the decompiler treats RAM as ordinary memory. A loop that waits for a variable written by an
interrupt (`while (kmi_vblank_count == start) ;`) reads the same address twice with no store in
between: the two reads are merged, the exit test becomes `x == x` and the loop becomes
`do {} while (true)`; the code after it is lost. kmiWaitVlank 8C3C359C, kmChangeDisplayFilterMode
8C3C3940 and _kmStopDisplayFrameBuffer 8C3C3B20 wait for kmi_vblank_count 8C5B90DC (incremented by
interupt_vblank_in_handler 8C3C2540, which acknowledges the vblank-in bit of SB_ISTNRM). Project rule
on `volatile` (CLAUDE.md, docs/221 §2): hardware registers, variables shared with an interrupt, errno.
The MMIO blocks are volatile already (waitVsync 8C38C6C8 reads SPG_STATUS at each turn); this file
lists the RAM variables. tools/ghidra/ApplyMutability.java (call `volatile`) gives them the VOLATILE
mutability.

Rule (image only, deterministic, no function list): a busy-wait loop is a conditional branch
(bt, bf, bt.s, bf.s) back to at most MAX_BODY bytes before it, whose body (target .. branch, delay slot
of bt.s/bf.s included) decodes as valid instructions and holds no store, no call, no other branch or
jump; in that body:
  - a load mov.{b,w,l} @Rb,Rx or @(disp,Rb),Rx whose base Rb holds a pool literal at each turn
    (mov.l @(disp,PC),Rb in the body before the load, or in the straight run of at most PRE
    instructions just before the loop with no write of Rb in the body);
  - the loaded register (or a copy, an extu/exts or an and of it) is read by a cmp/tst that sets
    the exit condition (the last T writer of the body);
  - the address is in a writable RAM block of symbols/memory-map.csv (data_bss, game_data,
    sdk_text_var*): a register of an MMIO block is volatile already.
A loop that walks a pointer (base register changed in the body by anything but a literal) is not a
busy-wait (searches in an array: guild_card_list_count_used...).

CSV: symbols/volatile.csv  start,size,kind,count,provenance,confidence,note
  kind `poll`; size = the load size; count = number of polling loops; note = their branch addresses.
ApplyMutability.java keeps a row only when one of the listed branches is an instruction inside a
function (decoding linearly may meet data).

Usage: tools/volatile_vars.py           write symbols/volatile.csv
       tools/volatile_vars.py --check   exit 1 if the file differs from a fresh computation
"""
import csv
import io
import struct
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from function_bounds import valid_op  # noqa: E402  (same opcode table as the bounds)

B = 0x8C000000
OUT = ROOT / "symbols" / "volatile.csv"
FIELDS = ["start", "size", "kind", "count", "provenance", "confidence", "note"]
MAX_BODY = 32         # bytes between the loop head and its backward branch
PRE = 8               # instructions of the straight run before the loop (base literal hoisted)
CODE_BLOCKS = ("game_text", "sinit_text", "sdk_text", "system")
RAM_BLOCKS = ("data_bss", "game_data")      # and sdk_text_var*

rom = (ROOT / "build" / "baserom.bin").read_bytes()


def u16(a):
    return struct.unpack_from("<H", rom, a - B)[0]


def u32(a):
    return struct.unpack_from("<I", rom, a - B)[0]


def read_map():
    with (ROOT / "symbols" / "memory-map.csv").open() as f:
        return [(int(r["start"], 16), int(r["end"], 16), r["name"]) for r in csv.DictReader(f)]


MAP = read_map()
CODE = [(lo, hi) for lo, hi, n in MAP if n in CODE_BLOCKS]
RAM = [(lo, hi) for lo, hi, n in MAP if n in RAM_BLOCKS or n.startswith("sdk_text_var")]


def inside(a, ranges):
    return any(lo <= a < hi for lo, hi in ranges)


def rn(op):
    return (op >> 8) & 0xF


def rm(op):
    return (op >> 4) & 0xF


def is_store(op):
    h, lo = op >> 12, op & 0xF
    return (h == 0x2 and lo in (0, 1, 2, 4, 5, 6)) or (h == 0x0 and lo in (4, 5, 6)) or h == 0x1 \
        or (h == 0x8 and rn(op) in (0, 1)) or (h == 0xC and rn(op) in (0, 1, 2)) \
        or (h == 0xF and lo in (0xA, 0xB)) or op & 0xF0FF in (0x00C3, 0x401B) \
        or (h == 0x4 and lo in (2, 3) and op & 0xF0 != 0xF0)     # sts.l/stc.l to @-Rn (lo 2,3)


def is_flow(op):
    """Branches, jumps, calls, returns, traps."""
    return op >> 12 in (0xA, 0xB) or op >> 8 in (0x89, 0x8B, 0x8D, 0x8F, 0xC3) \
        or op & 0xF0FF in (0x0003, 0x0023, 0x400B, 0x402B) or op in (0x000B, 0x002B)


def load(op):
    """(base, dest, offset, size) of mov.{b,w,l} @Rb,Rx / @(disp,Rb),Rx, else None."""
    h, lo = op >> 12, op & 0xF
    if h == 0x6 and lo in (0, 1, 2):
        return rm(op), rn(op), 0, 1 << lo
    if h == 0x5:
        return rm(op), rn(op), (op & 0xF) * 4, 4
    if h == 0x8 and rn(op) in (4, 5):
        size = 1 if rn(op) == 4 else 2
        return rm(op), 0, (op & 0xF) * size, size
    return None


def writes(op):
    """General registers op may write (conservative)."""
    h, n, m, lo = op >> 12, rn(op), rm(op), op & 0xF
    if h in (0x5, 0x7, 0x9, 0xD, 0xE):
        return {n}
    if h == 0x6:
        return {n, m} if lo in (4, 5, 6) else {n}
    if h == 0x3:
        return set() if lo in (0, 2, 3, 6, 7) else {n}
    if h == 0x2:
        return {n} if lo in (9, 0xA, 0xB, 0xD, 0xE, 0xF) else set()
    if h == 0x8:
        return {0} if rn(op) in (4, 5) else set()
    if h == 0xC:
        return {0} if rn(op) in (4, 5, 6, 7, 9, 0xA, 0xB) else set()
    if h == 0x4:
        return set() if (op & 0xFF) in (0x11, 0x15) else {n}
    if h == 0x0:
        return set(range(16)) if lo in (2, 9, 0xA, 0xC, 0xD, 0xE, 0xF) else set()
    return set() if h == 0xF else set(range(16))


def t_reads(op):
    """Registers read by a cmp/tst (T writer of the exit test), else None."""
    h, lo = op >> 12, op & 0xF
    if h == 0x3 and lo in (0, 2, 3, 6, 7):
        return {rn(op), rm(op)}
    if h == 0x2 and lo == 0x8:
        return {rn(op), rm(op)}
    if op >> 8 in (0x88, 0xC8):                      # cmp/eq #imm,r0 ; tst #imm,r0
        return {0}
    if h == 0x4 and (op & 0xFF) in (0x11, 0x15):     # cmp/pz, cmp/pl
        return {rn(op)}
    return None


def literal(a, op):
    return u32((a & ~3) + 4 + (op & 0xFF) * 4)


def loops():
    """{address: (size, [branch pc])} of the RAM words read by a busy-wait loop."""
    found = defaultdict(lambda: [0, []])
    for lo, hi in CODE:
        for pc in range(lo, hi, 2):
            op = u16(pc)
            if op >> 8 not in (0x89, 0x8B, 0x8D, 0x8F):
                continue
            d = op & 0xFF
            t = pc + 4 + 2 * (d - 0x100 if d & 0x80 else d)
            if not (pc - MAX_BODY <= t < pc) or not inside(t, CODE):
                continue
            end = pc + (4 if op >> 8 in (0x8D, 0x8F) else 2)
            body = list(range(t, end, 2))
            ops = [u16(a) for a in body]
            if not all(o and valid_op(o) for o in ops):
                continue
            inner = [o for a, o in zip(body, ops) if a != pc]
            if any(is_store(o) or is_flow(o) for o in inner):
                continue
            # base registers holding a literal before the loop (straight run, no flow in between)
            lit = {}
            a = t - 2
            run = []
            for _ in range(PRE):
                if not inside(a, CODE):
                    break
                o = u16(a)
                if not (o and valid_op(o)) or is_flow(o):
                    break
                run.append((a, o))
                a -= 2
            for a, o in reversed(run):
                for r in writes(o):
                    lit.pop(r, None)
                if o >> 12 == 0xD:
                    lit[rn(o)] = literal(a, o)
            written = set()
            for a, o in zip(body, ops):
                if a != pc and o >> 12 != 0xD:
                    written |= writes(o)
            for r in written:
                lit.pop(r, None)
            # walk the body: literal bases, loads, values derived from a load, last T writer
            cur = dict(lit)
            derived = {}
            last_t = None
            for a, o in zip(body, ops):
                if a == pc:
                    continue
                ld = load(o)
                if ld and ld[0] in cur:
                    addr = cur[ld[0]] + ld[2]
                    for r in writes(o):
                        cur.pop(r, None)
                        derived.pop(r, None)
                    derived[ld[1]] = (addr, ld[3])
                    continue
                tr = t_reads(o)
                if tr is not None:
                    last_t = {derived[r] for r in tr if r in derived}
                h, l4 = o >> 12, o & 0xF
                src = derived.get(rm(o))
                ws = writes(o)
                for r in ws:
                    cur.pop(r, None)
                if h == 0xD:
                    cur[rn(o)] = literal(a, o)
                    derived.pop(rn(o), None)
                elif h == 0x6 and l4 in (3, 0xC, 0xD, 0xE, 0xF) and src:     # mov, extu, exts
                    derived[rn(o)] = src
                elif h == 0x2 and l4 == 9 and (src or derived.get(rn(o))):   # and Rm,Rn
                    derived[rn(o)] = src or derived[rn(o)]
                elif o >> 8 == 0xC9 and derived.get(0):                      # and #imm,r0
                    pass
                else:
                    for r in ws:
                        derived.pop(r, None)
            if not last_t:
                continue
            for addr, size in sorted(last_t):
                if inside(addr, RAM):
                    e = found[addr]
                    e[0] = max(e[0], size)
                    e[1].append(pc)
    return found


def rows():
    out = []
    for addr, (size, pcs) in sorted(loops().items()):
        out.append({
            "start": "%08X" % addr, "size": str(size), "kind": "poll", "count": str(len(pcs)),
            "provenance": "code", "confidence": "certain",
            "note": "attente active en " + " ".join("%08X" % p for p in pcs),
        })
    return out


def render(rs):
    f = io.StringIO()
    w = csv.DictWriter(f, fieldnames=FIELDS, lineterminator="\n")
    w.writeheader()
    for r in rs:
        w.writerow(r)
    return f.getvalue()


def main():
    text = render(rows())
    if "--check" in sys.argv:
        ok = OUT.exists() and OUT.read_text() == text
        print("volatile_vars --check: %s" % ("OK" if ok else "%s differs (run tools/volatile_vars.py)" % OUT))
        return 0 if ok else 1
    OUT.write_text(text)
    print("volatile_vars: %d RAM variables polled by a busy-wait loop" % (text.count("\n") - 1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
