#!/usr/bin/env python3
"""Rebuild the C++ class hierarchy of PSO DC v2 and name its vtables, statically.

Method (details, proofs and dead ends in docs/05-class-hierarchy.md):

  * Each vtable of symbols/vtables.csv is loaded by a few `mov.l @(disp,PC),Rn`
    instructions ("installers"): they belong to the constructors and the
    destructor of the class, which store it in the object (at +0x18 for every
    TObject-derived class; the offset is measured per vtable).
  * Function bounds: Ghidra starts (symbols/functions.csv) plus the call targets
    resolved by our data-flow and the prologues that follow an `rts` (Ghidra
    misses some, e.g. a constructor merged into the destructor before it).
    Literal pools (targets of mov.l/mov.w/mova PC-relative) are never decoded.
  * A small forward data-flow runs over each function (SH-4, linear scan with
    states saved at branch targets). It tracks registers and stack slots
    holding an object - `this` (r4 at entry) or the value returned by a call
    (allocation followed by an inlined constructor) -, PC-relative literals and
    their dereference. Per object it records, in program order, "vtable V
    stored at the vptr offset" and "call G with r4 == object".
  * The sequence of vtables a function leaves on an object (calls expanded
    recursively) is, for a constructor, [root .. grand-parent, parent, own]
    (the base constructor runs first) and, for a destructor, [own, parent, ..
    root] (the vtable is re-installed before each base destructor). Adjacent
    pairs give child -> parent edges. A function is a destructor when it sits
    in slot 0 of the vtable it installs first (TObject layout, pso-gc), or when
    it stores before calling a base; otherwise a constructor.
  * Class name (rule of T007): the constructor of class C executes
    `this->m_name = g_C_name;` where g_C_name is a global `const char *` of
    .data pointing to the string "C" (8C2EEF50 -> "TObjPlayer"): `mov.l
    @(disp,PC),Rx` (&g_C_name), `mov.l @Rx,Ry`, `mov.l Ry,@Rthis`. TObject's own
    constructor does NOT write m_name on DC. A name store belongs to the vtable
    installed just before it on the same object (an inlined base constructor
    writes the base name first). Classes whose constructor writes no name stay
    unnamed (their objects carry the name of the nearest named ancestor): no
    name is ever invented. TObject itself is identified structurally (pso-gc).
  * Name written by an init function (phase 7): some constructors install
    their vtable, then call an init function with r4 == this that writes
    m_name (TWindowBase: ctor 8C0DB534 -> 8C0DC770 writes "TWindowBase").
    When a vtable gets no name from the rule above, a name written on its
    own `this` by a function called (r4 == object) after the vtable store,
    which installs no vtable itself (not a base constructor), is used, and
    noted "nom par init". Never preferred to a direct store.
  * Shared names (phase 7): a few constructors reuse the name variable of a
    neighbouring class (copy-paste in the sources: TObjContainerBase,
    TObjEneDf2Bringer_Eff_TpAbsorb1, TObjHexLine), so several vtables write
    the same m_name. The name variables (const char * of .data pointing to
    a class string) follow the order of the sources, like the constructors.
    Between the variable of the named class that precedes the group in the
    code and the one that follows it, the variables never read by any code
    ("orphans") plus the shared one are assigned to the members of the group
    in code order, only when their counts match (bijection). The member
    that keeps the shared variable keeps its confidence; the others get the
    orphan's string as class name, `probable` (`speculative` when unnamed
    classes coded inside the window had to be counted to reach the
    bijection: they take an orphan and stay unnamed), and the note "m_name
    ecrit <shared>" (the name the objects carry at run time, checked on the
    dumps).
  * Names by analysis (phase 11, docs/46): symbols/analysis-classes.csv
    (vtable,class,provenance,confidence,note) names anonymous vtables from
    reading the code (orphan name variables in source order, roles). Used only
    when no other rule names the vtable (static rule, init, shared names,
    structural pso-gc, dumps alone): never above them; speculative rows and
    names already used by another vtable are ignored. Such a name is a class
    name only: it is never written to m_name, so the runtime name of the
    objects (dumps) stays the one of the nearest named ancestor. Noted
    "nom d'analyse".
  * Confidence: parent `certain` when constructor and destructor chains agree,
    name `certain` when live objects of the RAM dumps carry it (+0x00) with
    that vtable (+0x18). Phase-1 names (symbols/classes.csv) are a fallback
    only when no constructor names the class anywhere; for vtables without
    constructor/destructor, a parent may be guessed by slot sharing
    (heuristic:class_hierarchy, speculative).

Output: symbols/class-hierarchy.csv
    vtable,class,parent_vtable,status,ctor,dtor,provenance,confidence,note

Usage:
    python3 tools/class_hierarchy.py              # write the CSV
    python3 tools/class_hierarchy.py --validate   # also check it (phase 1 names,
                                                  # cycles, slot counts)
"""

import argparse
import bisect
import csv
import re
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
B = 0x8C000000
GAME_TEXT = (0x8C010000, 0x8C26C140)
SDK_TEXT = (0x8C34D000, 0x8C418C84)
DATA = (0x8C26C140, 0x8C5DDC20)
TOBJECT_VT = 0x8C26CAA4
DUMP_DIR = ROOT / "tools" / "external" / "pso-solo-enhancement" / "dumps"
STATS = {}
# Structural identifications (the static rule cannot name these vtables: their
# constructor does not write m_name). Used only when the string exists in the image.
STRUCTURAL = {
    TOBJECT_VT: ("TObject", "pso-gc", "probable",
                 "ctor 8C0330E4 = TObject::TObject(parent) de pso-gc (flags m_up m_down freres) "
                 "sans m_name ; dtor 8C03311C teste DISALLOW_DESTRUCTION 0x20"),
}
NAME_RE = re.compile(r"T[A-Za-z0-9_]{1,48}")
CONF_RANK = {"speculative": 0, "probable": 1, "certain": 2}

d = (ROOT / "build" / "baserom.bin").read_bytes()
END = B + len(d)


def u32(a):
    return struct.unpack_from("<I", d, a - B)[0]


def u16(a):
    return struct.unpack_from("<H", d, a - B)[0]


def in_code(a):
    return GAME_TEXT[0] <= a < GAME_TEXT[1] or SDK_TEXT[0] <= a < SDK_TEXT[1]


def cstr(a):
    if not (DATA[0] <= a < DATA[1]):
        return None
    o = a - B
    e = d.find(b"\0", o, o + 64)
    if e <= o:
        return None
    try:
        return d[o:e].decode("ascii")
    except UnicodeDecodeError:
        return None


def class_string(a):
    s = cstr(a)
    return s if s and NAME_RE.fullmatch(s) else None


# ---------------------------------------------------------------- inputs

