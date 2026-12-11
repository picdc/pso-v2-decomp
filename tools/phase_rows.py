#!/usr/bin/env python3
"""Lignes à ajouter en fin de symbols/proofs.csv pour les fichiers de tests touchés (git status).

Usage : python3 tools/phase_rows.py PHASE DOC > rows.csv
  PHASE : numéro de phase (ex. 103) ; DOC : document de bilan (ex. docs/207-units-100.md).
Part de tools/missing_proofs.py ; nom de functions.csv ; compilateur et options du fichier
(@compiler, @flags pour les .c SHC ; « mars » par défaut) ; unité p/t comptée sur l'intervalle
qui contient l'adresse (« hors unite » sinon) ; une ligne par adresse.
"""
import csv, glob, re, subprocess, sys

phase, doc = sys.argv[1], sys.argv[2]
touched = set(subprocess.run("git status --short -uall tests | awk '{print $2}'", shell=True,
                             capture_output=True, text=True).stdout.split())
out = subprocess.run([sys.executable, 'tools/missing_proofs.py', '.'], capture_output=True, text=True).stdout
miss = [l.strip().split(',') for l in out.splitlines() if l.count(',') == 4]
miss = [m for m in miss if m[4] in touched]
names = {r['address']: r['name'] for r in csv.DictReader(open('symbols/functions.csv'))}
funcs = sorted(int(r['address'], 16) for r in csv.DictReader(open('symbols/functions.csv')))
tus = [(r['name'], int(r['start'], 16), int(r['end'], 16))
       for r in csv.DictReader(open('symbols/translation-units.csv'))]
proven = set()
for f in glob.glob('tests/mwshc/**/*.c*', recursive=True):
    if '/include/' in f:
        continue
    t = open(f, errors='replace').read()
    if '@expect-fail' in t or '@library' in t:
        continue
    proven |= {int(a, 16) for a in re.findall(r'@addr ([0-9A-Fa-f]{8})', t)}
seen = set()
for a, n, u, comp, f in miss:
    if a in seen:
        continue
    seen.add(a)
    n = names.get(a, n); x = int(a, 16); t = open(f).read()
    m = re.search(r'@compiler (\S+)', t)
    comp = m.group(1) if m else 'mars'
    if f.endswith('.c'):
        fl = re.search(r'@flags (.*)', t)
        if fl:
            comp += ' ' + fl.group(1).strip()
    spans = [(lo, hi) for nm, lo, hi in tus if nm == u and lo <= x <= hi] or \
            [(lo, hi) for nm, lo, hi in tus if nm == u]
    if not spans:
        ut = 'hors unite'
    else:
        lo, hi = spans[0]; fs = [y for y in funcs if lo <= y <= hi]
        ut = f'unite {u} {sum(y in proven for y in fs)}/{len(fs)}'
    print(f'{a},symbols/functions.csv,{n},"{ut} recompilee a l\'octet (phase {phase} {doc} {comp}) '
          f'relocations verifiees par @sym",{f}')
