#!/usr/bin/env python3
"""Navigable source tree from the Ghidra C export (phase 4, chantier US3, tasks T010-T011).

Reads
  build/decomp/8CXXxxxx.c        full C export (tools/ghidra/ExportDecomp.java): every function
                                 is preceded by `// ADDR  size N  name-source S`
  symbols/source-layout.csv      placement rules, by priority (pattern,target,reason)
  symbols/functions.csv          names (address,size,name,source)
  symbols/method-names.csv       virtual methods -> class
  symbols/class-hierarchy.csv    vtable -> class, parent, ctor, dtor
  symbols/classes.csv            class names found by RTTI-like strings
  symbols/vtables.csv            vtable installers
  symbols/function-names.csv     confidence of the phase-3 names
  symbols/memory-map.csv         regions (game_text, sdk_text, system...)
  symbols/sdk-matches.csv        (optional) exact SDK matches, column `library`
  symbols/translation-units.csv  (optional) translation units of the game text
                                 (tools/translation_units.py, docs/22-translation-units.md)
  symbols/types/*.h              types, aggregated into include/types.h
Writes (build/src/, not versioned: it contains code derived from SEGA's binary)
  game/units/<unit>.c (one file per translation unit), game/units/_gaps/<range>.c,
  and, without translation units (older layouts, --layout):
  game/classes/<Class>.c, game/classes/_unnamed/vt8C26XXXX.c, game/modules/<module>.c,
  third_party/<island>.c, sdk/<library>.c, sdk/_unattributed/<gap>.c,
  runtime/MSLRuntimeDC.c, include/types.h, include/prototypes.h, INDEX.md, index.csv

Every function of the export is placed exactly once: the rules of source-layout.csv are
applied in order (rule-major: each rule sees the placements of the previous ones), the first
rule that matches wins. Output is deterministic (sorted, no timestamp).

Usage
  python3 tools/gen_sources.py [--out build/src] [--decomp build/decomp]
  python3 tools/gen_sources.py --check     # generate twice, verify placement/index/determinism
  python3 tools/gen_sources.py --layout FILE   # other placement rules (e.g. an older layout)
"""
import argparse
import bisect
import collections
import csv
import hashlib
import os
import re
import shutil
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SYM = os.path.join(ROOT, 'symbols')
HDR = re.compile(r'^// ([0-9A-F]{8})  size (\d+)  name-source (\w+)$')
CONF_RANK = {'certain': 3, 'probable': 2, 'speculative': 1, '': 0}


