#!/usr/bin/env python3
"""Class layouts of PSO Ver.2 DC (phase 4 / US2, docs/17-class-layouts.md).

Reads the baserom, the class hierarchy and the function names, runs a small SH-4 data-flow
analysis on every constructor and method of the classes, and writes:

  symbols/class-fields.csv   class,offset,size,type,name,provenance,confidence,note
  symbols/types/classes.h    C structures generated from the CSV, the hierarchy and the
                             allocation sizes (parsed after base.h and objects.h)

Sources of a field (provenance column):
  code         stores / loads relative to `this` in the constructors and methods of the class
               (offset, width, floating point, extension, constant stored, pointer use)
  dump         live objects of the class in the 23 RAM dumps (pointer to an object of known vtable)
  objects.h    hand-written field of symbols/types/objects.h (its source is kept in the note)
  mwshc-proof  byte-identical recompilation (tests/mwshc/*.cpp)
  +<source>    the field got its name from symbols/field-names.csv (tools/field_names.py,
               docs/20-field-names.md): handler-flow, send-flow, newserv-struct, pso-gc-layout...;
               a field created there has that source alone
Sizes: sizeof(class) = the size passed to THeap_heap_alloc(obj_heap, size) before a call of the
constructor ("alloc"), cross-checked with the u16 the constructor writes at +0x1E (TObject.size).

Usage:
  python3 tools/class_layouts.py            regenerate the CSV and classes.h
  python3 tools/class_layouts.py --check    exit 1 if the versioned files are stale or if the
                                            headers do not compile with gcc -m32 (offsets, sizes)
  python3 tools/class_layouts.py --stats    print the analysis statistics
  python3 tools/class_layouts.py --migrate DIR
                                            write into DIR the migrated objects.h / globals.h
                                            (TObject 0x20, classes moved to classes.h)
Deterministic: same inputs, same files, same order.
"""

import argparse
import bisect
import collections
import csv
import io
import os
import re
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = 0x8C000000
CODE_END = 0x8C26C140
DUMPS = ROOT / "tools" / "external" / "pso-solo-enhancement" / "dumps"
TYPES = ROOT / "symbols" / "types"
OUT_CSV = ROOT / "symbols" / "class-fields.csv"
OUT_H = TYPES / "classes.h"
FIELD_NAMES = ROOT / "symbols" / "field-names.csv"   # tools/field_names.py (docs/20-field-names.md)

HEAP_ALLOC = 0x8C122AC8   # THeap::heap_alloc(heap, size) (THeap_heap_alloc)
OBJ_HEAP = 0x8C4EA2E0     # obj_heap
TOBJECT_VT = 0x8C26CAA4
TOBJECT_SIZE = 0x20       # decision of docs/17 (tests/mwshc/tobject_size.cpp)
BASE_MIN_CHILDREN = 3     # an unnamed class with at least this many subclasses is a struct base

# ------------------------------------------------------------------------------------------
# image


class Rom:
    def __init__(self, path=ROOT / "build" / "baserom.bin"):
        self.b = Path(path).read_bytes()

    def u16(self, a):
        o = a - BASE
        return struct.unpack_from("<H", self.b, o)[0] if 0 <= o <= len(self.b) - 2 else None

    def u32(self, a):
        o = a - BASE
        return struct.unpack_from("<I", self.b, o)[0] if 0 <= o <= len(self.b) - 4 else None


def s8(x):
    return x - 0x100 if x & 0x80 else x


def s12(x):
    return x - 0x1000 if x & 0x800 else x


# ------------------------------------------------------------------------------------------
# SH-4 data flow
#
# Abstract values (tuples, hashable, compared by equality at joins):
#   ('this', k)       this + k (k = 0: this)
#   ('c', v)          constant
#   ('sp', d)         r15 + d relative to the entry value of r15
#   ('alloc', pc)     result of THeap_heap_alloc called at pc
#   ('ret', target)   result of a call of target
#   ('fld', k)        32-bit value loaded from this + k
#   ('vt', k)         value loaded from (this + k)->+0x18 (vtable of the object pointed by field k)
#   ('vfn', k)        value loaded from that vtable (virtual function)
# None = unknown.

CALLEE_SAVED = range(8, 15)


class Access:
    __slots__ = ("pc", "kind", "off", "width", "fp", "value", "ext", "src")

    def __init__(self, pc, kind, off, width, fp=False, value=None, ext=None, src=None):
        self.pc, self.kind, self.off, self.width, self.fp = pc, kind, off, width, fp
        self.value, self.ext, self.src = value, ext, src


class FuncInfo:
    def __init__(self, start):
        self.start = start
        self.accesses = []        # Access relative to this
        self.calls = []           # (pc, target, {reg: value}) for r4..r7 at the call
        self.ptr_use = collections.Counter()   # field offset -> uses as a base pointer
        self.obj_use = collections.Counter()   # field offset -> virtual calls through it
        self.stored_alloc = []    # (field offset, alloc pc)
        self.stored_ret = []      # (field offset, call target)
        self.this_args = []       # (pc, target, k): call with r4 = this + k, k > 0
        self.alloc_vt = []        # (alloc pc, vtable stored at +0x18 of the new object, pc)
        self.fschg = False
        self.ok = True


def decode_dest(op):
    """General registers written by an instruction (conservative: may over-approximate)."""
    hi, n, m, lo = op >> 12, (op >> 8) & 0xF, (op >> 4) & 0xF, op & 0xF
    w = set()
    if hi == 0x0:
        if lo in (0x2, 0xA, 0xC, 0xD, 0xE) or (lo == 0x9 and m == 2):
            w.add(n)
    elif hi == 0x2:
        if lo in (4, 5, 6, 9, 0xA, 0xB, 0xD):
            w.add(n)
    elif hi == 0x3:
        if lo not in (0, 2, 3, 5, 6, 7, 0xD):
            w.add(n)
    elif hi == 0x4:
        low = op & 0xFF
        if not (low in (0x0B, 0x2B, 0x11, 0x15, 0x1B) or (low & 0xF) in (0xA, 0xE)):
            w.add(n)
    elif hi in (0x5, 0x6, 0x7, 0x9, 0xD, 0xE):
        w.add(n)
        if hi == 0x6 and lo in (4, 5, 6):
            w.add(m)
    elif hi == 0x8:
        if n in (4, 5):
            w.add(0)
    elif hi == 0xC:
        if n in (4, 5, 6, 7, 9, 0xA, 0xB):
            w.add(0)
    elif hi == 0xF:
        if lo == 0x9:
            w.add(m)
        elif lo == 0xB:
            w.add(n)
    return w


BRANCH_COND = {0x89: False, 0x8B: False, 0x8D: True, 0x8F: True}  # opcode byte -> has delay slot


