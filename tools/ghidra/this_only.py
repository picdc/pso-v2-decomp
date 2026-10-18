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
    particular no `jmp-indirect`: a `jmp @r0` is also the jump of a switch table (docs/45 P7.1,
    8C1E82AC), whose cases the flow does not follow.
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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--flow', default=os.path.join(ROOT, 'build', 'signatures', 'flow.pkl'))
    ap.add_argument('--out')
    ap.add_argument('--r4-only', action='store_true')
    args = ap.parse_args()
    params, infos = pickle.load(open(args.flow, 'rb'))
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
    for a in sorted(infos):
        fi = infos[a]
        if fi.flags:
            continue
        stack = sorted(fi.stack)
        if stack and stack != list(range(0, 4 * len(stack), 4)):
            continue        # stack words read, but not the first n words from @r15 (docs/45 P2.1)
        if not fi.iread <= {4, 5, 6, 7} or not fi.fread <= set(range(4, 12)):
            continue
        if not stack and fi.iread <= {4} and not fi.fread and fi.indirect_live <= {4}:
            # phase 14: nothing but r4 read, nothing passed through
            n4 += 1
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
                continue
        hi = 7 if stack else max(fi.iread | extra_i | {4})
        allf = fi.fread | extra_f
        fhi = max(allf) if allf else 0
        # integer parameters past r7: the 5th word at @r15 on entry, the 6th at @(4,r15)...
        # (docs/45 P2.1); the default model of Ghidra gives the same storage
        ints = '/'.join(['r%d' % r for r in range(4, hi + 1)] + ['s%d' % o for o in stack])
        flts = '/'.join('fr%d' % r for r in range(4, fhi + 1)) if fhi else '-'
        nx += 1
        rows.append(('%08X' % a, ints, flts,
                     'flot (infer_signatures): lus %s%s%s; %s' % (
                         ' '.join('r%d' % r for r in sorted(fi.iread)) or 'aucun entier',
                         (' ' + ' '.join('fr%d' % r for r in sorted(fi.fread))) if fi.fread else '',
                         ('; relayes a un appel indirect et poses par tous les %d sites directs: %s' % (
                             sites[a]['n'], ' '.join(['r%d' % r for r in sorted(extra_i)] +
                                                ['fr%d' % r for r in sorted(extra_f)])))
                         if extra_i or extra_f else
                         ('; %s vivants a un appel indirect mais poses par aucun des %d sites directs '
                          '(hors vtables)' % (dropped, sites[a]['n'])) if dropped else
                         '; aucun autre registre vivant a un appel indirect',
                         ('mots de pile lus ' + ' '.join('@(%d,r15)' % o for o in stack)) if stack else 'aucune pile')))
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
