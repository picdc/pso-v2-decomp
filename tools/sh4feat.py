#!/usr/bin/env python3
"""Minimal SH-4 feature extractor on the baserom (no Ghidra needed).

For a function [start, next function start) it decodes the handful of instruction forms
that carry identifying information and returns a Features record:

  calls     direct callees: literals loaded by mov.l @(disp,PC) that are
            function starts, plus bsr / bra targets that are function starts
  lits      32-bit literals loaded by mov.l @(disp,PC) (data addresses, constants)
  imms      small constants: mov #imm (sign-extended) and mov.w @(disp,PC) values
  fields    displacement offsets of register-relative loads/stores
            (mov.{b,w,l} @(disp,Rm) / Rn,@(disp,Rn)), in bytes, and the R0 value of
            indexed accesses @(R0,Rn) when R0 was just set by mov #imm / a literal, and
            `add #imm,Rn` followed by an access through @Rn
  vcalls    virtual call offsets: `mov.l @(0x18,Rm),Rn` (vtable pointer at +0x18)
            followed within 3 instructions by `mov.l @(d,Rn),Rk` -> d
  strings   literals that point to a NUL-terminated printable string, including
            GCC's `base + offset` string addressing (crude register tracking)
  lit_at    (pc, value) of each literal load, in order
  empty     the body is only `rts; nop`

Used by tools/pso_gc_match.py. Deterministic, pure Python.
"""

import bisect
import csv
import struct
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = 0x8C000000


@dataclass
class Features:
    start: int
    size: int
    calls: set = field(default_factory=set)
    lits: set = field(default_factory=set)
    imms: set = field(default_factory=set)
    fields: set = field(default_factory=set)
    vcalls: set = field(default_factory=set)
    strings: dict = field(default_factory=dict)
    lit_at: list = field(default_factory=list)
    empty: bool = False


