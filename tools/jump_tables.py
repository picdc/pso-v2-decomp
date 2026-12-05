#!/usr/bin/env python3
"""Jump tables of the indirect jumps of game_text and sdk_text -> symbols/jump-tables.csv (phase 113,
docs/217; sdk_text since phase 114, docs/218).

Read from the image only (build/baserom.bin, base 8C000000), deterministic. Applied by
tools/ghidra/ApplyJumpTables.java (tools/rebuild.sh, after the auto-analysis): the auto-analysis
does not recover these tables ("Could not recover jumptable ... Too many branches"), reads the jump
as a call and stops the function body there.

Shapes (docs/45 P7.1, P1.22):
  word  mwshc: `mova T,r0 ; mov.l @(r0,rI),rJ ; jmp @rJ`, table of absolute 32-bit addresses at T
        (4-aligned, right after the delay slot), rI = index * 4 (`shll2`).
  half  SHC: `mova T,r0 ; mov.w @(r0,rI),rJ ; braf rJ`, table of signed 16-bit offsets from the
        braf + 4, rI = index * 2 (`shll` or `add rI,rI`).
  byte  SHC: same with `mov.b`, rI = index (none in this image; kept for completeness).
  word, table loaded by a literal (phase 117, docs/221 §4): `mov.l @(disp,PC),rT ; mov.l @(r0,rT),rJ ;
        jmp @rJ`, r0 = index * 4 (a byte offset: Metrowerks runtime `_quick_mvn` 8C12C250, copy of
        n bytes by an unrolled sequence). Written only with a bound read in the code, and only when
        every target lies between the jump and the table (the cases follow the jump, the table follows
        the cases): a table of function pointers (ask_dispatch 8C1F5C28, docs/220 §3) never does.
        `_quick_evn_mvn` / `_quick_odd_mvn` (8C12C1AC, 8C12C1B8) share one such table, without a bound
        and with their cases before the jumps: not written (indirect tail calls, docs/221 §4).
Text scanned: the game_text block and the sdk_text blocks of symbols/memory-map.csv (the sdk_text
blocks are split by the carved data words `sdk_text_varN`). Phase 114: the SDK has 25 `half` tables
(SHC libraries), no `word` and no `byte` table; its other `braf` are data words.
The `mova` must be at most MAX_BACK instructions before the jump, in straight-line code, and r0 not
written in between.

Bound of the index: read in the code (column `bound` = `code`). The paths that reach the table read
are collected backwards (fall-through, returns from calls, and the bt/bf/bra of the text whose
target is on the path; pool words and branches with an invalid delay slot are not sources), then
each path is simulated forwards: constants (`mov #imm`, PC-relative literals), copies, `add #imm`,
`add`/`sub` of a constant register and shifts (`shll`, `shll2`, `add rI,rI`) are followed; the
comparisons with a constant (`cmp/gt`, `cmp/ge`, `cmp/hi`, `cmp/hs`, `cmp/pz`, `cmp/pl`) whose
branch direction is known on the path bound the value; `extu.b`/`extu.w` give 0..255/0..65535. A
path stops once the index is bounded on both sides; the index range is the union over the paths
(unknown if one path leaves it unbounded). When the code gives no bound (`bound` = `scan`), the
table is read from its start up to the first word that is not a plausible case, or the lowest case
(the cases follow the table); such rows are `probable`. In this image every table has a bound read
in the code, equal to the scan.

Guards (a row is written only when all hold; --check re-verifies them):
  - the jump, its delay slot and the dispatch sequence decode as valid SH-4 instructions; the delay
    slot is not itself a branch;
  - every target is in the scanned text (game_text or sdk_text), 2-aligned, outside the table, and
    decodes linearly (valid opcodes, no zero word, not into the table) up to an unconditional end and
    its delay slot;
  - `word`: table 4-aligned; `code` bound: 1 <= entries <= MAX_ENTRIES.
Columns: jump,table,format,entries,low,bound,targets,provenance,confidence,note
  jump     address of the jmp/braf;  table  address of entry 0 (the `mova` target)
  entries  number of table entries read (index low .. low+entries-1, at table + index * width)
  low      lowest index allowed by the code (entries below are not cases; 0 for `scan`)
  targets  case addresses in table order (duplicates kept), separated by spaces
Sorted by jump address.

Usage: tools/jump_tables.py           write symbols/jump-tables.csv, print stats
       tools/jump_tables.py --check   regenerate in memory and compare with the CSV, re-verify every
                                      row on the image (exit 1 on error)
       tools/jump_tables.py --list    print the rows (same as the CSV) on stdout
"""
import csv
import io
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from function_bounds import valid_op, is_end  # noqa: E402  (same opcode table as the bounds)

