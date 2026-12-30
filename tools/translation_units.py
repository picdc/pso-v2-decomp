#!/usr/bin/env python3
"""Translation units of the game text (phase 5, chantier US3, tasks T008-T009).

Reconstructs the object files (C++ translation units, TU) that the linker concatenated in
the game text, from indices that survive the link (research R3):

  pool        string pool: CodeWarrior addresses the string literals of a TU through one
              base (`@stringBase0`) + offset; two functions that load the same base are in
              the same TU, two different bases are two different TUs
  class       functions attributed to the same class (vtable slot, ctor/dtor, vtable
              installer, <Class>_ prefix: rules of symbols/source-layout.csv, reused from
              tools/gen_sources.py)
  data        data word (.rodata/.data/.bss) whose users are all game functions close to
              each other: a file-static variable or constant
  call        callee whose callers are all close to it: a `static` helper
  vtable      functions that load the same vtable address (ctor, dtor, inline ctor)
  order       the linker keeps the object order in .text and in each data section: two data
              words of the same section whose order is the reverse of the order of their
              first users glue the text between those users into one TU
Each index is an interval of the text that one TU must contain (a TU is contiguous). Units
are the connected components of these intervals; a unit containing two string pools is
split where the fewest intervals cross. Islands (SHC third party, MSL runtime) come from
symbols/source-layout.csv. The text left between units without any index is written as
`gap` units: those functions stay "rangées seulement par plage d'adresses". Phase 13 (docs/59):
a gap is named after its content when it is grounded (gap_label: string pool, common name
prefix, single named function); it stays a gap (evidence `gap;label=...`).

Proved units (phase 13, FR-003, docs/59): a unit declared `// @unit NAME` in tests/mwshc whose
file passes (build/logs/00-proofs.log, same rule as tools/match_units.py) and whose range [first
@addr, last @addr] holds only proved functions is a fixed segment: forced cuts on both sides, no
cut inside, output name = the declared NAME (stable, independent of the export names). The
segment is extended over neighbours proved by a file without `@unit` (dtors.cpp, families_*.cpp)
when a strong index (class, vtable, pool, theme) ties them to it. Inputs: tests/mwshc and the
proofs log only (run before this script by tools/rebuild.sh): no dependency on this CSV.

Static initializers (sinit_text, one per TU with global constructors) are attached to the
unit of their callees and data when it is unique.

Writes symbols/translation-units.csv: start,end,name,evidence,provenance,confidence,note
(disjoint ranges covering game_text and sinit_text, end inclusive = last function start).

Usage
  python3 tools/translation_units.py            # writes the CSV and prints statistics
  python3 tools/translation_units.py --stats    # statistics only (CSV not written)
  python3 tools/translation_units.py --validate # + validation (classes, data order)
Deterministic: same inputs, same CSV.
"""
import argparse
import bisect
import collections
import csv
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen_sources as GS  # noqa: E402
from sh4feat import Image  # noqa: E402

ROOT = GS.ROOT
OUT = os.path.join(ROOT, 'symbols', 'translation-units.csv')

TEXT = (0x8C010000, 0x8C26C140)
SINIT = (0x8C28D390, 0x8C28FB30)
SECTIONS = {  # data regions whose order follows the object order
    'rodata': (0x8C28FB30, 0x8C34D000),
    'vtables': (0x8C26C140, 0x8C28D390),
    'bss': (0x8C418C84, 0x8C5DDC20),
}
W = 32          # window (functions) of a "local" data word / static helper
W_CLASS = 64    # max distance between two consecutive functions of a class to glue them
MAX_USERS = 12  # a data word used by more functions is a global, not a file static


def A(x):
    return '%08X' % x


def sect(x):
    for k, (lo, hi) in SECTIONS.items():
        if lo <= x < hi:
            return k
    return None


# ----------------------------------------------------------------------------- inputs

def load():
    S = GS.load_symbols(with_tu=False)
    funcs = []
    for a, r in sorted(S['functions'].items()):
        f = GS.Func()
        f.addr, f.size, f.source, f.name = a, int(r['size']), r['source'], r['name']
        f.body, f.cname, f.proto, f.block = [], None, None, '%sxxxx' % A(a)[:4]
        funcs.append(f)
    # attribution rules only: everything that does not depend on the address alone
    keep = [r for r in S['rules'] if r['pattern'].partition(':')[0] not in
            ('class-neighbor', 'translation-unit', 'module-run', 'block')]
    rules = S['rules']
    S['rules'] = keep
    GS.place(funcs, S)
    S['rules'] = rules
    return S, funcs


def islands(S):
    """range: rules of source-layout.csv (SHC islands, MSL runtime) inside the game text."""
    out = []
    for r in S['rules']:
        kind, _, arg = r['pattern'].partition(':')
        if kind == 'range':
            lo, hi = (int(x, 16) for x in arg.split('-'))
            if TEXT[0] <= lo < TEXT[1]:
                out.append((lo, hi, r['target'], r['reason']))
    return sorted(out)