class Image:
    def __init__(self, rom_path=ROOT / "build" / "baserom.bin", funcs_path=ROOT / "symbols" / "functions.csv"):
        self.rom = Path(rom_path).read_bytes()
        self.funcs = {}
        with open(funcs_path) as f:
            for r in csv.DictReader(f):
                self.funcs[int(r["address"], 16)] = r
        self._feat = {}

    def u32(self, a):
        o = a - BASE
        if 0 <= o <= len(self.rom) - 4:
            return struct.unpack_from("<I", self.rom, o)[0]
        return None

    def u16(self, a):
        o = a - BASE
        if 0 <= o <= len(self.rom) - 2:
            return struct.unpack_from("<H", self.rom, o)[0]
        return None

    def cstring(self, a, maxlen=80, boundary=False):
        o = a - BASE
        if not (0x26C140 <= o < len(self.rom)):
            return None
        if boundary and self.rom[o - 1] != 0:
            return None
        end = self.rom.find(b"\0", o, o + maxlen)
        if end <= o:
            return None
        s = self.rom[o:end]
        if all(0x20 <= c < 0x7F for c in s) and len(s) >= 2:
            return s.decode("ascii")
        return None

    def size_of(self, a):
        r = self.funcs.get(a)
        return int(r["size"]) if r else 0

    def extent_of(self, a):
        """Bytes from `a` to the next function start. Ghidra's size counts only the body
        (literal pools and out-of-line blocks excluded), so a function can extend past
        start+size; capped at 2*size+0x100 when a function start is missing."""
        size = self.size_of(a)
        starts = self._sorted_starts()
        i = bisect.bisect_right(starts, a)
        nxt = starts[i] if i < len(starts) else a + size
        return max(size, min(nxt - a, 2 * size + 0x100))

    def name_of(self, a):
        r = self.funcs.get(a)
        return r["name"] if r else None

    def source_of(self, a):
        r = self.funcs.get(a)
        return r["source"] if r else None

    def features(self, start, size=None):
        if size is None:
            size = self.extent_of(start)
        key = (start, size)
        if key in self._feat:
            return self._feat[key]
        ft = Features(start, size)
        insns = []
        pc = start
        while pc < start + size:
            insns.append((pc, self.u16(pc)))
            pc += 2
        ft.empty = [i for _, i in insns] == [0x000B, 0x0009]
        regs = {}  # crude linear register tracking, only to resolve base+offset strings
        pend = {}  # register -> positive `add #imm` not yet dereferenced (field via @Rn)
        for k, (pc, op) in enumerate(insns):
            if op is None:
                continue
            hi = op >> 12
            n = (op >> 8) & 0xF
            m = (op >> 4) & 0xF
            if hi == 0x6 and (op & 0xF) == 3:  # mov Rm,Rn
                regs[n] = regs.get(m)
            elif hi == 0x3 and (op & 0xF) == 0xC:  # add Rm,Rn
                if regs.get(n) is not None and regs.get(m) is not None:
                    regs[n] = (regs[n] + regs[m]) & 0xFFFFFFFF
                    s = self.cstring(regs[n], boundary=True)
                    if s:
                        ft.strings[regs[n]] = s
                else:
                    regs[n] = None
            elif hi == 0x7:  # add #imm,Rn
                if 0 < (op & 0xFF) < 0x80:
                    pend[n] = op & 0xFF
                if regs.get(n) is not None:
                    v = op & 0xFF
                    regs[n] = (regs[n] + (v - 0x100 if v & 0x80 else v)) & 0xFFFFFFFF
                    s = self.cstring(regs[n], boundary=True)
                    if s:
                        ft.strings[regs[n]] = s
            elif hi in (0x5, 0x6) or (hi == 0x8 and n in (4, 5)) or hi == 0xC:
                regs[n if hi != 0x8 and hi != 0xC else 0] = None
            if hi == 0x6 and (op & 0xF) in (0, 1, 2) and m in pend:  # mov.x @Rm,Rn
                ft.fields.add(pend.pop(m))
            elif hi == 0x2 and (op & 0xF) in (0, 1, 2) and n in pend:  # mov.x Rm,@Rn
                ft.fields.add(pend.pop(n))
            elif hi != 0x7:
                pend.pop(n, None) if hi in (0x6, 0xE, 0xD, 0x9, 0x5) else None
            if hi == 0xD:  # mov.l @(disp,PC),Rn
                la = (pc & ~3) + 4 + (op & 0xFF) * 4
                v = self.u32(la)
                if v is None:
                    continue
                regs[n] = v
                ft.lit_at.append((pc, v))
                if v in self.funcs:
                    ft.calls.add(v)
                ft.lits.add(v)
                s = self.cstring(v)
                if s:
                    ft.strings[v] = s
            elif hi == 0x9:  # mov.w @(disp,PC),Rn
                v = self.u16(pc + 4 + (op & 0xFF) * 2)
                if v is not None:
                    ft.imms.add(v - 0x10000 if v & 0x8000 else v)
                    regs[n] = (v - 0x10000 if v & 0x8000 else v) & 0xFFFFFFFF
            elif hi == 0xE:  # mov #imm,Rn
                v = op & 0xFF
                ft.imms.add(v - 0x100 if v & 0x80 else v)
                regs[n] = (v - 0x100 if v & 0x80 else v) & 0xFFFFFFFF
            elif hi == 0xC and n in (0x8, 0x9, 0xA, 0xB):  # tst/and/xor/or #imm,R0
                ft.imms.add(op & 0xFF)
            elif hi == 0x8 and n == 0x8:  # cmp/eq #imm,R0
                v = op & 0xFF
                ft.imms.add(v - 0x100 if v & 0x80 else v)
            elif hi in (0xB, 0xA):  # bsr / bra
                d = op & 0xFFF
                d = d - 0x1000 if d & 0x800 else d
                t = pc + 4 + d * 2
                if t in self.funcs and t != start:
                    ft.calls.add(t)
                elif t == start:
                    ft.calls.add(t)
            elif hi == 0x5:  # mov.l @(disp,Rm),Rn
                d = (op & 0xF) * 4
                ft.fields.add(d)
                if d == 0x18:
                    for k2 in range(k + 1, min(k + 4, len(insns))):
                        op2 = insns[k2][1]
                        if op2 is not None and op2 >> 12 == 0x5 and ((op2 >> 4) & 0xF) == n:
                            ft.vcalls.add((op2 & 0xF) * 4)
                            break
            elif hi == 0x0 and (op & 0xF) in (4, 5, 6, 0xC, 0xD, 0xE):  # mov.x Rm,@(R0,Rn) / @(R0,Rm),Rn
                if regs.get(0) is not None and regs[0] < 0x10000:
                    ft.fields.add(regs[0])
            elif hi == 0x1:  # mov.l Rm,@(disp,Rn)
                ft.fields.add((op & 0xF) * 4)
            elif hi == 0x8 and n in (0x0, 0x1, 0x4, 0x5):  # mov.b/w R0 <-> @(disp,R)
                ft.fields.add((op & 0xF) * (2 if n in (1, 5) else 1))
        # self-recursion via jsr of a literal equal to start
        if start in ft.lits:
            ft.calls.add(start)
        return ft

    def callers(self, target):
        """Functions whose features list `target` as a callee (slow first call, cached)."""
        if not hasattr(self, "_callers"):
            self._callers = {}
            for a in sorted(self.funcs):
                if 0x8C010000 <= a < 0x8C26C140:
                    for c in self.features(a).calls:
                        self._callers.setdefault(c, set()).add(a)
        return self._callers.get(target, set())

    def literal_refs(self, value, lo=0x8C010000, hi=0x8C26C140):
        """Addresses of `mov.l @(disp,PC),Rn` instructions in [lo, hi) loading `value`
        (linear sweep of the code range, independent of Ghidra's function bounds)."""
        if not hasattr(self, "_litidx"):
            self._litidx = {}
            for pc in range(lo, hi, 2):
                op = self.u16(pc)
                if op is not None and op >> 12 == 0xD:
                    v = self.u32((pc & ~3) + 4 + (op & 0xFF) * 4)
                    self._litidx.setdefault(v, []).append(pc)
        return self._litidx.get(value, [])

    def data_pointers_to(self, target, lo=0x8C26C140):
        """Aligned data words (>= lo) whose value is `target`."""
        out = []
        b = struct.pack("<I", target)
        i = self.rom.find(b, lo - BASE)
        while i != -1:
            if i % 4 == 0:
                out.append(BASE + i)
            i = self.rom.find(b, i + 1)
        return out

    def find_string(self, s):
        """Addresses of NUL-terminated occurrences of `s` in the data area that are not the
        tail of a longer identifier."""
        out = []
        b = s.encode() + b"\0"
        i = self.rom.find(b, 0x26C140)
        while i != -1:
            c = self.rom[i - 1]
            if not (chr(c).isalnum() or c == ord("_")):
                out.append(BASE + i)
            i = self.rom.find(b, i + 1)
        return out

    def containing(self, addr):
        """Start of the function whose [start, start+size) contains addr, or None."""
        starts = self._sorted_starts()
        i = bisect.bisect_right(starts, addr) - 1
        best = starts[i] if i >= 0 else None
        if best is not None and addr < best + max(self.size_of(best), 2):
            return best
        return None

    def _sorted_starts(self):
        if not hasattr(self, "_starts"):
            self._starts = sorted(self.funcs)
        return self._starts
