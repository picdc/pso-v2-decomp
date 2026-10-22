"""Register-level dataflow over the SH-4 code of every function (phase 7, signatures).

For each function: integer / float parameter registers read before being written (on any path,
calls modelled with the parameter registers of their callee, iterated to a fixed point), stack
arguments, the use made of each parameter (dereference, extension, comparison, passed to a callee),
the origin of r0 / fr0 at each return, and, at each call site, the arguments set by the caller and
the use the caller makes of the returned r0 / fr0.
"""
import bisect
import csv
import os
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sh4dec import decode, BASE  # noqa: E402

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
CAP = 10
SUBSP = [True]      # phase 38 (docs/137 Z1): `sub rK,r15` with a known rK keeps r15 known
INTOPS = {'shll', 'shlr', 'rotl', 'rotr', 'shll2', 'shlr2', 'shll8', 'shlr8', 'shll16', 'shlr16', 'shal', 'shar',
          'rotcl', 'rotcr', 'dt', 'shad', 'shld', 'mul.l', 'mulw', 'dmul', 'and', 'or', 'xor', 'not', 'neg',
          'extu.b', 'extu.w', 'exts.b', 'exts.w', 'swap.b', 'swap.w', 'div1', 'div0s', 'lds fpul'}


def load_funcs():
    funcs = {}
    for r in csv.DictReader(open(os.path.join(ROOT, 'symbols', 'functions.csv'))):
        funcs[int(r['address'], 16)] = r
    return funcs


class FuncInfo:
    def __init__(self, start):
        self.start = start
        self.iread = set()          # int param regs read (4..7)
        self.fread = set()          # float param regs read (4..11)
        self.stack = set()          # incoming stack offsets read
        self.flags = set()
        self.ptr = defaultdict(set)
        self.ext = defaultdict(set)
        self.cmp = defaultdict(set)
        self.passed = defaultdict(set)   # k -> [(target, reg)]
        self.fpassed = defaultdict(set)
        self.stored = defaultdict(set)   # k -> widths of stores of the value
        self.tofloat = set()
        self.intuse = defaultdict(set)
        self.rts_r0 = set()            # list of origin sets at rts
        self.rts_fr0 = set()
        self.rts_fresh = set()
        self.rts_ffresh = set()     # phase 32 (docs/125 X1): fr0 written and not read since, at each rts
        self.calls = {}             # (pc, target, {reg: origins}, {freg: origins})
        self.ret_use = set()           # (target, pc, kind, detail) uses of a callee's r0
        self.fret_use = set()
        self.indirect_live = set()
        self.steps = 0
        self.r0_this = False
        self.stacknarrow = defaultdict(set)   # stack parameter k (8..) -> widths of its direct loads
        self.switches = 0           # phase 23: jump tables followed (mova + jmp)