def vptr_offset(installers):
    """Offset where the installers store the vtable: `mov.l Rv,@(disp,Rn)`
    shortly after `mov.l @(disp,PC),Rv`. +0x18 for TObject-derived classes,
    other values for the few classes outside that hierarchy."""
    seen = Counter()
    for pc in installers:
        r = (u16(pc) >> 8) & 15
        for k in range(1, 10):
            op = u16(pc + 2 * k)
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


def load_inputs():
    vt = {}
    with (ROOT / "symbols" / "vtables.csv").open() as f:
        for r in csv.DictReader(f):
            v = int(r["vtable"], 16)
            n = int(r["n_methods"])
            vt[v] = {
                "n": n,
                "slots": [u32(v + 8 + 4 * i) for i in range(n)],
                "installers": [int(x, 16) for x in r["installers"].split()],
            }
    for info in vt.values():
        info["voff"] = vptr_offset(info["installers"])
    phase1 = defaultdict(set)  # vtable -> names seen in the dumps
    stale = defaultdict(set)   # vtable -> ancestor vtables seen in the dumps
    with (ROOT / "symbols" / "classes.csv").open() as f:
        for r in csv.DictReader(f):
            v = int(r["vtable"], 16)
            phase1[v].add(r["class"])
            for s in filter(None, r["stale_vtables"].split()):
                stale[v].add(int(s.split(":")[0], 16))
    starts = set()
    with (ROOT / "symbols" / "functions.csv").open() as f:
        for r in csv.DictReader(f):
            a = int(r["address"], 16)
            if in_code(a):
                starts.add(a)
    for info in vt.values():
        starts.update(s for s in info["slots"] if in_code(s))
    return vt, phase1, stale, sorted(starts)


def load_analysis_classes(vt):
    """symbols/analysis-classes.csv (phase 11, docs/46) -> {vtable: (class, confidence, note)}.
    Speculative rows, unknown vtables and duplicate class names are left out."""
    p = ROOT / "symbols" / "analysis-classes.csv"
    out, seen = {}, Counter()
    if not p.exists():
        return out
    with p.open() as f:
        rows = [r for r in csv.DictReader(f)]
    for r in rows:
        seen[r["class"]] += 1
    for r in rows:
        v = int(r["vtable"], 16)
        if v not in vt or r["confidence"] not in ("probable", "certain") or seen[r["class"]] > 1 \
                or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", r["class"]):
            STATS["analysis_ignored"] = STATS.get("analysis_ignored", 0) + 1
            continue
        out[v] = (r["class"], r["confidence"], r["note"])
    return out


# ---------------------------------------------------------------- data-flow

THIS = ("this",)


def literal_pool():
    """Addresses read by PC-relative loads: data inside the code, never executed.
    PC-relative displacements are always positive, so a forward sweep that
    skips the literals already found never decodes a pool as instructions."""
    lits = set()
    for lo, hi in (GAME_TEXT, SDK_TEXT):
        for pc in range(lo, hi, 2):
            if pc in lits:
                continue
            op = u16(pc)
            if op >> 12 == 0xD:
                a = (pc & ~3) + 4 + (op & 0xFF) * 4
                lits.update((a, a + 2))
            elif op >> 12 == 0x9:
                lits.add(pc + 4 + (op & 0xFF) * 2)
            elif op >> 8 == 0xC7:                     # mova: constant or switch table
                a = (pc & ~3) + 4 + (op & 0xFF) * 4
                lits.update((a, a + 2))
                k = a + 4                             # jump table: code pointers nearby
                while k < hi and lo <= u32(k) < hi and abs(u32(k) - pc) < 0x10000:
                    lits.update((k, k + 2))
                    k += 4
    return lits


LITS = literal_pool()


