#!/usr/bin/env python3
"""Methods whose register parameters are all known from the data flow (phase 14 US1, phase 15 US3;
docs/62-fpscr-render.md §6, docs/69-proof-feedback-3.md §3).

Step 3 of ApplyTypes.java types `this` on the methods that have no signature line. When the
function has no parameter yet, it declares `(this, ...)`: the varargs flag keeps the further
register arguments visible at the call sites (in_r5...), because a locked one-parameter prototype
would hide them. For a function whose data flow is complete, that flag only adds a false `...` to
the C export (3 091 functions at the end of phase 13, docs/60; 1 234 at the end of phase 14).

This script lists the functions whose register data flow (build/signatures/flow.pkl, written by
tools/infer_signatures.py) shows:
  * integer parameter registers read before written: a subset of r4..r7 (direct callees
    included: the flow is iterated over the call graph);
  * float parameter registers read: a subset of fr4..fr11;
  * incoming stack words read: none, or exactly the first n words (@r15, @(4,r15)...: the 5th,
    6th... integer arguments, docs/45 P2.1), declared after r7 (`s0/s4` in int_read);
  * at every call whose callee has no known parameters (indirect call, tail jump, unknown
    target), a parameter register still holding its entry value is either read anyway, or set by
    every direct call site (then declared: an argument passed through), or set by none of them
    while the function fills no vtable slot (then ignored: an untouched register); otherwise the
    function keeps `(this, ...)`. "Set" = not a value killed by a call, not uninitialised, not the
    caller's own entry value of the same register;
  * no flag of the flow analysis (unknown stack pointer, atypical stack, timeout...); in
    particular no `jmp-indirect` at a switch table: a `jmp @r0` is also the jump of a switch
    table (docs/45 P7.1, 8C1E82AC), whose cases the flow does not follow.
Phase 16 (docs/75-open-points.md section 5): the functions flagged `jmp-indirect` whose jump
follows `mova table,r0 ; mov.l @(r0,rN),r0` (P7.1) are analysed again here with the cases of the
table as successors (SwitchAnalyzer), then their callers, up to a fixed point of the parameter
sets (the flow of tools/signatures/flow.py is reused, not changed). A `jmp-indirect` left after
that is an indirect tail call (`jmp @rN` through a vtable or a function pointer, never a jump
inside the function in C): it is already recorded as a call without known parameters, so the
pass-through rule below applies to it and the flag no longer excludes the function.
Phase 14 kept only `r4` (or nothing) read: ApplyTypes.java declares those `(this)`. Phase 15 adds
the methods that read r5..r7 and/or fr4..fr11: ApplyTypes.java declares `(this, undefined4
param_2, ..., float fparam_1, ...)` without varargs, one parameter per register up to the highest
one read (a lower register never read is still declared: the storage is positional).
The list is keyed by address only.

Output (stdout or --out): address,int_read,float_read,note (sorted); int_read = `-`, `r4` or
`r4/r5/r6` (highest register included, r4 implied), then `s0/s4` for stack words, float_read = `-` or `fr4/fr5`.
Usage: this_only.py [--out FILE] [--r4-only]   (--r4-only: phase 14 list)
"""
import argparse
import csv
from collections import Counter
import os
import pickle
import sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'signatures'))  # FuncInfo (pickle)


def passed_through(fi, params):
    """Parameter registers (int 4..7, float 4..11) that may still hold their entry value at a call
    to a callee without known parameters (indirect call, unknown target)."""
    ints, floats = set(), set()
    for pc, (t, args, fargs, tail) in fi.calls.items():
        if t is not None and t in params:
            continue
        for r, s in args.items():
            if any(isinstance(o, tuple) and o[0] == 'P' and o[1] == r and o[2] == 0 for o in s):
                ints.add(r)
        for r, s in fargs.items():
            if any(isinstance(o, tuple) and o[0] == 'F' and o[1] == r for o in s):
                floats.add(r)
    return ints, floats