def proved_units():
    """[(name, file, [addresses])] of the passing `// @unit` files, and {address: file} of
    every passing @addr tag (tools/match_units.py rules: counter-proofs, @library and files the
    proofs log reports failed are excluded)."""
    import match_units as MU
    failed = MU.failed_files()
    tags = MU.passing_tags()
    out = []
    for p in MU.proof_files():
        rel = p.relative_to(MU.ROOT).as_posix()
        t = p.read_text()
        m = re.search(r'//\s*@unit\s+(\S+)', t)
        if not m or rel in failed or MU.not_counted(t):
            continue
        out.append((m.group(1), rel, sorted(int(a, 16) for a in
                                            re.findall(r'//\s*@addr\s+([0-9A-Fa-f]{8})', t))))
    return out, tags


def partial_unit_files():
    """{relative path: declared NAME} of the proof files declaring `// @unit-partial NAME`."""
    import match_units as MU
    out = {}
    for p in MU.proof_files():
        m = re.search(r'//\s*@unit-partial\s+(\S+)', p.read_text())
        if m:
            out[p.relative_to(MU.ROOT).as_posix()] = m.group(1)
    return out


def fixed_segments(text, idx, edges, pools=None):
    """[(lo, hi, name, file, ext, merged)] text-index segments of the complete proved units (see
    the module docstring); ext = number of neighbours added by the extension; merged = names of
    the adjacent proved units folded in (phase 20, docs/89 §3). Overlapping declarations are
    dropped (printed)."""
    units, tags = proved_units()
    unit_files = {f for _, f, _ in units}
    # phase 68 (docs/171): a file declaring `@unit-partial OTHER` keeps its functions in OTHER; only
    # a partial file of the same unit (`@unit-partial NAME`) may join NAME's extension
    partial = partial_unit_files()
    segs = []
    for name, rel, addrs in units:
        ii = sorted(idx[a] for a in addrs if a in idx)
        if not ii:
            continue
        lo, hi = ii[0], ii[-1]
        if any(text[k].addr not in tags for k in range(lo, hi + 1)):
            continue            # not complete: left to the heuristic (match_units reports it)
        segs.append([lo, hi, name, rel, 0])
    segs.sort()
    bad = set()
    for x, y in zip(segs, segs[1:]):
        if y[0] <= x[1]:
            bad.update((x[2], y[2]))
    if bad:
        print('translation_units: unités prouvées qui se chevauchent, ignorées : %s' % ' '.join(sorted(bad)))
    segs = [g for g in segs if g[2] not in bad]
    # extension over neighbours proved by a file without @unit, tied by a strong index
    strong = collections.defaultdict(set)
    for i, j, k, _ in edges:
        if k in STRONG:
            strong[i].add(j)
            strong[j].add(i)

    def family(k, name):
        if not (0 <= k < len(text)) or tags.get(text[k].addr) is None:
            return False
        f = tags[text[k].addr]
        return f not in unit_files and partial.get(f, name) == name

    for g in segs:
        lo, hi = g[0], g[1]
        kl = lo
        while family(kl - 1, g[2]) and not any(h[0] <= kl - 1 <= h[1] for h in segs):
            kl -= 1
        kr = hi
        while family(kr + 1, g[2]) and not any(h[0] <= kr + 1 <= h[1] for h in segs):
            kr += 1
        # hull of the strong edges inside [kl, kr] that touch or span the segment
        a, b = lo, hi
        while True:
            na, nb = a, b
            for i in range(kl, kr + 1):
                for j in strong[i]:
                    if kl <= j <= kr and min(i, j) <= b and max(i, j) >= a:
                        na, nb = min(na, i, j), max(nb, i, j)
            if (na, nb) == (a, b):
                break
            a, b = na, nb
        g[4] = (lo - a) + (b - hi)
        g[0], g[1] = a, b
    # two extensions that meet: keep the first segment's, cut the second
    for x, y in zip(segs, segs[1:]):
        if y[0] <= x[1]:
            y[4] -= x[1] + 1 - y[0]
            y[0] = x[1] + 1
    # phase 20 (docs/89 §3): one class written as two adjacent proof files (`@unit A`, then
    # `@unit B`) is one translation unit: two proved segments that touch (no function between
    # them) and are tied by a class or vtable index are merged, unless each one has its own
    # string pool (one pool per unit). The name is the one equal to the class, else the first.
    tie = collections.defaultdict(set)
    for i, j, k, lab in edges:
        if k in ('class', 'vtable'):
            tie[(i, j)].add(lab)
    pool_at = collections.defaultdict(set)
    for b, us in (pools or {}).items():
        for u in us:
            pool_at[u].add(b)
    out = []
    for g in segs:
        g = list(g) + [[]]
        if out:
            x = out[-1]
            labs = set()
            if g[0] == x[1] + 1:
                for (i, j), ls in tie.items():
                    if x[0] <= i <= x[1] and g[0] <= j <= g[1]:
                        labs |= ls
            px = set().union(*(pool_at[k] for k in range(x[0], x[1] + 1)))
            pg = set().union(*(pool_at[k] for k in range(g[0], g[1] + 1)))
            if labs and not (px and pg and px != pg):
                keep = g if g[2] in labs and x[2] not in labs else x
                x[5] = x[5] + [x[2] if keep is g else g[2]] + g[5]
                x[1], x[4] = g[1], x[4] + g[4]
                x[2], x[3] = keep[2], keep[3]
                continue
        out.append(g)
    return [tuple(g) for g in out]