def rd(name):
    path = os.path.join(SYM, name)
    if not os.path.exists(path):
        return None
    with open(path, newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def h(a):
    return int(a, 16)


def A(x):
    return '%08X' % x


# ----------------------------------------------------------------------------- inputs

class Func:
    __slots__ = ('addr', 'size', 'source', 'name', 'body', 'cname', 'proto', 'block',
                 'file', 'rule', 'cls', 'conf', 'line')


def parse_export(ddir):
    funcs = []
    files = sorted(f for f in os.listdir(ddir) if re.match(r'^8C[0-9A-F]{2}xxxx\.c$', f))
    if not files:
        sys.exit('gen_sources: no export in %s (run tools/rebuild.sh step 5)' % ddir)
    for fn in files:
        with open(os.path.join(ddir, fn), encoding='utf-8', errors='replace') as f:
            lines = f.read().split('\n')
        cur = None
        for ln in lines:
            m = HDR.match(ln)
            if m:
                cur = Func()
                cur.addr, cur.size, cur.source = h(m.group(1)), int(m.group(2)), m.group(3)
                cur.body = []
                cur.block = fn[:-2]
                funcs.append(cur)
            elif cur is not None:
                cur.body.append(ln)
    for fu in funcs:
        while fu.body and not fu.body[0].strip():
            fu.body.pop(0)
        while fu.body and not fu.body[-1].strip():
            fu.body.pop()
        fu.cname, fu.proto = signature(fu.body)
    funcs.sort(key=lambda x: x.addr)
    return funcs


def signature(body):
    """C identifier and prototype from Ghidra's text (comments dropped)."""
    if any(l.startswith('// DECOMPILATION FAILED') for l in body):
        return None, None
    sig = []
    for l in body:
        if l.strip() == '{':
            break
        sig.append(l)
    text = re.sub(r'/\*.*?\*/', ' ', '\n'.join(sig), flags=re.S)
    text = ' '.join(text.split())
    m = re.search(r'([A-Za-z_][A-Za-z0-9_]*)\s*\(', text)
    return (m.group(1) if m else None), (text + ';' if text else None)


def load_tu():
    """symbols/translation-units.csv -> sorted list of (start, end, row); kind in row['kind']."""
    rows = rd('translation-units.csv')
    if not rows:
        return []
    out = []
    for r in rows:
        ev = r['evidence'].split(';')[0]
        r['kind'] = 'island' if ev == 'island' else 'gap' if ev == 'gap' else 'unit'
        out.append((h(r['start']), h(r['end']), r))
    out.sort(key=lambda x: x[0])
    for (s1, e1, r1), (s2, e2, r2) in zip(out, out[1:]):
        if s2 <= e1:
            sys.exit('gen_sources: translation-units.csv: overlapping rows %s and %s' % (r1['start'], r2['start']))
    return out


def unit_path(r):
    if r['kind'] == 'gap':
        # phase 13 (docs/59): a gap named after its content keeps its range and shows its label
        lab = '' if r['name'].startswith('gap_') else '_' + r['name']
        return 'game/units/_gaps/%s-%s%s.c' % (r['start'], r['end'], lab)
    return 'game/units/%s.c' % r['name']


def load_symbols(layout=None, with_tu=True):
    S = {}
    S['functions'] = {h(r['address']): r for r in rd('functions.csv')}
    S['methods'] = {h(r['address']): r for r in rd('method-names.csv')}
    S['hier'] = rd('class-hierarchy.csv')
    S['classes_csv'] = rd('classes.csv') or []
    S['vtables'] = rd('vtables.csv')
    S['fnames'] = {h(r['address']): r for r in (rd('function-names.csv') or [])}
    S['sdkm'] = {h(r['address']): r for r in (rd('sdk-matches.csv') or [])}
    S['mmap'] = [(h(r['start']), h(r['end']), r['name']) for r in rd('memory-map.csv')]
    S['tu'] = load_tu() if with_tu else []
    with open(layout or os.path.join(SYM, 'source-layout.csv'), newline='', encoding='utf-8') as f:
        rows = list(csv.reader(f))
    if rows[0] != ['pattern', 'target', 'reason'] or any(len(r) != 3 for r in rows[1:]):
        sys.exit('gen_sources: source-layout.csv must have exactly 3 columns pattern,target,reason')
    S['rules'] = [dict(pattern=r[0], target=r[1], reason=r[2]) for r in rows[1:]]
    # vtable -> class (named classes; unnamed vtables get a structural pseudo-class)
    vt_class = {}
    for r in S['hier']:
        vt_class[r['vtable']] = r['class'] or 'vt' + r['vtable']
    S['vt_class'] = vt_class
    known = set(c for c in vt_class.values())
    known |= set(r['class'] for r in S['classes_csv'])
    known |= set(r['class'] for r in S['methods'].values())
    S['known_classes'] = known
    return S


def region_of(mmap, a):
    for s, e, n in mmap:
        if s <= a < e:
            return re.sub(r'_var\d+$', '', n)
    return 'none'


def norm_lib(lib):
    """One file name per SDK library, whatever the source: `libninja` (CRC signature names
    rNN.libninja.a._sym) and `ninja.elf.lib` (sdk-matches.csv) both give `ninja`."""
    lib = os.path.basename(lib.strip())
    while True:
        b = re.sub(r'\.(a|lib|LIB|elf|obj|o)$', '', lib)
        if b == lib:
            break
        lib = b
    return re.sub(r'^lib', '', lib)


def lib_of_func(S, f):
    """SDK library of a function, from sdk-matches.csv or from a CRC signature name."""
    if f.addr in S['sdkm']:
        return norm_lib(S['sdkm'][f.addr]['library'])
    m = re.match(r'^r\d+\.(lib\w+)\.a\.', f.name)
    return norm_lib(m.group(1)) if m else None


def class_path(cls):
    if re.match(r'^vt8C[0-9A-F]{6}$', cls):
        return 'game/classes/_unnamed/%s.c' % cls
    return 'game/classes/%s.c' % cls


def name_conf(S, fu):
    """Confidence attached to the function's current name, from the symbol files."""
    if fu.addr in S['sdkm']:
        return 'certain'
    if fu.addr in S['methods']:
        return S['methods'][fu.addr]['confidence']
    if fu.addr in S['fnames']:
        return S['fnames'][fu.addr]['confidence']
    return 'probable'


# ----------------------------------------------------------------------------- placement

def place(funcs, S):
    by_addr = {f.addr: f for f in funcs}
    hier_by_vt = {r['vtable']: r for r in S['hier']}
    # ctor/dtor -> class (a function shared by several classes is ambiguous and skipped)
    cd = collections.defaultdict(set)
    cd_conf = {}
    for r in S['hier']:
        for k in ('ctor', 'dtor'):
            for a in filter(None, r[k].split(';')):
                cd[h(a)].add(S['vt_class'][r['vtable']])
                cd_conf[h(a)] = r['confidence']
    # installers -> containing function -> classes
    starts = [f.addr for f in funcs]
    inst = collections.defaultdict(set)
    for r in S['vtables']:
        cls = S['vt_class'].get(r['vtable'])
        if not cls:
            continue
        for a in r['installers'].split():
            x = h(a)
            i = bisect.bisect_right(starts, x) - 1
            if i >= 0 and x < funcs[i].addr + max(funcs[i].size, 1):
                inst[funcs[i].addr].add(cls)
    known = sorted(S['known_classes'], key=lambda c: (-len(c), c))
    vtre = re.compile(r'^vt(8C[0-9A-F]{6})_')
    regions = {f.addr: region_of(S['mmap'], f.addr) for f in funcs}

    def prefix_class(name):
        m = vtre.match(name)
        if m and m.group(1) in S['vt_class']:
            return S['vt_class'][m.group(1)]
        for c in known:
            if name.startswith(c + '_'):
                return c
        return None

    def set_place(f, path, rule, cls, conf):
        f.file, f.rule, f.cls, f.conf = path, rule, cls or '', conf

    for f in funcs:
        f.file = None
        f.name = S['functions'][f.addr]['name'] if f.addr in S['functions'] else (f.cname or 'FUN_%08x' % f.addr)
    stats = collections.OrderedDict()
    for idx, rule in enumerate(S['rules']):
        kind, _, arg = rule['pattern'].partition(':')
        tgt = rule['target']
        rid = '%02d %s' % (idx + 1, kind)
        todo = [f for f in funcs if f.file is None]
        n0 = len(todo)
        if kind == 'sdk-match':
            for f in todo:
                if f.addr in S['sdkm']:
                    set_place(f, tgt.replace('{library}', norm_lib(S['sdkm'][f.addr]['library'])),
                              rid, '', 'certain')
        elif kind == 'range':
            lo, hi = (h(x) for x in arg.split('-'))
            for f in todo:
                if lo <= f.addr <= hi:
                    named = not f.name.startswith('FUN_')
                    conf = 'certain' if (tgt.startswith('runtime/') and named) or f.addr in S['sdkm'] else 'probable'
                    set_place(f, tgt, rid, '', conf)
        elif kind == 'name':
            rx = re.compile(arg)
            for f in todo:
                m = rx.search(f.name)
                if m:
                    path = tgt
                    for i, g in enumerate(m.groups(), 1):
                        path = path.replace('{%d}' % i, g or '')
                    if path.startswith('sdk/'):
                        path = 'sdk/%s.c' % norm_lib(path[4:-2])
                    set_place(f, path, rid, '', name_conf(S, f))
        elif kind == 'sdk-neighbor':
            regs = set(arg.split(';'))
            seq = [f for f in funcs if regions[f.addr] in regs]
            lib_of = {}
            for f in seq:
                if f.file and f.file.startswith('sdk/') and not f.file.startswith('sdk/_'):
                    lib_of[f.addr] = f.file[4:-2]
            for i, f in enumerate(seq):
                if f.file is not None:
                    continue
                prev = nxt = None
                for j in range(i - 1, -1, -1):
                    if seq[j].addr in lib_of:
                        prev = seq[j]
                        break
                for j in range(i + 1, len(seq)):
                    if seq[j].addr in lib_of:
                        nxt = seq[j]
                        break
                lp = lib_of.get(prev.addr) if prev else None
                ln = lib_of.get(nxt.addr) if nxt else None
                if lp and lp == ln:
                    set_place(f, tgt.replace('{library}', lp), rid, '', 'probable')
                else:
                    gap = '%s__%s' % (lp or 'start', ln or 'end')
                    set_place(f, 'sdk/_unattributed/%s.c' % gap, rid + ' (gap)', '', 'speculative')
        elif kind == 'method':
            for f in todo:
                if f.addr in S['methods']:
                    m = S['methods'][f.addr]
                    cls = m['class']
                    if re.match(r'^vt8C[0-9A-F]{6}$', cls) and cls[2:] in S['vt_class']:
                        cls = S['vt_class'][cls[2:]]
                    set_place(f, class_path(cls), rid, cls, m['confidence'])
        elif kind == 'ctor-dtor':
            for f in todo:
                if len(cd.get(f.addr, ())) == 1:
                    cls = next(iter(cd[f.addr]))
                    set_place(f, class_path(cls), rid, cls, cd_conf[f.addr])
        elif kind == 'class-prefix':
            for f in todo:
                cls = prefix_class(f.name)
                if cls:
                    set_place(f, class_path(cls), rid, cls, name_conf(S, f))
        elif kind == 'vtable-installer':
            for f in todo:
                if len(inst.get(f.addr, ())) == 1:
                    cls = next(iter(inst[f.addr]))
                    set_place(f, class_path(cls), rid, cls, 'probable')
        elif kind == 'class-neighbor':
            seq = [f for f in funcs if regions[f.addr] == 'game_text']
            placed_cls = [f.cls if (f.file and f.file.startswith('game/classes/')) else
                          (None if f.file is None else '') for f in seq]
            # nearest placed neighbour before/after; '' = placed outside a class (breaks)
            prev = [None] * len(seq)
            last = None
            for i, c in enumerate(placed_cls):
                prev[i] = last
                if c is not None:
                    last = c
            nxt = [None] * len(seq)
            last = None
            for i in range(len(seq) - 1, -1, -1):
                nxt[i] = last
                if placed_cls[i] is not None:
                    last = placed_cls[i]
            for i, f in enumerate(seq):
                if f.file is None and prev[i] and prev[i] == nxt[i]:
                    set_place(f, class_path(prev[i]), rid, prev[i], 'speculative')
        elif kind == 'thunk':
            for f in todo:
                m = re.match(r'^thunk_FUN_([0-9a-f]{8})$', f.name)
                t = by_addr.get(int(m.group(1), 16)) if m else None
                if t is not None and t.file and t.file.startswith('game/classes/'):
                    set_place(f, t.file, rid, t.cls, 'speculative' if t.conf == 'speculative' else 'probable')
        elif kind == 'translation-unit':
            # one file per translation unit of symbols/translation-units.csv: the free
            # functions of a unit with indices are placed (speculative), those of a gap
            # stay "non classé"; the game functions already placed (classes, themes) are
            # regrouped into the file of their unit, with their rule, class and confidence
            tu = [x for x in S['tu'] if x[2]['kind'] != 'island']
            tstarts = [x[0] for x in tu]
            moved = 0
            for f in funcs:
                k = bisect.bisect_right(tstarts, f.addr) - 1
                if k < 0 or f.addr > tu[k][1]:
                    continue
                r = tu[k][2]
                path = tgt.replace('{unit}', r['name']) if r['kind'] == 'unit' else unit_path(r)
                if f.file is None:
                    if r['kind'] == 'gap':
                        set_place(f, path, rid + ' (trou)', '', '')
                    else:
                        set_place(f, path, rid, '', 'speculative')
                elif f.file.startswith('game/') and f.file != path:
                    f.file = path
                    moved += 1
            S['tu_moved'] = moved
        elif kind == 'module-run':
            reg, _, mn = arg.partition(';')
            mn = int(mn or 1)
            seq = [f for f in funcs if regions[f.addr] == reg]
            runs = []
            cur = []
            for f in seq:
                if f.file is None:
                    cur.append(f)
                elif cur:  # any placed function (class, island, thematic module) ends the run
                    runs.append(cur)
                    cur = []
            if cur:
                runs.append(cur)
            for run in runs:
                nm = '%s-%s' % (A(run[0].addr), A(run[-1].addr))
                for f in run:
                    if len(run) >= mn:
                        set_place(f, tgt.replace('{run}', nm), rid, '', '')
                    else:  # short run: pooled per 64 KiB block, the run stays in the comment
                        set_place(f, os.path.dirname(tgt) + '/misc_%s.c' % f.block, rid + ' (plage courte ' + nm + ')', '', '')
        elif kind == 'block':
            for f in todo:
                set_place(f, tgt.replace('{block}', f.block), rid, '', '')
        else:
            sys.exit('gen_sources: unknown rule kind %r' % kind)
        stats[rid] = (n0 - sum(1 for f in funcs if f.file is None), rule)
    left = [f for f in funcs if f.file is None]
    return stats, left, regions


# ----------------------------------------------------------------------------- output

def category(path):
    if path.startswith('game/units/_gaps/'):
        return 'game/units/_gaps (trous)'
    if path.startswith('game/units/'):
        return 'game/units'
    if path.startswith('game/classes/_unnamed/'):
        return 'game/classes (vtable anonyme)'
    if path.startswith('game/classes/'):
        return 'game/classes'
    if path.startswith('game/modules/'):
        return 'game/modules'
    if path.startswith('sdk/_unattributed/'):
        return 'sdk/_unattributed'
    return path.split('/')[0]


def write(out, funcs, S, stats, regions):
    if os.path.exists(out):
        shutil.rmtree(out)
    os.makedirs(out)
    files = collections.defaultdict(list)
    for f in funcs:
        files[f.file].append(f)
    rules = {('%02d %s' % (i + 1, r['pattern'].partition(':')[0])): r for i, r in enumerate(S['rules'])}
    hier_by_cls = collections.defaultdict(list)
    for r in S['hier']:
        hier_by_cls[S['vt_class'][r['vtable']]].append(r)

    def chain(vt):
        out_ = []
        seen = set()
        while vt and vt not in seen:
            seen.add(vt)
            r = next((x for x in S['hier'] if x['vtable'] == vt), None)
            if not r:
                break
            out_.append(S['vt_class'][vt])
            vt = r['parent_vtable']
        return out_

    tu_rows = collections.defaultdict(list)
    for x in S['tu']:
        if x[2]['kind'] != 'island':
            tu_rows[unit_path(x[2]) if x[2]['kind'] == 'gap' else 'game/units/%s.c' % x[2]['name']].append(x[2])
    for path in sorted(files):
        fl = files[path]
        hdr = ['/* %s' % path,
               ' * PSO Ver.2 DC USA (2OEF) - arborescence de sources non-matching, générée par',
               ' * tools/gen_sources.py depuis l\'export Ghidra build/decomp/. Ne pas éditer.',
               ' *',
               ' * Règle(s) de placement (symbols/source-layout.csv) :']
        used = collections.Counter(f.rule.split(' (')[0] for f in fl)
        for rid in sorted(used):
            r = rules[rid]
            hdr.append(' *   [%s] %s -> %s : %s (%d fonction(s))' % (
                rid, r['pattern'], r['target'], r['reason'], used[rid]))
        if path.startswith('game/units/'):
            hdr.append(' *')
            for r in tu_rows.get(path, []):
                if r['start'] == r['end'] and r['evidence'].startswith('sinit'):
                    hdr.append(' * Initialiseur statique %s (%s) : %s' % (r['start'], r['evidence'], r['note']))
                    continue
                hdr.append(' * Unité de traduction %s : %s-%s (symbols/translation-units.csv, docs/22)' % (
                    r['name'], r['start'], r['end']))
                hdr.append(' *   indices : %s ; confiance : %s' % (r['evidence'], r['confidence'] or 'aucune (trou)'))
                hdr.append(' *   %s' % r['note'])
        cls_in = collections.Counter(f.cls for f in fl if f.cls)
        if path.startswith('game/classes/') or (path.startswith('game/units/') and cls_in):
            for cls, k in sorted(cls_in.items(), key=lambda kv: (-kv[1], kv[0])):
                hdr.append(' *')
                hdr.append(' * Classe : %s (%d fonction(s) dans ce fichier)' % (cls, k))
                for r in sorted(hier_by_cls.get(cls, []), key=lambda x: x['vtable']):
                    hdr.append(' *   vtable %s  héritage : %s  ctor %s  dtor %s  (%s, %s)' % (
                        r['vtable'], ' : '.join(chain(r['vtable'])), r['ctor'] or '-', r['dtor'] or '-',
                        r['provenance'], r['confidence']))
        hdr.append(' *')
        hdr.append(' * %d fonction(s), %s-%s, par adresse croissante. Confiance du placement : %s' % (
            len(fl), A(fl[0].addr), A(fl[-1].addr),
            ', '.join('%s %d' % (k or 'aucune (non classé)', v) for k, v in
                      sorted(collections.Counter(f.conf for f in fl).items(), key=lambda kv: -CONF_RANK[kv[0]]))))
        hdr.append(' */')
        hdr.append('')
        hdr.append('#include "%sinclude/types.h"' % ('../' * path.count('/')))
        hdr.append('#include "%sinclude/prototypes.h"' % ('../' * path.count('/')))
        hdr.append('')
        lines = hdr
        for f in fl:
            lines.append('')
            f.line = len(lines) + 1
            lib = lib_of_func(S, f)
            lines.append('// %s  %s  size %d  [%s; %s%s%s]' % (
                A(f.addr), f.name, f.size, f.rule, f.conf or 'non classé',
                '; classe ' + f.cls if f.cls else '', '; bibliothèque SDK ' + lib if lib else ''))
            lines.extend(f.body)
            lines.append('')
        os.makedirs(os.path.dirname(os.path.join(out, path)), exist_ok=True)
        with open(os.path.join(out, path), 'w', encoding='utf-8', newline='\n') as w:
            w.write('\n'.join(lines) + '\n')

    # include/types.h
    tdir = os.path.join(SYM, 'types')
    order = ['base.h', 'objects.h', 'classes.h', 'commands.h', 'globals.h']
    hs = [x for x in order if os.path.exists(os.path.join(tdir, x))]
    hs += sorted(x for x in os.listdir(tdir) if x.endswith('.h') and x not in hs)
    os.makedirs(os.path.join(out, 'include'))
    with open(os.path.join(out, 'include/types.h'), 'w', encoding='utf-8', newline='\n') as w:
        w.write('/* include/types.h - agrégat de symbols/types/*.h (ordre : %s).\n'
                ' * Généré par tools/gen_sources.py. Ne pas éditer : modifier symbols/types/. */\n'
                '#ifndef PSOV2_TYPES_H\n#define PSOV2_TYPES_H\n' % ', '.join(hs))
        for x in hs:
            with open(os.path.join(tdir, x), encoding='utf-8') as r:
                w.write('\n/* ===== symbols/types/%s ===== */\n' % x)
                w.write(r.read().rstrip('\n') + '\n')
        w.write('\n#endif /* PSOV2_TYPES_H */\n')
    # include/prototypes.h
    with open(os.path.join(out, 'include/prototypes.h'), 'w', encoding='utf-8', newline='\n') as w:
        w.write('/* include/prototypes.h - prototypes de toutes les fonctions de l\'export, par adresse.\n'
                ' * Signature telle que Ghidra la décompile (types Ghidra : undefined4, dword...).\n'
                ' * Les noms SDK rNN.libX.a._sym deviennent rNN_libX_a__sym (identifiant C de Ghidra).\n'
                ' * Généré par tools/gen_sources.py. Ne pas éditer. */\n'
                '#ifndef PSOV2_PROTOTYPES_H\n#define PSOV2_PROTOTYPES_H\n\n')
        cur = None
        for f in funcs:
            if f.block != cur:
                cur = f.block
                w.write('\n/* ---- %s ---- */\n' % cur)
            if f.proto:
                w.write('%s /* %s %s */\n' % (f.proto, A(f.addr), f.file))
            else:
                w.write('/* %s %s : décompilation échouée, pas de prototype */\n' % (A(f.addr), f.name))
        w.write('\n#endif /* PSOV2_PROTOTYPES_H */\n')
    # index.csv
    with open(os.path.join(out, 'index.csv'), 'w', encoding='utf-8', newline='') as w:
        cw = csv.writer(w, lineterminator='\n')
        cw.writerow(['address', 'name', 'file', 'line', 'class', 'confidence'])
        for f in funcs:
            cw.writerow([A(f.addr), f.name, f.file, f.line, f.cls, f.conf])
    write_index_md(out, funcs, files, S, stats)


def write_index_md(out, funcs, files, S, stats):
    L = ['# Arborescence de sources — PSO Ver.2 DC USA (2OEF)', '',
         'Généré par `tools/gen_sources.py` depuis l\'export Ghidra et `symbols/`. Ne pas éditer.',
         'Règles : `symbols/source-layout.csv` ; documentation : `docs/18-source-tree.md`.',
         'Index complet par fonction : [`index.csv`](index.csv) (`address,name,file,line,class,confidence`).',
         'Prototypes : [`include/prototypes.h`](include/prototypes.h) ; types : [`include/types.h`](include/types.h).', '']
    cat = collections.Counter(category(f.file) for f in funcs)
    catf = collections.Counter(category(p) for p in files)
    L += ['## Résumé', '', '| Catégorie | Fichiers | Fonctions | Octets |', '|---|---:|---:|---:|']
    catb = collections.Counter()
    for f in funcs:
        catb[category(f.file)] += f.size
    for k in sorted(cat):
        L.append('| `%s` | %d | %d | %d |' % (k, catf[k], cat[k], catb[k]))
    L.append('| **total** | %d | %d | %d |' % (len(files), len(funcs), sum(catb.values())))
    L += ['', '### Fonctions par règle', '', '| # | Motif | Cible | Fonctions |', '|---|---|---|---:|']
    for rid, (n, r) in stats.items():
        L.append('| %s | `%s` | `%s` | %d |' % (rid.split()[0], r['pattern'], r['target'], n))
    # classes tree
    L += ['', '## Classes', '',
          'Arbre d\'héritage de `symbols/class-hierarchy.csv` (une ligne par vtable ; `nF` = fonctions du '
          'fichier de la classe). Les vtables sans nom de classe sont des pseudo-classes `vt8C26XXXX` '
          'rangées dans `game/classes/_unnamed/`.', '']
    cls_count = collections.Counter(f.cls for f in funcs if f.file.startswith('game/') and f.cls)
    cls_files = collections.defaultdict(collections.Counter)
    for f in funcs:
        if f.file.startswith('game/') and f.cls:
            cls_files[f.cls][f.file] += 1

    def cls_link(cls):
        n = cls_count.get(cls, 0)
        if not n:
            return '`%s` (0F)' % cls
        fl_ = sorted(cls_files[cls].items(), key=lambda kv: (-kv[1], kv[0]))
        more = '' if len(fl_) == 1 else ', ' + ', '.join('[%s](%s) %d' % (os.path.basename(p_)[:-2], p_, k)
                                                          for p_, k in fl_[1:])
        return '[`%s`](%s) (%dF%s)' % (cls, fl_[0][0], n, more)
    children = collections.defaultdict(list)
    vts = {r['vtable']: r for r in S['hier']}
    roots = []
    for r in S['hier']:
        p = r['parent_vtable']
        if p and p in vts:
            children[p].append(r['vtable'])
        else:
            roots.append(r['vtable'])
    seen_cls = set()

    def emit(vt, depth, seen):
        if vt in seen:
            return
        seen.add(vt)
        cls = S['vt_class'][vt]
        link = cls_link(cls)
        seen_cls.add(cls)
        L.append('%s- %s — vtable `%s` %s' % ('  ' * depth, link, vt, vts[vt]['confidence']))
        for c in sorted(children[vt], key=lambda v: (S['vt_class'][v], v)):
            emit(c, depth + 1, seen)

    seen = set()
    for vt in sorted(roots, key=lambda v: (-len(children[v]), S['vt_class'][v], v)):
        emit(vt, 0, seen)
    extra = sorted(c for c in cls_count if c not in seen_cls)
    if extra:
        L += ['', '### Classes sans vtable dans la hiérarchie', '']
        for c in extra:
            L.append('- %s' % cls_link(c))
    # translation units
    if any(p.startswith('game/units/') for p in files):
        rid_target = {('%02d %s' % (i + 1, r['pattern'].partition(':')[0])): r['target'] for i, r in enumerate(S['rules'])}
        themes = collections.defaultdict(collections.Counter)
        for f in funcs:
            t = rid_target.get(f.rule.split(' (')[0], '')
            if f.rule.split()[1] == 'name' and t.startswith('game/modules/'):
                themes[os.path.basename(t)[:-2]][f.file] += 1
        rows_by_path = collections.defaultdict(list)
        for x in S['tu']:
            r = x[2]
            if r['kind'] == 'unit' and not r['evidence'].startswith('sinit'):
                rows_by_path['game/units/%s.c' % r['name']].append(r)
        L += ['', '## Unités de traduction (`game/units/`)', '',
              'Un fichier par unité de `symbols/translation-units.csv` (`tools/translation_units.py`, '
              '`docs/22-translation-units.md`), nommé d\'après sa classe dominante, son thème ou la première chaîne de '
              'son pool. Les trous (texte sans indice entre deux unités) sont dans `game/units/_gaps/`.', '',
              '| Fichier | Plage | Fonctions | dont nommées | Classes (fonctions) | Indices | Confiance |',
              '|---|---|---:|---:|---|---|---|']
        for p in sorted(x for x in files if x.startswith('game/units/') and not x.startswith('game/units/_gaps/')):
            fl = files[p]
            rr = rows_by_path.get(p, [{}])[0]
            cc = collections.Counter(f.cls for f in fl if f.cls)
            L.append('| [`%s`](%s) | %s–%s | %d | %d | %s | %s | %s |' % (
                p[len('game/units/'):], p, A(fl[0].addr), A(fl[-1].addr), len(fl),
                sum(1 for f in fl if not f.name.startswith('FUN_')),
                ' '.join('%s %d' % kv for kv in sorted(cc.items(), key=lambda kv: (-kv[1], kv[0]))[:3]),
                rr.get('evidence', ''), rr.get('confidence', '')))
        gaps = sorted(x for x in files if x.startswith('game/units/_gaps/'))
        L += ['', '### Trous (`game/units/_gaps/`) : %d fichiers, %d fonctions' % (
            len(gaps), sum(len(files[p]) for p in gaps)), '']
        L.append(' '.join('[`%s`](%s) (%d)' % (os.path.basename(p)[:-2], p, len(files[p])) for p in gaps))
        if themes:
            L += ['', '### Thèmes (règles `name:`) répartis dans les unités', '',
                  '| Thème | Fonctions | Fichiers |', '|---|---:|---|']
            for t in sorted(themes):
                L.append('| `%s` | %d | %s |' % (t, sum(themes[t].values()), ', '.join(
                    '[%s](%s) %d' % (os.path.basename(p)[:-2], p, k)
                    for p, k in sorted(themes[t].items(), key=lambda kv: (-kv[1], kv[0])))))
    # modules
    if any(p.startswith('game/modules/') for p in files):
        L += ['', '## Modules du jeu (`game/modules/`)', '',
              'Modules thématiques (règles `name:`) puis plages d\'adresses du reste du code du jeu.', '',
              '| Fichier | Plage | Fonctions | dont nommées |', '|---|---|---:|---:|']
    for p in sorted((x for x in files if x.startswith('game/modules/')),
                    key=lambda x: (bool(re.match(r'^(8C|misc_)', os.path.basename(x))), x)):
        fl = files[p]
        L.append('| [`%s`](%s) | %s–%s | %d | %d |' % (
            p[len('game/modules/'):], p, A(fl[0].addr), A(fl[-1].addr), len(fl),
            sum(1 for f in fl if not f.name.startswith('FUN_'))))
    for title, pref in (('Bibliothèques SDK (`sdk/`)', 'sdk/'), ('Îlots tiers SHC (`third_party/`)', 'third_party/'),
                        ('Runtime C++ (`runtime/`)', 'runtime/')):
        L += ['', '## ' + title, '', '| Fichier | Plage (min–max) | Fonctions | dont nommées |', '|---|---|---:|---:|']
        for p in sorted(x for x in files if x.startswith(pref)):
            fl = files[p]
            L.append('| [`%s`](%s) | %s–%s | %d | %d |' % (
                p[len(pref):], p, A(fl[0].addr), A(fl[-1].addr), len(fl),
                sum(1 for f in fl if not f.name.startswith('FUN_'))))
    with open(os.path.join(out, 'INDEX.md'), 'w', encoding='utf-8', newline='\n') as w:
        w.write('\n'.join(L) + '\n')


# ----------------------------------------------------------------------------- driver

def generate(out, ddir, quiet=False, layout=None):
    t0 = time.time()
    S = load_symbols(layout)
    funcs = parse_export(ddir)
    stats, left, regions = place(funcs, S)
    if left:
        sys.exit('gen_sources: %d functions not placed (no fallback rule?)' % len(left))
    write(out, funcs, S, stats, regions)
    return funcs, S, stats, time.time() - t0


def tree_sha(out):
    hs = hashlib.sha1()
    for dp, dn, fn in sorted(os.walk(out)):
        dn.sort()
        for x in sorted(fn):
            p = os.path.join(dp, x)
            hs.update(os.path.relpath(p, out).encode() + b'\0')
            with open(p, 'rb') as f:
                hs.update(hashlib.sha1(f.read()).digest())
    return hs.hexdigest()


def print_stats(funcs, S, stats, dt):
    files = collections.defaultdict(list)
    for f in funcs:
        files[f.file].append(f)
    print('gen_sources: %d fonctions, %d fichiers, %.1f s' % (len(funcs), len(files), dt))
    cat = collections.Counter(category(f.file) for f in funcs)
    catf = collections.Counter(category(p) for p in files)
    for k in sorted(cat):
        print('  %-32s %5d fichiers %6d fonctions (%.1f %%)' % (k, catf[k], cat[k], 100.0 * cat[k] / len(funcs)))
    print('  par règle :')
    for rid, (n, r) in stats.items():
        print('    %6d  %s  %s -> %s' % (n, rid.split()[0], r['pattern'], r['target']))
    conf = collections.Counter(f.conf for f in funcs)
    print('  confiance du placement : ' + ', '.join('%s=%d' % (k or 'non-classé', v) for k, v in sorted(conf.items())))
    game = [f for f in funcs if f.file.startswith('game/')]
    cl = sum(1 for f in game if f.cls)
    thematic = sum(1 for f in game if not f.cls and f.conf and f.rule.split()[1] == 'name')
    tu = sum(1 for f in game if f.conf and f.rule.split()[1] == 'translation-unit')
    unc = sum(1 for f in game if not f.conf)
    print('  jeu : %d fonctions ; classes %d (%.1f %%) ; thèmes %d (%.1f %%) ; unité de traduction seule %d (%.1f %%) ; '
          'non classé (plages) %d (%.1f %%)' % (
              len(game), cl, 100.0 * cl / len(game), thematic, 100.0 * thematic / len(game),
              tu, 100.0 * tu / len(game), unc, 100.0 * unc / len(game)))
    if S.get('tu_moved') is not None:
        print('  unités de traduction : %d lignes dans translation-units.csv ; %d fonctions déjà placées regroupées '
              'dans le fichier de leur unité' % (len(S['tu']), S['tu_moved']))
    mods = collections.Counter()
    modf = collections.defaultdict(set)
    for f in game:
        if f.file.startswith('game/modules/') or f.file.startswith('game/units/'):
            b = os.path.basename(f.file)
            k = ('trous' if f.file.startswith('game/units/_gaps/') else
                 'misc (plages < seuil)' if b.startswith('misc_') else
                 'plages' if re.match(r'^8C[0-9A-F]{6}-8C[0-9A-F]{6}\.c$', b) else
                 'blocs' if re.match(r'^8C[0-9A-F]{2}xxxx\.c$', b) else
                 'trous' if f.file.startswith('game/units/_gaps/') else
                 'unités' if f.file.startswith('game/units/') else 'thématiques')
            mods[k] += 1
            modf[k].add(f.file)
    print('  modules/unités : ' + ' ; '.join('%s %d fichiers %d fonctions' % (k, len(modf[k]), mods[k]) for k in sorted(mods)))
    allc = sum(1 for f in funcs if f.conf)
    print('  global : classé %d (%.1f %%), non classé %d (%.1f %%)' % (
        allc, 100.0 * allc / len(funcs), len(funcs) - allc, 100.0 * (len(funcs) - allc) / len(funcs)))
    mism = [(A(f.addr), f.cname) for f in funcs if f.addr in S['functions'] and f.cname and
               re.sub(r'[^A-Za-z0-9_]', '_', S['functions'][f.addr]['name']) != f.cname]
    print('  noms : %d fonctions de l\'export absentes de functions.csv, %d dans functions.csv absentes de l\'export, '
          '%d noms C différents du nom de functions.csv %s' % (
              sum(1 for f in funcs if f.addr not in S['functions']),
              len(set(S['functions']) - set(f.addr for f in funcs)), len(mism), mism[:5]))


def check(out, ddir, layout=None):
    ok = True
    funcs, S, stats, dt = generate(out, ddir, layout=layout)
    print_stats(funcs, S, stats, dt)
    sha1 = tree_sha(out)
    # [1] every export function placed exactly once (count blocks in the generated files)
    seen = collections.Counter()
    for dp, dn, fn in os.walk(out):
        for x in fn:
            if x.endswith('.c'):
                with open(os.path.join(dp, x), encoding='utf-8') as f:
                    for ln in f:
                        m = re.match(r'^// ([0-9A-F]{8})  \S+  size \d+  \[', ln)
                        if m:
                            seen[h(m.group(1))] += 1
    exp = collections.Counter(f.addr for f in funcs)
    raw = 0
    for fn in os.listdir(ddir):
        if re.match(r'^8C[0-9A-F]{2}xxxx\.c$', fn):
            with open(os.path.join(ddir, fn), encoding='utf-8', errors='replace') as f:
                raw += sum(1 for ln in f if HDR.match(ln.rstrip('\n')))
    dup = [a for a, n in seen.items() if n != 1]
    missing = set(exp) - set(seen)
    extra = set(seen) - set(exp)
    r1 = not dup and not missing and not extra and raw == len(funcs) == sum(seen.values())
    print('[1] placement unique : %d fonctions dans l\'export, %d blocs placés, %d doublons, %d manquantes, %d en trop -> %s' % (
        raw, sum(seen.values()), len(dup), len(missing), len(extra), 'OK' if r1 else 'ÉCHEC'))
    ok &= r1
    # [2] index complete: every address and name resolves to file:line holding that function
    with open(os.path.join(out, 'index.csv'), newline='', encoding='utf-8') as f:
        idx = list(csv.DictReader(f))
    cache = {}
    bad = 0
    names = set()
    for r in idx:
        p = os.path.join(out, r['file'])
        if p not in cache:
            with open(p, encoding='utf-8') as f:
                cache[p] = f.read().split('\n')
        ln = cache[p][int(r['line']) - 1] if r['line'].isdigit() and 0 < int(r['line']) <= len(cache[p]) else ''
        if not ln.startswith('// %s  %s  ' % (r['address'], r['name'])):
            bad += 1
        names.add(r['name'])
    want_names = set(S['functions'][a]['name'] for a in exp if a in S['functions'])
    r2 = (len(idx) == len(funcs) and bad == 0 and set(h(r['address']) for r in idx) == set(exp)
          and want_names <= names)
    print('[2] index : %d lignes, %d adresses, %d noms distincts, %d lignes qui ne pointent pas sur leur fonction, '
          'noms de functions.csv non résolus %d -> %s' % (
              len(idx), len(set(r['address'] for r in idx)), len(names), bad, len(want_names - names),
              'OK' if r2 else 'ÉCHEC'))
    ok &= r2
    # [3] determinism
    tmp = out.rstrip('/') + '.check'
    generate(tmp, ddir, layout=layout)
    sha2 = tree_sha(tmp)
    shutil.rmtree(tmp)
    r3 = sha1 == sha2
    print('[3] déterminisme : sha %s / %s -> %s' % (sha1, sha2, 'OK' if r3 else 'ÉCHEC'))
    ok &= r3
    return ok


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--out', default=os.path.join(ROOT, 'build/src'))
    ap.add_argument('--decomp', default=os.path.join(ROOT, 'build/decomp'))
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--layout', default=None, help='placement rules (default symbols/source-layout.csv)')
    a = ap.parse_args()
    if a.check:
        ok = check(a.out, a.decomp, a.layout)
        print('gen_sources --check : %s' % ('OK' if ok else 'ÉCHEC'))
        sys.exit(0 if ok else 1)
    funcs, S, stats, dt = generate(a.out, a.decomp, layout=a.layout)
    print_stats(funcs, S, stats, dt)


if __name__ == '__main__':
    main()