_SLOTS = {}


def slot_targets():
    """Addresses held by a slot of a vtable of symbols/vtables.csv (read on the image)."""
    if 'v' not in _SLOTS:
        import struct
        rom = open(os.path.join(ROOT, 'build', 'baserom.bin'), 'rb').read()
        out = set()
        with open(os.path.join(ROOT, 'symbols', 'vtables.csv')) as f:
            for r in csv.DictReader(f):
                v = int(r['vtable'], 16) - 0x8C000000
                for i in range(int(r['n_methods'])):
                    if 0 <= v + 8 + 4 * i <= len(rom) - 4:
                        out.add(struct.unpack_from('<I', rom, v + 8 + 4 * i)[0])
        _SLOTS['v'] = out
    return _SLOTS['v']


def u16(rom, a):
    import struct
    return struct.unpack_from('<H', rom, a - 0x8C000000)[0]


def u32(rom, a):
    import struct
    return struct.unpack_from('<I', rom, a - 0x8C000000)[0]


def switch_table(rom, pc, start, end):
    """Case addresses of the switch jump at pc (docs/45 P7.1: `mova T,r0` up to 4 instructions
    before, `mov.l @(r0,rN),r0 ; jmp @r0`), or None. The table holds absolute addresses inside the
    function; it ends at the first word that is not one, or where the first case starts."""
    if u16(rom, pc) != 0x402B:
        return None
    p1 = u16(rom, pc - 2)
    if p1 & 0xFF0F != 0x000E:
        return None
    table = None
    for k in range(2, 6):
        op = u16(rom, pc - 2 * k)
        if op & 0xFF00 == 0xC700:
            table = ((pc - 2 * k) & ~3) + 4 + (op & 0xFF) * 4
            break
    if table is None:
        return None
    out, a = [], table
    while a + 4 <= end and (not out or a < min(out)):
        w = u32(rom, a)
        if not (start <= w < end and w % 2 == 0):
            break
        out.append(w)
        a += 4
    return sorted(set(out)) or None


def switch_sites(rom, fi, end):
    """Tail-indirect call sites of fi that are switch jumps."""
    return [pc for pc, (t, _a, _f, tail) in sorted(fi.calls.items())
            if t is None and tail and switch_table(rom, pc, fi.start, end)]


def follow_switches(params, infos):
    """Phase 16: analyse again the functions whose `jmp-indirect` is a switch, with the cases as
    successors, then their callers whose parameters may change; returns the updated infos and the
    number of functions re-analysed / whose parameters changed."""
    import bisect
    import flow
    rom = open(os.path.join(ROOT, 'build', 'baserom.bin'), 'rb').read()
    funcs = flow.load_funcs()

    class SwitchAnalyzer(flow.Analyzer):
        def _block(self, fi, pc, g, f, sz, end_lim):
            # walk to the first branch without executing; a switch jump is handled here, any
            # other block by flow.Analyzer unchanged
            q = pc
            for _ in range(4000):
                ins = self.decode(q, sz)
                if ins is None or ins.mn.startswith('unk') or ins.fschg:
                    break
                if ins.br is None:
                    q += 2
                    continue
                cases = switch_table(rom, q, fi.start, end_lim) if ins.br == 'jmp' else None
                if not cases:
                    break
                while pc < q:
                    sz = self._exec(fi, self.decode(pc, sz), g, f, sz)
                    pc += 2
                self._exec_reads_only(fi, ins, g, f)
                slot = self.decode(q + 2, sz)
                if slot is None or slot.br:
                    fi.flags.add('badslot')
                    return []
                sz = self._exec(fi, slot, g, f, sz)
                return [(t, tuple(g), tuple(f), sz) for t in cases]
            return flow.Analyzer._block(self, fi, pc, g, f, sz, end_lim)

    an = SwitchAnalyzer(rom, funcs)
    an.params = dict(params)
    starts = sorted(funcs)

    def end_of(a):
        i = bisect.bisect_right(starts, a)
        return min(starts[i] if i < len(starts) else a + 0x1000, a + 0x10000)

    callers = {}
    for a, fi in infos.items():
        for _pc, (t, _x, _y, _z) in fi.calls.items():
            if t is not None:
                callers.setdefault(t, set()).add(a)
    work = sorted(a for a, fi in infos.items()
                  if 'jmp-indirect' in fi.flags and switch_sites(rom, fi, end_of(a)))
    infos = dict(infos)
    seen, changed = set(), set()
    for _ in range(8):
        if not work:
            break
        nxt = set()
        for a in work:
            fi = an.analyze(a)
            infos[a] = fi
            seen.add(a)
            p = (frozenset(range(4, max(fi.iread) + 1)) if fi.iread else frozenset(),
                 frozenset(range(4, max(fi.fread) + 1)) if fi.fread else frozenset())
            if an.params.get(a) != p:
                an.params[a] = p
                changed.add(a)
                nxt |= callers.get(a, set())
        work = sorted(nxt)
    return infos, an.params, rom, end_of, len(seen), len(changed)


