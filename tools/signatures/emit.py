"""build/signatures/candidates.csv -> text of symbols/analysis-signatures.csv (sorted, deterministic)."""
import csv
import glob
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
BUILD = os.environ.get('SIG_BUILD') or os.path.join(ROOT, 'build', 'signatures')   # phase 20: overridable (parallel work)


def shape(sig):
    """(integer parameters, float parameters, return kind void/f32/value) of a prototype."""
    m = re.match(r'^(.*?)\b\w+\s*\((.*)\)\s*$', sig)
    if not m:
        return None
    ret, inner = m.group(1).strip(), m.group(2).strip()
    ps = [] if inner in ('', 'void') else [p for p in inner.split(' | ') if p != '...']
    nf = sum(1 for p in ps if re.match(r'^f(32|64)\s+\w+$', p))
    return (len(ps) - nf, nf, 'void' if ret == 'void' else 'f32' if ret in ('f32', 'f64') else 'valeur')


def render():
    """Return (csv text, number of rows, rows matching a byte-identical mwshc source)."""
    proof_src = {}
    for fn in sorted(glob.glob(os.path.join(ROOT, 'tests', 'mwshc', '*.cpp'))):
        if 'xfail' in fn:
            continue
        for m in re.finditer(r'// @addr ([0-9A-F]{8}) ', open(fn).read()):
            proof_src.setdefault(m.group(1), os.path.basename(fn))
    # phase 16 (docs/72): the agreement is checked against the prototype of the proof
    # (symbols/proof-signatures.csv, `def` rows), not only claimed from the presence of a source
    proof_shape = {}
    pp = os.path.join(ROOT, 'symbols', 'proof-signatures.csv')
    if os.path.exists(pp):
        for r in csv.DictReader(open(pp)):
            if r['note'].startswith('def') and 'triviale' not in r['note']:
                proof_shape[r['address']] = shape(r['signature'])
    rows = []
    for r in csv.DictReader(open(os.path.join(BUILD, 'candidates.csv'))):
        if r['kept'] != '1':
            continue
        note = r['evidence'].replace(',', '/').replace('"', '')
        if r['address'] in proof_src and not r['evidence'].startswith('prototype de la preuve'):
            ps = proof_shape.get(r['address'])
            mine = shape(r['proto_or_reason'])
            if ps is None:
                note += '; source recompilee a l identique tests/mwshc/%s' % proof_src[r['address']]
            elif ps == mine:
                note += ('; arite et retour concordent avec la source recompilee a l identique tests/mwshc/%s'
                         % proof_src[r['address']])
            else:
                note += ('; differe de la preuve tests/mwshc/%s (arite %d+%df/retour %s ici; %d+%df/retour %s'
                         ' dans la preuve)' % ((proof_src[r['address']],) + mine + ps))
        rows.append((r['address'], r['name'], r['proto_or_reason'], 'analysis', 'probable', note))
    rows.sort()
    out = ['address,name,signature,provenance,confidence,note\n']
    for row in rows:
        assert all(',' not in x for x in row), row
        out.append(','.join(row) + '\n')
    return ''.join(out), len(rows), sum(1 for r in rows if 'concordent avec la source' in r[5])