class Func:
    """Events of one function, from a forward scan with value tracking."""

    def __init__(self, start, end, vtables):
        self.start, self.end = start, end
        # per object: [("store", pc, V) | ("call", pc, target)]. Objects are
        # THIS (r4 at entry) or ("obj", pc): the value returned by the call at
        # pc (an allocation followed by an inlined constructor).
        self.objs = defaultdict(list)
        self.targets = set()  # every resolved call target (any `this`)
        self.obj_names = defaultdict(list)  # object -> [(pc, name, global_var or None)]
        self.scan(vtables)
        self.events = self.objs.get(THIS, [])
        self.names = self.obj_names.get(THIS, [])

    def scan(self, vtables):
        reg = [None] * 16
        reg[4] = THIS
        reg[15] = ("sp", 0)
        stack = {}
        pending = {}          # branch target -> (reg, stack)
        pc = self.start
        after_uncond = False

        def val_store(base, off, v, at):
            if base and base[0] in ("this", "obj"):
                if v and v[0] == "lit" and v[1] in vtables and off == vtables[v[1]]["voff"]:
                    self.objs[base].append(("store", at, v[1]))
                elif off == 0 and v:
                    if v[0] == "deref":
                        s = class_string(u32(v[1])) if DATA[0] <= v[1] < DATA[1] else None
                        if s:
                            self.obj_names[base].append((at, s, v[1]))
                    elif v[0] == "lit":
                        s = class_string(v[1])
                        if s:
                            self.obj_names[base].append((at, s, None))
            elif base and base[0] == "sp":
                stack[base[1] + off] = v

        def val_load(base, off):
            if base and base[0] == "sp":
                return stack.get(base[1] + off)
            if base and base[0] == "lit" and off == 0:
                return ("deref", base[1])
            return None

        while pc < self.end:
            if pc in pending and after_uncond:
                reg, stack = list(pending[pc][0]), dict(pending[pc][1])
            after_uncond = False
            if pc in LITS:
                pc += 2
                after_uncond = True
                continue
            op = u16(pc)
            hi, n, m, lo = op >> 12, (op >> 8) & 15, (op >> 4) & 15, op & 15
            nxt_uncond = False
            call = None
            if op == 0x000B:                          # rts
                nxt_uncond = True
            elif hi == 0xD:
                lit = (pc & ~3) + 4 + (op & 0xFF) * 4
                reg[n] = ("lit", u32(lit)) if lit < END else None
            elif hi == 0x9:
                lit = pc + 4 + (op & 0xFF) * 2
                reg[n] = ("imm", struct.unpack_from("<h", d, lit - B)[0]) if lit < END else None
            elif hi == 0xE:
                reg[n] = ("imm", (op & 0xFF) - 256 if op & 0x80 else op & 0xFF)
            elif hi == 0x6 and lo == 3:
                reg[n] = reg[m]
            elif hi == 0x6 and lo in (2, 6):          # mov.l @Rm(+),Rn
                v = val_load(reg[m], 0)
                if lo == 6 and reg[m] and reg[m][0] == "sp":
                    reg[m] = ("sp", reg[m][1] + 4)
                reg[n] = v
            elif hi == 0x5:                           # mov.l @(disp,Rm),Rn
                reg[n] = val_load(reg[m], (op & 15) * 4)
            elif hi == 0x2 and lo == 2:               # mov.l Rm,@Rn
                val_store(reg[n], 0, reg[m], pc)
            elif hi == 0x2 and lo in (4, 5, 6):       # mov.x Rm,@-Rn
                if reg[n] and reg[n][0] == "sp":
                    k = {4: 1, 5: 2, 6: 4}[lo]
                    v = reg[m]
                    reg[n] = ("sp", reg[n][1] - k)
                    stack[reg[n][1]] = v if lo == 6 else None
                else:
                    reg[n] = None
            elif hi == 0x2 and lo in (0, 1, 7, 8, 0xC):
                pass
            elif hi == 0x1:                           # mov.l Rm,@(disp,Rn)
                val_store(reg[n], (op & 15) * 4, reg[m], pc)
            elif hi == 0x0 and lo == 6:               # mov.l Rm,@(r0,Rn)
                if reg[0] and reg[0][0] == "imm":
                    val_store(reg[n], reg[0][1], reg[m], pc)
            elif hi == 0x0 and lo in (4, 5, 7, 8, 0xB):   # stores @(r0,Rn), mul, system
                pass
            elif hi == 0x7:                           # add #imm,Rn
                imm = (op & 0xFF) - 256 if op & 0x80 else op & 0xFF
                r = reg[n]
                if r and r[0] == "sp":
                    reg[n] = ("sp", r[1] + imm)
                elif r and r[0] == "imm":
                    reg[n] = ("imm", r[1] + imm)
                else:
                    reg[n] = None
            elif hi == 0x3 and lo in (0, 2, 3, 6, 7):  # compares
                pass
            elif hi == 0x4:
                sub = op & 0xFF
                if sub == 0x0B or sub == 0x2B:        # jsr / jmp @Rn
                    call = reg[n][1] if reg[n] and reg[n][0] == "lit" else -1
                    nxt_uncond = sub == 0x2B
                elif sub in (0x02, 0x12, 0x22, 0x52, 0x62, 0x03, 0x13, 0x23, 0x33, 0x43, 0xF2):
                    if reg[n] and reg[n][0] == "sp":
                        reg[n] = ("sp", reg[n][1] - 4)
                        stack[reg[n][1]] = None
                    else:
                        reg[n] = None
                elif sub in (0x06, 0x16, 0x26, 0x56, 0x66, 0x07, 0x17, 0x27, 0x37, 0x47, 0xF6):
                    if reg[n] and reg[n][0] == "sp":
                        reg[n] = ("sp", reg[n][1] + 4)
                    else:
                        reg[n] = None
                elif sub in (0x0A, 0x1A, 0x2A, 0x5A, 0x6A, 0x0E, 0x1E, 0x2E, 0x3E, 0x4E,
                             0x11, 0x15, 0x1B, 0xFA) or (op & 0xF) in (0xC, 0xD, 0xF):
                    if (op & 0xF) in (0xC, 0xD):      # shad/shld write Rn
                        reg[n] = None
                else:
                    reg[n] = None
            elif hi == 0x8:
                sub = n
                if sub in (0x4, 0x5):
                    reg[0] = None
                elif sub in (0x9, 0xB, 0xD, 0xF):     # bt/bf(/s)
                    tgt = pc + 4 + ((op & 0xFF) - 256 if op & 0x80 else op & 0xFF) * 2
                    pending.setdefault(tgt, (list(reg), dict(stack)))
            elif hi == 0xA or hi == 0xB:              # bra / bsr
                disp = op & 0xFFF
                tgt = pc + 4 + (disp - 4096 if disp & 0x800 else disp) * 2
                if hi == 0xA:
                    pending.setdefault(tgt, (list(reg), dict(stack)))
                    nxt_uncond = True
                else:
                    call = tgt
            elif hi == 0xC:
                if n in (4, 5, 6, 7, 9, 0xA, 0xB):
                    reg[0] = None
            elif hi == 0xF:
                if lo == 0xB and reg[n] and reg[n][0] == "sp":     # fmov FRm,@-r15
                    reg[n] = ("sp", reg[n][1] - 4)
                    stack[reg[n][1]] = None
                elif lo == 0x9 and reg[m] and reg[m][0] == "sp":   # fmov @r15+,FRn
                    reg[m] = ("sp", reg[m][1] + 4)
                elif lo in (0x9, 0xB):
                    r = m if lo == 9 else n
                    reg[r] = None
            elif hi == 0x0 and lo in (0x2, 0x3, 0x9, 0xA, 0xC, 0xD, 0xE):
                # stc/sts/movt/loads write Rn; nop, div0u, bsrf, braf do not
                if op not in (0x0009, 0x0019) and not (lo == 3 and m in (0, 2)):
                    reg[n] = None
            else:
                reg[n] = None
            if call is not None or nxt_uncond:
                # execute the delay slot first (one instruction, no nesting)
                slot_pc = pc + 2
                self._step_slot(slot_pc, reg, stack, val_store, val_load)
                if call is not None:
                    if call > 0:
                        self.targets.add(call)
                    this_obj = reg[4] if reg[4] and reg[4][0] in ("this", "obj") else None
                    if this_obj and call > 0:
                        self.objs[this_obj].append(("call", pc, call))
                    for r in range(8):
                        reg[r] = None
                    # constructors return `this`; any other call may return a
                    # freshly allocated object
                    reg[0] = this_obj or ("obj", pc)
                pc = slot_pc + 2
                if nxt_uncond:
                    after_uncond = True
                continue
            pc += 2

    def _step_slot(self, pc, reg, stack, val_store, val_load):
        """Minimal semantics for delay-slot instructions."""
        op = u16(pc)
        hi, n, m, lo = op >> 12, (op >> 8) & 15, (op >> 4) & 15, op & 15
        if hi == 0x6 and lo == 3:
            reg[n] = reg[m]
        elif hi == 0x6 and lo in (2, 6):
            v = val_load(reg[m], 0)
            if lo == 6 and reg[m] and reg[m][0] == "sp":
                reg[m] = ("sp", reg[m][1] + 4)
            reg[n] = v
        elif hi == 0x5:
            reg[n] = val_load(reg[m], (op & 15) * 4)
        elif hi == 0x2 and lo == 2:
            val_store(reg[n], 0, reg[m], pc)
        elif hi == 0x2 and lo == 6 and reg[n] and reg[n][0] == "sp":
            reg[n] = ("sp", reg[n][1] - 4)
            stack[reg[n][1]] = reg[m]
        elif hi == 0x1:
            val_store(reg[n], (op & 15) * 4, reg[m], pc)
        elif hi == 0x7:
            imm = (op & 0xFF) - 256 if op & 0x80 else op & 0xFF
            r = reg[n]
            reg[n] = ("sp", r[1] + imm) if r and r[0] == "sp" else (
                ("imm", r[1] + imm) if r and r[0] == "imm" else None)
        elif hi == 0xE:
            reg[n] = ("imm", (op & 0xFF) - 256 if op & 0x80 else op & 0xFF)
        elif hi == 0xD:
            lit = (pc & ~3) + 4 + (op & 0xFF) * 4
            reg[n] = ("lit", u32(lit)) if lit < END else None
        elif hi == 0x4 and (op & 0xFF) in (0x26, 0x06, 0x16, 0x56, 0x66):
            if reg[n] and reg[n][0] == "sp":
                reg[n] = ("sp", reg[n][1] + 4)
        elif hi == 0xF and lo == 0x9 and reg[m] and reg[m][0] == "sp":
            reg[m] = ("sp", reg[m][1] + 4)
        elif op == 0x0009 or (hi == 0x3 and lo in (0, 2, 3, 6, 7)) or (hi == 0x2 and lo in (0, 1, 8)):
            pass
        elif hi == 0xF:
            pass
        else:
            reg[n] = None