B = 0x8C000000
OUT = ROOT / "symbols" / "jump-tables.csv"
FIELDS = ["jump", "table", "format", "entries", "low", "bound", "targets", "provenance", "confidence",
          "note"]
MAX_BACK = 6          # instructions between the mova and the jump
MAX_ENTRIES = 1024    # bound read in the code
MAX_SCAN = 256        # table read without a bound
WALK_STEPS = 64       # instructions walked back per path
WALK_PATHS = 64       # paths explored per jump
WIDTH = {"word": 4, "half": 2, "byte": 1}


TEXT_BLOCKS = ("game_text", "sdk_text")


def text_ranges():
    """Blocks of symbols/memory-map.csv scanned for jumps (game_text, then the sdk_text pieces)."""
    with (ROOT / "symbols" / "memory-map.csv").open() as f:
        return [(int(r["start"], 16), int(r["end"], 16)) for r in csv.DictReader(f)
                if r["name"] in TEXT_BLOCKS]


RANGES = text_ranges()
rom = (ROOT / "build" / "baserom.bin").read_bytes()


def in_text(a):
    return any(lo <= a < hi for lo, hi in RANGES)


def u16(a):
    return struct.unpack_from("<H", rom, a - B)[0]


def u32(a):
    return struct.unpack_from("<I", rom, a - B)[0]


def s16(a):
    return struct.unpack_from("<h", rom, a - B)[0]


def s8(a):
    return struct.unpack_from("<b", rom, a - B)[0]


def rn(op):
    return (op >> 8) & 0xF


def rm(op):
    return (op >> 4) & 0xF


def simm8(op):
    v = op & 0xFF
    return v - 0x100 if v & 0x80 else v


# ---------------------------------------------------------------------------------- decoding
def cond_branch(op):
    """'bt'/'bf'/'bt.s'/'bf.s' or None."""
    return {0x89: "bt", 0x8B: "bf", 0x8D: "bt.s", 0x8F: "bf.s"}.get(op >> 8)


def cond_target(pc, op):
    return pc + 4 + simm8(op) * 2


def bra_target(pc, op):
    d = op & 0xFFF
    return pc + 4 + (d - 0x1000 if d & 0x800 else d) * 2


def is_bra(op):
    return op >> 12 == 0xA


def is_call(op):
    """bsr, bsrf, jsr."""
    return op >> 12 == 0xB or op & 0xF0FF in (0x0003, 0x400B)


def delayed_uncond(op):
    """bra, braf, jmp, rts, rte: no fall-through after the delay slot."""
    return is_end(op)


def t_writer(op):
    """Instructions that write the T bit (cmp, tst, shifts, dt, div, addc..., ldc sr...)."""
    if op >> 12 == 0x3 and op & 0xF in (0, 2, 3, 4, 6, 7, 0xA, 0xB, 0xE, 0xF):
        return True
    if op >> 12 == 0x2 and op & 0xF in (7, 8, 0xC):        # div0s, tst, cmp/str
        return True
    if op >> 8 in (0x88, 0xC8):                            # cmp/eq #imm, tst #imm
        return True
    if op & 0xF0FF in (0x4000, 0x4001, 0x4004, 0x4005, 0x4010, 0x4011, 0x4015, 0x4020, 0x4021,
                       0x4024, 0x4025, 0x4007, 0x400E, 0x4017, 0x401B):
        return True
    if op in (0x0008, 0x0018, 0x0019, 0x0028, 0x002B):     # clrt, sett, div0u, clrmac.., rte
        return True
    if op >> 12 == 0xF and op & 0xF in (4, 5):             # fcmp/eq, fcmp/gt
        return True
    return False