class Analyzer:
    def __init__(self, rom, funcs):
        self.rom = rom
        self.funcs = funcs
        self.starts = sorted(funcs)
        self.params = {}            # start -> (set int regs, set float regs) from previous iteration
        self.cache = {}

    def decode(self, pc, sz):
        k = (pc, sz)
        d = self.cache.get(k)
        if d is None:
            d = decode(self.rom, pc, sz)
            self.cache[k] = d
        return d

    def extent(self, a):
        i = bisect.bisect_right(self.starts, a)
        nxt = self.starts[i] if i < len(self.starts) else a + 0x1000
        return min(nxt - a, 0x10000)

    def analyze(self, start):
        fi = FuncInfo(start)
        init_g = [frozenset(['U'])] * 16
        for k in (4, 5, 6, 7):
            init_g[k] = frozenset([('P', k, 0)])
        init_g[15] = frozenset([('S', 0)])
        init_g = init_g + [frozenset(), frozenset([False])]   # g[16]: stack slots; g[17]: r0 written and not read since
        init_f = [frozenset(['U'])] * 16
        for k in range(4, 12):
            init_f[k] = frozenset([('F', k)])
        init_f = init_f + [frozenset([False])]   # f[16]: fr0 written and not read since (phase 32)
        states = {}
        work = [(start, tuple(init_g), tuple(init_f), False)]
        end_lim = start + self.extent(start)
        while work:
            pc, g, f, sz = work.pop()
            key = (pc, sz)
            old = states.get(key)
            if old is not None:
                ng = tuple(self._merge(a, b) for a, b in zip(old[0][:16], g[:16])) + (self._mmerge(old[0][16], g[16]), old[0][17] | g[17])
                nf = tuple(self._merge(a, b) for a, b in zip(old[1], f))
                if ng == old[0] and nf == old[1]:
                    continue
                g, f = ng, nf
            states[key] = (g, f)
            fi.steps += 1
            if fi.steps > 40000:
                fi.flags.add('timeout')
                break
            succ = self._block(fi, pc, list(g), list(f), sz, end_lim)
            work.extend(succ)
        return fi

    def _mmerge(self, a, b):
        if a == b:
            return a
        da = {o: (k, v) for (o, k, v) in a}
        db = {o: (k, v) for (o, k, v) in b}
        out = []
        for o in set(da) & set(db):
            if da[o][0] != db[o][0]:
                continue
            out.append((o, da[o][0], self._merge(da[o][1], db[o][1])))
        return frozenset(out)

    @staticmethod
    def _merge(a, b):
        if a == b:
            return a
        u = a | b
        ks = [x for x in u if isinstance(x, tuple) and x[0] in ('K', 'S')]
        if ks and ('L' in u or len(ks) > 3):
            u = frozenset([x for x in u if x not in ks] + ['L'])
        ps = [x for x in u if isinstance(x, tuple) and x[0] == 'P' and x[2] not in (0, None)]
        if ps and any(isinstance(x, tuple) and x[0] == 'P' and x[2] is None for x in u):
            u = frozenset([x for x in u if x not in ps] + [('P', p[1], None) for p in ps])
        elif len(ps) > 3:
            u = frozenset([x for x in u if x not in ps] + [('P', p[1], None) for p in ps])
        if len(u) > CAP:
            keep = set()
            for x in u:
                if isinstance(x, tuple) and x[0] == 'P':
                    keep.add(('P', x[1], None if x[2] != 0 else 0))
                elif isinstance(x, tuple) and x[0] in ('F', 'C', 'FC'):
                    keep.add(x)
            keep.add('L')
            u = frozenset(keep)
        return u

    # ------------------------------------------------------------------------------------------
    def _block(self, fi, pc, g, f, sz, end_lim):
        """Run from pc until a branch; return successor states."""
        n = 0
        while True:
            n += 1
            if n > 4000:
                fi.flags.add('runaway')
                return []
            ins = self.decode(pc, sz)
            if ins is None:
                fi.flags.add('badpc')
                return []
            if ins.mn.startswith('unk'):
                fi.flags.add('unknown-insn')
                return []
            if ins.br is None:
                sz = self._exec(fi, ins, g, f, sz)
                pc += 2
                continue
            # branch
            if ins.br == 'cond':
                if ins.delayed:
                    slot = self.decode(pc + 2, sz)
                    if slot is None or slot.br:
                        fi.flags.add('badslot')
                        return []
                    sz = self._exec(fi, slot, g, f, sz)
                    fall = pc + 4
                else:
                    fall = pc + 2
                self._exec_reads_only(fi, ins, g, f)
                out = [(fall, tuple(g), tuple(f), sz)]
                out.append((ins.target, tuple(g), tuple(f), sz))
                return out
            # delayed unconditional: evaluate the register operand before the slot
            tgt_origins = g[ins.rd[0]] if ins.rd else None
            self._exec_reads_only(fi, ins, g, f)
            slot = self.decode(pc + 2, sz)
            if slot is None or slot.br:
                fi.flags.add('badslot')
                return []
            sz = self._exec(fi, slot, g, f, sz)
            if ins.br == 'ret':
                fi.rts_r0.add(g[0])
                fi.rts_fresh.add((g[0], g[17]))
                fi.rts_fr0.add(f[0])
                fi.rts_ffresh.add(f[16])
                return []
            if ins.br == 'bra':
                t = ins.target
                if t in self.funcs and t != fi.start:
                    self._call(fi, pc, t, g, f, tail=True)
                    return []
                return [(t, tuple(g), tuple(f), sz)]
            if ins.br in ('call', 'callr'):
                t = None
                if ins.mn == 'bsr':
                    t = ins.target
                elif ins.br == 'call' and tgt_origins and len(tgt_origins) == 1:
                    o = next(iter(tgt_origins))
                    if isinstance(o, tuple) and o[0] == 'K':
                        t = o[1] & 0xFFFFFFFF
                self._call(fi, pc, t, g, f, tail=False)
                return [(pc + 4, tuple(g), tuple(f), sz)]
            if ins.br == 'jmp':
                t = None
                if tgt_origins and len(tgt_origins) == 1:
                    o = next(iter(tgt_origins))
                    if isinstance(o, tuple) and o[0] == 'K':
                        t = o[1] & 0xFFFFFFFF
                cases = self._switch_cases(fi, pc, end_lim) if t is None else None
                if cases:
                    # phase 23 (docs/103 §3): `mova table,r0 ; mov.l @(r0,rI),r0 ; jmp @r0` is a switch
                    # (docs/45 P7), not an indirect tail call: its cases are followed
                    fi.switches += 1
                    if ins.rd:
                        g[ins.rd[0]] = frozenset(['U'])     # the case address: garbage for the cases
                    return [(c, tuple(g), tuple(f), sz) for c in cases]
                if t is not None and t in self.funcs and t != fi.start:
                    self._call(fi, pc, t, g, f, tail=True)
                elif t is not None:
                    return [(t, tuple(g), tuple(f), sz)]
                else:
                    self._call(fi, pc, None, g, f, tail=True)
                    fi.flags.add('jmp-indirect')
                return []
            if ins.br == 'braf':
                cases = self._braf_cases(fi, pc, end_lim) if SUBSP[0] else None
                if cases:
                    # phase 38 (docs/137 Z2): SHC switch `mova table,r0 ; mov.w @(r0,rI),r0 ;
                    # braf r0` (table of 16-bit offsets from the braf + 4, docs/45 P7.41): its cases
                    # are followed like the `jmp @r0` tables of docs/103 §3
                    fi.switches += 1
                    if ins.rd:
                        g[ins.rd[0]] = frozenset(['U'])
                    return [(c, tuple(g), tuple(f), sz) for c in cases]
                fi.flags.add('braf')
                return []
            fi.flags.add('other-branch')
            return []

    def _switch_cases(self, fi, pc, end_lim):
        """Phase 23 (docs/103 §3): case addresses of a jump table read through `mova` just before
        `jmp @rT` (straight-line code, at most 6 instructions back): the words of the table that are
        code addresses of this function (the first other word ends the table); None otherwise."""
        q = pc - 2
        base = None
        for _ in range(6):
            if q < fi.start:
                return None
            try:
                d = self.decode(q, False)
            except (KeyError, IndexError):
                return None
            if d is None or d.br:
                return None
            if d.mn == 'mova':
                base = d.lit
                break
            q -= 2
        if base is None:
            return None
        cases = []
        o = base - BASE
        while 0 <= o <= len(self.rom) - 4 and len(cases) < 256:
            w = int.from_bytes(self.rom[o:o + 4], 'little')
            if not (fi.start <= w < end_lim) or w & 1:
                break
            cases.append(w)
            o += 4
        return sorted(set(cases)) or None

    def _braf_cases(self, fi, pc, end_lim):
        """Phase 38 (docs/137 Z2): case addresses of an SHC `braf` jump table: `mova table,r0`
        then `mov.w @(r0,rI),rT` (or mov.b) just before `braf rT` (straight-line code, at most 6
        instructions back); each entry is a signed offset from braf + 4. The table ends where the
        lowest case address begins (the cases follow it), or at the first entry that leaves the
        function; None when the shape is not recognised."""
        try:
            br = self.decode(pc, False)
        except (KeyError, IndexError):
            return None
        if br is None or not br.rd:
            return None
        treg = br.rd[0]
        q = pc - 2
        base = width = None
        for _ in range(6):
            if q < fi.start:
                return None
            try:
                d = self.decode(q, False)
            except (KeyError, IndexError):
                return None
            if d is None or d.br:
                return None
            if width is None and treg in d.wr:
                if not (d.mem is not None and d.mem[5] == 'r0' and not d.mem[3] and d.mem[2] in (1, 2)):
                    return None
                width = d.mem[2]
            elif width is not None and d.mn == 'mova':
                base = d.lit
                break
            q -= 2
        if base is None:
            return None
        cases = []
        o = base - BASE
        lowest = end_lim
        while 0 <= o <= len(self.rom) - width and len(cases) < 256 and base + len(cases) * width < lowest:
            v = int.from_bytes(self.rom[o:o + width], 'little', signed=True)
            t = pc + 4 + v
            if not (fi.start <= t < end_lim) or t & 1:
                break
            cases.append(t)
            lowest = min(lowest, t)
            o += width
        return sorted(set(cases)) or None

    def _read(self, fi, r, g):
        for o in g[r]:
            if isinstance(o, tuple):
                if o[0] == 'P':
                    if o[1] <= 7:
                        fi.iread.add(o[1])
                elif o[0] == 'C':
                    fi.ret_use.add((o[1], o[2], 'read', None))

    def _fread(self, fi, r, f):
        for o in f[r]:
            if isinstance(o, tuple):
                if o[0] == 'F':
                    fi.fread.add(o[1])
                elif o[0] == 'FC':
                    fi.fret_use.add((o[1], o[2], 'read', None))

    def _exec_reads_only(self, fi, ins, g, f):
        if 0 in ins.rd:
            g[17] = frozenset([False])
        if 0 in ins.frd:
            f[16] = frozenset([False])
        for r in ins.rd:
            self._read(fi, r, g)
        for r in ins.frd:
            self._fread(fi, r, f)

    @staticmethod
    def _single(s):
        if len(s) == 1:
            o = next(iter(s))
            if isinstance(o, tuple):
                return o
        return None

    def _call(self, fi, pc, t, g, f, tail):
        known = self.params.get(t) if t is not None else None
        args = {r: g[r] for r in (4, 5, 6, 7)}
        fargs = {r: f[r] for r in range(4, 12)}
        prev = fi.calls.get(pc)
        if prev is not None:
            args = {r: prev[1][r] | args[r] for r in args}
            fargs = {r: prev[2][r] | fargs[r] for r in fargs}
        fi.calls[pc] = (t, args, fargs, tail)
        if known is not None:
            ir, fr_ = known
            for r in ir:
                self._read(fi, r, g)
                o = self._single(g[r])
                if o and o[0] == 'P' and o[2] == 0:
                    fi.passed[o[1]].add((t, r))
                if o and o[0] == 'C':
                    fi.ret_use.add((o[1], o[2], 'pass', (t, r)))
            for r in fr_:
                self._fread(fi, r, f)
                o = self._single(f[r])
                if o and o[0] == 'F':
                    fi.fpassed[o[1]].add((t, r))
                if o and o[0] == 'FC':
                    fi.fret_use.add((o[1], o[2], 'pass', (t, r)))
        else:
            for r in (4, 5, 6, 7):
                o = self._single(g[r])
                if o and o[0] == 'P' and o[1] == r and o[2] == 0:
                    fi.indirect_live.add(r)
        if tail:
            fi.rts_fresh.add((frozenset([('C', t, pc)]) if t is not None else frozenset(['X']), frozenset([False])))
            fi.rts_ffresh.add(frozenset([False]))
            if t is not None:
                fi.rts_r0.add(frozenset([('C', t, pc)]))
                fi.rts_fr0.add(frozenset([('FC', t, pc)]))
            else:
                fi.rts_r0.add(frozenset(['X']))
                fi.rts_fr0.add(frozenset(['X']))
            return
        g[0] = frozenset([('C', t, pc)])
        g[17] = frozenset([False])
        for r in range(1, 8):
            g[r] = frozenset(['X'])
        f[0] = frozenset([('FC', t, pc)])
        f[16] = frozenset([False])
        for r in range(1, 12):
            f[r] = frozenset(['X'])

    def _exec(self, fi, ins, g, f, sz):
        """Apply one non-branch instruction; return the new sz."""
        mn = ins.mn
        if 0 in ins.rd:
            g[17] = frozenset([False])
        if 0 in ins.frd:
            f[16] = frozenset([False])
        # ---- evidence before the writes
        for r in ins.rd:
            self._read(fi, r, g)
        for r in ins.frd:
            self._fread(fi, r, f)
        if ins.mem is not None:
            base, disp, width, store, isf, mode = ins.mem
            if mode == 'r0':
                c = self._single(g[0])
                disp = c[1] if c and c[0] == 'K' else None
                # base may be either register of @(R0,Rn)
            bo = self._single(g[base])
            if mode == 'dec':
                disp = -width
            if bo and bo[0] == 'P':
                fi.ptr[bo[1]].add((None if disp is None or bo[2] is None else bo[2] + disp, width, store, isf))
            elif bo and bo[0] == 'S' and disp is not None and mode in ('d', 'r0', 'inc'):
                off = bo[1] + disp
                if off >= 0:
                    fi.stack.add(off)
            elif bo and bo[0] == 'S' and disp is None:
                pass
            elif bo and bo[0] == 'C':
                fi.ret_use.add((bo[1], bo[2], 'deref', (disp, width, store, isf)))
            elif mode == 'r0':
                # @(R0,Rn): the "base" may be R0
                co = self._single(g[0])
                if co and co[0] == 'P':
                    fi.ptr[co[1]].add((None, width, store, isf))
                elif co and co[0] == 'C':
                    fi.ret_use.add((co[1], co[2], 'deref', (None, width, store, isf)))
            if bo is None and base == 15:
                fi.flags.add('sp-unknown')
            # value stored
            if store and not isf and ins.rd:
                v = ins.rd[0]
                vo = self._single(g[v])
                if vo and vo[0] == 'P' and vo[2] == 0 and v != base:
                    fi.stored[vo[1]].add(width)
                if vo and vo[0] == 'C' and v != base:
                    fi.ret_use.add((vo[1], vo[2], 'store', width))
            if store and isf and ins.frd:
                vo = self._single(f[ins.frd[0]])
                if vo and vo[0] == 'FC':
                    fi.fret_use.add((vo[1], vo[2], 'store', width))
        if ins.ext:
            o = self._single(g[ins.rd[0]])
            if o and o[0] == 'P' and o[2] == 0:
                fi.ext[o[1]].add(ins.ext)
            if o and o[0] == 'C':
                fi.ret_use.add((o[1], o[2], 'ext', ins.ext))
        if ins.cmp and ins.cmp not in ('tst', 'str'):
            for r in ins.rd:
                o = self._single(g[r])
                if o and o[0] == 'P' and o[2] == 0:
                    fi.cmp[o[1]].add(ins.cmp)
                if o and o[0] == 'C':
                    fi.ret_use.add((o[1], o[2], 'cmp', ins.cmp))
        if ins.cmp == 'tst':
            for r in ins.rd:
                o = self._single(g[r])
                if o and o[0] == 'C':
                    fi.ret_use.add((o[1], o[2], 'tst', None))
        if mn in INTOPS or (mn == 'cmp/eq#' and ins.imm != 0) or ins.cmp in ('hs', 'ge', 'hi', 'gt', 'pz', 'pl') \
                or (mn in ('tst#', 'and#', 'or#', 'xor#')):
            for r in ins.rd:
                o = self._single(g[r])
                if o and o[0] == 'P' and o[2] == 0:
                    fi.intuse[o[1]].add(mn)
        if mn == 'lds fpul':
            o = self._single(g[ins.rd[0]])
            if o and o[0] == 'P':
                fi.tofloat.add(o[1])
        if mn in ('fcmp/eq', 'fcmp/gt', 'fadd', 'fsub', 'fmul', 'fdiv', 'fmov', 'flds', 'ftrc', 'fmac'):
            for r in ins.frd:
                o = self._single(f[r])
                if o and o[0] == 'FC':
                    fi.fret_use.add((o[1], o[2], 'fop', mn))
        # ---- writes
        newg = {}
        if mn == 'mov':
            newg[ins.wr[0]] = g[ins.rd[0]]
        elif mn == 'add#':
            n = ins.wr[0]
            newg[n] = self._addk(g[n], ins.imm)
        elif mn == 'add':
            m, n = ins.rd
            cm = self._single(g[m])
            if cm and cm[0] == 'K':
                newg[n] = self._addk(g[n], cm[1])
            else:
                cn = self._single(g[n])
                if cn and cn[0] == 'K' and g[m] and all(isinstance(o, tuple) and o[0] in ('S',) for o in g[m]):
                    newg[n] = self._addk(g[m], cn[1])
                elif any(isinstance(o, tuple) and o[0] == 'S' for o in g[n]):
                    newg[n] = frozenset(['Svar'])
                else:
                    newg[n] = frozenset(['L'])
        elif mn in ('mov#',) or (ins.imm == 0 and mn in ('xor', 'sub')):
            newg[ins.wr[0]] = frozenset([('K', ins.imm)])
        elif mn == 'sub' and SUBSP[0] and ins.rd[1] == 15 and self._single(g[ins.rd[0]]) and \
                self._single(g[ins.rd[0]])[0] == 'K' and g[15] and all(isinstance(o, tuple) and o[0] == 'S' for o in g[15]):
            # phase 38 (docs/137 Z1): frame larger than an `add #imm` reaches (`mov.l lit,r2 ;
            # sub r2,r15`, docs/45 P2.50): r15 keeps a known offset (the slots of the frame and the
            # incoming stack words stay distinct); before, r15 became unknown (flag sp-unknown)
            newg[15] = self._addk(g[15], -self._single(g[ins.rd[0]])[1])
        elif mn in ('mov.l@pc', 'mov.w@pc', 'mova'):
            v = ins.lit if ins.lit is not None else 0
            newg[ins.wr[0]] = frozenset([('K', v)])
        elif ins.mem is not None and ins.mem[5] in ('dec', 'inc') and ins.wr:
            # pointer update (+ loaded value for @Rm+)
            base = ins.mem[0]
            w = ins.mem[2]
            delta = -w if ins.mem[5] == 'dec' else w
            for r in ins.wr:
                if r == base:
                    newg[r] = self._addk(g[r], delta)
                else:
                    newg[r] = frozenset(['L'])
        elif ins.ext:
            newg[ins.wr[0]] = frozenset([('E', ins.ext)])
        elif ins.mem is not None and not ins.mem[3] and not ins.mem[4] and ins.mem[2] < 4 \
                and mn.startswith('mov') and len(ins.wr) == 1:
            # phase 17 (docs/77 R11): byte / word loaded and not extended (mov.b / mov.w sign-extend;
            # an argument that stays so is passed to a narrow parameter, docs/45 P2.4)
            newg[ins.wr[0]] = frozenset([('N', ins.mem[2])])
        else:
            for r in ins.wr:
                newg[r] = frozenset(['L'])
        # @Rm+ with m == n: loaded value wins
        if ins.mem is not None and ins.mem[5] == 'inc' and len(ins.wr) == 1 and ins.wr[0] == ins.mem[0] \
                and not ins.mn.startswith('lds') and not ins.mem[4]:
            newg[ins.wr[0]] = frozenset(['L'])
        # ---- stack slots (spills of parameters / this)
        slot_load = None
        if ins.mem is not None:
            base, disp, width, store, isf, mode = ins.mem
            if mode == 'r0':
                c = self._single(g[0])
                disp = c[1] if c and c[0] == 'K' else None
            bo = self._single(g[base])
            if bo and bo[0] == 'S' and disp is not None:
                off = bo[1] + disp
                mem = {o: (k, v) for (o, k, v) in g[16]}
                if store:
                    for o in list(mem):
                        if o < off + width and off < o + 4:
                            del mem[o]
                    if width == 4 and not isf and ins.rd and ins.rd[0] != base and not mn.startswith('sts') \
                            and not mn.startswith('stc'):
                        mem[off] = ('g', g[ins.rd[0]])
                    elif width == 4 and isf and ins.frd:
                        mem[off] = ('f', f[ins.frd[0]])
                    g[16] = frozenset((o, k, v) for o, (k, v) in mem.items())
                elif width == 4 and off in mem:
                    slot_load = mem[off]
                elif off >= 0 and off % 4 == 0 and not isf and off <= 0x1C:
                    # phase 17 (docs/77 R13): word of the incoming stack arguments (5th integer
                    # argument and beyond, @r15 on entry, docs/45 P2.1), never written here: the
                    # value of parameter 8 + off/4, followed like r4..r7 (its uses type it)
                    if width == 4:
                        slot_load = ('g', frozenset([('P', 8 + off // 4, 0)]))
                    elif not mn.startswith(('sts', 'stc', 'lds', 'ldc')):
                        fi.stacknarrow[8 + off // 4].add(width)
        for r, v in newg.items():
            g[r] = v
        if mn == 'fmov':
            for a, b in zip(ins.frd, ins.fwr):
                f[b] = f[a]
        else:
            for r in ins.fwr:
                f[r] = frozenset(['FL'])
        if 0 in ins.fwr:
            f[16] = frozenset([True])
        if 0 in newg or (slot_load is not None and ins.wr and 0 in ins.wr):
            g[17] = frozenset([True])
        if slot_load is not None:
            kind, v = slot_load
            if ins.mem[4] and kind == 'f' and ins.fwr:
                f[ins.fwr[0]] = v
            elif not ins.mem[4] and kind == 'g' and ins.wr and mn.startswith('mov'):
                dst = [r for r in ins.wr if r != ins.mem[0]] or list(ins.wr)
                g[dst[0]] = v
        if ins.fschg:
            fi.flags.add('fschg')
            sz = not sz
        return sz

    @staticmethod
    def _addk(s, k):
        out = []
        for o in s:
            if isinstance(o, tuple) and o[0] == 'S':
                out.append(('S', o[1] + k))
            elif isinstance(o, tuple) and o[0] == 'P':
                out.append(('P', o[1], None if o[2] is None else o[2] + k))
            elif isinstance(o, tuple) and o[0] == 'K':
                out.append(('K', o[1] + k))
            else:
                out.append('L')
        return frozenset(out)


def run(iterations=4, only=None):
    rom = open(os.path.join(ROOT, 'build', 'baserom.bin'), 'rb').read()
    funcs = load_funcs()
    an = Analyzer(rom, funcs)
    infos = {}
    targets = sorted(funcs) if only is None else only
    for it in range(iterations):
        changed = 0
        for a in targets:
            fi = an.analyze(a)
            infos[a] = fi
            p = (frozenset(range(4, max(fi.iread) + 1)) if fi.iread else frozenset(),
                 frozenset(range(4, max(fi.fread) + 1)) if fi.fread else frozenset())
            if an.params.get(a) != p:
                changed += 1
                an.params[a] = p
        print('iteration %d: %d prototypes changed' % (it, changed), file=sys.stderr)
        if changed == 0:
            break
    return an, infos, funcs