# ---------------------------------------------------------------- hierarchy

def is_prologue(a):
    """sts.l pr,@-r15 / mov.l Rm,@-r15 / fmov.s FRm,@-r15 / add #-n,r15."""
    op = u16(a)
    return (op == 0x4F22 or op & 0xFF0F == 0x2F06 or op & 0xFF0F == 0xFF0B
            or (op & 0xFF80) == 0x7F80)


def follows_end(a):
    """Preceded (literal pool and padding aside) by rts/jmp/bra + delay slot."""
    b = a - 2
    while b in LITS or u16(b) in (0x0009, 0x0000):
        b -= 2
    # b is the delay slot, or the branch itself when the slot was a nop
    return any(op == 0x000B or op & 0xF0FF == 0x402B or op >> 12 == 0xA
               for op in (u16(b), u16(b - 2)))


class Analyzer:
    def __init__(self, vt, starts):
        self.vt = vt
        self.starts = starts
        self.funcs = {}
        self.seq_memo = {}
        self.refine_starts()
        self.slot0 = defaultdict(set)   # function -> vtables having it in slot 0
        for v, info in vt.items():
            if info["slots"]:
                self.slot0[info["slots"][0]].add(v)

    def refine_starts(self):
        """Ghidra misses some function starts (a constructor merged with the
        destructor before it, cf. TObjNpcMaleDwarf). Add (1) every call target
        resolved by the data-flow in game code and (2) every prologue following
        an `rts`, its delay slot, a literal pool and padding. A call target is
        kept only when it looks like a prologue or follows the end of a
        function (resolution errors land in the middle of code)."""
        known = set(self.starts)
        extra = set()
        for st in self.starts:
            if GAME_TEXT[0] <= st < GAME_TEXT[1]:
                extra |= self.func(st).targets
        lo, hi = GAME_TEXT
        for pc in range(lo, hi, 2):
            if u16(pc) == 0x000B and pc not in LITS:
                a = pc + 4
                while a < hi and (a in LITS or u16(a) in (0x0009, 0x0000)):
                    a += 2
                if a < hi and is_prologue(a):
                    extra.add(a)
        extra = {a for a in extra if GAME_TEXT[0] <= a < GAME_TEXT[1]
                 and a % 2 == 0 and a not in LITS and (is_prologue(a) or follows_end(a))}
        self.added_starts = len(extra - known)
        self.starts = sorted(known | extra)
        self.funcs = {}

    def func_of(self, pc):
        i = bisect.bisect_right(self.starts, pc) - 1
        return self.starts[i] if i >= 0 else None

    def func(self, start):
        if start not in self.funcs:
            i = bisect.bisect_right(self.starts, start)
            end = self.starts[i] if i < len(self.starts) else start + 0x2000
            end = min(end, start + 0x4000)
            self.funcs[start] = Func(start, end, self.vt)
        return self.funcs[start]

    def seq(self, start, depth=0, stack=()):
        """Vtables successively left on `this` by the function at `start`."""
        if start in self.seq_memo:
            return self.seq_memo[start]
        if depth > 24 or start in stack or not in_code(start):
            return []
        out = self.expand(self.func(start).events, depth, stack + (start,))
        self.seq_memo[start] = out
        return out

    def expand(self, events, depth=0, stack=()):
        out = []
        for ev in events:
            if ev[0] == "store":
                if not out or out[-1] != ev[2]:
                    out.append(ev[2])
            else:
                for v in self.seq(ev[2], depth + 1, stack):
                    if not out or out[-1] != v:
                        out.append(v)
        return out

    def inline_ctors(self, start):
        """Objects allocated in the function and constructed inline:
        [(own_vtable, chain child->root, names)]."""
        f = self.func(start)
        out = []
        for obj, evs in sorted(f.objs.items(), key=lambda kv: str(kv[0])):
            if obj == THIS or not any(e[0] == "store" for e in evs):
                continue
            own = [e[2] for e in evs if e[0] == "store"][-1]
            chain = self.trim(list(reversed(self.expand(evs, 0, (start,)))), own)
            out.append((own, chain, attribute_names(evs, f.obj_names.get(obj, [])), evs))
        return out

    def classify(self, start):
        """Return (kind, own_vtable, ordered chain child->...->root) or None."""
        f = self.func(start)
        if not any(e[0] == "store" for e in f.events):
            return None
        s = self.seq(start)
        first, last = f.events[0], f.events[-1]
        first_store = next(e for e in f.events if e[0] == "store")[2]
        if start in self.slot0 and first_store in self.slot0[start]:
            kind = "dtor"
        elif first[0] == "store" and last[0] == "call":
            kind = "dtor"
        elif first[0] == "call" and last[0] == "store":
            kind = "ctor"
        elif start in self.slot0:
            kind = "dtor"
        else:
            kind = "ctor"
        chain = s if kind == "dtor" else list(reversed(s))
        # own vtable = the one installed by this very function first (dtor) or
        # last (ctor)
        stores = [e[2] for e in f.events if e[0] == "store"]
        own = stores[0] if kind == "dtor" else stores[-1]
        return kind, own, self.trim(chain, own)

    def trim(self, chain, own):
        """Chain from `own` to the root, keeping only the vtables stored at the
        same vptr offset (a secondary base installs its own vptr elsewhere)."""
        off = self.vt[own]["voff"]
        chain = [v for v in chain if self.vt[v]["voff"] == off]
        return chain[chain.index(own):] if own in chain else [own]


def image_has_string(name):
    return d.find(b"\0" + name.encode() + b"\0") >= 0