class Analyzer:
    def __init__(self, rom, starts):
        self.rom = rom
        self.starts = starts
        self.cache = {}

    def end_of(self, a):
        i = bisect.bisect_right(self.starts, a)
        return self.starts[i] if i < len(self.starts) else a + 0x1000

    def analyze(self, start):
        if start in self.cache:
            return self.cache[start]
        fi = FuncInfo(start)
        self.cache[start] = fi
        end = min(self.end_of(start), start + 0x4000)
        rom = self.rom
        # ---- blocks: discover reachable instructions and leaders
        leaders = {start}
        succ = {}
        work = [start]
        seen = set()
        insn = {}
        while work:
            pc = work.pop()
            while start <= pc < end and pc not in seen:
                seen.add(pc)
                op = rom.u16(pc)
                if op is None:
                    break
                insn[pc] = op
                hi8 = op >> 8
                if op == 0x000B or (op & 0xF0FF) in (0x402B, 0x0023):   # rts, jmp, braf
                    if pc + 2 < end:
                        insn[pc + 2] = rom.u16(pc + 2)
                        seen.add(pc + 2)
                    break
                if op >> 12 == 0xA:   # bra
                    t = pc + 4 + 2 * s12(op & 0xFFF)
                    if pc + 2 < end:
                        insn[pc + 2] = rom.u16(pc + 2)
                        seen.add(pc + 2)
                    leaders.add(t)
                    work.append(t)
                    break
                if hi8 in BRANCH_COND:
                    t = pc + 4 + 2 * s8(op & 0xFF)
                    leaders.add(t)
                    work.append(t)
                    nxt = pc + (4 if BRANCH_COND[hi8] else 2)
                    if BRANCH_COND[hi8] and pc + 2 < end:
                        insn[pc + 2] = rom.u16(pc + 2)
                        seen.add(pc + 2)
                    leaders.add(nxt)
                    pc = nxt
                    continue
                pc += 2
        if not insn:
            fi.ok = False
            return fi
        # ---- fixed point over block entry states
        order = sorted(pc for pc in leaders if pc in insn)
        entry = {start: self.initial_state()}
        pending = [start]
        visits = collections.Counter()
        final_pass = {}
        while pending:
            pending.sort()
            b = pending.pop(0)
            visits[b] += 1
            if visits[b] > 12:
                continue
            outs = self.run_block(b, entry[b], insn, leaders, fi, record=False)
            for t, st in outs:
                if t not in insn:
                    continue
                if t not in entry:
                    entry[t] = st
                    pending.append(t)
                else:
                    m = meet(entry[t], st)
                    if m != entry[t]:
                        entry[t] = m
                        if t not in pending:
                            pending.append(t)
        for b in order:
            if b in entry:
                self.run_block(b, entry[b], insn, leaders, fi, record=True)
        return fi

    @staticmethod
    def initial_state():
        regs = [None] * 16
        regs[4] = ("this", 0)
        regs[15] = ("sp", 0)
        return (tuple(regs), ())

    def run_block(self, b, state, insn, leaders, fi, record):
        regs = list(state[0])
        stack = dict(state[1])
        rom = self.rom
        outs = []
        pc = b
        first = True
        while pc in insn:
            if not first and pc in leaders:
                outs.append((pc, freeze(regs, stack)))
                return outs
            first = False
            op = insn[pc]
            hi8 = op >> 8
            # control flow with delay slot: execute the slot first
            if op == 0x000B or (op & 0xF0FF) in (0x402B, 0x0023):
                if pc + 2 in insn:
                    self.step(pc + 2, insn[pc + 2], regs, stack, insn, fi, record)
                return outs
            if op >> 12 == 0xA:
                if pc + 2 in insn:
                    self.step(pc + 2, insn[pc + 2], regs, stack, insn, fi, record)
                outs.append((pc + 4 + 2 * s12(op & 0xFFF), freeze(regs, stack)))
                return outs
            if hi8 in BRANCH_COND:
                if BRANCH_COND[hi8]:
                    if pc + 2 in insn:
                        self.step(pc + 2, insn[pc + 2], regs, stack, insn, fi, record)
                    outs.append((pc + 4 + 2 * s8(op & 0xFF), freeze(regs, stack)))
                    outs.append((pc + 4, freeze(regs, stack)))
                else:
                    outs.append((pc + 4 + 2 * s8(op & 0xFF), freeze(regs, stack)))
                    outs.append((pc + 2, freeze(regs, stack)))
                return outs
            if (op & 0xF0FF) == 0x400B or op >> 12 == 0xB or (op & 0xF0FF) == 0x0003:   # jsr, bsr, bsrf
                if op >> 12 == 0xB:
                    target = ("c", pc + 4 + 2 * s12(op & 0xFFF))
                elif (op & 0xF0FF) == 0x400B:
                    target = regs[(op >> 8) & 0xF]
                else:
                    target = None
                if pc + 2 in insn:
                    self.step(pc + 2, insn[pc + 2], regs, stack, insn, fi, record)
                self.call(pc, target, regs, fi, record)
                pc += 4
                continue
            self.step(pc, op, regs, stack, insn, fi, record)
            pc += 2
        return outs

    def call(self, pc, target, regs, fi, record):
        tgt = target[1] if target and target[0] == "c" else None
        if record:
            fi.calls.append((pc, tgt, {r: regs[r] for r in (4, 5, 6, 7)}))
            r4 = regs[4]
            if tgt is not None and r4 and r4[0] == "this" and r4[1] > 0:
                fi.this_args.append((pc, tgt, r4[1]))
            if target and target[0] == "vfn":
                fi.obj_use[target[1]] += 1
        if tgt == HEAP_ALLOC and regs[5] and regs[5][0] == "c":
            ret = ("alloc", pc)
        elif tgt is not None:
            ret = ("ret", tgt)
        else:
            ret = None
        for r in range(8):
            regs[r] = None
        regs[0] = ret

    def addr_of(self, base, disp):
        if base is None:
            return None
        if base[0] == "this":
            return ("this", base[1] + disp)
        if base[0] == "sp":
            return ("sp", base[1] + disp)
        if base[0] == "fld" and disp == 0x18:
            return ("vtof", base[1])
        if base[0] == "vt":
            return ("vfnof", base[1])
        if base[0] == "fld":
            return ("via", base[1])
        if base[0] == "alloc":
            return ("allocfld", base[1], disp)
        return None

    def load(self, addr, width, stack):
        if addr is None:
            return None
        if addr[0] == "sp" and width == 4:
            return stack.get(addr[1])
        if addr[0] == "this" and width == 4:
            return ("fld", addr[1])
        if addr[0] == "vtof":
            return ("vt", addr[1])
        if addr[0] == "vfnof":
            return ("vfn", addr[1])
        return None

    def mem(self, pc, kind, addr, width, val, regs, stack, insn, fi, record, fp=False, dest=None):
        """A memory access at abstract address `addr`."""
        if addr is None:
            return None
        if addr[0] == "sp":
            if kind == "st":
                stack[addr[1]] = val if width == 4 else None
                return None
            return stack.get(addr[1]) if width == 4 else None
        if addr[0] == "allocfld":
            if record and kind == "st" and addr[2] == 0x18 and val and val[0] == "c":
                fi.alloc_vt.append((addr[1], val[1], pc))
            return None
        if addr[0] == "via" and record:
            fi.ptr_use[addr[1]] += 1
        if addr[0] in ("vtof", "vfnof") and record:
            fi.ptr_use[addr[1]] += 1
        if addr[0] == "this" and record:
            ext = None
            if kind == "ld" and dest is not None and width < 4:
                ext = self.ext_after(pc, dest, insn)
            a = Access(pc, kind, addr[1], width, fp, val if kind == "st" else None, ext)
            fi.accesses.append(a)
            if kind == "st" and val:
                if val[0] == "alloc":
                    fi.stored_alloc.append((addr[1], val[1]))
                elif val[0] == "ret":
                    fi.stored_ret.append((addr[1], val[1]))
        if kind == "ld":
            return self.load(addr, width, stack)
        return None

    def ext_after(self, pc, reg, insn):
        """'u' if the loaded register is zero-extended right after (extu.b/w), 's' if it is
        used in a signed comparison, else None."""
        p = pc + 2
        for _ in range(4):
            op = insn.get(p)
            if op is None:
                return None
            hi, n, m, lo = op >> 12, (op >> 8) & 0xF, (op >> 4) & 0xF, op & 0xF
            if hi == 0x6 and lo in (0xC, 0xD) and m == reg:
                return "u"
            if hi == 0x3 and lo in (3, 7) and reg in (n, m):
                return "s"
            if hi == 0x4 and (op & 0xFF) in (0x11, 0x15) and n == reg:
                return "s"
            if hi == 0x3 and lo in (2, 6) and reg in (n, m):
                return "u"
            if reg in decode_dest(op):
                return None
            p += 2
        return None

    def step(self, pc, op, regs, stack, insn, fi, record):
        hi, n, m, lo = op >> 12, (op >> 8) & 0xF, (op >> 4) & 0xF, op & 0xF
        rom = self.rom
        R = regs
        if hi == 0x6 and lo == 3:                       # mov Rm,Rn
            R[n] = R[m]
            return
        if hi == 0xE:                                   # mov #imm,Rn
            R[n] = ("c", s8(op & 0xFF) & 0xFFFFFFFF)
            return
        if hi == 0x9:                                   # mov.w @(disp,PC),Rn
            v = rom.u16(pc + 4 + 2 * (op & 0xFF))
            R[n] = ("c", (v - 0x10000 if v is not None and v & 0x8000 else v) & 0xFFFFFFFF) if v is not None else None
            return
        if hi == 0xD:                                   # mov.l @(disp,PC),Rn
            v = rom.u32(((pc + 4) & ~3) + 4 * (op & 0xFF))
            R[n] = ("c", v) if v is not None else None
            return
        if hi == 0xC and n == 7:                        # mova
            R[0] = ("c", ((pc + 4) & ~3) + 4 * (op & 0xFF))
            return
        if hi == 0x7:                                   # add #imm,Rn
            v, k = R[n], s8(op & 0xFF)
            if v and v[0] in ("this", "sp"):
                R[n] = (v[0], v[1] + k)
            elif v and v[0] == "c":
                R[n] = ("c", (v[1] + k) & 0xFFFFFFFF)
            else:
                R[n] = None
            return
        if hi == 0x3 and lo == 0xC:                     # add Rm,Rn
            a, b = R[n], R[m]
            if a and b and a[0] == "c" and b[0] in ("this", "sp"):
                R[n] = (b[0], b[1] + s32(a[1]))
            elif a and b and b[0] == "c" and a[0] in ("this", "sp"):
                R[n] = (a[0], a[1] + s32(b[1]))
            elif a and b and a[0] == "c" and b[0] == "c":
                R[n] = ("c", (a[1] + b[1]) & 0xFFFFFFFF)
            else:
                R[n] = None
            return
        # ---- stores
        if hi == 0x2 and lo in (0, 1, 2):               # mov.x Rm,@Rn
            self.mem(pc, "st", self.addr_of(R[n], 0), 1 << lo, R[m], R, stack, insn, fi, record)
            return
        if hi == 0x2 and lo in (4, 5, 6):               # mov.x Rm,@-Rn
            w = 1 << (lo - 4)
            v = R[n]
            if v and v[0] in ("this", "sp"):
                R[n] = (v[0], v[1] - w)
                self.mem(pc, "st", R[n], w, R[m], R, stack, insn, fi, record)
            else:
                R[n] = None
            return
        if hi == 0x1:                                   # mov.l Rm,@(disp,Rn)
            self.mem(pc, "st", self.addr_of(R[n], 4 * lo), 4, R[m], R, stack, insn, fi, record)
            return
        if hi == 0x8 and n in (0, 1):                   # mov.b/w R0,@(disp,Rn)
            w = 1 << n
            self.mem(pc, "st", self.addr_of(R[m], w * lo), w, R[0], R, stack, insn, fi, record)
            return
        if hi == 0x0 and lo in (4, 5, 6):               # mov.x Rm,@(R0,Rn)
            self.mem(pc, "st", idx(R[0], R[n]), 1 << (lo - 4), R[m], R, stack, insn, fi, record)
            return
        # ---- loads
        if hi == 0x6 and lo in (0, 1, 2, 4, 5, 6):       # mov.x @Rm,Rn / @Rm+,Rn
            w = 1 << (lo & 3)
            v = self.mem(pc, "ld", self.addr_of(R[m], 0), w, None, R, stack, insn, fi, record, dest=n)
            if lo >= 4 and m != n:
                b = R[m]
                R[m] = (b[0], b[1] + w) if b and b[0] in ("this", "sp") else None
            R[n] = v
            return
        if hi == 0x5:                                   # mov.l @(disp,Rm),Rn
            R[n] = self.mem(pc, "ld", self.addr_of(R[m], 4 * lo), 4, None, R, stack, insn, fi, record, dest=n)
            return
        if hi == 0x8 and n in (4, 5):                   # mov.b/w @(disp,Rm),R0
            w = 1 << (n - 4)
            R[0] = self.mem(pc, "ld", self.addr_of(R[m], w * lo), w, None, R, stack, insn, fi, record, dest=0)
            return
        if hi == 0x0 and lo in (0xC, 0xD, 0xE):         # mov.x @(R0,Rm),Rn
            R[n] = self.mem(pc, "ld", idx(R[0], R[m]), 1 << (lo - 0xC), None, R, stack, insn, fi, record, dest=n)
            return
        # ---- floating point moves (single precision assumed, see fschg)
        if hi == 0xF and lo in (0xA, 0x7, 0xB, 0x8, 0x6, 0x9):
            if lo == 0xA:
                self.mem(pc, "st", self.addr_of(R[n], 0), 4, None, R, stack, insn, fi, record, fp=True)
            elif lo == 0x7:
                self.mem(pc, "st", idx(R[0], R[n]), 4, None, R, stack, insn, fi, record, fp=True)
            elif lo == 0xB:
                v = R[n]
                R[n] = (v[0], v[1] - 4) if v and v[0] in ("this", "sp") else None
                if R[n] and R[n][0] == "sp":
                    stack[R[n][1]] = None
                else:
                    self.mem(pc, "st", R[n], 4, None, R, stack, insn, fi, record, fp=True)
            elif lo == 0x8:
                self.mem(pc, "ld", self.addr_of(R[m], 0), 4, None, R, stack, insn, fi, record, fp=True)
            elif lo == 0x6:
                self.mem(pc, "ld", idx(R[0], R[m]), 4, None, R, stack, insn, fi, record, fp=True)
            else:
                self.mem(pc, "ld", self.addr_of(R[m], 0), 4, None, R, stack, insn, fi, record, fp=True)
                b = R[m]
                R[m] = (b[0], b[1] + 4) if b and b[0] in ("this", "sp") else None
            return
        if op == 0xF3FD:                                # fschg
            fi.fschg = True
            return
        if hi == 0x4 and (op & 0xFF) == 0x22:           # sts.l pr,@-Rn
            v = R[n]
            R[n] = (v[0], v[1] - 4) if v and v[0] == "sp" else None
            if R[n]:
                stack[R[n][1]] = None
            return
        if hi == 0x4 and (op & 0xFF) == 0x26:           # lds.l @Rm+,pr
            v = R[n]
            R[n] = (v[0], v[1] + 4) if v and v[0] == "sp" else None
            return
        for r in decode_dest(op):
            R[r] = None


def s32(v):
    return v - 0x100000000 if v & 0x80000000 else v


def idx(r0, rn):
    if r0 and rn and r0[0] == "c" and rn[0] in ("this", "sp"):
        return (rn[0], rn[1] + s32(r0[1]))
    if r0 and rn and rn[0] == "c" and r0[0] in ("this", "sp"):
        return (r0[0], r0[1] + s32(rn[1]))
    return None


def freeze(regs, stack):
    return (tuple(regs), tuple(sorted(stack.items())))


def meet(a, b):
    ra = tuple(x if x == y else None for x, y in zip(a[0], b[0]))
    sa, sb = dict(a[1]), dict(b[1])
    st = tuple(sorted((k, v) for k, v in sa.items() if sb.get(k) == v))
    return (ra, st)




# ------------------------------------------------------------------------------------------
# inputs