def writes(op, r):
    """True when op may write general register r (conservative: unknown forms count as writes)."""
    h = op >> 12
    n, m = rn(op), rm(op)
    lo = op & 0xF
    lb = op & 0xFF
    if h in (0x5, 0x6, 0x7, 0x9, 0xD, 0xE):            # loads, moves, add #imm, literals, mov #imm
        return n == r or (h == 0x6 and lo in (4, 5, 6) and m == r)   # mov.x @rm+,rn: rm too
    if h == 0x3:                                        # cmp/xx, dmul: no register written
        return lo not in (0, 2, 3, 5, 6, 7, 0xD) and n == r
    if h == 0x2:
        if lo in (4, 5, 6):                             # mov.x rm,@-rn
            return n == r
        return lo in (9, 0xA, 0xB, 0xD) and n == r      # and, xor, or, xtrct
    if h == 0x4:
        if lb in (0x11, 0x15, 0x0A, 0x1A, 0x2A, 0x5A, 0x6A, 0x0E, 0x1E, 0x2E, 0x3E, 0x4E, 0xFA,
                  0x0B, 0x2B, 0x1B):                    # cmp/pz, cmp/pl, lds, ldc, jsr, jmp, tas.b
            return False
        return n == r or (lo == 0xF and m == r)         # shifts, dt, @-rn / @rn+ forms, mac.w
    if h == 0x0:
        if op in (0x0008, 0x0009, 0x000B, 0x0018, 0x0019, 0x001B, 0x002B, 0x0028, 0x0038, 0x0048,
                  0x0058):
            return False
        if lo in (3, 4, 5, 6, 7):                       # bsrf/braf/pref.., mov.x rm,@(r0,rn), mul.l
            return False
        if lo == 0xF:                                   # mac.l @rm+,@rn+
            return n == r or m == r
        return n == r                                   # stc, sts, movt, mov.x @(r0,rm),rn
    if h == 0x8:
        return ((op >> 8) & 0xF) in (4, 5) and r == 0   # mov.b/w @(disp,rm),r0
    if h == 0xC:
        return ((op >> 8) & 0xF) in (4, 5, 6, 7, 9, 0xA, 0xB) and r == 0
    if h == 0x1:
        return False
    if h == 0xF:
        if lo == 9:                                     # fmov @rm+,frn
            return m == r
        if lo == 0xB:                                   # fmov frm,@-rn
            return n == r
        return False
    if h in (0xA, 0xB):
        return False
    return True


def decodes_to_end(t, forbidden):
    """Linear decode from t up to an unconditional end + delay slot: valid opcodes, no zero word,
    nothing inside `forbidden` (lo, hi). Returns None when fine, else the reason."""
    a = t
    while a < t + 0x1000:
        if forbidden[0] <= a < forbidden[1]:
            return "entre dans la table"
        if not in_text(a):
            return "sort du texte"
        op = u16(a)
        if op == 0:
            return "mot nul"
        if not valid_op(op):
            return "opcode indefini %04X" % op
        if is_end(op):
            d = u16(a + 2)
            if forbidden[0] <= a + 2 < forbidden[1]:
                return "delai dans la table"
            return None if d and valid_op(d) and not is_end(d) and not cond_branch(d) else "delai invalide"
        a += 2
    return "pas de fin en 4 Kio"


# ------------------------------------------------------------------------- branch predecessors
def branch_sources():
    """{target: [source]} of every bt/bf/bt.s/bf.s/bra of the scanned text (2-aligned sweep)."""
    src = defaultdict(list)
    for lo, hi in RANGES:
        for pc in range(lo, hi, 2):
            op = u16(pc)
            if pc % 4 == 0 and u16(pc + 2) >> 8 == 0x8C:
                continue                # low half of a pointer of a literal pool (8C......)
            if (cond_branch(op) in ("bt.s", "bf.s") or is_bra(op)) and not (
                    valid_op(u16(pc + 2)) and u16(pc + 2) and not is_end(u16(pc + 2))
                    and not cond_branch(u16(pc + 2))):
                continue                # invalid delay slot: not code
            if cond_branch(op):
                src[cond_target(pc, op)].append(pc)
            elif is_bra(op):
                src[bra_target(pc, op)].append(pc)
    return src