def attribute_names(events, names):
    """A name store belongs to the vtable installed just before it on the same
    object (an inlined base constructor writes the base name, then the class
    installs its own vtable and overwrites the name), or to the first one
    installed after it when the name is written first."""
    stores = [(e[1], e[2]) for e in events if e[0] == "store"]
    out = []
    for pc, nm, var in names:
        before = [v for p, v in stores if p < pc]
        after = [v for p, v in stores if p > pc]
        owner = before[-1] if before else (after[0] if after else None)
        if owner is not None:
            out.append((owner, pc, nm, var))
    return out


def init_names(an, events):
    """Name stores done by init functions: [(pc_of_call, name, var)] for each
    call on the object to a function that writes m_name on its own `this`
    and installs no vtable (a base constructor is already handled by the
    chains). The call pc stands for the store pc in attribute_names."""
    out = []
    for ev in events:
        if ev[0] != "call" or not in_code(ev[2]) or not GAME_TEXT[0] <= ev[2] < GAME_TEXT[1]:
            continue
        g = an.func(ev[2])
        if any(e[0] == "store" for e in g.events):
            continue
        for _, nm, var in g.names:
            out.append((ev[1], nm, var if var else None, ev[2]))
    return out


def name_vars():
    """Name variables: aligned words of .data pointing to a class string,
    and the set of every aligned word of the image (a variable read by code
    appears in a literal pool)."""
    words = set(struct.unpack_from(f"<{len(d) // 4}I", d))
    out = []
    for a in range(DATA[0], DATA[1] - 3, 4):
        x = u32(a)
        if DATA[0] <= x < DATA[1] and d[x - B] == 0x54 and class_string(x):   # 'T'
            out.append(a)
    return out, words


def resolve_shared_names(cls, names, code_of):
    """Groups of vtables whose constructors write the same name variable:
    {vtable: (shared name, shared variable, orphan variable)} for the members
    renamed after an orphan variable (see the module docstring). cls is
    updated in place."""
    def evidence(v):
        out = []
        for e in names[v][cls[v]]:
            m = re.fullmatch(r"(?:[0-9A-F]{8}@)?([0-9A-F]{8})>([0-9A-F]{8})", e)
            if m:
                out.append((int(m[1], 16), int(m[2], 16)))
        return out
    groups = defaultdict(list)
    for v, n in sorted(cls.items()):
        groups[n].append(v)
    if not any(len(g) > 1 for g in groups.values()):
        return {}
    nvars, words = name_vars()
    ev = {v: evidence(v) for v in cls}
    allev = sorted((pc, var) for v in cls for pc, var in ev[v])
    taken = set(cls.values())
    out = {}
    for n, g in sorted(groups.items()):
        if len(g) < 2 or not all(ev[v] for v in g):
            continue
        shared = {var for v in g for _, var in ev[v]}
        if len(shared) != 1:
            continue
        s = shared.pop()
        first = {v: min(pc for pc, _ in ev[v]) for v in g}
        lo, hi = min(first.values()), max(pc for v in g for pc, _ in ev[v])
        before = [var for pc, var in allev if pc < lo and var != s]
        after = [var for pc, var in allev if pc > hi and var != s]
        if not before or not after or not before[-1] < s < after[0]:
            continue
        cands = sorted([s] + [a for a in nvars if before[-1] < a < after[0] and a != s
                              and a not in words and class_string(u32(a)) not in taken])
        order, strict = sorted(g, key=first.get), True
        if len(cands) != len(g):
            # unnamed classes coded inside the window may own an orphan too (their
            # constructor writes no name): they take part in the order, stay unnamed
            lo_pc = max(pc for pc, var in allev if pc < lo and var != s)
            hi_pc = min(pc for pc, var in allev if pc > hi and var != s)
            extra = [w for w, a in code_of.items() if w not in cls and lo_pc < a < hi_pc]
            if len(cands) != len(g) + len(extra):
                continue
            first.update({w: code_of[w] for w in extra})
            order, strict = sorted(g + extra, key=first.get), False
        for v, var in zip(order, cands):
            if v not in cls:
                continue
            if var != s:
                cls[v] = class_string(u32(var))
                out[v] = (n, s, var, strict)
    return out


def add_init_names(an, events, into):
    for owner, pc, nm, var in attribute_names(events, [(pc, nm, var) for pc, nm, var, _ in init_names(an, events)]):
        g = next(t for p, n, _, t in init_names(an, events) if p == pc and n == nm)
        into[owner][nm].add(f"{g:08X}@{pc:08X}" + (f">{var:08X}" if var else ""))


def slot_parent(vt, v):
    """Best parent guess by slot sharing (speculative)."""
    info = vt[v]
    best = None
    for p, pi in vt.items():
        if p == v or pi["n"] > info["n"] or pi["n"] < 2:
            continue
        shared = sum(1 for a, b in zip(pi["slots"], info["slots"]) if a == b)
        if shared < 2 or shared < pi["n"] // 2:
            continue
        key = (shared, pi["n"], -p)
        if best is None or key > best[0]:
            best = (key, p)
    return best[1] if best else None


