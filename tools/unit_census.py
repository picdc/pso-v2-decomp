#!/usr/bin/env python3
"""Partial translation units: missing bytes, proved/total, proof files (integration of a phase).

Usage: tools/unit_census.py DIR ROOT  (DIR holds functions.csv and tu.csv, copies of
symbols/functions.csv and symbols/translation-units.csv; ROOT is the repository).
Prints one line per partial unit, sorted by missing bytes. Phase 89 (docs/192): kept in the
repository because the scratchpad does not survive a reboot."""
import csv, re, sys, glob, bisect
S = sys.argv[1]; root = sys.argv[2]
funcs = sorted((int(r['address'],16), int(r['size'] or 0), r['name']) for r in csv.DictReader(open(S+'/functions.csv')))
proven, where = set(), {}
for f in glob.glob(root+'/tests/mwshc/**/*.c*', recursive=True):
    t = open(f, errors='replace').read()
    if '@expect-fail' in t or '@library' in t: continue
    for a in re.findall(r'@addr ([0-9A-Fa-f]{8})', t):
        proven.add(int(a,16)); where[int(a,16)] = f.split('tests/mwshc/')[1]
addrs = [a for a,_,_ in funcs]
rows = []
for r in csv.DictReader(open(S+'/tu.csv')):
    s, e = int(r['start'],16), int(r['end'],16)
    i, j = bisect.bisect_left(addrs, s), bisect.bisect_right(addrs, e)
    fs = funcs[i:j]
    if not fs: continue
    p = [f for f in fs if f[0] in proven]
    if not p or len(p) == len(fs): continue
    miss = [f for f in fs if f[0] not in proven]
    files = sorted({where[f[0]] for f in p})
    rows.append((sum(m[1] for m in miss), r['name'], len(p), len(fs), len(miss), ' '.join(files)))
rows.sort()
print(len(rows), 'partial units;', sum(r[0] for r in rows), 'missing bytes')
for r in rows: print('%6d %-32s %3d/%-3d miss %-3d %s' % r)