def attribution(f):
    """(kind, label) of a function's placement by gen_sources rules, or None."""
    if not f.file:
        return None
    if f.file.startswith('game/classes/'):
        return ('class', f.cls)
    if f.file.startswith('game/modules/'):
        return ('theme', os.path.basename(f.file)[:-2])
    if f.file.startswith('sdk/'):
        return ('sdk', os.path.basename(f.file)[:-2])
    return ('other', f.file)


# ----------------------------------------------------------------------------- evidence

def pool_bases(im, a, ft):
    """String pool bases loaded by the function: a literal that is a string start and from
    which the function addresses at least one other string by offset."""
    lits = sorted(L for L in ft.lits if SECTIONS['rodata'][0] <= L < SECTIONS['rodata'][1])
    out = set()
    for s in ft.strings:
        if s in ft.lits:
            continue
        i = bisect.bisect_right(lits, s) - 1
        if i >= 0 and s - lits[i] < 0x2000 and lits[i] in ft.strings:
            out.add(lits[i])
    return out


def build(S, funcs, im):
    isl = islands(S)

    def in_island(a):
        return any(lo <= a <= hi for lo, hi, _, _ in isl)

    text = [f for f in funcs if TEXT[0] <= f.addr < TEXT[1] and not in_island(f.addr)
            and not (f.file and f.file.startswith('sdk/'))]
    idx = {f.addr: i for i, f in enumerate(text)}
    feats = {f.addr: im.features(f.addr) for f in funcs
             if TEXT[0] <= f.addr < TEXT[1] or SINIT[0] <= f.addr < SINIT[1]}
    # all users (whole program, SDK included) of each data word
    allusers = collections.defaultdict(set)
    for f in funcs:
        if f.addr in feats:
            for L in feats[f.addr].lits:
                if sect(L):
                    allusers[L].add(f.addr)
    callers = collections.defaultdict(set)
    for a, ft in feats.items():
        for c in ft.calls:
            if c != a:
                callers[c].add(a)

    edges = []  # (i, j, kind, label)   i < j indexes in `text`

    def add(i, j, kind, label):
        if i != j:
            edges.append((min(i, j), max(i, j), kind, label))

    # pool
    pools = {}
    pool_users = collections.defaultdict(list)
    for f in text:
        for b in pool_bases(im, f.addr, feats[f.addr]):
            pool_users[b].append(idx[f.addr])
    for b, us in pool_users.items():
        pools[b] = sorted(us)
        for u in us[1:]:
            add(us[0], u, 'pool', A(b))
    # class: consecutive functions of the same class within W_CLASS
    by_cls = collections.defaultdict(list)
    for i, f in enumerate(text):
        at = attribution(f)
        if at and at[0] == 'class':
            by_cls[at[1]].append(i)
    for c, ii in by_cls.items():
        for x, y in zip(ii, ii[1:]):
            if y - x <= W_CLASS:
                add(x, y, 'class', c)
    # theme (thematic name rules): consecutive functions of the same theme
    by_th = collections.defaultdict(list)
    for i, f in enumerate(text):
        at = attribution(f)
        if at and at[0] == 'theme':
            by_th[at[1]].append(i)
    for c, ii in by_th.items():
        for x, y in zip(ii, ii[1:]):
            if y - x <= W_CLASS:
                add(x, y, 'theme', c)
    # data words private to a window, vtables
    for L, us in allusers.items():
        if any(u not in idx for u in us) or len(us) > MAX_USERS:
            continue
        ii = sorted(idx[u] for u in us)
        if ii[-1] - ii[0] > W:
            continue
        kind = 'vtable' if sect(L) == 'vtables' else 'data'
        for u in ii[1:]:
            add(ii[0], u, kind, A(L))
    # static helpers
    for c, cs in callers.items():
        if c not in idx or any(x not in idx for x in cs) or len(cs) > MAX_USERS:
            continue
        ii = sorted(idx[x] for x in cs) + [idx[c]]
        if max(ii) - min(ii) > W:
            continue
        for u in ii:
            add(idx[c], u, 'call', A(c))
    # order inversions per section between local data words (first user)
    for sec in SECTIONS:
        items = []
        for L, us in allusers.items():
            if sect(L) != sec or any(u not in idx for u in us) or len(us) > MAX_USERS:
                continue
            ii = sorted(idx[u] for u in us)
            if ii[-1] - ii[0] > W:
                continue
            items.append((L, ii[0]))
        items.sort()
        for (L1, t1), (L2, t2) in zip(items, items[1:]):
            if t2 < t1 and t1 - t2 <= W:
                add(t2, t1, 'order', '%s>%s' % (A(L1), A(L2)))
    return text, idx, feats, edges, pools, isl, allusers, callers




# ----------------------------------------------------------------------------- units

STRONG = ('pool', 'class', 'theme', 'vtable')
WEAK = ('data', 'call', 'order')