def build():
    vt, phase1, stale, starts = load_inputs()
    an = Analyzer(vt, starts)
    STATS["added_starts"] = an.added_starts
    ctors, dtors = defaultdict(set), defaultdict(set)
    edges = defaultdict(lambda: defaultdict(set))  # child -> parent -> {sources}
    names = defaultdict(lambda: defaultdict(set))  # vtable -> name -> {evidence}
    inames = defaultdict(lambda: defaultdict(set))  # same, name written by an init call
    inline = defaultdict(set)                      # vtable -> functions with an inlined ctor
    funcs_done = set()
    for v, info in sorted(vt.items()):
        for pc in info["installers"]:
            fs = an.func_of(pc)
            if fs is None or fs in funcs_done or not GAME_TEXT[0] <= fs < GAME_TEXT[1]:
                continue
            funcs_done.add(fs)
            for own, chain, nms, evs in an.inline_ctors(fs):
                inline[own].add(fs)
                add_init_names(an, evs, inames)
                for child, parent in zip(chain, chain[1:]):
                    edges[child][parent].add("ctor-chain")
                for owner, pc2, nm, var in nms:
                    names[owner][nm].add(f"{pc2:08X}" + (f">{var:08X}" if var else ""))
            c = an.classify(fs)
            if not c:
                continue
            kind, own, chain = c
            (dtors if kind == "dtor" else ctors)[own].add(fs)
            src = "dtor-chain" if kind == "dtor" else "ctor-chain"
            for child, parent in zip(chain, chain[1:]):
                edges[child][parent].add(src)
            if kind == "ctor":
                f = an.func(fs)
                for owner, pc2, nm, var in attribute_names(f.events, f.names):
                    names[owner][nm].add(f"{pc2:08X}" + (f">{var:08X}" if var else ""))
                add_init_names(an, f.events, inames)
    # ---- parents from the constructor / destructor chains
    parent, pinfo = {}, {}
    for v in sorted(vt):
        cand = edges.get(v, {})
        if not cand:
            continue
        ranked = sorted(cand.items(), key=lambda kv: (-len(kv[1]), kv[0]))
        p, srcs = ranked[0]
        parent[v] = p
        pinfo[v] = (srcs, [q for q, _ in ranked[1:]])
    has_chain = {v for v in vt if v in ctors or v in dtors or v in inline}

    def ancestors(v):
        seen = []
        while v in parent and v not in seen:
            seen.append(v)
            v = parent[v]
        return seen + [v]

    # ---- fallback parents: slot sharing, never creating a cycle
    guessed = set()
    for v in sorted(vt):
        if v in parent or v in has_chain:
            continue
        g = slot_parent(vt, v)
        if g is not None and v not in ancestors(g):
            parent[v] = g
            guessed.add(v)

    # ---- class names (static rule), then the name each object carries at run time
    cls = {}
    by_init = set()
    for v in sorted(vt):
        if not names.get(v) and inames.get(v):
            names[v] = inames[v]
            by_init.add(v)
            STATS["init_named"] = STATS.get("init_named", 0) + 1
        if names.get(v):
            cls[v] = sorted(names[v].items(), key=lambda kv: (-len(kv[1]), kv[0]))[0][0]
    rt_name = dict(cls)            # the string m_name holds at run time
    code_of = {v: min(set(ctors.get(v, ())) | set(dtors.get(v, ())) | set(inline.get(v, ())))
               for v in vt if ctors.get(v) or dtors.get(v) or inline.get(v)}
    renamed = resolve_shared_names(cls, names, code_of)
    for v, (n, _, _, _) in renamed.items():
        rt_name[v] = n
    STATS["shared_resolved"] = len(renamed)
    static_owner = defaultdict(list)
    for v, n in cls.items():
        static_owner[n].append(v)

    def runtime_owner(v):
        """Nearest vtable in the chain (itself included) whose ctor writes the
        name: TObject's ctor leaves m_name untouched, so an object reports the
        name of its nearest named ancestor."""
        for a in ancestors(v):
            if a in cls:
                return a
            if a in guessed:
                return None
        return None

    # confirmation by the dumps: live objects whose vtable (or a descendant
    # inheriting the name) carries exactly the predicted name
    confirmed = defaultdict(int)   # vtable owning the name -> objects agreeing
    for (w, nm), c in dump_pairs(vt).items():
        o = runtime_owner(w)
        if o is not None and rt_name[o] == nm:
            confirmed[o] += c

    analysis = load_analysis_classes(vt)
    # names an analysis row may not take: structural names and every name of the dumps
    taken_struct = {s[0] for s in STRUCTURAL.values()} | {n for ns in phase1.values() for n in ns}
    rows = []
    for v in sorted(vt):
        notes = []
        p = parent.get(v)
        pprov = pconf = None
        if v in pinfo:
            srcs, others = pinfo[v]
            pprov = "ctor-chain" if "ctor-chain" in srcs else "dtor-chain"
            pconf = "certain" if len(srcs) >= 2 else "probable"
            if len(srcs) < 2 and p in stale.get(v, ()):
                pconf = "certain"
                notes.append("parent vu dans les dumps")
            if others:
                notes.append("autres parents " + " ".join(f"{q:08X}" for q in others))
                pconf = "probable"
            notes.append("parent=" + "+".join(sorted(srcs)))
        elif v in guessed:
            pprov, pconf = "heuristic:class_hierarchy", "speculative"
            notes.append("parent par partage de slots")
        if inline.get(v):
            notes.append("ctor inline dans " + " ".join(f"{a:08X}" for a in sorted(inline[v])))
        # name
        name, nprov, nconf = cls.get(v, ""), None, None
        if name:
            ranked = sorted(names[v].items(), key=lambda kv: (-len(kv[1]), kv[0]))
            nprov, nconf = "ctor-chain", "probable"
            notes.append(("nom par init " if v in by_init else "nom ") + " ".join(sorted(ranked[0][1])[:2]))
            if len(ranked) > 1:
                notes.append("autres noms " + " ".join(n for n, _ in ranked[1:]))
                nconf = "speculative"
            if v in renamed:
                _, shared_var, orphan, strict = renamed[v]
                notes.append(f"m_name ecrit {rt_name[v]} (variable {shared_var:08X} partagee) ; "
                             f"nom de classe par la variable orpheline {orphan:08X} (ordre des sources"
                             + ("" if strict else " ; avec des classes sans nom intercalees") + ")")
                nconf = "probable" if strict else "speculative"
            if len(static_owner[name]) > 1:
                notes.append("nom partage avec " + " ".join(
                    f"{w:08X}" for w in static_owner[name] if w != v))
            if confirmed.get(v) and nconf == "probable" and v not in renamed:
                nconf = "certain"
                notes.append(f"nom confirme par {confirmed[v]} objets des dumps")
            elif confirmed.get(v):
                notes.append(f"m_name confirme par {confirmed[v]} objets des dumps")
        elif v in STRUCTURAL and image_has_string(STRUCTURAL[v][0]):
            name, nprov, nconf, why = STRUCTURAL[v]
            notes.append(why)
        else:
            o = runtime_owner(v)
            if o is not None:
                notes.append(f"nom a l'execution {rt_name[o]} (herite de {o:08X})")
            dn = next(iter(phase1[v])) if len(phase1.get(v, ())) == 1 else None
            if dn and o is None and dn not in static_owner:
                name, nprov, nconf = dn, "dumps", "probable"
                notes.append("nom issu des dumps seuls")
            elif dn and dn != (rt_name[o] if o is not None else None):
                where = " ".join(f"{w:08X}" for w in static_owner.get(dn, []))
                notes.append(f"dumps phase 1 {dn} ecarte (nom residuel; ctor de {where or '?'})")
            # phase 11: name established by reading the code, below every other rule
            an_cls = analysis.get(v)
            if not name and an_cls and an_cls[0] not in static_owner and an_cls[0] not in taken_struct:
                name, nprov, nconf = an_cls[0], "analysis", an_cls[1]
                notes.append("nom d'analyse (symbols/analysis-classes.csv; docs/46)")
                STATS["analysis_named"] = STATS.get("analysis_named", 0) + 1
        # status / provenance / confidence
        if p is not None:
            status = "named" if name else "unnamed"
        elif v in has_chain:
            status = "root"
            pprov = "ctor-chain" if v in ctors or v in inline else "dtor-chain"
            pconf = "certain" if (v in ctors or v in inline) and v in dtors else "probable"
            notes.append("racine: ni ctor ni dtor n'appelle de base")
        else:
            status = "orphan"
            notes.append("ni ctor ni dtor exploitable")
        prov = (nprov if status == "root" and nprov else pprov) or nprov or "vtable"
        confs = [c for c in (pconf, nconf) if c]
        conf = min(confs, key=CONF_RANK.get) if confs else "speculative"
        rows.append({
            "vtable": f"{v:08X}",
            "class": name,
            "parent_vtable": f"{p:08X}" if p is not None else "",
            "status": status,
            "ctor": ";".join(f"{a:08X}" for a in sorted(ctors.get(v, ()))),
            "dtor": ";".join(f"{a:08X}" for a in sorted(dtors.get(v, ()))),
            "provenance": prov,
            "confidence": conf,
            "note": "; ".join(notes).replace(",", " "),
        })
    return rows, vt, phase1