def emit(a, fi, stack, extra_i, extra_f, sites, dropped):
    """this-only.csv row: one parameter per register up to the highest one read or relayed."""
    hi = 7 if stack else max(fi.iread | extra_i | {4})
    allf = fi.fread | extra_f
    fhi = max(allf) if allf else 0
    # integer parameters past r7: the 5th word at @r15 on entry, the 6th at @(4,r15)...
    # (docs/45 P2.1); the default model of Ghidra gives the same storage
    ints = '/'.join(['r%d' % r for r in range(4, hi + 1)] + ['s%d' % o for o in stack])
    flts = '/'.join('fr%d' % r for r in range(4, fhi + 1)) if fhi else '-'
    relayed = ' '.join(['r%d' % r for r in sorted(extra_i)] + ['fr%d' % r for r in sorted(extra_f)])
    return ('%08X' % a, ints, flts,
            'flot (infer_signatures): lus %s%s%s; %s' % (
                ' '.join('r%d' % r for r in sorted(fi.iread)) or 'aucun entier',
                (' ' + ' '.join('fr%d' % r for r in sorted(fi.fread))) if fi.fread else '',
                ('; relayes a un appel indirect et lus par une autre impl. du slot: %s' % relayed)
                if relayed and sites is None else
                ('; relayes a un appel indirect et poses par tous les %d sites directs: %s' % (
                    sites[a]['n'], relayed)) if relayed else
                ('; %s vivants a un appel indirect mais poses par aucun des %d sites directs '
                 '(hors vtables)' % (dropped, sites[a]['n'])) if dropped else
                '; aucun autre registre vivant a un appel indirect' if sites is not None else
                '; aucun relais retenu',
                ('mots de pile lus ' + ' '.join('@(%d,r15)' % o for o in stack)) if stack else 'aucune pile'))


def slot_impls():
    """function -> {(defining vtable, slot)} for the slots of symbols/vtables.csv (the definer is the
    topmost ancestor of symbols/class-hierarchy.csv that has the slot, as in docs/42)."""
    import struct
    rom = open(os.path.join(ROOT, 'build', 'baserom.bin'), 'rb').read()
    n, parent = {}, {}
    with open(os.path.join(ROOT, 'symbols', 'vtables.csv')) as f:
        for r in csv.DictReader(f):
            n[int(r['vtable'], 16)] = int(r['n_methods'])
    path = os.path.join(ROOT, 'symbols', 'class-hierarchy.csv')
    if os.path.exists(path):
        with open(path) as f:
            for r in csv.DictReader(f):
                if r['parent_vtable']:
                    parent[int(r['vtable'], 16)] = int(r['parent_vtable'], 16)
    out = {}
    for v in sorted(n):
        chain, c, seen = [], parent.get(v), {v}
        while c is not None and c not in seen:
            chain.append(c)
            seen.add(c)
            c = parent.get(c)
        for i in range(n[v]):
            d = v
            for anc in chain:
                if n.get(anc, 0) > i:
                    d = anc
            fn = struct.unpack_from('<I', rom, v + 8 + 4 * i - 0x8C000000)[0]
            out.setdefault(fn, set()).add((d, i))
    return out


