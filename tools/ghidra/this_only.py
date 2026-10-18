#!/usr/bin/env python3
"""Methods that read no parameter besides `this` (phase 14 US1, docs/62-fpscr-render.md §6).

Step 3 of ApplyTypes.java types `this` on the methods that have no signature line. When the
function has no parameter yet, it declares `(this, ...)`: the varargs flag keeps the further
register arguments visible at the call sites (in_r5...), because a locked one-parameter prototype
would hide them. For a function that provably reads nothing but r4, that flag only adds a false
`...` to the C export (3 091 functions at the end of phase 13, docs/60).

This script lists the functions whose register data flow (build/signatures/flow.pkl, written by
tools/infer_signatures.py) shows:
  * integer parameter registers read before written: none, or only r4;
  * no float parameter register read, no incoming stack word read;
  * no register r5..r7 live at an indirect call or tail jump (a parameter passed through);
  * no flag of the flow analysis (unknown stack pointer, atypical stack...).
ApplyTypes.java declares those `(this)` without varargs. The list is keyed by address only.

Output (stdout or --out): address,int_read,note (sorted). Usage: this_only.py [--out FILE]
"""
import argparse
import csv
import os
import pickle
import sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'signatures'))  # FuncInfo (pickle)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--flow', default=os.path.join(ROOT, 'build', 'signatures', 'flow.pkl'))
    ap.add_argument('--out')
    args = ap.parse_args()
    _params, infos = pickle.load(open(args.flow, 'rb'))
    rows = []
    for a in sorted(infos):
        fi = infos[a]
        if not fi.iread <= {4} or fi.fread or fi.stack or fi.flags:
            continue
        if not fi.indirect_live <= {4}:
            continue
        rows.append(('%08X' % a, 'r4' if fi.iread else '-',
                     'flot (infer_signatures): parametres lus %s, aucun flottant, aucune pile, '
                     'aucun r5..r7 vivant a un appel indirect' % ('r4' if fi.iread else 'aucun')))
    out = open(args.out, 'w') if args.out else sys.stdout
    w = csv.writer(out, lineterminator='\n')
    w.writerow(['address', 'int_read', 'note'])
    w.writerows(rows)
    if args.out:
        out.close()
    print('this_only: %d fonctions sans autre parametre que r4' % len(rows), file=sys.stderr)


if __name__ == '__main__':
    main()