# ---------------------------------------------------------------- validation

def validate(rows, vt, phase1):
    by = {int(r["vtable"], 16): r for r in rows}
    ok = True
    # cycles
    cycles = 0
    for v in by:
        seen, cur = set(), v
        while cur is not None and by.get(cur) and by[cur]["parent_vtable"]:
            if cur in seen:
                cycles += 1
                print(f"CYCLE via {v:08X}")
                break
            seen.add(cur)
            cur = int(by[cur]["parent_vtable"], 16)
    # slot counts
    bad_slots = []
    for v, r in sorted(by.items()):
        if r["parent_vtable"]:
            p = int(r["parent_vtable"], 16)
            if vt[p]["n"] > vt[v]["n"]:
                bad_slots.append((v, p))
    for v, p in bad_slots:
        print(f"SLOTS {v:08X} ({vt[v]['n']}) < parent {p:08X} ({vt[p]['n']}) "
              f"[{by[v]['provenance']}/{by[v]['confidence']}]")
    # phase 1 agreement (vtables paired with exactly one name in the dumps)
    static_owner = defaultdict(list)
    for v, r in by.items():
        if r["class"] and re.search(r"nom (par init )?8C", r["note"]):
            static_owner[r["class"]].append(v)

    def runtime_name(v):
        """Name written at +0x00 by the constructor chain (static rule only:
        a structural name such as TObject is never written to m_name)."""
        seen = set()
        while v in by and v not in seen:
            seen.add(v)
            m = re.search(r"m_name ecrit (\S+)", by[v]["note"])
            if m:
                return m[1]
            if by[v]["class"] and re.search(r"nom (par init )?8C", by[v]["note"]):
                return by[v]["class"]
            if not by[v]["parent_vtable"] or by[v]["provenance"].startswith("heuristic"):
                return ""
            v = int(by[v]["parent_vtable"], 16)
        return ""

    agree, inherited, residual, other = 0, [], [], []
    for v, ns in sorted(phase1.items()):
        if len(ns) != 1:
            continue
        want = next(iter(ns))
        # a name by analysis (phase 11) is never written to m_name: compare as unnamed
        got = "" if "nom d'analyse" in by[v]["note"] else by[v]["class"]
        if got == want:
            agree += 1
        elif runtime_name(v) == want:
            inherited.append((v, want))
        elif not got and static_owner.get(want):
            residual.append((v, want))
        else:
            other.append((v, want, got))
    known = agree + len(inherited) + len(residual) + len(other)
    for v, want in inherited:
        print(f"DESACCORD {v:08X}: phase1={want}, statique=(aucun) ; nom herite a l'execution "
              f"(le ctor du parent ecrit {want})")
    for v, want in residual:
        where = " ".join(f"{w:08X}" for w in static_owner[want])
        print(f"DESACCORD {v:08X}: phase1={want}, statique=(aucun) ; nom residuel du heap "
              f"(le ctor de {v:08X} n'ecrit pas m_name ; {want} est pose par le ctor de {where})")
    for v, want, got in other:
        print(f"DESACCORD {v:08X}: phase1={want}, statique={got or '(aucun)'} ; inexplique")
    for v, ns in sorted((v, ns) for v, ns in phase1.items() if len(ns) > 1):
        el = sorted(n for n in ns if static_owner.get(n))
        print(f"VTABLE PARTAGEE {v:08X}: {len(ns)} noms en phase 1 (objets {by[v]['class'] or 'sans nom'} "
              f"nommes par l'appelant) ; {len(el)} de ces noms ont un ctor statique ailleurs")
    # hierarchy vs dumps: a freed object keeps the vtable of an ancestor
    # (destructor chain), so every stale vtable of classes.csv must be an
    # ancestor of the vtable paired with the class
    anc_ok, anc_ko = 0, []
    with (ROOT / "symbols" / "classes.csv").open() as f:
        for r in csv.DictReader(f):
            v = int(r["vtable"], 16)
            chain, cur = [], v
            while cur in by and cur not in chain:
                chain.append(cur)
                cur = int(by[cur]["parent_vtable"], 16) if by[cur]["parent_vtable"] else None
            for x in filter(None, r["stale_vtables"].split()):
                sv = int(x.split(":")[0], 16)
                if sv in chain:
                    anc_ok += 1
                else:
                    anc_ko.append((r["class"], v, sv))
    for c, v, sv in anc_ko:
        print(f"ANCETRE NON VU {c}: vtable {v:08X}, vtable perimee {sv:08X} absente de la chaine")
    dump_stats = check_dumps(by, vt, runtime_name)
    st = Counter(r["status"] for r in rows)
    named = sum(1 for r in rows if r["class"])
    named_static = sum(1 for r in rows if r["class"] and re.search(r"nom (par init )?8C", r["note"]))
    named_init = sum(1 for r in rows if r["class"] and "nom par init 8C" in r["note"])
    named_orphan = sum(1 for r in rows if "variable orpheline" in r["note"])
    named_struct = sum(1 for r in rows if r["class"] and r["provenance"] == "pso-gc")
    named_analysis = sum(1 for r in rows if "nom d'analyse" in r["note"])
    with_parent = sum(1 for r in rows if r["parent_vtable"])
    conf = Counter(r["confidence"] for r in rows)
    prov = Counter(r["provenance"] for r in rows)
    print()
    print(f"debuts de fonction     : {STATS.get('added_starts', '?')} ajoutes a ceux de Ghidra")
    print(f"vtables                : {len(rows)}")
    print(f"nommees                : {named} ({100 * named / len(rows):.1f} %), dont {named_static} "
          f"par la regle statique (dont {named_init} par une init appelee par le ctor, "
          f"{named_orphan} par variable de nom orpheline) et {named_struct} par identification "
          f"structurelle (pso-gc)")
    print(f"noms par analyse       : {named_analysis} (symbols/analysis-classes.csv ; "
          f"{STATS.get('analysis_ignored', 0)} lignes ignorees)")
    print(f"avec parent            : {with_parent} ({100 * with_parent / len(rows):.1f} %)")
    print(f"statuts                : " + ", ".join(f"{k}={st[k]}" for k in ("named", "unnamed", "root", "orphan")))
    print(f"parent ou racine/orph. : {len(rows)} (100 %)")
    print(f"provenances            : " + ", ".join(f"{k}={v}" for k, v in sorted(prov.items())))
    print(f"confiances             : " + ", ".join(f"{k}={v}" for k, v in sorted(conf.items())))
    ncert = sum(1 for r in rows if "nom confirme" in r["note"])
    pcert = sum(1 for r in rows if "parent=ctor-chain+dtor-chain" in r["note"]
                and "autres parents" not in r["note"] or "parent vu dans" in r["note"])
    print(f"noms certains          : {ncert} (ctor + objets des dumps)")
    print(f"parents certains       : {pcert} (ctor-chain et dtor-chain concordent)")
    unnamed = [r for r in rows if not r["class"]]
    inh = sum(1 for r in unnamed if "nom a l'execution" in r["note"])
    noctor = sum(1 for r in unnamed if not r["ctor"] and "ctor inline" not in r["note"])
    print(f"sans nom               : {len(unnamed)} dont {inh} dont les objets portent le nom d'un "
          f"ancetre ; {noctor} sans ctor trouve")
    ctors = {a for r in rows for a in r["ctor"].split(";") if a}
    dtors = [(int(r["vtable"], 16), int(a, 16)) for r in rows for a in r["dtor"].split(";") if a]
    in_slots = {x for v in vt for x in vt[v]["slots"]}
    print(f"ctor / dtor            : {len(ctors)} constructeurs ({sum(int(a, 16) in in_slots for a in ctors)} "
          f"presents dans une vtable), {len(dtors)} destructeurs "
          f"({sum(1 for v, a in dtors if vt[v]['slots'][0] == a)} au slot 0 de leur vtable)")
    print("racines                : " + " ".join(r["vtable"] for r in rows if r["status"] == "root"))
    print("orphelines             : " + " ".join(r["vtable"] for r in rows if r["status"] == "orphan"))
    offs = Counter(vt[v]["voff"] for v in vt)
    print("decalage du vptr       : " + ", ".join(f"+0x{o:X}={c}" for o, c in sorted(offs.items())))
    shared = Counter(r["class"] for r in rows if r["class"])
    sh = {n: c for n, c in shared.items() if c > 1}
    print(f"noms partages          : {len(sh)} noms sur {sum(sh.values())} vtables "
          + " ".join(f"{n}x{c}" for n, c in sorted(sh.items())))
    print(f"cycles                 : {cycles}")
    print(f"vtables perimees ph. 1 : {anc_ok}/{anc_ok + len(anc_ko)} sont des ancetres "
          f"(indice faible : pollue par les noms residuels)")
    print(f"violations n_slots     : {len(bad_slots)}")
    if dump_stats:
        n, live, inh, freed, unpred, unpred_tobj, bad = dump_stats
        print(f"objets des dumps       : {n} (vptr +0x18, nom +0x00) ; {live} vivants conformes "
              f"(dont {inh} par nom herite d'un ancetre), "
              f"{freed} liberes conformes (nom d'un descendant), {bad} non conformes, "
              f"{unpred} sans nom predit (dont {unpred_tobj} sur la vtable TObject)")
    rate = 100 * agree / known if known else 0
    rt = agree + len(inherited)
    print(f"accord phase 1 (nom)   : {agree}/{known} vtables a nom unique ({rate:.1f} %) ; "
          f"{len(inherited)} nom herite, {len(residual)} nom residuel, {len(other)} inexplique(s)")
    print(f"accord phase 1 (exec.) : {rt}/{known} ({100 * rt / known:.1f} %) en comparant le nom "
          f"que l'objet porte a l'execution")
    if cycles or rate < 95 or other:
        ok = False
    return ok


