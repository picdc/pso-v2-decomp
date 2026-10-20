"""Virtual calls whose slot is known (phase 24, docs/107-signatures-7.md V1).

An indirect call `jsr @rN` / `jmp @rN` whose target is the word loaded at offset `off` of the vtable
of a receiver object (docs/45 P4.13):

    mov.l @(24,r4),r0 ; mov.l @(off,r0),r0 ; jsr @r0              (off <= 0x3C)
    mov.l @(24,r4),r0 ; mov #off,r2 ; add r0,r2 ; mov.l @r2,r0     (0x40..0x7C)
    mov.l @(24,r4),r0 ; mov.l lit(off),r2 ; add r0,r2 ; mov.l @r2,r0

calls slot (off - 8) / 4 of the receiver's class. pointers.TypedAnalyzer tags the loaded words with
their address (('M', base, d)); VAnalyzer adds the sum of such a word and a constant (('VA', tag, k))
so that the two longer forms are followed too. For every indirect call of a function, `vcall()`
returns (receiver origin, vptr offset, slot) when the target is such a word, the receiver being
the value passed in r4.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pointers  # noqa: E402


class VAnalyzer(pointers.TypedAnalyzer):
    """TypedAnalyzer that also follows `add rK,rN` of a loaded word and a constant."""

    def _exec(self, fi, ins, g, f, sz):
        va = None
        ld = None
        if ins.mn == 'add' and len(ins.rd) == 2:
            m, n = ins.rd
            om, on = self._single(g[m]), self._single(g[n])
            if om and on:
                if om[0] == 'K' and on[0] in ('M', 'VA'):
                    va = (n, on, om[1])
                elif on[0] == 'K' and om[0] in ('M', 'VA'):
                    va = (n, om, on[1])
        mm = ins.mem
        if mm is not None and not mm[3] and not mm[4] and mm[2] == 4 and mm[5] == 'd' and ins.wr \
                and ins.mn.startswith('mov'):
            bo = self._single(g[mm[0]])
            if bo and bo[0] == 'VA':
                ld = (ins.wr[0], ('M', bo[1], bo[2] + (mm[1] or 0)))
        sz = super()._exec(fi, ins, g, f, sz)
        if va is not None:
            n, t, k = va
            if t[0] == 'VA':
                t, k = t[1], t[2] + k
            g[n] = frozenset([('VA', t, k)])
        if ld is not None:
            g[ld[0]] = frozenset([ld[1]])
        return sz


def vcall(tg, args):
    """(receiver origin, vptr offset, slot) of an indirect call whose target origins `tg` are one
    word of a vtable read through the object passed in r4; None otherwise."""
    if len(tg) != 1:
        return None
    t = next(iter(tg))
    if not (isinstance(t, tuple) and t[0] == 'M'):
        return None
    vp, off = t[1], t[2]
    if not (isinstance(vp, tuple) and vp[0] == 'M') or off < 8 or off % 4 or off > 0x1000:
        return None
    recv, vpoff = vp[1], vp[2]
    r4 = args.get(4, frozenset())
    if len(r4) != 1 or next(iter(r4)) != recv:
        return None
    return recv, vpoff, (off - 8) // 4


def local_vcall(rom, start, pc, limit=24):
    """(None, vptr offset, slot) when the indirect call at `pc` is a virtual call read in the
    straight-line code before it (docs/45 P4.13), whatever the data flow knows of the receiver: the
    target is the word at `off` of the vtable loaded at `vp` of an object, and r4 holds that object
    at the call. Receiver of unknown class (loops over children, merged origins). None otherwise."""
    from sh4dec import decode

    def dec(q):
        try:
            return decode(rom, q)
        except (KeyError, IndexError):
            return None
    seq = []
    q = pc - 2
    while q >= start and len(seq) < limit:
        d = dec(q)
        if d is None:
            return None
        if d.br == 'cond':
            q -= 2
            continue
        if d.br:
            if seq:
                seq.pop()       # delay slot of that earlier branch
            break
        seq.append(d)
        q -= 2
    seq.reverse()
    call = dec(pc)
    slot_ins = dec(pc + 2)
    if call is None or slot_ins is None or not call.rd or slot_ins.br:
        return None
    val = {r: ('R', r) for r in range(16)}

    def step(d):
        mn = d.mn
        if mn == 'mov' and len(d.rd) == 1:
            val[d.wr[0]] = val[d.rd[0]]
            return
        if mn == 'mov#':
            val[d.wr[0]] = ('K', d.imm)
            return
        if mn in ('mov.l@pc', 'mov.w@pc'):
            val[d.wr[0]] = ('K', d.lit if d.lit is not None else 0)
            return
        if mn == 'add#':
            v = val[d.wr[0]]
            val[d.wr[0]] = ('A', v[1], v[2] + d.imm) if v[0] == 'A' else ('A', v, d.imm) if v[0] == 'LD' else ('?',)
            return
        if mn == 'add' and len(d.rd) == 2:
            m, n = d.rd
            vm, vn = val[m], val[n]
            if vm[0] == 'K' and vn[0] == 'LD':
                val[n] = ('A', vn, vm[1])
            elif vn[0] == 'K' and vm[0] == 'LD':
                val[n] = ('A', vm, vn[1])
            else:
                val[n] = ('?',)
            return
        m = d.mem
        if m is not None and not m[3] and not m[4] and m[2] == 4 and mn.startswith('mov') and d.wr \
                and m[5] in ('d', 'r0'):
            base, disp = m[0], m[1] or 0
            b = val[base]
            if m[5] == 'r0':
                k0 = val[0]
                if k0[0] == 'K':
                    disp = k0[1]
                elif b[0] == 'K':
                    b, disp = k0, b[1]
                else:
                    b = ('?',)
            if b[0] == 'A':
                val[d.wr[0]] = ('LD', b[1], b[2] + disp)
            elif b[0] in ('R', 'LD'):
                val[d.wr[0]] = ('LD', b, disp)
            else:
                val[d.wr[0]] = ('?',)
            return
        for r in d.wr:
            val[r] = ('?',)
    for d in seq:
        step(d)
    tgt = val[call.rd[0]]
    step(slot_ins)
    if tgt[0] != 'LD' or tgt[1][0] != 'LD':
        return None
    off = tgt[2]
    vpt = tgt[1]
    recv, vp = vpt[1], vpt[2]
    if val[4] != recv or recv[0] == '?' or off < 8 or off % 4 or off > 0x1000:
        return None
    return None, vp, (off - 8) // 4
