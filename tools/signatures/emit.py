"""build/signatures/candidates.csv -> text of symbols/analysis-signatures.csv (sorted, deterministic)."""
import csv
import glob
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
BUILD = os.path.join(ROOT, 'build', 'signatures')


def render():
    """Return (csv text, number of rows, rows matching a byte-identical mwshc source)."""
    proof_src = {}
    for fn in sorted(glob.glob(os.path.join(ROOT, 'tests', 'mwshc', '*.cpp'))):
        if 'xfail' in fn:
            continue
        for m in re.finditer(r'// @addr ([0-9A-F]{8}) ', open(fn).read()):
            proof_src.setdefault(m.group(1), os.path.basename(fn))
    rows = []
    for r in csv.DictReader(open(os.path.join(BUILD, 'candidates.csv'))):
        if r['kept'] != '1':
            continue
        note = r['evidence'].replace(',', '/').replace('"', '')
        if r['address'] in proof_src and not r['evidence'].startswith('prototype de la preuve'):
            note += ('; arite et retour concordent avec la source recompilee a l identique tests/mwshc/%s'
                     % proof_src[r['address']])
        rows.append((r['address'], r['name'], r['proto_or_reason'], 'analysis', 'probable', note))
    rows.sort()
    out = ['address,name,signature,provenance,confidence,note\n']
    for row in rows:
        assert all(',' not in x for x in row), row
        out.append(','.join(row) + '\n')
    return ''.join(out), len(rows), sum(1 for r in rows if r[0] in proof_src)