_DUMP_PAIRS = None


def dump_pairs(vt):
    """Counter of (vtable at +0x18, class-name string at +0x00) over every
    word of the RAM dumps that equals a vtable address (empty without dumps)."""
    global _DUMP_PAIRS
    if _DUMP_PAIRS is not None:
        return _DUMP_PAIRS
    _DUMP_PAIRS = Counter()
    try:
        import numpy as np
    except ImportError:
        return _DUMP_PAIRS
    dumps = sorted(p for p in DUMP_DIR.glob("*.bin") if p.stat().st_size == 0x1000000)
    keys = np.array(sorted(v for v in vt if vt[v]["voff"] == 0x18), dtype=np.uint32)
    strings = {}
    for p in dumps:
        w = np.fromfile(p, dtype="<u4")
        for i in np.nonzero(np.isin(w, keys))[0]:
            if i < 6:
                continue
            nptr = int(w[i - 6])
            if nptr not in strings:
                strings[nptr] = class_string(nptr)
            if strings[nptr]:
                _DUMP_PAIRS[(int(w[i]), strings[nptr])] += 1
    return _DUMP_PAIRS


def check_dumps(by, vt, runtime_name):
    """Objects of the RAM dumps: the name at +0x00 must be the name predicted
    for the vtable at +0x18 (nearest named ancestor), or, for a freed object
    whose vtable was reset by the destructor chain, the predicted name of one
    of its descendants."""
    pairs = dump_pairs(vt)
    if not pairs:
        return None
    pred = {v: runtime_name(v) for v in by}
    desc_names = defaultdict(set)   # vtable -> predicted names of its strict descendants
    for v in by:
        seen, cur = set(), by[v]["parent_vtable"]
        while cur and int(cur, 16) not in seen:
            a = int(cur, 16)
            seen.add(a)
            if pred[v]:
                desc_names[a].add(pred[v])
            cur = by[a]["parent_vtable"] if a in by else ""
    n = live = inherited = freed = unpred = unpred_tobj = 0
    bad = Counter()
    for (v, name), c in sorted(pairs.items()):
        n += c
        if pred[v] and name == pred[v]:
            live += c
            inherited += c * (not re.search(r"nom (par init )?8C", by[v]["note"]))
        elif name in desc_names[v]:
            freed += c
        elif not pred[v]:
            unpred += c
            unpred_tobj += c * (v == TOBJECT_VT)
        else:
            bad[(v, name, pred[v])] += c
    for (v, name, want), c in bad.most_common(15):
        print(f"DUMP NON CONFORME vtable {v:08X}: nom observe {name}, predit {want} ({c} objets)")
    return n, live, inherited, freed, unpred, unpred_tobj, sum(bad.values())


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--validate", action="store_true")
    a = ap.parse_args()
    rows, vt, phase1 = build()
    out = ROOT / "symbols" / "class-hierarchy.csv"
    with out.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {out.relative_to(ROOT)} ({len(rows)} vtables)")
    if a.validate and not validate(rows, vt, phase1):
        sys.exit(1)


if __name__ == "__main__":
    main()