SOURCES = branch_sources()


def predecessors(cur):
    """Sequences of instructions executed just before cur, newest first: [(addr, T)] where T is the
    value of the T bit implied by a conditional branch (None for other instructions)."""
    out = []
    p = cur - 2
    if in_text(p):
        op = u16(p)
        op2 = u16(p - 2) if in_text(p - 2) else 0
        if op and valid_op(op):
            if delayed_uncond(op2):
                pass                    # p is the delay slot of bra/jmp/rts: no fall-through
            elif is_call(op2):
                out.append([(p, None), (p - 2, None)])      # return from a call (delay slot first)
            elif cond_branch(op2) in ("bt.s", "bf.s"):
                out.append([(p, None), (p - 2, cond_branch(op2) == "bf.s")])
            elif delayed_uncond(op) or is_call(op):
                pass
            elif cond_branch(op) in ("bt", "bf"):
                out.append([(p, cond_branch(op) == "bf")])
            elif cond_branch(op):
                pass                    # cur is the delay slot of a bt.s/bf.s: not a block start
            else:
                out.append([(p, None)])
    for b in SOURCES.get(cur, ()):
        op = u16(b)
        c = cond_branch(op)
        if c in ("bt", "bf"):
            out.append([(b, c == "bt")])
        elif c in ("bt.s", "bf.s"):
            out.append([(b + 2, None), (b, c == "bt.s")])
        elif is_bra(op):
            out.append([(b + 2, None), (b, None)])
    return out