def read_csv(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


class Hierarchy:
    def __init__(self, rom):
        self.rows = read_csv(ROOT / "symbols" / "class-hierarchy.csv")
        nmeth = {int(r["vtable"], 16): int(r["n_methods"]) for r in read_csv(ROOT / "symbols" / "vtables.csv")}
        self.vt = {}        # vtable -> class name (structural vtNNNNNNNN when unnamed)
        self.parent = {}    # class -> parent class
        self.ctors = {}     # class -> [ctor addresses]
        self.dtor = {}
        self.vtable_of = {}
        self.status = {}
        for r in self.rows:
            v = int(r["vtable"], 16)
            name = r["class"] or "vt%08X" % v
            self.vt[v] = name
        for r in self.rows:
            v = int(r["vtable"], 16)
            name = self.vt[v]
            self.vtable_of[name] = v
            self.status[name] = r["status"]
            pv = int(r["parent_vtable"], 16) if r["parent_vtable"] else None
            self.parent[name] = self.vt.get(pv) if pv else None
            self.ctors[name] = [int(x, 16) for x in r["ctor"].split(";") if x]
            self.dtor[name] = int(r["dtor"], 16) if r["dtor"] else None
        self.slots = {}     # class -> [function addresses of the vtable slots]
        for name, v in self.vtable_of.items():
            n = nmeth.get(v, 0)
            self.slots[name] = [rom.u32(v + 8 + 4 * i) or 0 for i in range(n)]
        self.ctor_class = {}
        for name in sorted(self.ctors):
            for c in self.ctors[name]:
                self.ctor_class.setdefault(c, name)
        # phase 19 (US2, docs/86): offset of the vptr, as tools/class_hierarchy.py computes it
        # from the installers of vtables.csv (+0x18 for TObject; +0x0, +0x4, +0x8, +0x14, +0x20
        # for the roots outside TObject, docs/45 P4.14)
        inst = {int(r["vtable"], 16): [int(x, 16) for x in r["installers"].split()]
                for r in read_csv(ROOT / "symbols" / "vtables.csv")}
        self.voff = {name: vptr_offset(rom, inst.get(v, [])) for name, v in self.vtable_of.items()}

    def chain(self, cls):
        """[cls, parent, ..., root]"""
        out = []
        while cls and cls not in out:
            out.append(cls)
            cls = self.parent.get(cls)
        return out

    def is_tobject(self, cls):
        return "TObject" in self.chain(cls)

    def is_laid_out(self, cls):
        """Class that gets a layout: the TObject family, and (phase 19, docs/86) the families of
        the roots outside TObject that have a constructor or a destructor in the code (the
        orphan vtables of RAM are left out)."""
        if self.is_tobject(cls):
            return True
        ch = self.chain(cls)
        root = ch[-1] if ch else None
        return bool(root) and self.vtable_of.get(root, 0) < 0x8C2EC000 and any(
            self.ctors.get(c) or self.dtor.get(c) for c in ch)

    def vptr_of(self, cls):
        """Offset of the vptr of a class outside TObject (that of its root), else None."""
        if self.is_tobject(cls):
            return None
        ch = self.chain(cls)
        return self.voff.get(ch[-1]) if ch else None

    def lca(self, classes):
        chains = [self.chain(c) for c in classes]
        for c in chains[0]:
            if all(c in ch for ch in chains[1:]):
                return c
        return None


def vptr_offset(rom, installers):
    """Offset where the installers store the vtable (copy of tools/class_hierarchy.py
    vptr_offset): `mov.l Rv,@(disp,Rn)` or `mov.l Rv,@Rn` shortly after `mov.l @(disp,PC),Rv`."""
    seen = collections.Counter()
    for pc in installers:
        r = (rom.u16(pc) >> 8) & 15
        for k in range(1, 10):
            op = rom.u16(pc + 2 * k)
            if op >> 12 == 0x1 and (op >> 4) & 15 == r:
                seen[(op & 15) * 4] += 1
                break
            if op >> 12 == 0x2 and op & 15 == 2 and (op >> 4) & 15 == r:
                seen[0] += 1
                break
            if (op >> 8) & 15 == r and op >> 12 in (0x5, 0x6, 0x7, 0x9, 0xD, 0xE):
                break
    if not seen:
        return 0x18
    return sorted(seen.items(), key=lambda kv: (-kv[1], kv[0] != 0x18, kv[0]))[0][0]


def method_owners(h):
    """address -> owner class for the virtual methods: the topmost ancestor whose vtable has the
    same function at the same slot (the method is inherited from there)."""
    owner = {}
    tob = set()
    # TObject family first; then (phase 19, docs/86) the laid-out families outside TObject, for
    # the functions that no TObject vtable holds (a function shared across two families has no
    # common class: it stays with the TObject side, the results of which do not change)
    order = [c for c in sorted(h.slots) if h.is_tobject(c)] + \
            [c for c in sorted(h.slots) if not h.is_tobject(c) and h.is_laid_out(c)]
    for cls in order:
        ch = h.chain(cls)
        other = not h.is_tobject(cls)
        for i, f in enumerate(h.slots[cls]):
            if not f or f >= CODE_END:
                continue
            top = cls
            for anc in ch[1:]:
                sl = h.slots.get(anc, [])
                if i < len(sl) and sl[i] == f:
                    top = anc
                else:
                    break
            if other and f in tob:
                continue
            prev = owner.get(f)
            owner[f] = top if prev is None else (h.lca([prev, top]) or prev)
            if not other:
                tob.add(f)
    return owner


def named_methods(h):
    """address -> class for non-virtual functions named <Class>_<x> (function-names.csv and
    method-names.csv), excluding the factories <Class>_create*."""
    out = {}
    for path in ("function-names.csv", "method-names.csv"):
        for r in read_csv(ROOT / "symbols" / path):
            name = r["name"]
            m = re.match(r"^(T[A-Za-z0-9]+|vt8C[0-9A-F]{6})_(.+)$", name)
            if not m or m.group(1) not in h.vtable_of or m.group(2).startswith("create"):
                continue
            if path == "method-names.csv" and r.get("class") and r["class"] in h.vtable_of:
                cls = r["class"]
            else:
                cls = m.group(1)
            out.setdefault(int(r["address"], 16), cls)
    return out


def find_alloc_callers(rom, starts):
    """Functions with a literal THeap_heap_alloc in their pool (cheap pre-filter)."""
    pat = struct.pack("<I", HEAP_ALLOC)
    res = set()
    b = rom.b
    i = b.find(pat, 0, CODE_END - BASE)
    while i >= 0:
        if i % 4 == 0:
            a = BASE + i
            k = bisect.bisect_right(starts, a) - 1
            if k >= 0:
                res.add(starts[k])
        i = b.find(pat, i + 1, CODE_END - BASE)
    return sorted(res)


# ------------------------------------------------------------------------------------------
# dumps


class Dumps:
    def __init__(self, h):
        self.files = sorted(DUMPS.glob("*.bin")) if DUMPS.is_dir() else []
        self.h = h
        self.inst = collections.defaultdict(list)   # class -> [(dump index, address)]
        self.data = []
        vts = {struct.pack("<I", v): c for v, c in h.vt.items()}
        for di, f in enumerate(self.files):
            b = f.read_bytes()
            self.data.append(b)
            import numpy as np
            w = np.frombuffer(b[: len(b) // 4 * 4], dtype="<u4")
            vtarr = np.array(sorted(h.vt), dtype="<u4")
            hit = np.nonzero(np.isin(w, vtarr))[0]
            for k in hit:
                a = BASE + 4 * int(k) - 0x18
                if a < 0x8C26C140 or not self.plausible(b, a):
                    continue
                self.inst[h.vt[int(w[k])]].append((di, a))
        # phase 19 (US1, docs/85): indices of the virgin dumps (no newserv patch site rewritten:
        # pso-ram.bin); the others ran with client patches online (docs/84). Found from the patch
        # sites by tools/check_globals.py, not from a list.
        self.virgin = set()
        if self.files:
            import check_globals as CG
            rom = (ROOT / "build" / "baserom.bin").read_bytes()
            v, _p, _st = CG.split_dumps([(f.name, b) for f, b in zip(self.files, self.data)], rom)
            self.virgin = {i for i, f in enumerate(self.files) if f.name in v}

    def patched_only(self, dis):
        """True when the dump indices dis (the dumps that support a fact) are all patched dumps."""
        return bool(dis) and not any(di in self.virgin for di in dis)

    @staticmethod
    def u32(b, a):
        o = a - BASE
        return struct.unpack_from("<I", b, o)[0] if 0 <= o <= len(b) - 4 else None

    def plausible(self, b, a):
        """TObject header: prev/up/down are NULL or RAM pointers, prev never NULL."""
        prev, up, down = self.u32(b, a + 8), self.u32(b, a + 0x10), self.u32(b, a + 0x14)
        nxt = self.u32(b, a + 0xC)
        ram = lambda p: p is not None and BASE <= p < BASE + 0x1000000 and p % 4 == 0
        return ram(prev) and (nxt == 0 or ram(nxt)) and (up == 0 or ram(up)) and (down == 0 or ram(down))

    def values(self, cls, off, width=4):
        out = []
        for di, a in self.inst.get(cls, []):
            b = self.data[di]
            o = a + off - BASE
            if 0 <= o <= len(b) - width:
                out.append(int.from_bytes(b[o:o + width], "little"))
        return out

    def object_class(self, di, p):
        """Class of the object at p in dump di (vtable at +0x18), or None."""
        b = self.data[di]
        v = self.u32(b, p + 0x18) if p and p % 4 == 0 else None
        if v in self.h.vt and self.plausible(b, p):
            return self.h.vt[v]
        return None


# ------------------------------------------------------------------------------------------
# analysis


class Model:
    def __init__(self, use_dumps=True):
        self.rom = Rom()
        self.starts = sorted(int(r["address"], 16) for r in read_csv(ROOT / "symbols" / "functions.csv"))
        self.an = Analyzer(self.rom, self.starts)
        self.h = Hierarchy(self.rom)
        self.stats = collections.OrderedDict()
        self.log = []
        self.compute_sizes()
        self.collect_methods()
        self.dumps = Dumps(self.h) if use_dumps else None

    # ---- sizes ---------------------------------------------------------------------------
    def compute_sizes(self):
        h, an = self.h, self.an
        self.alloc_sizes = collections.defaultdict(collections.Counter)   # class -> Counter(size)
        self.alloc_class = {}                                             # alloc pc -> class
        self.alloc_size_at = {}                                           # alloc pc -> size
        callers = find_alloc_callers(self.rom, self.starts)
        for f in callers:
            fi = an.analyze(f)
            ev = collections.defaultdict(list)
            for pc, tgt, args in fi.calls:
                if tgt == HEAP_ALLOC and args[5] and args[5][0] == "c":
                    self.alloc_size_at[pc] = args[5][1]
                r4 = args[4]
                if r4 and r4[0] == "alloc" and tgt in h.ctor_class:
                    ev[r4[1]].append((pc, h.ctor_class[tgt]))
            for site, vt, pc in fi.alloc_vt:
                if vt in h.vt:
                    ev[site].append((pc, h.vt[vt]))
            for site, lst in ev.items():
                lst.sort()
                cls = lst[-1][1]
                # the last class installed must descend from every earlier one
                if not all(c in h.chain(cls) for _, c in lst):
                    continue
                self.alloc_class[site] = cls
                if site in self.alloc_size_at:
                    self.alloc_sizes[cls][self.alloc_size_at[site]] += 1
        # u16 written at +0x1E by the constructors (last constant store in the constructor)
        self.size1e = {}
        self.n_size_writers = 0
        for cls in sorted(h.ctors):
            if not h.is_tobject(cls):       # +0x1E is TObject.size (docs/86: not outside TObject)
                continue
            vals = set()
            for c in h.ctors[cls]:
                fi = an.analyze(c)
                st = [a for a in fi.accesses if a.kind == "st" and a.off == 0x1E and a.width == 2
                      and a.value and a.value[0] == "c"]
                if st:
                    vals.add(max(st, key=lambda a: a.pc).value[1])
                    self.n_size_writers += 1
            if len(vals) == 1:
                self.size1e[cls] = vals.pop()
        self.size = {}
        self.size_src = {}
        agree = disagree = only_alloc = only_1e = 0
        for cls in sorted(set(self.alloc_sizes) | set(self.size1e)):
            al = self.alloc_sizes.get(cls)
            e = self.size1e.get(cls)
            if al:
                top, n = al.most_common(1)[0]
                if len(al) > 1:
                    self.log.append("taille: %s allouee avec %s" % (cls, ", ".join("0x%X x%d" % kv for kv in sorted(al.items()))))
                if e is not None and e != top:
                    disagree += 1
                    self.log.append("taille: %s alloc 0x%X != +0x1E 0x%X" % (cls, top, e))
                    if e in al:
                        top = e
                if e == top:
                    agree += 1
                    self.size_src[cls] = "alloc x%d = +0x1E" % sum(al.values())
                else:
                    only_alloc += 1
                    self.size_src[cls] = "alloc x%d" % sum(al.values())
                self.size[cls] = top
            else:
                only_1e += 1
                self.size[cls] = e
                self.size_src[cls] = "+0x1E"
        self.size["TObject"] = TOBJECT_SIZE
        self.size_src["TObject"] = "mwshc-proof tobject_size.cpp"
        self.stats["fonctions appelant heap_alloc"] = len(callers)
        self.stats["sites d'allocation resolus (classe)"] = len(self.alloc_class)
        self.stats["classes: taille alloc = +0x1E"] = agree
        self.stats["classes: taille alloc != +0x1E"] = disagree
        self.stats["classes: taille alloc seule"] = only_alloc
        self.stats["classes: taille +0x1E seule"] = only_1e

    # ---- methods ---------------------------------------------------------------------------
    def collect_methods(self):
        h = self.h
        self.methods = collections.defaultdict(set)   # class -> function addresses (this = class)
        self.method_kind = {}
        for f, cls in method_owners(h).items():
            self.methods[cls].add(f)
            self.method_kind.setdefault(f, "vtable")
        for f, cls in named_methods(h).items():
            self.methods[cls].add(f)
            self.method_kind.setdefault(f, "nom")
        for cls, cs in h.ctors.items():
            for c in cs:
                self.methods[cls].add(c)
                self.method_kind[c] = "ctor"
        # a function claimed by two classes is kept by their common ancestor
        claims = collections.defaultdict(set)
        for cls, fs in self.methods.items():
            for f in fs:
                claims[f].add(cls)
        for f, cs in claims.items():
            if len(cs) > 1:
                anc = h.lca(sorted(cs))
                tob = sorted(c for c in cs if h.is_tobject(c))
                if anc is None and tob and len(tob) < len(cs):
                    # phase 19 (docs/86): claimed across the TObject family and another family:
                    # kept as before by the TObject side
                    anc = h.lca(tob) if len(tob) > 1 else tob[0]
                for c in cs:
                    self.methods[c].discard(f)
                if anc:
                    self.methods[anc].add(f)
        self.helpers = self.helper_methods()
        for f, cls in self.helpers.items():
            self.methods[cls].add(f)
            self.method_kind.setdefault(f, "aide")
        self.stats["fonctions d'aide (appelees avec this par les seules methodes)"] = len(self.helpers)
        self.stats["methodes (fonctions avec this) analysees"] = sum(len(v) for v in self.methods.values())

    def helper_methods(self, rounds=4):
        """Phase 22 (docs/100): a function of the game code that is no method, but whose every
        reference in the image is a call from methods of the same family with r4 = this
        unchanged, receives that object: it is a helper (non-virtual method with a free name,
        e.g. color_fade_step_rgb 8C0F7CF0 for TWindowPartGauge). Its accesses join the layout of
        the common ancestor of the callers. Any other reference (data table, call with another
        r4, tail call, caller that is no method) excludes the function. From the image only."""
        h, an, rom = self.h, self.an, self.rom
        owner = {}
        for cls, fs in self.methods.items():
            for f in fs:
                owner[f] = cls
        cand = {a for a in self.starts if 0x8C010000 <= a < CODE_END and a not in owner}
        refs = collections.defaultdict(list)
        n = len(rom.b) // 4
        for i, w in enumerate(struct.unpack_from("<%dI" % n, rom.b)):
            if w in cand:
                refs[w].append(BASE + 4 * i)
        out = {}
        for _ in range(rounds):
            new = {}
            for g in sorted(refs):
                if g in out:
                    continue
                classes = set()
                for r in refs[g]:
                    if not 0x8C010000 <= r < CODE_END:
                        break
                    i = bisect.bisect_right(self.starts, r) - 1
                    f = self.starts[i] if i >= 0 else None
                    cls = owner.get(f) or out.get(f)
                    if cls is None or not h.is_laid_out(cls):
                        break
                    calls = [c for c in an.analyze(f).calls if c[1] == g]
                    if not calls or any(c[2].get(4) != ("this", 0) for c in calls):
                        break
                    classes.add(cls)
                else:
                    if classes:
                        c = h.lca(sorted(classes))
                        if c and c != "TObject" and h.is_laid_out(c):
                            new[g] = c
            if not new:
                break
            out.update(new)
        return out

    # ---- fields ----------------------------------------------------------------------------
    def factory_class(self):
        """call target -> class for the factories <Class>_create* of function-names.csv."""
        out = {}
        for r in read_csv(ROOT / "symbols" / "function-names.csv"):
            m = re.match(r"^(T[A-Za-z0-9]+|vt8C[0-9A-F]{6})_create", r["name"])
            if m and m.group(1) in self.h.vtable_of:
                bare = re.fullmatch(r".*_create(?:_[0-9A-F]{8})?", r["name"]) is not None
                out[int(r["address"], 16)] = (m.group(1), bare)
        return out

    def compute_fields(self):
        h, an = self.h, self.an
        fac = self.factory_class()
        # raw evidence per class of the method (offset relative to this)
        raw = collections.defaultdict(list)       # cls -> [(off, width, fp, ext, kind, value, func)]
        ptr = collections.defaultdict(collections.Counter)     # cls -> off -> pointer uses
        obj = collections.defaultdict(collections.Counter)     # cls -> off -> virtual calls through
        target = collections.defaultdict(lambda: collections.defaultdict(set))  # cls -> off -> {class}
        embedded = collections.defaultdict(dict)  # cls -> off -> class (ctor called on this + off)
        for cls in sorted(self.methods):
            if not h.is_laid_out(cls):
                continue
            for f in sorted(self.methods[cls]):
                fi = an.analyze(f)
                if fi.fschg:
                    fps = {a.off for a in fi.accesses if a.fp}
                else:
                    fps = set()
                for a in fi.accesses:
                    if a.off in fps:      # double-precision moves possible: width unknown
                        continue
                    raw[cls].append((a.off, a.width, a.fp, a.ext, a.kind, a.value, f))
                for k, n in fi.ptr_use.items():
                    ptr[cls][k] += n
                for k, n in fi.obj_use.items():
                    obj[cls][k] += n
                for k, site in fi.stored_alloc:
                    if site in self.alloc_class:
                        target[cls][k].add(self.alloc_class[site])
                for k, t in fi.stored_ret:
                    if t in fac:
                        fcls, bare = fac[t]
                        # A role-named helper of the class itself (TAdHunLicence_create_menu)
                        # creates ANOTHER object: not evidence for a self pointer (docs/56 §6).
                        if fcls == cls and not bare:
                            continue
                        target[cls][k].add(fcls)
                for pc, t, k in fi.this_args:
                    if t in h.ctor_class:
                        embedded[cls].setdefault(k, h.ctor_class[t])
        self.raw, self.ptr, self.obj, self.target, self.embedded = raw, ptr, obj, target, embedded
        # ---- extents of the classes of unknown size (own accesses beyond the known ancestors)
        order = self.topo_order(families=True)
        self.bound = {"TObject": TOBJECT_SIZE}
        self.ext = {}
        for cls in order:
            if cls == "TObject":
                continue
            par = h.parent.get(cls)
            # phase 19 (docs/86): a root outside TObject starts at 0 and holds its vptr
            pb = self.bound.get(par, TOBJECT_SIZE) if h.is_tobject(cls) or par else 0
            vp = h.vptr_of(cls)
            if cls in self.size:
                self.bound[cls] = self.size[cls]
            else:
                own = [o + w for (o, w, *_r) in raw.get(cls, []) if o >= pb]
                if vp is not None and par is None:
                    own.append(vp + 4)
                self.ext[cls] = max(own) if own else pb
                self.bound[cls] = self.ext[cls]
        # ---- attribution of each access to the class level that owns the offset
        per = collections.defaultdict(lambda: collections.defaultdict(list))   # owner -> off -> evid
        dropped = collections.Counter()
        for cls in order:
            ch = list(reversed(h.chain(cls)))     # root first
            top = self.bound.get(cls)
            for ev in raw.get(cls, []):
                o, w = ev[0], ev[1]
                if o < 0 or top is None or o + w > top:
                    dropped["hors de l'objet"] += 1
                    continue
                vp = h.vptr_of(cls)
                if vp is None and o < TOBJECT_SIZE:
                    dropped["en-tete TObject"] += 1
                    continue
                if vp is not None and o < vp + 4 and o + w > vp:
                    dropped["vptr hors TObject"] += 1
                    continue
                owner = None
                for anc in ch:
                    b = self.bound.get(anc)
                    if b is not None and o < b:
                        owner = anc
                        break
                if owner is None:
                    dropped["sans niveau"] += 1
                    continue
                if o + w > self.bound[owner]:
                    dropped["a cheval sur deux niveaux"] += 1
                    continue
                per[owner][o].append(ev + (cls,))
        self.per = per
        self.dropped = dropped

    def owner_of(self, cls, o):
        for anc in reversed(self.h.chain(cls)):
            b = self.bound.get(anc)
            if b is not None and o < b:
                return anc
        return None

    def topo_order(self, families=False):
        """Classes of the TObject family, parents first; with families=True (phase 19, docs/86),
        also the laid-out families outside TObject (after them)."""
        h = self.h
        seen, out = set(), []

        def visit(c):
            if c in seen or c is None:
                return
            seen.add(c)
            visit(h.parent.get(c))
            out.append(c)
        for c in sorted(h.vtable_of):
            if h.is_tobject(c):
                visit(c)
        if families:
            for c in sorted(h.vtable_of):
                if not h.is_tobject(c) and h.is_laid_out(c):
                    visit(c)
        return out

    # ---- resolution into typed fields ------------------------------------------------------
    def resolve(self):
        h = self.h
        rows = []           # dicts: cls, off, size, type, name, prov, conf, note
        unions = []
        for owner in sorted(self.per):
            offs = self.per[owner]
            # embedded objects (constructor called on this + k) of this level
            emb = {}
            for cls, d in self.embedded.items():
                for k, x in d.items():
                    if self.owner_of(cls, k) == owner and x in self.size:
                        emb.setdefault(k, x)
            # intervals and clusters of overlapping accesses
            iv = sorted({(o, ev[1]) for o, evs in offs.items() for ev in evs})
            clusters = []
            for o, w in iv:
                if clusters and o < clusters[-1][1]:
                    clusters[-1][1] = max(clusters[-1][1], o + w)
                    clusters[-1][2].add((o, w))
                else:
                    clusters.append([o, o + w, {(o, w)}])
            emb_ranges = [(k, k + self.size[x], x) for k, x in sorted(emb.items())]
            taken_end = -1
            for k, e, x in emb_ranges:
                if k < taken_end or e > self.bound.get(owner, 0):
                    continue
                n_in = sum(1 for c in clusters if k <= c[0] < e)
                rows.append(dict(cls=owner, off=k, size=e - k, type=x, name="f_%04X" % k, prov="code",
                                 conf="probable",
                                 note="objet inclus: constructeur %s appele sur this+0x%X; %d acces internes"
                                 % (x, k, n_in)))
                taken_end = e
            emb_cover = [(k, e) for k, e, x in emb_ranges if any(r["cls"] == owner and r["off"] == k for r in rows)]
            for start, end, members in clusters:
                if any(k <= start < e for k, e in emb_cover):
                    continue
                evs = [ev for o in range(start, end) for ev in offs.get(o, [])]
                funcs = sorted({ev[6] for ev in evs})
                if len(members) > 1:
                    unions.append((owner, start, end, sorted(members), funcs))
                    rows.append(dict(cls=owner, off=start, size=end - start, type="union",
                                     name="f_%04X" % start, prov="code", conf="speculative",
                                     note="union de fait: acces %s; fonctions %s" % (
                                         " ".join("+0x%X/%d" % m for m in sorted(members)),
                                         " ".join("%08X" % f for f in funcs[:6]) + (" ..." if len(funcs) > 6 else ""))))
                    continue
                (o, w), = members
                rows.append(self.type_field(owner, o, w, evs, funcs))
        self.rows = rows
        self.unions = unions

    def type_field(self, owner, o, w, evs, funcs):
        fp = any(ev[2] for ev in evs)
        exts = {ev[3] for ev in evs if ev[3]}
        consts = sorted({ev[5][1] for ev in evs if ev[4] == "st" and ev[5] and ev[5][0] == "c"})
        n_ld = sum(1 for ev in evs if ev[4] == "ld")
        n_st = len(evs) - n_ld
        users = sorted({ev[7] for ev in evs})
        ptr_n = sum(self.ptr[c].get(o, 0) for c in users)
        obj_n = sum(self.obj[c].get(o, 0) for c in users)
        targets = set()
        for c in users:
            targets |= self.target[c].get(o, set())
        note = []
        prov, conf = "code", "probable"
        # phase 16 (docs/75 section 3): mwshc also copies integers with fmov.s ([45] P6.6). A
        # field that carries an extension / signedness, or receives a new/create, or receives
        # a non-zero constant that is not a plausible float (exponent 0: denormal or small
        # integer; exponent 0xFF with a mantissa: NaN) while fmov.s makes at most half of its
        # accesses, is not f32 (TWindowDD +0x8C: 0xFFFFFFC4, 0xFFFFFFCE, 0xFFFFFFFF, 2 fmov.s
        # out of 53 accesses; +0x68/+0x6C: 1 and 2). A float with a sentinel stays f32
        # (TItemMagSub +0x80: -1 integer in the ctor, 4 fmov.s out of 5, fadd).
        n_fp = sum(1 for ev in evs if ev[2])
        not_float = [c for c in consts
                     if c and ((c >> 23) & 0xFF == 0 or ((c >> 23) & 0xFF == 0xFF and c & 0x7FFFFF))]
        if w == 4 and fp and (exts or targets or (not_float and 2 * n_fp <= len(evs))):
            note.append("fmov.s ecarte (%s)" % (
                "extension/comparaison entiere" if exts else "recoit new/create" if targets else
                "constante non flottante 0x%X, %d fmov.s sur %d acces" % (not_float[0], n_fp, len(evs))))
            fp = False
        if w == 4 and fp:
            typ = "f32"
            note.append("fmov.s")
        elif w == 4 and targets:
            x = self.h.lca(sorted(targets)) or "TObject"
            typ = x + " *"
            note.append("recoit new/create de %s" % ", ".join(sorted(targets)))
        elif w == 4 and obj_n:
            typ = "TObject *"
            note.append("appel virtuel via ->+0x18 (%d)" % obj_n)
        elif w == 4 and ptr_n:
            typ = "void *"
            note.append("dereference (%d)" % ptr_n)
        else:
            sign = "u"
            if "s" in exts and "u" not in exts:
                sign = "s"
                note.append("comparaison signee")
            elif "u" in exts:
                note.append("extu" if w < 4 else "comparaison non signee")
            elif w < 4 and n_ld:
                note.append("signe indetermine")
            typ = "%s%d" % (sign, 8 * w)
        if consts:
            note.append("ctor/stocke " + " ".join("0x%X" % c for c in consts[:4]) + (" ..." if len(consts) > 4 else ""))
        note.append("%d lect. %d ecr. dans %d fonction(s): %s" % (
            n_ld, n_st, len(funcs), " ".join("%08X" % f for f in funcs[:4]) + (" ..." if len(funcs) > 4 else "")))
        if len(funcs) == 1 and not consts and not targets:
            conf = "speculative"
        return dict(cls=owner, off=o, size=w, type=typ, name="f_%04X" % o, prov=prov, conf=conf,
                    note="; ".join(note))


# ------------------------------------------------------------------------------------------
# hand-written headers (objects.h, globals.h)

STRUCT_RE = re.compile(r"^\s*(typedef\s+)?(struct|union)\s+(\w+)\s*\{\s*(?://\s*size\s+0x([0-9A-Fa-f]+))?")
FIELD_RE = re.compile(r"^\s*/\*\s*0x([0-9A-Fa-f]+)\s*\*/\s*([^;]*?)\b(\w+)\s*((?:\[[^\]]*\])*)\s*;\s*(?://\s*(.*))?$")
FWD_RE = re.compile(r"^\s*typedef\s+struct\s+(\w+)\s+(\w+)\s*;")


def parse_header(path):
    """{name: {'size', 'fields': [(off, type, name, dims, comment)], 'lines': (first, last)}},
    set of forward-typedef'd names."""
    structs, fwd = {}, set()
    cur = None
    lines = path.read_text().splitlines() if path.exists() else []
    for i, line in enumerate(lines):
        m = FWD_RE.match(line)
        if m and "{" not in line:
            fwd.add(m.group(2))
            continue
        m = STRUCT_RE.match(line)
        if m:
            cur = dict(size=int(m.group(4), 16) if m.group(4) else None, fields=[], first=i,
                       typedef=bool(m.group(1)))
            structs[m.group(3)] = cur
            continue
        if cur is not None:
            if re.match(r"^\s*\}", line):
                cur["last"] = i
                cur = None
                continue
            m = FIELD_RE.match(line)
            if m:
                cur["fields"].append((int(m.group(1), 16), m.group(2).strip(), m.group(3), m.group(4),
                                      (m.group(5) or "").strip()))
    return structs, fwd, lines


PRIM = {"u8": 1, "s8": 1, "u16": 2, "s16": 2, "u32": 4, "s32": 4, "f32": 4, "u64": 8, "s64": 8, "f64": 8,
        "char": 1}


def type_size(t, known):
    t = t.strip()
    m = re.match(r"^(.*?)((?:\[[0-9xXa-fA-F]+\])+)$", t)
    if m:
        n = 1
        for d in re.findall(r"\[([0-9xXa-fA-F]+)\]", m.group(2)):
            n *= int(d, 0)
        s = type_size(m.group(1), known)
        return s * n if s else None
    if t.endswith("*"):
        return 4
    if t in PRIM:
        return PRIM[t]
    return known.get(t)


def conf_of(comment):
    m = re.search(r"\[(certain|probable|speculative)\]", comment)
    return m.group(1) if m else "probable"


CONF_RANK = {"speculative": 0, "probable": 1, "certain": 2}


# ------------------------------------------------------------------------------------------
# rows of class-fields.csv

OBJ_IMPORT = {   # struct of objects.h -> class of the hierarchy
    "TObjPlayer": "TObjPlayer", "TPlyItem": "TPlyItem", "TItemList": "TItemList", "TItem": "TItem",
    "TItemObj": "TItemObject", "TLockOnCursor": "TLockOnCursor", "TProtocol": "TProtocol",
}
TOBJECT_PROOF = "tests/mwshc/tobject.cpp"
TOBJECT_SIZE_PROOF = "tests/mwshc/tobject_size.cpp"


def build_rows(m):
    """List of CSV rows (dicts) for every class level."""
    h = m.h
    objs, _fwd, _ = parse_header(TYPES / "objects.h")
    known = {n: s["size"] for n, s in objs.items() if s["size"]}
    rows = []
    # ---- TObject (objects.h + proofs)
    for off, typ, name, dims, comment in objs.get("TObject", {}).get("fields", []):
        rows.append(dict(cls="TObject", off=off, size=type_size(typ + dims, known), type=typ, name=name,
                         prov="mwshc-proof", conf="certain",
                         note="%s; objects.h: %s" % (TOBJECT_PROOF, re.sub(r"^source:\s*", "", comment))))
    have = {r["off"] for r in rows}
    if 0x1C not in have:
        rows.append(dict(cls="TObject", off=0x1C, size=2, type="u16", name="exec_time", prov="mwshc-proof",
                         conf="certain",
                         note="%s (TMainTask::run_task 8C03373C: syTmrCountToMicro de la duree de run_tasks); "
                              "affiche \"Exec Time\" pour main_task (8C011F00) et par l'arbre de debug 8C033330 "
                              "pour chaque objet" % TOBJECT_SIZE_PROOF))
    if 0x1E not in have:
        rows.append(dict(cls="TObject", off=0x1E, size=2, type="u16", name="size", prov="mwshc-proof",
                         conf="certain",
                         note="%s (TMainTask ctor: sizeof = 0x20); %d constructeurs ecrivent sizeof(classe), "
                              "egal a l'allocation pour %d classes; main_task y met \"Disp Time\" (8C0337CC); "
                              "affiche par l'arbre de debug 8C033330" % (
                                  TOBJECT_SIZE_PROOF, m.n_size_writers, m.stats["classes: taille alloc = +0x1E"])))
    # ---- code
    code = {(r["cls"], r["off"]): r for r in m.rows}
    # ---- objects.h imports (hand-written fields keep their source in the note)
    imported = []
    for sname, cls in sorted(OBJ_IMPORT.items()):
        if sname not in objs or cls not in h.vtable_of:
            continue
        for off, typ, name, dims, comment in objs[sname]["fields"]:
            if name == "obj" or name.startswith("_pad_") or off < TOBJECT_SIZE:
                continue
            owner = m.owner_of(cls, off) or cls
            size = type_size(typ + dims, known)
            if size is None:
                continue
            note = "objects.h %s: %s" % (sname, re.sub(r"^source:\s*", "", comment.split("[")[0].strip()))
            if owner != cls:
                note += "; niveau %s (tailles des classes)" % owner
            imported.append(dict(cls=owner, off=off, size=size, type=typ + ("" if not dims else dims),
                                 name=name, prov="objects.h", conf=conf_of(comment), note=note))
    for r in imported:
        lo, hi = r["off"], r["off"] + r["size"]
        clash = [k for k, c in code.items() if k[0] == r["cls"] and c["off"] < hi and c["off"] + c["size"] > lo]
        covered = []
        for k in clash:
            c = code.pop(k)
            if c["off"] == lo and c["size"] == r["size"]:
                r["prov"] = "objects.h+code"
                if c["type"] != r["type"] and c["type"] != "union":
                    r["note"] += "; code: %s (%s)" % (c["type"], c["note"].split(";")[0])
                if CONF_RANK[c["conf"]] > CONF_RANK[r["conf"]]:
                    r["conf"] = c["conf"]
            else:
                covered.append(c)
        if len(covered) == 1:
            c = covered[0]
            r["note"] += "; recouvre le champ code %s +0x%X/%d (%s)" % (c["type"], c["off"], c["size"],
                                                                     c["note"].split(";")[0])
        elif covered:
            r["note"] += "; recouvre %d champs code (+0x%X..+0x%X)" % (
                len(covered), min(c["off"] for c in covered), max(c["off"] + c["size"] for c in covered))
    dedup = {}
    for r in imported:
        k = (r["cls"], r["off"])
        if k in dedup:
            d = dedup[k]
            if d["size"] == r["size"]:
                d["note"] += "; " + r["note"].split(":", 1)[0] + " (meme champ)"
            continue
        dedup[k] = r
    rows += list(dedup.values())
    rows += list(code.values())
    # ---- vptr of the roots outside TObject (phase 19, docs/86)
    for cls in m.topo_order(families=True):
        vp = h.vptr_of(cls)
        if vp is None or h.parent.get(cls) or cls not in m.bound:
            continue
        rows.append(dict(cls=cls, off=vp, size=4, type="void **", name="vtable", prov="code", conf="certain",
                         note="vptr: le constructeur ou le destructeur range la vtable %08X en +0x%X "
                              "(installeurs de vtables.csv, decalage de tools/class_hierarchy.py; docs/45 P4.14)"
                              % (h.vtable_of[cls], vp)))
    # ---- dumps
    if m.dumps is not None and m.dumps.files:
        dump_pass(m, rows)
    # ---- field names (symbols/field-names.csv, tools/field_names.py)
    apply_field_names(m, rows, known)
    apply_proof_types(m, rows)
    rows.sort(key=lambda r: (r["cls"], r["off"]))
    return rows


# Field types established by byte-identical recompilation (phase 6, US1, docs/24-matching.md):
# the signedness or the integer/float nature that the SH-4 analysis cannot see. Applied after the
# names; the replaced type is kept in the note.
PROOF_TYPES = [
    ("vt8C26C7FC", 0x34, "u32", "tests/mwshc/enemies.cpp: game_flags &= ~0x200 (unsigned long), 7 fonctions"),
    ("vt8C26D23C", 0x308, "s16", "tests/mwshc/player_o2.cpp: player_type == 3 (short)"),
    ("TItemEquipBase", 0x140, "s16", "tests/mwshc/items.cpp: recoit -1 (short)"),
    ("TItemWpnCSorcer", 0x238, "s16", "tests/mwshc/items.cpp: recoit -1 (short); contre-epreuve xfail_u16_minus1.cpp"),
    ("TItemWpnPsychowand", 0x234, "s16", "tests/mwshc/items.cpp: recoit -1 (short); contre-epreuve xfail_u16_minus1.cpp"),
    ("TObjEneMe1CanadinLeader", 0x4EC, "s32", "tests/mwshc/enemies.cpp: f_04EC <= 0 (long)"),
    # phase 10 US4 (docs/43-proof-feedback.md): contradictions 4 and 5 of docs/24 still open
    ("TObjEneDD", 0x390, "s32", "tests/mwshc/enemies.cpp: f_0390 compare au s16 phase +0x30A (long)"),
    ("TItemEquipBase", 0x142, "s16", "tests/mwshc/items.cpp: +0x142 lu par mov.w puis exts.w vers un int "
                                     "(TItemProShieldModel_v26 8C260A04; contre-epreuve xfail_short_promotion.cpp)"),
]


def vtable_class_names():
    """vt8CXXXXXX -> current class name (symbols/class-hierarchy.csv). Hand-written files keyed by
    an anonymous class keep working when the class gets a name (phase 7: vt8C26F70C became
    TObjBoss1Rock and its analysis fields were dropped)."""
    out = {}
    p = ROOT / "symbols" / "class-hierarchy.csv"
    if p.exists():
        with open(p) as f:
            for r in csv.DictReader(f):
                if r.get("class"):
                    out["vt" + r["vtable"]] = r["class"]
    return out


def apply_proof_types(m, rows):
    by = {(r["cls"], r["off"]): r for r in rows}
    n = 0
    vt = vtable_class_names()
    for cls, off, typ, proof in PROOF_TYPES:
        r = by.get((cls, off)) or by.get((vt.get(cls, cls), off))
        if r is None or PRIM.get(typ) != r["size"]:
            m.log.append("types prouves: %s+0x%X %s: champ absent ou largeur differente, ignore" % (cls, off, typ))
            continue
        if r["type"] != typ:
            r["note"] = "{preuve mwshc: type %s -> %s; %s} %s" % (r["type"], typ, proof, r["note"])
            r["type"] = typ
            n += 1
    m.stats["types prouves par recompilation (mwshc)"] = n


GENERIC_TYPES = {"union", "void *", "TObject *", "u8", "u16", "u32", "s8", "s16", "s32"}
NAME_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
RESERVED = {"obj", "vtable"}


def apply_field_names(m, rows, known):
    """Merge symbols/field-names.csv: the name replaces f_XXXX (the derived classes inherit it
    through the FIELDS_ macros); a compatible type replaces a generic one; a name for bytes that
    no field covers adds the field. Names already set (objects.h, proofs) are kept; a name used
    twice along a class chain is refused. Conflicts go to m.log."""
    path = FIELD_NAMES
    m.stats["noms de champs: lignes de field-names.csv"] = 0
    if not path.exists():
        return
    h = m.h
    by = {(r["cls"], r["off"]): r for r in rows}
    level_rows = collections.defaultdict(list)
    for r in rows:
        level_rows[r["cls"]].append(r)
    n_named = n_new = n_typed = n_conf = 0
    entries = read_csv(path)
    m.stats["noms de champs: lignes de field-names.csv"] = len(entries)
    # field-names.csv keys a class by its name in the Ghidra export; a vtable named since the
    # export (class-hierarchy.csv) is still vt8CXXXXXX there: resolve it by vtable (phase 12)
    vt_names = vtable_class_names()
    for e in entries:
        cls, off, name, typ = e["class"], int(e["offset"], 16), e["name"], e["type"].strip()
        if cls not in h.vtable_of and vt_names.get(cls) in h.vtable_of:
            cls = vt_names[cls]
        tag = "{nom %s/%s: %s}" % (e["provenance"], e["confidence"], e["note"].replace("{", "(").replace("}", ")"))
        if not NAME_RE.match(name) or name in RESERVED or name.startswith("f_") or name.startswith("_"):
            m.log.append("noms: %s+0x%X %s: nom invalide, ignore" % (cls, off, name))
            n_conf += 1
            continue
        if cls != "TObject" and cls in h.vtable_of and m.owner_of(cls, off) not in (None, cls):
            m.log.append("noms: %s+0x%X %s: le decalage appartient a %s, ignore" % (cls, off, name, m.owner_of(cls, off)))
            n_conf += 1
            continue
        r = by.get((cls, off))
        if r is not None:
            if not r["name"].startswith("f_"):
                if r["name"] != name:
                    m.log.append("noms: %s+0x%X: nom etabli %s (%s) garde, %s (%s) refuse" % (
                        cls, off, r["name"], r["prov"], name, e["provenance"]))
                    n_conf += 1
                continue
            if typ:
                w = type_size(typ, known)
                if w != r["size"]:
                    m.log.append("noms: %s+0x%X %s: type %s (%s octets) != largeur %d, type ignore" % (
                        cls, off, name, typ, w, r["size"]))
                elif typ != r["type"] and (r["type"] in GENERIC_TYPES or typ.endswith("]") or (
                        # a pointer read in the code (analysis) moved through fmov.s: f32 is not its type
                        e["provenance"] == "analysis" and r["type"] == "f32" and typ.endswith("*")) or (
                        # a bit field read in the code (analysis) moved through fmov.s: every access is a
                        # (uint) cast with masks (phase 8: TWindowBase.window_flags)
                        e["provenance"] == "analysis" and r["type"] == "f32" and typ in ("u32", "s32"))):
                    r["note"] = "{type %s -> %s} " % (r["type"], typ) + r["note"]
                    r["type"] = typ
                    n_typed += 1
            r["name"] = name
            r["prov"] = r["prov"] + "+" + e["provenance"]
            r["nconf"] = e["confidence"]
            r["note"] = tag + " " + r["note"]
            n_named += 1
            continue
        # a new field: the bytes must be free in its class level
        size = type_size(typ, known) if typ else None
        lo = TOBJECT_SIZE if h.parent.get(cls) in (None, "TObject") else m.bound.get(h.parent.get(cls), TOBJECT_SIZE)
        if h.vptr_of(cls) is not None and not h.parent.get(cls):
            lo = 0                      # root outside TObject (phase 19, docs/86)
        hi = m.bound.get(cls)
        if not size or hi is None or off < lo or off + size > hi:
            m.log.append("noms: %s+0x%X %s: nouveau champ hors de [0x%X, 0x%s) ou sans taille, ignore" % (
                cls, off, name, lo, "%X" % hi if hi is not None else "?"))
            n_conf += 1
            continue
        clash = [x for x in level_rows[cls] if x["off"] < off + size and x["off"] + x["size"] > off]
        if clash:
            m.log.append("noms: %s+0x%X %s (%s): recouvre %s, ignore" % (
                cls, off, name, typ, ", ".join("%s+0x%X" % (x["name"], x["off"]) for x in clash[:3])))
            n_conf += 1
            continue
        r = dict(cls=cls, off=off, size=size, type=typ, name=name, prov=e["provenance"], conf=e["confidence"],
                 note=tag, nconf=e["confidence"])
        rows.append(r)
        by[(cls, off)] = r
        level_rows[cls].append(r)
        n_new += 1
        n_named += 1
    # a name must be unique along every class chain (the flat structs list all the levels)
    for c in sorted(h.vtable_of):
        if not h.is_laid_out(c):
            continue
        seen = {}
        for lvl in reversed(h.chain(c)):
            for r in sorted(level_rows.get(lvl, []), key=lambda r: r["off"]):
                if r["name"].startswith("f_") or lvl == "TObject":
                    continue
                if r["name"] in seen and seen[r["name"]] is not r:
                    o = seen[r["name"]]
                    m.log.append("noms: %s %s+0x%X: deja %s+0x%X dans la chaine, remis a f_%04X" % (
                        r["name"], r["cls"], r["off"], o["cls"], o["off"], r["off"]))
                    if "+" in r["prov"]:
                        r["prov"] = r["prov"].rsplit("+", 1)[0]
                    r["name"] = "f_%04X" % r["off"]
                    n_named -= 1
                    n_conf += 1
                    continue
                seen[r["name"]] = r
    m.stats["noms de champs: appliques"] = n_named
    m.stats["noms de champs: nouveaux champs"] = n_new
    m.stats["noms de champs: types precises"] = n_typed
    m.stats["noms de champs: refuses (conflits)"] = n_conf


def descendants(h, cls):
    out = [c for c in h.vtable_of if cls in h.chain(c)]
    return sorted(out)


def dump_pass(m, rows):
    """Confidence from the live objects; pointer fields found only in the dumps."""
    h, d = m.h, m.dumps
    occupied = collections.defaultdict(list)
    for r in rows:
        occupied[r["cls"]].append((r["off"], r["off"] + (r["size"] or 0)))
    stats = collections.Counter()
    for r in rows:
        if r["cls"] == "TObject" or r["prov"].startswith("objects.h") and r["conf"] == "certain":
            continue
        inst = [(di, a) for c in descendants(h, r["cls"]) for (di, a) in d.inst.get(c, [])]
        if not inst:
            continue
        if r["type"] == "f32":
            vals = [struct.unpack("<f", struct.pack("<I", v))[0] for v in vals_of(d, inst, r["off"], 4)]
            if vals and all(v == v and abs(v) < 1e9 for v in vals) and any(v != 0 for v in vals):
                r["conf"] = "certain"
                r["note"] += "; dumps: %d objets, flottants finis" % len(vals)
                stats["f32 confirmes"] += 1
                # phase 19 (docs/85): nonzero values only in patched dumps
                if d.patched_only([di for (di, a), v in zip(inst, vals) if v != 0]):
                    r["note"] += " (dumps-patched)"
                    stats["f32 confirmes par les seuls dumps patches"] += 1
        elif r["type"].endswith("*") and r["size"] == 4:
            vals = vals_of(d, inst, r["off"], 4)
            nn = [v for v in vals if v]
            if nn and all(BASE <= v < BASE + 0x1000000 for v in nn):
                cls_seen = sorted({d.object_class(di, v) or "?" for (di, a), v in zip(inst, vals) if v})
                r["conf"] = "certain"
                r["note"] += "; dumps: %d objets, %d pointeurs non nuls (%s)" % (
                    len(vals), len(nn), " ".join(cls_seen[:3]) + (" ..." if len(cls_seen) > 3 else ""))
                stats["pointeurs confirmes"] += 1
                if d.patched_only([di for (di, a), v in zip(inst, vals) if v]):
                    r["note"] += " (dumps-patched)"
                    stats["pointeurs confirmes par les seuls dumps patches"] += 1
            elif nn:
                r["note"] += "; dumps: valeurs hors RAM (%d/%d)" % (sum(1 for v in nn if not BASE <= v < BASE + 0x1000000), len(nn))
                stats["pointeurs non confirmes"] += 1
    # dump-only object pointers, in the range of each class level
    new = []
    for cls in m.topo_order():
        if cls == "TObject" or cls not in m.bound:
            continue
        par = h.parent.get(cls)
        lo, hi = m.bound.get(par, TOBJECT_SIZE), m.bound[cls]
        inst = [(di, a) for c in descendants(h, cls) for (di, a) in d.inst.get(c, [])]
        if len(inst) < 3:
            continue
        for off in range((lo + 3) & ~3, hi - 3, 4):
            if any(a < off + 4 and b > off for a, b in occupied[cls]):
                continue
            vals = vals_of(d, inst, off, 4)
            nn = [((di, a), v) for (di, a), v in zip(inst, vals) if v]
            if len(nn) < 2:
                continue
            classes = [d.object_class(di, v) for (di, a), v in nn]
            if any(c is None for c in classes):
                continue
            # an object pointing to itself is not evidence of a field (list heads, etc.) unless typed
            x = h.lca(sorted(set(classes))) or "TObject"
            new.append(dict(cls=cls, off=off, size=4, type=x + " *", name="f_%04X" % off, prov="dump",
                            conf="probable",
                            note="dumps: %d objets, %d pointeurs non nuls vers des objets (%s)" % (
                                len(vals), len(nn), " ".join(sorted(set(classes))[:3]) +
                                (" ..." if len(set(classes)) > 3 else "")) +
                            (" (dumps-patched)" if d.patched_only([di for (di, a), v in nn]) else "")))
            stats["pointeurs dumps seuls"] += 1
            stats["pointeurs dumps seuls, dumps patches seuls"] += d.patched_only([di for (di, a), v in nn])
    rows += new
    m.stats.update(("dumps: " + k, v) for k, v in sorted(stats.items()))


def vals_of(d, inst, off, width):
    out = []
    for di, a in inst:
        b = d.data[di]
        o = a + off - BASE
        out.append(int.from_bytes(b[o:o + width], "little") if 0 <= o <= len(b) - width else 0)
    return out


# ------------------------------------------------------------------------------------------
# outputs

CSV_HEADER = ["class", "offset", "size", "type", "name", "provenance", "confidence", "note"]


def csv_text(rows):
    out = io.StringIO()
    w = csv.writer(out, lineterminator="\n")
    w.writerow(CSV_HEADER)
    for r in rows:
        w.writerow([r["cls"], "0x%04X" % r["off"], "0x%X" % r["size"], r["type"], r["name"], r["prov"],
                    r["conf"], r["note"]])
    return out.getvalue()


def read_rows():
    rows = []
    for r in read_csv(OUT_CSV):
        rows.append(dict(cls=r["class"], off=int(r["offset"], 16), size=int(r["size"], 16), type=r["type"],
                         name=r["name"], prov=r["provenance"], conf=r["confidence"], note=r["note"]))
    return rows


def header_text(m, rows, objects_h=TYPES / "objects.h", globals_h=TYPES / "globals.h"):
    """classes.h from the rows, the hierarchy and the sizes.

    Every struct is flat: `TObject obj`, then the fields of each class level of its chain, root
    first. The fields of a level that has subclasses are written once, in a macro
    FIELDS_<Class> that covers exactly the bytes [sizeof(parent), sizeof(level)) (fields and
    _pad_ bytes); a struct expands the macros of its ancestors and lists its own fields.
    Classes already defined in objects.h or globals.h are skipped (docs/17: migration). If
    objects.h still has a TObject of 0x1C bytes, the two u16 of the DC header (+0x1C exec_time,
    +0x1E size) are written after `obj` in every struct.
    Sets m.header_classes, m.header_log and m.header_fields [(struct, field, offset)]."""
    h = m.h
    objs, ofwd, _ = parse_header(objects_h)
    globs, gfwd, _ = parse_header(globals_h)
    defined_elsewhere = set(objs) | set(globs)
    known = {n: s["size"] for n, s in list(objs.items()) + list(globs.items()) if s["size"]}
    tobj = objs.get("TObject", {}).get("size") or 0x1C
    tail = [r for r in rows if r["cls"] == "TObject" and r["off"] >= tobj]
    by_cls = collections.defaultdict(list)
    for r in rows:
        by_cls[r["cls"]].append(r)
    classes = [c for c in m.topo_order(families=True) if c != "TObject" and c not in defined_elsewhere and c in m.bound]
    gen = set(classes)
    usable = gen | set(ofwd) | {n for n, s in objs.items() if s.get("typedef")}
    log = []

    def ctype(t):
        """C type usable here, and the original type when it had to be replaced."""
        base = t[:-1].strip() if t.endswith("*") else None
        if base is not None:
            if base in usable or base in PRIM or base in ("void", "const char", "void *") or base == "TObject":
                return t, None
            if base in h.vtable_of:
                return "TObject *", base + " *"
            return "void *", t
        return t, None

    # ---- every class level of every generated chain: its byte range and its field lines
    def lo_of(lvl):
        par = h.parent.get(lvl)
        if par is None and h.vptr_of(lvl) is not None:
            return 0                    # root outside TObject (phase 19, docs/86)
        return TOBJECT_SIZE if par in (None, "TObject") else m.bound.get(par, TOBJECT_SIZE)

    levels = set()
    for c in classes:
        for lvl in h.chain(c):
            if lvl != "TObject":
                levels.add(lvl)
    deps = collections.defaultdict(set)
    body = {}          # level -> [(offset, field name, C line without comment, comment)]
    for lvl in sorted(levels):
        lo, hi = lo_of(lvl), m.bound.get(lvl, lo_of(lvl))
        if hi < lo:
            log.append("%s: borne 0x%X < celle du parent 0x%X, niveau vide" % (lvl, hi, lo))
            hi = lo
        out, pos = [], lo
        for r in sorted(by_cls.get(lvl, []), key=lambda r: r["off"]):
            off, size = r["off"], r["size"]
            if off < pos or off + size > hi:
                log.append("%s: champ +0x%X/%d hors de [0x%X, 0x%X) ou chevauchant, ignore" % (lvl, off, size, pos, hi))
                continue
            if off > pos:
                out.append((pos, "_pad_%04X" % pos, "u8 _pad_%04X[0x%X];" % (pos, off - pos), None))
            t, note = r["type"], None
            if t in h.vtable_of:                      # embedded object
                if t in gen:
                    deps[lvl].add(t)
                elif known.get(t) != size:
                    t, note = "u8[0x%X]" % size, "objet inclus " + t
            if t == "union":
                out.append((off, "_union_%04X" % off, "u8 _union_%04X[0x%X];" % (off, size),
                             "union de fait (non typee) [%s]" % r["conf"]))
            else:
                dims = ""
                mm = re.match(r"^(.*?)((?:\[[0-9xXa-fA-F]+\])+)$", t)
                if mm:
                    t, dims = mm.group(1).strip(), mm.group(2)
                t2, orig = ctype(t)
                orig = orig or note
                sep = "" if t2.endswith("*") else " "
                nm = ""
                if r.get("nconf") or "+" in r["prov"] and not r["name"].startswith("f_"):
                    np_ = r["prov"].rsplit("+", 1)[-1]
                    nm = " nom: %s %s" % (np_, r.get("nconf", ""))
                out.append((off, r["name"], "%s%s%s%s;" % (t2, sep, r["name"], dims),
                            "[%s]%s%s" % (r["conf"], nm.rstrip(), " " + orig if orig else "")))
            pos = off + size
        if hi > pos:
            out.append((pos, "_pad_%04X" % pos, "u8 _pad_%04X[0x%X];" % (pos, hi - pos), None))
        body[lvl] = out
    nkids = collections.Counter(h.parent.get(c) for c in classes)
    macro = {lvl for lvl in levels if nkids[lvl] > 0}
    # ---- order: embedded objects before the structs that include them, else hierarchy order
    sdeps = {c: set().union(*[deps[l] for l in h.chain(c) if l != "TObject"]) - {c} for c in classes}
    order, seen = [], set()

    def visit(c):
        if c in seen:
            return
        seen.add(c)
        for d in sorted(sdeps[c]):
            visit(d)
        order.append(c)
    for c in classes:
        visit(c)

    out = []
    w = out.append
    w("/* symbols/types/classes.h -- class layouts of PSO Ver.2 DC USA (2OEF). GENERATED by")
    w(" * tools/class_layouts.py from symbols/class-fields.csv, symbols/class-hierarchy.csv and the")
    w(" * allocation sizes: do not edit (docs/17-class-layouts.md).")
    w(" * Parsed after base.h and objects.h (TObject, TLockOnEntry...). Every struct is flat: TObject obj,")
    w(" * then the fields of each level of its class chain, root first. The fields of a class that has")
    w(" * subclasses are written once, in the macro FIELDS_<Class>, which covers exactly its bytes")
    w(" * [sizeof(parent), sizeof(class)). Each field gives its confidence; f_XXXX = field known by its")
    w(" * offset, width and use only (symbols/class-fields.csv has the evidence of every field).")
    w(" * Classes outside TObject (phase 19, docs/86): no TObject obj; the root starts at 0 and holds")
    w(" * its vptr (void **vtable) where the constructor stores it (+0x0, +0x4, +0x8, +0x14, +0x20).")
    w(" * \"// size 0xNN\" = sizeof(class) = THeap_heap_alloc size before the constructor (or the u16 the")
    w(" * constructor writes at +0x1E); a struct without it is open-ended (abstract class of unknown size).")
    w(" * Classes defined in objects.h / globals.h are not repeated here: %s. */" % (
        ", ".join(sorted(c for c in defined_elsewhere if c in h.vtable_of)) or "none"))
    w("")
    w("/* Forward declarations. */")
    for c in sorted(gen):
        if c not in ofwd:
            w("typedef struct %s %s;" % (c, c))
    w("")
    w("/* Fields of the class levels that have subclasses. */")
    for lvl in sorted(macro):
        lo, hi = lo_of(lvl), max(lo_of(lvl), m.bound.get(lvl, lo_of(lvl)))
        w("")
        w("/* %s [0x%X, 0x%X)%s */" % (lvl, lo, hi, "" if lvl in m.size else " (open-ended)"))
        lines = body[lvl]
        if not lines:
            w("#define FIELDS_%s" % lvl)
            continue
        w("#define FIELDS_%s \\" % lvl)
        for i, (off, name, decl, cm) in enumerate(lines):
            cmt = " /* %s */" % cm if cm else ""
            w("    /* 0x%04X */ %s%s%s" % (off, decl, cmt, " \\" if i < len(lines) - 1 else ""))
    fields = []
    for c in order:
        ch = list(reversed(h.chain(c)))[1:]          # root first, without TObject
        size = m.size.get(c)
        total = m.bound[c]
        w("")
        w("/* %s (vtable %08X) : %s */" % (c, h.vtable_of[c], " < ".join(h.chain(c)[1:]) or "-"))
        if size is not None:
            w("struct %s { // size 0x%X  [%s]" % (c, size, m.size_src.get(c, "")))
        else:
            w("struct %s { // open-ended: sizeof unknown, fields up to 0x%X" % (c, total))
        if h.is_tobject(c):
            w("    /* 0x0000 */ TObject obj;")
            fields.append((c, "obj", 0))
            for r in tail:
                w("    /* 0x%04X */ %s %s; // TObject DC header [%s] (docs/17)" % (r["off"], r["type"], r["name"], r["conf"]))
                fields.append((c, r["name"], r["off"]))
        else:
            ch = list(reversed(h.chain(c)))          # root outside TObject: no TObject obj (docs/86)
        for lvl in ch:
            if lvl in macro:
                w("    FIELDS_%s" % lvl)
            else:
                for off, name, decl, cm in body[lvl]:
                    w("    /* 0x%04X */ %s%s" % (off, decl, " // " + cm if cm else ""))
            for off, name, decl, cm in body[lvl]:
                fields.append((c, name, off))
        w("};")
    m.header_log = log
    m.header_classes = order
    m.header_fields = fields
    return "\n".join(out) + "\n"


# ------------------------------------------------------------------------------------------
# migration of the hand-written headers (TObject 0x20, classes moved to classes.h)

GLOBALS_MOVED = ["TMainTask", "TWindowCtrl", "TWindowMainMenu", "TCameraCtrl", "TRaderMapCore", "TMapCsnCtrl",
                 "TItemDrop"]


def remove_struct(lines, name):
    """Drop the definition of struct `name` and the comment block right above it."""
    structs, _f, _l = parse_header_lines(lines)
    if name not in structs:
        return lines
    a, b = structs[name]["first"], structs[name]["last"]
    while a > 0 and (lines[a - 1].startswith("/*") or lines[a - 1].startswith(" *")):
        a -= 1
    while a > 0 and lines[a - 1].strip() == "" and (a < 2 or lines[a - 2].strip() == ""):
        a -= 1
    if a > 0 and lines[a - 1].strip().startswith("/* ----"):
        a -= 1
    out = lines[:a] + lines[b + 1:]
    # collapse the blank lines left behind
    res = []
    for l in out:
        if l.strip() == "" and res and res[-1].strip() == "":
            continue
        res.append(l)
    return res


def parse_header_lines(lines):
    tmp = Path(tempfile.mkstemp(suffix=".h")[1])
    try:
        tmp.write_text("\n".join(lines) + "\n")
        return parse_header(tmp)
    finally:
        tmp.unlink()


def shift_pads(lines, tobj_old, tobj_new):
    """`TObject obj;` followed by a pad starting at the old header end: shrink the pad."""
    out = []
    pad_re = re.compile(r"^(\s*)/\*\s*0x%04X\s*\*/\s*u8 _pad_%04X\[0x([0-9A-Fa-f]+)\];(.*)$" % (tobj_old, tobj_old))
    prev_obj = False
    for l in lines:
        mm = pad_re.match(l)
        if prev_obj and mm:
            n = int(mm.group(2), 16) - (tobj_new - tobj_old)
            if n > 0:
                out.append("%s/* 0x%04X */ u8 _pad_%04X[0x%X];%s" % (mm.group(1), tobj_new, tobj_new, n, mm.group(3)))
            prev_obj = False
            continue
        prev_obj = bool(re.search(r"\bTObject obj;", l))
        out.append(l)
    return out


def migrate(m, rows, outdir):
    outdir.mkdir(parents=True, exist_ok=True)
    objs, _fwd, olines = parse_header(TYPES / "objects.h")
    tobj_old = objs["TObject"]["size"]
    tob = [r for r in rows if r["cls"] == "TObject"]
    lines = list(olines)
    # TObject: add the DC header tail
    t = objs["TObject"]
    a, b = t["first"], t["last"]
    body = [lines[a].replace("// size 0x%X" % tobj_old, "// size 0x%X" % TOBJECT_SIZE)]
    body += lines[a + 1:b]
    for r in tob:
        if r["off"] >= tobj_old:
            body.append("    /* 0x%04X */ %s %s;%s// source: %s [%s]" % (
                r["off"], r["type"], r["name"], " " * max(1, 14 - len(r["type"] + r["name"])),
                r["note"].replace("tests/mwshc/", "mwshc-proof tests/mwshc/"), r["conf"]))
    body.append(lines[b])
    lines = lines[:a] + body + lines[b + 1:]
    lines = [l.replace("source: pso-gc TObject.h + doc03 (vtable at +0x18 on DC) */",
                       "source: pso-gc TObject.h + doc03 (vtable at +0x18 on DC); 0x20 bytes on DC (docs/17) */")
             for l in lines]
    moved = [s for s, c in sorted(OBJ_IMPORT.items()) if s != "TItemObj" and c in m.h.vtable_of]
    for s_ in moved:
        lines = remove_struct(lines, s_)
    lines = shift_pads(lines, tobj_old, TOBJECT_SIZE)
    # a note in the file comment
    for i, l in enumerate(lines):
        if l.startswith(" * Confidence in brackets"):
            lines.insert(i, " * The classes %s are generated in classes.h (symbols/class-fields.csv," % ", ".join(moved))
            lines.insert(i + 1, " * tools/class_layouts.py, docs/17-class-layouts.md); only their forward declarations stay here.")
            break
    (outdir / "objects.h").write_text("\n".join(lines) + "\n")
    # globals.h
    _g, _gf, glines = parse_header(TYPES / "globals.h")
    gl = list(glines)
    for s_ in GLOBALS_MOVED:
        gl = remove_struct(gl, s_)
    gl = shift_pads(gl, tobj_old, TOBJECT_SIZE)
    gl = [l.replace("Parsed after base.h and objects.h (it uses u8..u32 and TObject)",
                    "Parsed after base.h, objects.h and classes.h (it uses u8..u32, TObject and the classes)")
          for l in gl]
    (outdir / "globals.h").write_text("\n".join(gl) + "\n")
    # complete types directory: base.h, commands.h copied, classes.h generated for the migrated state
    for n in ("base.h", "commands.h"):
        (outdir / n).write_text((TYPES / n).read_text())
    (outdir / "classes.h").write_text(header_text(m, rows, outdir / "objects.h", outdir / "globals.h"))
    errs, n = gcc_check([outdir / "base.h", outdir / "objects.h", outdir / "classes.h", outdir / "globals.h",
                         outdir / "commands.h"], [outdir / "objects.h", outdir / "classes.h", outdir / "globals.h"],
                        m.header_fields)
    print("class_layouts: etat migre: classes.h %d structures; gcc -m32 base + objects + classes + globals + "
          "commands: %d assertions, %d erreurs" % (len(m.header_classes), n, len(errs)))
    for e in errs[:20]:
        print("  " + e)
    print("class_layouts: en-tetes migres ecrits dans %s (objects.h: TObject 0x%X -> 0x%X, %s retires; "
          "globals.h: %s retires)" % (outdir, tobj_old, TOBJECT_SIZE, ", ".join(moved), ", ".join(GLOBALS_MOVED)))


# ------------------------------------------------------------------------------------------
# checks


def gcc_check(header_files, checked, fields=()):
    """Compile the headers with gcc -m32 and assert every "/* 0xNNNN */" offset and "// size" of the
    headers in `checked`, plus the (struct, field, offset) of `fields` (fields expanded from the
    FIELDS_ macros of classes.h). Returns (error lines, number of assertions)."""
    asserts = ["_Static_assert(__builtin_offsetof(struct %s, %s) == 0x%X, \"%s.%s\");" % (c, f, o, c, f)
               for c, f, o in fields]
    cur = None
    lines = [l for c in checked for l in Path(c).read_text().splitlines()]
    for line in lines:
        mm = STRUCT_RE.match(line)
        if mm:
            cur = mm.group(3)
            if mm.group(4):
                asserts.append("_Static_assert(sizeof(struct %s) == 0x%s, \"size %s\");" % (cur, mm.group(4), cur))
            continue
        if cur and re.match(r"^\s*\}", line):
            cur = None
            continue
        if cur:
            f = FIELD_RE.match(line)
            if f:
                asserts.append("_Static_assert(__builtin_offsetof(struct %s, %s) == 0x%s, \"%s.%s\");"
                               % (cur, f.group(3), f.group(1), cur, f.group(3)))
    with tempfile.TemporaryDirectory() as td:
        src = Path(td) / "check.c"
        src.write_text("".join('#include "%s"\n' % h for h in header_files) + "\n".join(asserts) + "\n")
        r = subprocess.run(["gcc", "-m32", "-fsyntax-only", "-std=gnu11", str(src)], capture_output=True, text=True)
    errs = [l for l in r.stderr.splitlines() if "error" in l]
    return errs, len(asserts)


def generate(use_dumps=True):
    m = Model(use_dumps=use_dumps)
    m.compute_fields()
    m.resolve()
    rows = build_rows(m)
    return m, rows, csv_text(rows), header_text(m, rows)


def summary(m, rows):
    out = []
    for k, v in m.stats.items():
        out.append("class_layouts: %s: %s" % (k, v))
    out.append("class_layouts: acces ecartes: %s" % ", ".join("%s %d" % kv for kv in sorted(m.dropped.items())))
    levels = sorted({r["cls"] for r in rows})
    out.append("class_layouts: %d champs sur %d niveaux de classe; confiance %s; provenance %s; unions de fait %d"
               % (len(rows), len(levels),
                  " ".join("%s=%d" % kv for kv in sorted(collections.Counter(r["conf"] for r in rows).items())),
                  " ".join("%s=%d" % kv for kv in sorted(collections.Counter(r["prov"] for r in rows).items())),
                  sum(1 for r in rows if r["type"] == "union")))
    out.append("class_layouts: classes.h: %d structures (%d avec sizeof, %d ouvertes)" % (
        len(m.header_classes), sum(1 for c in m.header_classes if c in m.size),
        sum(1 for c in m.header_classes if c not in m.size)))
    for l in m.log + m.header_log:
        out.append("class_layouts:   " + l)
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--stats", action="store_true")
    ap.add_argument("--migrate", metavar="DIR")
    a = ap.parse_args()
    m, rows, ctext, htext = generate()
    if not m.dumps.files:
        print("class_layouts: dumps absents (%s): confiances et champs des dumps non calcules" % DUMPS, file=sys.stderr)
    if a.migrate:
        migrate(m, rows, Path(a.migrate))
        return 0
    if a.check:
        bad = 0
        for path, text in ((OUT_CSV, ctext), (OUT_H, htext)):
            if not path.exists() or path.read_text() != text:
                print("class_layouts: %s n'est pas a jour (relancer tools/class_layouts.py)" % path.relative_to(ROOT))
                bad = 1
        errs, n = gcc_check([TYPES / "base.h", TYPES / "objects.h", TYPES / "classes.h"],
                            [TYPES / "objects.h", TYPES / "classes.h"], m.header_fields)
        print("class_layouts: gcc -m32 base.h + objects.h + classes.h: %d assertions (offsets, tailles), %d erreurs"
              % (n, len(errs)))
        for e in errs[:20]:
            print("  " + e)
        errs2, _ = gcc_check([TYPES / "base.h", TYPES / "objects.h", TYPES / "classes.h", TYPES / "globals.h",
                              TYPES / "commands.h"], [])
        print("class_layouts: gcc -m32 avec globals.h + commands.h (redefinitions): %d erreurs" % len(errs2))
        for e in errs2[:20]:
            print("  " + e)
        return 1 if bad or errs or errs2 else 0
    OUT_CSV.write_text(ctext)
    OUT_H.write_text(htext)
    print(summary(m, rows) if a.stats else summary(m, rows).split("\nclass_layouts:   ")[0])
    return 0


if __name__ == "__main__":
    sys.exit(main())