_BY_SLOT = {}


def impls_of(impls, key):
    if not _BY_SLOT:
        for fn, ks in impls.items():
            for k in ks:
                _BY_SLOT.setdefault(k, set()).add(fn)
    return _BY_SLOT.get(key, ())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--flow', default=os.path.join(ROOT, 'build', 'signatures', 'flow.pkl'))
    ap.add_argument('--out')
    ap.add_argument('--r4-only', action='store_true')
    args = ap.parse_args()
    params, infos = pickle.load(open(args.flow, 'rb'))
    if not args.r4_only:
        infos, params, rom, end_of, n_sw, n_ch = follow_switches(params, infos)
        print('this_only: switch (P7.1) suivis: %d fonctions reanalysees, %d prototypes changes'
              % (n_sw, n_ch), file=sys.stderr)
    rows = []
    n4 = nx = 0
    # direct call sites: does every one of them set r5..r7 / fr4..fr11 ?
    sites = {}
    for ci in infos.values():
        for pc, (t, cargs, cfargs, tail) in ci.calls.items():
            if t is None or t not in infos:
                continue
            d = sites.setdefault(t, {'i': {}, 'f': {}, 'any_i': {}, 'any_f': {}, 'n': 0})
            d['n'] += 1
            # set by the caller: no killed / uninitialised value, not its own entry value of the
            # same register (an untouched register is not an argument)
            for r, o in cargs.items():
                ok = bool(o) and not o & {'X', 'U'} and ('P', r, 0) not in o
                d['i'][r] = d['i'].get(r, True) and ok
                d['any_i'][r] = d['any_i'].get(r, False) or ok
            for r, o in cfargs.items():
                ok = bool(o) and not o & {'X', 'U'} and ('F', r) not in o
                d['f'][r] = d['f'].get(r, True) and ok
                d['any_f'][r] = d['any_f'].get(r, False) or ok
    deferred = []           # phase 16: slot functions blocked by a relayed register
    declared = {}           # address -> (int registers, float registers) of the first pass
    for a in sorted(infos):
        fi = infos[a]
        # phase 16: a jmp-indirect left is an indirect tail call (recorded as a call without known
        # parameters), unless it is a switch whose table could not be read
        if fi.flags - {'jmp-indirect'} or ('jmp-indirect' in fi.flags and (
                args.r4_only or switch_sites(rom, fi, end_of(a)))):
            continue
        stack = sorted(fi.stack)
        if stack and stack != list(range(0, 4 * len(stack), 4)):
            continue        # stack words read, but not the first n words from @r15 (docs/45 P2.1)
        if not fi.iread <= {4, 5, 6, 7} or not fi.fread <= set(range(4, 12)):
            continue
        if not stack and fi.iread <= {4} and not fi.fread and fi.indirect_live <= {4}:
            # phase 14: nothing but r4 read, nothing passed through
            n4 += 1
            declared[a] = ({4} if fi.iread else set(), set())
            rows.append(('%08X' % a, 'r4' if fi.iread else '-', '-',
                         'flot (infer_signatures): parametres lus %s, aucun flottant, aucune pile, '
                         'aucun r5..r7 vivant a un appel indirect' % ('r4' if fi.iread else 'aucun')))
            continue
        if args.r4_only:
            continue
        pi, pf = passed_through(fi, params)
        extra_i, extra_f = pi - fi.iread - {4}, pf - fi.fread
        # a register only passed through to an unknown callee is a parameter when every direct call
        # site sets it (never a value killed by an earlier call); otherwise it is not declared and
        # the function keeps `(this, ...)`
        dropped = ''
        if (extra_i or extra_f) and not (sites.get(a) and all(
                sites[a]['i'].get(r) for r in extra_i) and all(sites[a]['f'].get(r) for r in extra_f)):
            # no direct call site sets any of them, and the function fills no vtable slot (a virtual
            # call may pass more): they are untouched registers, not parameters
            if (a in sites and a not in slot_targets()
                    and not any(sites[a]['any_i'].get(r) for r in extra_i)
                    and not any(sites[a]['any_f'].get(r) for r in extra_f)):
                dropped = ' '.join(['r%d' % r for r in sorted(extra_i)] + ['fr%d' % r for r in sorted(extra_f)])
                extra_i, extra_f = set(), set()
            else:
                if a in slot_targets():
                    deferred.append((a, fi, stack, extra_i, extra_f))
                continue
        nx += 1
        declared[a] = (fi.iread | extra_i | {4}, fi.fread | extra_f)
        rows.append(emit(a, fi, stack, extra_i, extra_f, sites, dropped))
    # phase 16 (docs/75 section 5): a method overriding a virtual slot has the parameters of the
    # slot. Registers relayed intact to an indirect call by a slot function are declared when
    # other implementations of the same slot (same defining vtable, docs/42) read them, and
    # ignored when none does, provided the other implementations with a complete flow (first pass
    # above: witnesses) show that the slot takes parameters (a register beyond r4 read by at
    # least 1 % of them).
    n_slot = 0
    if not args.r4_only:
        impls = slot_impls()
        for a, fi, stack, extra_i, extra_f in deferred:
            wit = sorted({g for k in impls.get(a, ()) for g in impls_of(impls, k) if g != a and g in declared})
            if not wit:
                continue
            # a register counts when enough witnesses read it: at least 1 %% of them (one reader
            # among the 626 witnesses of TObject slot 1 run_task is a flow artefact, 8C16556C)
            need = max(1, -(-len(wit) // 100))
            ci = Counter(r for g in wit for r in declared[g][0])
            cf = Counter(r for g in wit for r in declared[g][1])
            ui = {r for r, k in ci.items() if k >= need}
            uf = {r for r, k in cf.items() if k >= need}
            if not (ui - {4} or uf):
                # no witness shows that the slot takes parameters: its implementations may all
                # ignore them (TObjEnemy 86 restore_state relays its entry to slot 87, which reads
                # it, while the 3 other implementations ignore it): no conclusion
                continue
            kept_i, kept_f = extra_i & ui, extra_f & uf
            ign = ' '.join(['r%d' % r for r in sorted(extra_i - ui)] + ['fr%d' % r for r in sorted(extra_f - uf)])
            n_slot += 1
            row = emit(a, fi, stack, kept_i, kept_f, None, '')
            rows.append(row[:3] + (row[3] + '; regle des slots: %d autre(s) impl. du slot (%s) lisent %s (seuil %d)%s' % (
                len(wit), ' '.join('%08X' % g for g in wit[:4]) + (' ...' if len(wit) > 4 else ''),
                ' '.join(['r%d' % r for r in sorted(ui)] + ['fr%d' % r for r in sorted(uf)]) or 'rien', need,
                ('; relayes ignores: ' + ign) if ign else ''),))
        rows.sort()
    nx += n_slot
    out = open(args.out, 'w') if args.out else sys.stdout
    w = csv.writer(out, lineterminator='\n')
    w.writerow(['address', 'int_read', 'float_read', 'note'])
    w.writerows(rows)
    if args.out:
        out.close()
    print('this_only: %d fonctions sans autre parametre que r4, %d a parametres registres complets'
          % (n4, nx), file=sys.stderr)


if __name__ == '__main__':
    main()
