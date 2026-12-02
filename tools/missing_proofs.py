#!/usr/bin/env python3
"""@addr tags of tests/mwshc absent from symbols/proofs.csv: address,name,unit,compiler,file.

Usage: tools/missing_proofs.py ROOT > rows.csv. The integration of a phase keeps the rows of the
files the phase touched and writes them at the end of proofs.csv (docs/192, CLAUDE.md).
Compiler is the first word after @compiler (SHC files: read @compiler and @flags)."""
import csv, glob, re, sys, os, bisect
root = sys.argv[1]
have = {r['address'] for r in csv.DictReader(open(root + '/symbols/proofs.csv'))}
names = {r['address']: r['name'] for r in csv.DictReader(open(root + '/symbols/functions.csv'))}
tu = [(int(r['start'],16), int(r['end'],16), r['name']) for r in csv.DictReader(open(root + '/symbols/translation-units.csv'))]
tu.sort(); starts = [t[0] for t in tu]
out = []
for f in sorted(glob.glob(root + '/tests/mwshc/**/*.c*', recursive=True)):
    if '/include/' in f: continue
    t = open(f, errors='replace').read()
    if '@expect-fail' in t or '@library' in t: continue
    comp = re.search(r'@compiler (\w+)', t); comp = comp.group(1) if comp else 'mars'
    for a in re.findall(r'@addr ([0-9A-Fa-f]{8})', t):
        a = a.upper()
        if a in have: continue
        x = int(a, 16); k = bisect.bisect_right(starts, x) - 1
        unit = tu[k][2] if k >= 0 and tu[k][0] <= x <= tu[k][1] else '?'
        out.append((a, names.get(a, '?'), unit, comp, os.path.relpath(f, root)))
for o in out: print(','.join(o))
print(len(out), 'manquantes', file=sys.stderr)