def crossing(n, edges, kinds):
    """crossing[c] = number of edges (i, j) of these kinds with i <= c < j (cut after c)."""
    diff = [0] * (n + 1)
    for i, j, k, _ in edges:
        if k in kinds:
            diff[i] += 1
            diff[j] -= 1
    out, s = [], 0
    for c in range(n):
        s += diff[c]
        out.append(s)
    return out


def components(n, edges):
    """Maximal intervals covered by overlapping edge intervals."""
    reach = [-1] * n
    for i, j, _, _ in edges:
        if j > reach[i]:
            reach[i] = j
    comps = []
    i = 0
    while i < n:
        if reach[i] < 0:
            i += 1
            continue
        s, e, k = i, reach[i], i
        while k <= e:
            e = max(e, reach[k])
            k += 1
        comps.append((s, e))
        i = e + 1
    return comps


def pool_groups(pools):
    """String pools whose users overlap are one pool (a function loading two bases)."""
    g = []
    for s, e, b in sorted((us[0], us[-1], b) for b, us in pools.items()):
        if g and s <= g[-1][1]:
            g[-1][1] = max(g[-1][1], e)
            g[-1][2].append(b)
        else:
            g.append([s, e, [b]])
    return g


def segment(n, edges, pools, forced=(), fixed=()):
    strong = crossing(n, edges, STRONG)
    strong_np = crossing(n, edges, tuple(k for k in STRONG if k != 'pool'))
    weak = crossing(n, edges, WEAK)
    groups = pool_groups(pools)
    cuts = dict((c, 'island') for c in (forced or ()))
    # proved units (FR-003): cut on both sides, never inside
    inside = set()
    for lo, hi in fixed:
        inside.update(range(lo, hi))
    for c, _ in list(cuts.items()):
        if c in inside:
            del cuts[c]
    for lo, hi in fixed:
        if lo > 0:
            cuts.setdefault(lo - 1, 'proof')
        if hi < n - 1:
            cuts.setdefault(hi, 'proof')
    # (a) two string pools = two TUs: cut in the gap where the fewest intervals cross
    for (s1, e1, b1), (s2, e2, b2) in zip(groups, groups[1:]):
        if any(c in cuts for c in range(e1, s2)):
            continue
        cand = [c for c in range(e1, s2) if c not in inside]
        if not cand:
            continue
        best = min(cand, key=lambda c: (strong_np[c], weak[c], c))
        cuts[best] = 'pool'
    # (b) no strong interval and at most one weak interval across the cut
    for c in range(n - 1):
        if c not in cuts and c not in inside and strong[c] == 0 and weak[c] <= 1:
            cuts[c] = 'weak' if weak[c] else 'zero'
    cut_sorted = sorted(cuts)
    kept = []
    for e in edges:
        i, j = e[0], e[1]
        k = bisect.bisect_left(cut_sorted, i)
        if k < len(cut_sorted) and cut_sorted[k] < j:
            continue
        kept.append(e)
    return components(n, kept), kept, cuts, groups, (strong, weak)


def unit_name(fl, pools_in, im):
    """Dominant named class, else dominant pseudo-class vt8C..., else dominant theme, else
    first string of the pool."""
    cnt = collections.Counter()
    for f in fl:
        at = attribution(f)
        if at and at[0] in ('class', 'theme'):
            cnt[at] += 1
    order = sorted(cnt.items(), key=lambda kv: (
        {'class': 0, 'theme': 2}[kv[0][0]] + (1 if re.match(r'^vt8C', kv[0][1]) else 0), -kv[1], kv[0][1]))
    if order:
        return order[0][0][1], cnt
    for b in sorted(pools_in):
        s = im.cstring(b)
        w = re.sub(r'[^A-Za-z0-9_]+', '_', s or '').strip('_')[:24]
        if w:
            return 'str_' + w, cnt
    return None, cnt


# words that do not name a theme on their own (verbs, generic nouns)
GENERIC = {'get', 'set', 'is', 'has', 'can', 'send', 'init', 'load', 'free', 'create', 'update',
           'draw', 'find', 'clear', 'do', 'on', 'check', 'count', 'call', 'make', 'add', 'remove',
           'delete', 'release', 'render', 'run', 'start', 'stop', 'reset', 'show', 'hide', 'apply',
           'compute', 'calc', 'read', 'write', 'copy', 'test', 'any', 'all', 'local', 'current',
           'debug', 'game', 'mode', 'FUN', 'thunk', 'stub', 'wrap', 'func', 'sub', 'unit'}
NAMED_SOURCES = ('ANALYSIS', 'USER_DEFINED', 'IMPORTED')