class Sim:
    """Forward simulation of one path (oldest instruction first). Register values: ('c', v) a
    constant, ('a', sym, s, o) the affine value s * sym + o of a symbol, the symbols being the
    registers at the start of the path or values the path computes without knowing them (loads,
    call results, extu/exts...). The comparisons followed by a branch of known direction bound the
    symbols (only with scale 1 against a constant)."""

    def __init__(self):
        self.nsym = 0
        self.reg = [self.fresh(True) for _ in range(16)]
        self.bounds = {}
        self.T = None

    def fresh(self, initial=False, lo=None, hi=None):
        self.nsym += 1
        sym = (self.nsym, initial)
        if lo is not None or hi is not None:
            self.bounds[sym] = [lo, hi]
        return ("a", sym, 1, 0)

    def bound(self, sym, lo, hi):
        b = self.bounds.setdefault(sym, [None, None])
        if lo is not None:
            b[0] = lo if b[0] is None else max(b[0], lo)
        if hi is not None:
            b[1] = hi if b[1] is None else min(b[1], hi)

    def constrain(self, kind, x, y, t):
        """T = (x REL y) is t. Bound the symbol of an affine side of scale 1 against a constant."""
        if kind in ("pz", "pl"):
            if x[0] != "a" or x[2] != 1:
                return
            sym, o = x[1], x[3]
            k = 0 if kind == "pz" else 1                 # x >= k
            self.bound(sym, k - o, None) if t else self.bound(sym, None, k - 1 - o)
            return
        if kind == "eq":
            return
        flip = {"gt": "lt", "ge": "le", "hi": "lo", "hs": "ls"}
        if x[0] == "c" and y[0] == "a":
            x, y, kind = y, x, flip[kind]
        if x[0] != "a" or y[0] != "c" or x[2] != 1:
            return
        sym, o, c = x[1], x[3], y[1]
        if kind in ("hi", "hs", "lo", "ls"):
            if c < 0:
                return
            # unsigned: only the forms that give 0 <= x+o <= k
            if (kind == "hi" and not t) or (kind == "ls" and t):
                self.bound(sym, -o, c - o)
            elif (kind == "hs" and not t) or (kind == "lo" and t):
                self.bound(sym, -o, c - 1 - o)
            elif (kind == "hs" and t) or (kind == "lo" and not t):
                # x+o >=u c: a lower bound once an unsigned upper bound has made x+o non-negative
                self.bound(sym, c - o, None)
            elif (kind == "hi" and t) or (kind == "ls" and not t):
                self.bound(sym, c + 1 - o, None)
            return
        if not t:
            kind = {"gt": "le", "ge": "lt", "lt": "ge", "le": "gt"}[kind]
        if kind == "gt":
            self.bound(sym, c + 1 - o, None)
        elif kind == "ge":
            self.bound(sym, c - o, None)
        elif kind == "lt":
            self.bound(sym, None, c - 1 - o)
        elif kind == "le":
            self.bound(sym, None, c - o)

    def step(self, a, t):
        op = u16(a)
        R = self.reg
        h, n, m, lo, lb = op >> 12, rn(op), rm(op), op & 0xF, op & 0xFF
        if t is not None:                                # conditional branch, direction known
            if self.T is not None:
                self.constrain(self.T[0], self.T[1], self.T[2], t)
            return
        if cond_branch(op) or is_bra(op):
            return
        if is_call(op):
            for r in range(8):
                R[r] = self.fresh()
            self.T = None
            return
        if t_writer(op):
            if h == 0x3 and lo in (2, 3, 6, 7):
                self.T = ({2: "hs", 3: "ge", 6: "hi", 7: "gt"}[lo], R[n], R[m])
            elif h == 0x4 and lb in (0x11, 0x15):
                self.T = ("pz" if lb == 0x11 else "pl", R[n], None)
            else:
                self.T = None
        v = None
        if h == 0xE:
            v = ("c", simm8(op))
        elif h == 0x9:
            v = ("c", s16(a + 4 + (op & 0xFF) * 2))
        elif h == 0xD:
            w = u32((a & ~3) + 4 + (op & 0xFF) * 4)
            v = ("c", w - (1 << 32) if w & 0x80000000 else w)
        elif op >> 8 == 0xC7:
            R[0] = ("c", (a & ~3) + 4 + (op & 0xFF) * 4)
            return
        elif h == 0x6 and lo == 3:
            v = R[m]
        elif h == 0x6 and lo in (0xC, 0xD):              # extu.b / extu.w
            x = R[m]
            v = ("c", x[1] & (0xFF if lo == 0xC else 0xFFFF)) if x[0] == "c" else \
                self.fresh(lo=0, hi=0xFF if lo == 0xC else 0xFFFF)
        elif h == 0x7:
            x = R[n]
            v = ("c", x[1] + simm8(op)) if x[0] == "c" else ("a", x[1], x[2], x[3] + simm8(op))
        elif h == 0x3 and lo in (0x8, 0xC):              # sub / add rm,rn
            x, y = R[n], R[m]
            sg = -1 if lo == 0x8 else 1
            if m == n and lo == 0xC:
                v = ("c", 2 * x[1]) if x[0] == "c" else ("a", x[1], 2 * x[2], 2 * x[3])
            elif y[0] == "c":
                v = ("c", x[1] + sg * y[1]) if x[0] == "c" else ("a", x[1], x[2], x[3] + sg * y[1])
            elif x[0] == "c" and sg == 1:
                v = ("a", y[1], y[2], y[3] + x[1])
        elif h == 0x4 and lb in (0x00, 0x20, 0x08, 0x18, 0x28):
            k = {0x00: 2, 0x20: 2, 0x08: 4, 0x18: 256, 0x28: 65536}[lb]
            x = R[n]
            v = ("c", x[1] * k) if x[0] == "c" else ("a", x[1], x[2] * k, x[3] * k)
        if v is not None:
            R[n] = v
            return
        if h == 0x3 and lo in (0x8, 0xC):
            # sum with a register not known on this path yet: a longer path may resolve it
            R[n] = self.fresh(initial=True)
            return
        for r in range(16):
            if writes(op, r):
                R[r] = self.fresh()