def gap_label(fl, pools_in, im):
    """(label, basis) naming a gap after its content, or (None, None) when nothing is grounded:
    - the first string of a string pool the gap loads (the pool is the TU, docs/45 P1.7);
    - the longest name prefix (1 to 3 words; a single word must be specific, >= 4 letters, not
      a verb) shared by at least two named functions and by at least half of them;
    - a single function named by reading: its name.
    Names from FUN_ / thunk_ / *_stub functions are not used."""
    for b in sorted(pools_in):
        w = re.sub(r'[^A-Za-z0-9_]+', '_', im.cstring(b) or '').strip('_')[:24]
        if len(w) >= 4:
            return 'str_' + w, 'pool %s' % A(b)
    names = [f.name for f in fl if f.name and f.source in NAMED_SOURCES
             and not re.match(r'^(FUN_|thunk_|LAB_|DAT_)', f.name)
             and not re.search(r'(^|_)stub(_|$)', f.name)]
    if not names:
        return None, None
    if len(fl) == 1:
        return names[0][:40], 'fonction unique nommée par lecture'
    need = max(2, (len(names) + 1) // 2)
    cand = []
    for k in (1, 2, 3):
        cnt = collections.Counter('_'.join(n.split('_')[:k]) for n in names if len(n.split('_')) > k)
        for pre, c in cnt.items():
            words = pre.split('_')
            if c < need or all(w in GENERIC or len(w) < 3 for w in words):
                continue
            if k == 1 and (len(pre) < 4 or pre in GENERIC):
                continue
            cand.append((c, k, pre))
    best = None
    if cand:
        # the most specific prefix that keeps at least 80 % of the best coverage
        top = max(c for c, _, _ in cand)
        c, k, pre = max((x for x in cand if x[0] >= 0.8 * top), key=lambda x: (x[1], x[0], x[2]))
        best = (pre, c)
    if best:
        return best[0][:40], 'préfixe %s_ (%d/%d fonctions nommées)' % (best[0], best[1], len(names))
    return None, None


def make_units(S, funcs, im):
    text, idx, feats, edges, pools, isl, allusers, callers = build(S, funcs, im)
    n = len(text)
    # an island (SHC third party code, MSL runtime) between two functions ends a unit
    forced = [i for i in range(n - 1)
              if any(text[i].addr < lo <= text[i + 1].addr for lo, hi, _, _ in isl)]
    segs = fixed_segments(text, idx, edges, pools)
    comps, kept, cuts, groups, cross = segment(n, edges, pools, forced, [(g[0], g[1]) for g in segs])
    # a proved unit is one component, even without any index inside (single function)
    comps = sorted([c for c in comps if not any(g[0] <= c[0] <= g[1] for g in segs)] +
                   [(g[0], g[1]) for g in segs])
    proof_of = {(g[0], g[1]): g for g in segs}
    fset = set(forced) | set(c for c, k in cuts.items() if k == 'proof')
    comp_of = [None] * n
    for k, (s, e) in enumerate(comps):
        for i in range(s, e + 1):
            comp_of[i] = k
    units = []
    i = 0
    while i < n:
        if comp_of[i] is not None:
            s, e = comps[comp_of[i]]
            units.append(dict(s=s, e=e, kind='unit', proof=proof_of.get((s, e))))
            i = e + 1
            continue
        if attribution(text[i]):
            units.append(dict(s=i, e=i, kind='attr'))
            i += 1
            continue
        j = i
        while j + 1 < n and comp_of[j + 1] is None and not attribution(text[j + 1]) and j not in fset:
            j += 1
        units.append(dict(s=i, e=j, kind='gap'))
        i = j + 1
    starts = [u['s'] for u in units]

    def unit_of(i):
        return bisect.bisect_right(starts, i) - 1

    for u in units:
        u['ev'] = collections.Counter()
        u['cut_before'] = cuts.get(u['s'] - 1)
    for i, j, k, lab in kept:
        units[unit_of(i)]['ev'][k] += 1
    for u in units:
        fl = text[u['s']:u['e'] + 1]
        u['fl'] = fl
        u['pools'] = sorted(b for b, us in pools.items() if u['s'] <= us[0] <= u['e'])
        u['name'], u['cnt'] = unit_name(fl, u['pools'], im)
        if u.get('proof'):
            u['name'] = u['proof'][2]
    # static initializers: __sinit_table (sinit_text) lists one initializer per TU in link
    # order. Votes: callees (1) and data words private to one unit (2); then the assignment
    # with the best total score that keeps the order of the units strictly increasing
    # (weighted longest increasing subsequence; one initializer per unit).
    sinit = []
    for f in funcs:
        if not (SINIT[0] <= f.addr < SINIT[1]):
            continue
        ft = feats[f.addr]
        votes = collections.Counter()
        for c in ft.calls:
            if c in idx:
                votes[unit_of(idx[c])] += 1
        for L in ft.lits:
            if sect(L):
                us = [idx[x] for x in allusers[L] if x in idx]
                if us and len(set(unit_of(x) for x in us)) == 1:
                    votes[unit_of(us[0])] += 2
        for u in list(votes):
            if units[u]['kind'] == 'gap':
                del votes[u]
        sinit.append(dict(f=f, unit=None, votes=sorted(votes.items(), key=lambda kv: (-kv[1], kv[0]))))
    pairs = [(k, u, w) for k, si in enumerate(sinit) for u, w in si['votes']]
    best = []  # best[p] = (score, prev)
    for p, (k, u, w) in enumerate(pairs):
        cand = [(best[q][0] + w, q) for q in range(p) if pairs[q][0] < k and pairs[q][1] < u]
        best.append(max(cand) if cand else (w, -1))
    if pairs:
        p = max(range(len(pairs)), key=lambda q: (best[q][0], -q))
        while p >= 0:
            k, u, w = pairs[p]
            sinit[k]['unit'] = u
            p = best[p][1]
    return dict(text=text, idx=idx, feats=feats, edges=edges, kept=kept, pools=pools, groups=groups,
                isl=isl, units=units, cuts=cuts, cross=cross, sinit=sinit, allusers=allusers,
                unit_of=unit_of, segs=segs)


# ----------------------------------------------------------------------------- rows

def conf_of(u):
    if u.get('proof'):
        return 'certain'
    if u['kind'] == 'gap':
        return ''
    ev = u['ev']
    if u['pools'] or sum(ev[k] for k in STRONG) >= 3:
        return 'probable'
    return 'speculative'


def rows_of(S, funcs, im):
    C = make_units(S, funcs, im)
    units = C['units']
    rows = []
    for u in units:
        fl = u['fl']
        label = None
        if u['kind'] == 'gap':
            evs = ['gap']
            label, basis = gap_label(fl, u['pools'], im)
            if label:
                evs.append('label=%s' % ('pool' if basis.startswith('pool') else
                                         'fonction' if basis.startswith('fonction') else 'prefixe'))
        else:
            evs = ['%s=%d' % (k, u['ev'][k]) for k in STRONG + WEAK if u['ev'].get(k)]
            if u.get('proof'):
                evs.insert(0, 'proof=%d' % len(fl) + (';ext=%d' % u['proof'][4] if u['proof'][4] else ''))
            if u['kind'] == 'attr':
                evs.append('attr=%s' % attribution(fl[0])[0])
        if u['cut_before'] in ('pool', 'weak', 'proof'):
            evs.append('cut=%s' % u['cut_before'])
        note = []
        if u['pools']:
            note.append('pool ' + ' '.join(A(b) for b in u['pools']))
        if u['cnt']:
            note.append(' '.join('%s:%d' % (k[1], v) for k, v in
                                 sorted(u['cnt'].items(), key=lambda kv: (-kv[1], kv[0][1]))[:5]))
        note.append('%d fonction(s)' % len(fl))
        if label:
            note.insert(0, 'trou nommé d\'après son contenu : %s' % basis)
        if u.get('proof'):
            note.insert(0, 'unité prouvée à l\'octet (@unit %s, %s)%s%s' % (
                u['proof'][2], u['proof'][3], ', étendue à %d voisine(s) prouvée(s) hors @unit' % u['proof'][4]
                if u['proof'][4] else '',
                ', fusionnée avec %s (même classe, fichiers voisins)' % ' '.join(
                    '@unit %s' % m for m in u['proof'][5]) if u['proof'][5] else ''))
        u['row'] = dict(start=fl[0].addr, end=fl[-1].addr, base=u['name'] or ('gap' if u['kind'] == 'gap' else 'unit'),
                        evidence=';'.join(evs), proof=bool(u.get('proof')),
                        provenance='proof:' + u['proof'][3] if u.get('proof') else 'heuristic:translation_units',
                        confidence=conf_of(u), note='; '.join(note), kind=u['kind'], n=len(fl),
                        label=label)
        rows.append(u['row'])
    for lo, hi, tgt, reason in C['isl']:
        fl = [f for f in funcs if lo <= f.addr <= hi]
        rows.append(dict(start=fl[0].addr, end=fl[-1].addr, base=os.path.basename(tgt)[:-2],
                         evidence='island', provenance='source-layout', confidence='probable',
                         note='%s; %d fonction(s); fichier %s' % (reason.split(';')[0].split(':')[0], len(fl), tgt),
                         kind='island', n=len(fl)))
    for s in C['sinit']:
        u = units[s['unit']] if s['unit'] is not None else None
        sc = dict(s['votes']).get(s['unit'], 0)
        rows.append(dict(start=s['f'].addr, end=s['f'].addr, base=u['row']['base'] if u else 'sinit',
                         evidence='sinit=%d' % sc if u else 'gap;sinit',
                         provenance='heuristic:translation_units', confidence='speculative' if u else '',
                         note=('initialiseur statique de l\'unité %s' % A(u['row']['start'])) if u else
                         'initialiseur statique sans unité compatible avec l\'ordre de __sinit_table '
                         '(%d candidate(s))' % len(s['votes']),
                         kind='sinit' if u else 'gap', n=1, unit=u['row'] if u else None))
    rows.sort(key=lambda r: r['start'])
    # unique names: <base> if unique among unit rows, else <base>_<START>
    # (proved units keep their declared name; a heuristic unit with the same base is suffixed)
    cnt = collections.Counter(r['base'] for r in rows if r['kind'] in ('unit', 'attr'))
    declared = set(r['base'] for r in rows if r.get('proof'))
    glab = collections.Counter(r.get('label') for r in rows if r['kind'] == 'gap' and r.get('label'))
    for r in rows:
        if r['kind'] in ('unit', 'attr'):
            r['name'] = r['base'] if r.get('proof') or (cnt[r['base']] == 1 and r['base'] not in declared) \
                else '%s_%s' % (r['base'], A(r['start']))
            if not r.get('proof') and r['name'] in declared:
                r['name'] = '%s_%s_%s' % (r['base'], A(r['start']), A(r['end']))
        elif r['kind'] == 'island':
            r['name'] = r['base']
        elif r['kind'] == 'gap':
            # gap named after its content (phase 13, docs/59): <label> when no other unit has
            # that name, else <label>_<START>; never renames another unit
            lab = r.get('label')
            r['name'] = 'gap_%s' % A(r['start']) if not lab else lab if (
                cnt[lab] == 0 and glab[lab] == 1) else '%s_%s' % (lab, A(r['start']))
    for r in rows:
        if r['kind'] == 'sinit':
            r['name'] = r['unit']['name']
    return rows, C


def write_csv(rows, path=OUT):
    with open(path, 'w', newline='', encoding='utf-8') as w:
        cw = csv.writer(w, lineterminator='\n')
        cw.writerow(['start', 'end', 'name', 'evidence', 'provenance', 'confidence', 'note'])
        for r in rows:
            cw.writerow([A(r['start']), A(r['end']), r['name'], r['evidence'], r['provenance'],
                         r['confidence'], r['note']])


def stats(rows, C):
    kinds = collections.Counter(r['kind'] for r in rows)
    nk = collections.Counter()
    for r in rows:
        nk[r['kind']] += r['n']
    tot = sum(nk[k] for k in ('unit', 'attr', 'gap', 'sinit'))
    print('translation_units : %d lignes ; %s' % (len(rows), ' ; '.join(
        '%s %d (%d fonctions)' % (k, kinds[k], nk[k]) for k in ('unit', 'attr', 'gap', 'sinit', 'island'))))
    print('  code du jeu hors îlots : %d fonctions ; dans une unité étayée %d (%.1f %%) ; trous (plage seule) %d (%.1f %%)' % (
        tot, tot - nk['gap'], 100.0 * (tot - nk['gap']) / tot, nk['gap'], 100.0 * nk['gap'] / tot))
    print('  indices (intervalles) : %s ; conservés après coupes : %s' % (
        ' '.join('%s=%d' % kv for kv in sorted(collections.Counter(e[2] for e in C['edges']).items())),
        ' '.join('%s=%d' % kv for kv in sorted(collections.Counter(e[2] for e in C['kept']).items()))))
    print('  pools de chaînes : %d bases, %d groupes ; coupes : %s' % (
        len(C['pools']), len(C['groups']), dict(collections.Counter(C['cuts'].values()))))
    sizes = sorted(r['n'] for r in rows if r['kind'] == 'unit')
    print('  taille des unités (fonctions) : médiane %d, max %d ; confiance : %s' % (
        sizes[len(sizes) // 2], sizes[-1],
        dict(collections.Counter(r['confidence'] or 'aucune' for r in rows if r['kind'] in ('unit', 'attr', 'gap')))))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--stats', action='store_true', help='statistics only, CSV not written')
    ap.add_argument('--validate', action='store_true', help='also print the validation')
    a = ap.parse_args()
    import proof_sources
    proof_sources.guard('translation_units', 'symbols/translation-units.csv')
    S, funcs = load()
    im = Image()
    rows, C = rows_of(S, funcs, im)
    if not a.stats:
        write_csv(rows)
        print('écrit %s' % os.path.relpath(OUT, ROOT))
    stats(rows, C)
    if a.validate:
        validate(S, funcs, rows, C)


def validate(S, funcs, rows, C):
    """Independent checks of the segmentation (printed; docs/22-translation-units.md)."""
    text, edges, units, unit_of = C['text'], C['edges'], C['units'], C['unit_of']
    n = len(text)
    groups = C['groups']
    # [V1] precision of each index against the string pools (a pool = one TU, two pools =
    # two TUs): an interval inside one pool span is right, one that goes from a pool span
    # to the next one is wrong, the others cannot be tested
    gs = [g[0] for g in groups]
    res = collections.Counter()
    for i, j, k, _ in edges:
        p = bisect.bisect_right(gs, i) - 1
        if p >= 0 and j <= groups[p][1]:
            res[(k, 'ok')] += 1
        elif p >= 0 and i <= groups[p][1] and p + 1 < len(groups) and j >= groups[p + 1][0]:
            res[(k, 'faux')] += 1
        else:
            res[(k, '?')] += 1
    print('[V1] indices contre les pools de chaînes (justes / faux / non testables) :')
    for k in STRONG + WEAK:
        t, f = res[(k, 'ok')], res[(k, 'faux')]
        print('     %-7s %5d / %3d / %5d  précision %s' % (k, t, f, res[(k, '?')],
                                                        '%.3f' % (t / (t + f)) if t + f else '-'))
    # [V2] leave-pools-out: segment again without the pool index, then compare with the pools
    noP = [e for e in edges if e[2] != 'pool']
    forced = [c for c, k in C['cuts'].items() if k == 'island']
    comps, kept, cuts, _, _ = segment(n, noP, {}, forced)
    cs = sorted(cuts)
    found = inside = 0
    for (s1, e1, _), (s2, e2, _) in zip(groups, groups[1:]):
        k = bisect.bisect_left(cs, e1)
        if k < len(cs) and cs[k] < s2:
            found += 1
    split_spans = 0
    for s1, e1, _ in groups:
        k = bisect.bisect_left(cs, s1)
        if k < len(cs) and cs[k] < e1:
            split_spans += 1
            inside += sum(1 for c in cs[k:] if c < e1)
    print('[V2] sans l\'indice pool : %d / %d frontières entre pools retrouvées (%.1f %%) ; '
          '%d / %d pools coupés à tort (%d coupes)' % (
              found, len(groups) - 1, 100.0 * found / max(1, len(groups) - 1), split_spans, len(groups), inside))
    # [V3] classes: units spanned by each named class (functions placed by vtable slot or ctor/dtor)
    cls_units = collections.defaultdict(set)
    for i, f in enumerate(text):
        if getattr(f, 'rule', None) and f.rule.split()[1] in ('method', 'ctor-dtor') and not re.match(r'^vt8C', f.cls):
            cls_units[f.cls].add(unit_of(i))
    multi = [c for c in cls_units if len(cls_units[c]) > 1]
    print('[V3] classes nommées (méthodes virtuelles, ctor/dtor) : %d ; dans une seule unité %d (%.1f %%) ; '
          'réparties sur 2 unités %d, sur 3 ou plus %d' % (
              len(cls_units), len(cls_units) - len(multi), 100.0 * (len(cls_units) - len(multi)) / len(cls_units),
              sum(1 for c in multi if len(cls_units[c]) == 2), sum(1 for c in multi if len(cls_units[c]) > 2)))
    # hierarchy: in units holding several classes, are the classes of one family?
    parent = {}
    for r in S['hier']:
        c = S['vt_class'][r['vtable']]
        if r['parent_vtable'] in S['vt_class']:
            parent.setdefault(c, S['vt_class'][r['parent_vtable']])
    roots = {'TObject'}

    def anc(c):
        out = []
        while c in parent and c not in out and c not in roots:
            out.append(c)
            c = parent[c]
        return out
    def classes(u):
        return sorted(set(f.cls for f in u['fl'] if getattr(f, 'cls', None) and getattr(f, 'rule', None)
                          and f.rule.split()[1] in ('method', 'ctor-dtor')))

    def related(x, y):
        return bool(set(anc(x)) & set(anc(y)))
    rel = tot = 0
    for u in units:
        cl = classes(u)
        for x in range(len(cl)):
            for y in range(x + 1, len(cl)):
                tot += 1
                rel += related(cl[x], cl[y])
    # baseline: the last class of a unit and the first class of the next unit with classes
    withc = [classes(u) for u in units if classes(u)]
    brel = sum(1 for a, b in zip(withc, withc[1:]) if related(a[-1], b[0]))
    print('[V3] paires de classes dans une même unité : %d, dont %d (%.1f %%) apparentées '
          '(ancêtre commun sous TObject) ; témoin, classes voisines de part et d\'autre d\'une frontière : '
          '%d / %d (%.1f %%)' % (tot, rel, 100.0 * rel / max(1, tot), brel, len(withc) - 1,
                                  100.0 * brel / max(1, len(withc) - 1)))
    # [V5] static initializers: one per TU, in link order
    si = C['sinit']
    cand = [x for x in si if x['votes']]
    got = [x for x in si if x['unit'] is not None]
    top_ok = sum(1 for x in got if x['votes'][0][0] == x['unit'])
    print('[V5] initialiseurs statiques : %d ; avec une unité candidate %d ; affectés en respectant l\'ordre '
          'de __sinit_table %d (dont %d sur leur candidate la mieux notée) ; écartés par l\'ordre %d' % (
              len(si), len(cand), len(got), top_ok, len(cand) - len(got)))
    # [V4] data order: the linker keeps the object order in each data section, so two data
    # words private to two units, adjacent in memory, must be in the order of the units.
    # Sections are not known: only neighbours less than 0x400 bytes apart are compared.
    for sec in SECTIONS:
        items = []
        for L, us in C['allusers'].items():
            if sect(L) != sec or any(x not in C['idx'] for x in us):
                continue
            uu = set(unit_of(C['idx'][x]) for x in us)
            if len(uu) == 1:
                items.append((L, uu.pop()))
        items.sort()
        cnt = collections.Counter()
        for (l1, u1), (l2, u2) in zip(items, items[1:]):
            if l2 - l1 < 0x400:
                cnt['=' if u1 == u2 else '<' if u1 < u2 else ('>1' if u1 - u2 == 1 else '>')] += 1
        tot = sum(cnt.values())
        print('[V4] %-8s %5d mots propres à une unité ; paires voisines : même unité %d, ordre respecté %d, '
              'inversées %d (%.1f %%, dont %d entre unités consécutives)' % (
                  sec, len(items), cnt['='], cnt['<'], cnt['>'] + cnt['>1'],
                  100.0 * (cnt['>'] + cnt['>1']) / max(1, tot), cnt['>1']))


if __name__ == '__main__':
    main()