def index_range(load, reg):
    """(lo, hi) of the byte offset read by the table load at `load` from register reg: union over the
    paths that reach it (backward DFS, then forward simulation of each path), or None."""
    budget = [WALK_PATHS]
    results = []

    def evaluate(path):
        sim = Sim()
        for a, t in reversed(path):
            sim.step(a, t)
        x = sim.reg[reg]
        if x[0] == "c":
            return "done", (x[1], x[1])
        sym, s, o = x[1], x[2], x[3]
        b = sim.bounds.get(sym, [None, None])
        if s > 0 and b[0] is not None and b[1] is not None:
            return "done", (s * b[0] + o, s * b[1] + o)
        return ("more" if sym[1] else "stuck"), None

    def dfs(cur, path, seen):
        if budget[0] <= 0:
            results.append(None)
            return
        budget[0] -= 1
        state, r = evaluate(path)
        if state == "done":
            results.append(r)
            return
        if state == "stuck" or len(path) >= WALK_STEPS:
            results.append(None)
            return
        preds = predecessors(cur)
        if not preds:
            results.append(None)
            return
        for seq in preds:
            if seq[-1][0] in seen:
                results.append(None)
                continue
            dfs(seq[-1][0], path + seq, seen | {a for a, _ in seq})

    dfs(load, [], frozenset({load}))
    if not results or None in results:
        return None
    return min(r[0] for r in results), max(r[1] for r in results)


# ------------------------------------------------------------------------------- recognition
def dispatch(pc):
    """(format, table, load_pc, index_reg) of the switch jump at pc, or None."""
    op = u16(pc)
    if op & 0xF0FF == 0x402B:
        kind = "jmp"
    elif op & 0xF0FF == 0x0023:
        kind = "braf"
    else:
        return None
    j = rn(op)
    d = u16(pc + 2)
    if not (d and valid_op(d)) or is_end(d) or cond_branch(d) or is_call(d) or is_bra(d):
        return None
    load = fmt = idx = None
    lit_ok = True
    a = pc - 2
    for _ in range(MAX_BACK):
        o = u16(a)
        if not valid_op(o) or cond_branch(o) or is_bra(o) or is_end(o) or is_call(o):
            return None
        if load is None:
            if o & 0xF00F in (0x000C, 0x000D, 0x000E) and rn(o) == j:
                fmt = {0xE: "word", 0xD: "half", 0xC: "byte"}[o & 0xF]
                if (kind == "jmp") != (fmt == "word"):
                    return None
                load, idx = a, rm(o)
            elif writes(o, j):
                return None
        else:
            if o >> 8 == 0xC7:
                if idx == 0:
                    return None
                return fmt, (a & ~3) + 4 + (o & 0xFF) * 4, load, idx
            # phase 117: the table base comes from a literal, the index is r0 (byte offset); the
            # literal is the first write of the base register met going back
            if fmt == "word" and lit_ok and idx != 0 and o >> 12 == 0xD and rn(o) == idx:
                return "word-lit", u32((a & ~3) + 4 + (o & 0xFF) * 4), load, 0
            if idx != 0 and writes(o, idx):
                lit_ok = False
            if writes(o, 0):
                return None
        a -= 2
    return None


def target_of(fmt, pc, table, i):
    w = WIDTH[fmt]
    a = table + i * w
    if fmt == "word":
        return u32(a)
    return pc + 4 + (s16(a) if fmt == "half" else s8(a))


def plausible(t, table_span):
    return in_text(t) and t % 2 == 0 and not (table_span[0] <= t < table_span[1])


def read_table(pc):
    """Row dict for the jump at pc, or (None, reason)."""
    r = dispatch(pc)
    if r is None:
        return None, None
    fmt, table, load, idx = r
    lit = fmt == "word-lit"
    if lit:
        fmt = "word"
    w = WIDTH[fmt]
    if fmt == "word" and table % 4:
        return None, "table non alignee"
    if lit and not (in_text(table) and table > pc):
        return None, "table par literal hors du texte ou avant le saut"
    rng = index_range(load, idx)
    lo, hi = rng if rng else (None, None)
    if lo is not None and lo <= hi and lo % w == 0 and hi % w == 0 \
            and 0 <= lo and (hi - lo) // w + 1 <= MAX_ENTRIES:
        low, n, bound = lo // w, (hi - lo) // w + 1, "code"
        idxs = range(low, low + n)
    elif lit:
        return None, "table par literal sans borne lue dans le code"
    else:
        bound, low = "scan", 0
        idxs, lowest = [], None
        i = 0
        while i < MAX_SCAN:
            a = table + i * w
            if lowest is not None and a >= lowest:
                break
            t = target_of(fmt, pc, table, i)
            if not plausible(t, (table, a + w)) or decodes_to_end(t, (table, a + w)):
                break
            idxs.append(i)
            lowest = t if lowest is None or t < lowest else lowest
            i += 1
        n = len(idxs)
        if n == 0:
            return None, "table vide"
    span = (table + low * w, table + (low + n) * w)
    targets = [target_of(fmt, pc, table, i) for i in idxs]
    for t in targets:
        if lit and not pc + 4 <= t < table:
            return None, "table par literal : cible %08X hors de l'intervalle saut-table" % t
        if not plausible(t, span):
            return None, "cible %08X hors du texte, impaire ou dans la table" % t
        why = decodes_to_end(t, span)
        if why:
            return None, "cible %08X : %s" % (t, why)
    return {
        "jump": "%08X" % pc, "table": "%08X" % table, "format": fmt, "entries": str(n),
        "low": str(low), "bound": bound,
        "targets": " ".join("%08X" % t for t in targets),
        "provenance": "image", "confidence": "certain" if bound == "code" else "probable",
        "note": "%s %d cas distincts%s" % (
            "literal+mov.l+jmp" if lit else
            {"word": "mova+mov.l+jmp", "half": "mova+mov.w+braf", "byte": "mova+mov.b+braf"}[fmt],
            len(set(targets)), "" if bound == "code" else " borne non lue: table lue jusqu'au premier cas"),
    }, None


def scan():
    rows, rejected = [], []
    for lo, hi in RANGES:
        for pc in range(lo, hi, 2):
            op = u16(pc)
            if op & 0xF0FF not in (0x402B, 0x0023):
                continue
            row, why = read_table(pc)
            if row:
                rows.append(row)
            elif why:
                rejected.append((pc, why))
    return rows, rejected


def to_csv(rows):
    f = io.StringIO()
    w = csv.DictWriter(f, fieldnames=FIELDS, lineterminator="\n")
    w.writeheader()
    for r in rows:
        w.writerow(r)
    return f.getvalue()


def stats(rows, rejected):
    c = Counter((r["format"], r["bound"]) for r in rows)
    print("jump_tables: %d tables (%s), %d targets; %d rejected" % (
        len(rows), ", ".join("%s/%s %d" % (k[0], k[1], v) for k, v in sorted(c.items())),
        sum(len(r["targets"].split()) for r in rows), len(rejected)))
    for pc, why in rejected:
        print("  rejet %08X : %s" % (pc, why))


def main():
    rows, rejected = scan()
    text = to_csv(rows)
    if "--list" in sys.argv:
        sys.stdout.write(text)
        return 0
    if "--check" in sys.argv:
        errors = 0
        if not OUT.exists() or OUT.read_text() != text:
            print("jump_tables --check: %s differs from the image (run tools/jump_tables.py)" % OUT)
            errors += 1
        with OUT.open() as f:
            for r in csv.DictReader(f):
                pc = int(r["jump"], 16)
                got, why = read_table(pc)
                if got != r:
                    print("jump_tables --check: %s not re-read from the image (%s)" % (r["jump"], why))
                    errors += 1
        stats(rows, rejected)
        print("jump_tables --check: %s" % ("OK" if not errors else "%d error(s)" % errors))
        return 1 if errors else 0
    OUT.write_text(text)
    stats(rows, rejected)
    return 0


if __name__ == "__main__":
    sys.exit(main())
