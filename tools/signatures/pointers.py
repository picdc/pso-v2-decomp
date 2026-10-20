"""Typed pointers: `void *` parameters and returns of the inferred prototypes -> `T *`
(phase 8, US4, docs/34-typed-pointers.md).

Called by synth.main() after the prototype synthesis, before candidates.csv is written.

A `void *` parameter (register rK of function F) becomes `T *` when
  (a) every direct call site of F passes in rK a value of known type `T *` (the caller's own
      typed parameter or `this`, the return of a typed function, a typed global of
      symbols/globals.csv, a typed field read through a typed pointer, a C string, the address
      of a scalar field of a typed object); the constant 0 (NULL) is neutral; or
  (b) F passes rK unchanged to a callee whose parameter is `T *`, or stores it unchanged into a
      field (or a global) declared `T *`;
and in every case
  (c) every access F makes through rK lies in sizeof(T) (or in the declared fields of an
      open-ended class) and hits a field of T with the same width and kind (float / integer),
      or bytes of T whose layout is unknown (_pad_ / _union_ / arrays).
The lower bounds of (a) and the upper bounds of (b) must agree (subclass relation of
class-hierarchy.csv; sibling classes give their nearest common ancestor); otherwise `void *`
stays (conflict). Same rules for a `void *` return.

Fixed point on the call graph: nodes are the emitted `void *` parameters / returns and the
parameters / returns of the functions without prototype (internal types, never written).
(a) is a forward flow of sets of types (a function without direct call site, or an unknown
origin, poisons the node); (b) is a backward propagation of required types that never reads the
sets of (a), so that the two cannot justify each other in a cycle.

Values loaded from memory: flow.py records them as an unknown 'L'. TypedAnalyzer re-analyses
every function and tags the word loaded by `mov.l @(d,Rm),Rn` with its address: ('M', base, d),
('G', addr), ('GA', base) (global array, unknown index). flow.pkl and the arity inference are
untouched.

Type names and renamings: the class structs come from classes.h of the previous pipeline pass,
the class names from class-hierarchy.csv of the current pass. A classes.h struct is the class of
vtable V; its name is used only if class-hierarchy.csv still names V the same way (named class,
or 'vt' + V for an anonymous class). A struct whose class has been renamed since (vt8C26F70C ->
TObjBoss1Rock) is not used during that pass: it would be unknown either to check_types.py (old
classes.h) or to ApplyTypes.java (new classes.h); the next pass, with a consistent classes.h,
types it.
"""
import collections
import csv
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
import flow  # noqa: E402
import sdk_api  # noqa: E402
import katana_headers  # noqa: E402

TYPES = os.path.join(ROOT, 'symbols', 'types')
# headers loaded by ApplyTypes.java before the signatures (globals.h added in phase 8 for the
# pointers to BattleRules, THeapNode... of the globals)
SIG_HEADERS = ('base.h', 'objects.h', 'classes.h', 'commands.h', 'globals.h', 'sdk.h')   # sdk.h: phase 11 (docs/48)
SCALAR = {'u8': 1, 's8': 1, 'char': 1, 'u16': 2, 's16': 2, 'u32': 4, 's32': 4, 'int': 4, 'f32': 4,
          'u64': 8, 's64': 8, 'f64': 8}
TAGS = ('M', 'G', 'GA')
MAX_DEPTH = 3
MAX_ROUNDS = 40
STRICT_FLOAT = False   # True: an integer word access to an f32 field is refused (measured: fewer types, no error found)


# ------------------------------------------------------------------------------- headers
FIELD_RE = re.compile(r'/\*\s*0x([0-9A-Fa-f]+)\s*\*/\s*(?:const\s+)?(\w+)\s*(\*+)?\s*(\w+)\s*((?:\[[^\]]*\])*)\s*;')
STRUCT_RE = re.compile(r'^\s*(?:typedef\s+)?(?:struct|union)\s+(\w+)\s*\{(.*)$')
SIZE_RE = re.compile(r'//\s*size\s+0x([0-9A-Fa-f]+)')
OPEN_RE = re.compile(r'open-ended: sizeof unknown, fields up to 0x([0-9A-Fa-f]+)')


class Layout:
    """Flat layout of a struct: fields (offset, end, kind, type) sorted by offset.
    kind: 'f' float scalar, 'i' integer scalar, 'p' pointer (type = pointee or None), 'b' unknown
    bytes (_pad_, _union_, arrays, nested structs of unknown layout)."""

    def __init__(self, name, size, bound):
        self.name = name
        self.size = size          # sizeof, or None (open-ended)
        self.bound = bound        # sizeof, or end of the declared fields of an open-ended class
        self.fields = []

    def field_at(self, o):
        for f in self.fields:
            if f[0] <= o < f[1]:
                return f
        return None


def _parse_headers(files):
    raw = {}       # name -> (size, bound, [(off, type, ptr, name, arr)])
    macros = {}
    for h in files:
        lines = open(os.path.join(TYPES, h)).read().split('\n')
        i = 0
        while i < len(lines):
            line = lines[i]
            m = re.match(r'#define (FIELDS_\w+)\s*\\?$', line)
            if m:
                body = []
                i += 1
                while i < len(lines):
                    body.append(lines[i])
                    if not lines[i].rstrip().endswith('\\'):
                        break
                    i += 1
                macros[m.group(1)] = [x for x in (FIELD_RE.search(b) for b in body) if x]
                i += 1
                continue
            m = STRUCT_RE.match(line)
            if m and not line.rstrip().endswith(';'):
                name = m.group(1)
                ms = SIZE_RE.search(m.group(2))
                mo = OPEN_RE.search(m.group(2))
                size = int(ms.group(1), 16) if ms else None
                bound = size if size is not None else (int(mo.group(1), 16) if mo else None)
                flds = []
                depth = line.count('{') - line.count('}')
                i += 1
                while i < len(lines) and depth > 0:
                    b = lines[i]
                    depth += b.count('{') - b.count('}')
                    mm = re.match(r'\s*(FIELDS_\w+)\s*$', b)
                    if mm:
                        flds += [('M', mm.group(1))]
                    else:
                        f = FIELD_RE.search(b)
                        if f:
                            flds.append(('F', f))
                    i += 1
                raw[name] = (size, bound, flds)
                continue
            i += 1
    return raw, macros


def _field_tuple(f):
    return int(f.group(1), 16), f.group(2), f.group(3) or '', f.group(4), f.group(5)


def load_layouts(files):
    raw, macros = _parse_headers(files)
    lay = {}

    def build(name, stack=()):
        if name in lay:
            return lay[name]
        if name not in raw or name in stack:
            return None
        size, bound, flds = raw[name]
        items = []
        for kind, x in flds:
            if kind == 'M':
                items += [_field_tuple(f) for f in macros.get(x, [])]
            else:
                items.append(_field_tuple(x))
        items.sort(key=lambda t: t[0])
        L = Layout(name, size, bound)
        for j, (off, typ, ptr, fname, arr) in enumerate(items):
            nxt = items[j + 1][0] if j + 1 < len(items) else (size if size is not None else None)
            if ptr:
                w = 4
                n = 1
                for a in re.findall(r'\[([^\]]*)\]', arr):
                    n *= int(a, 0)
                if arr:
                    L.fields.append((off, off + 4 * n, 'b', None))
                else:
                    L.fields.append((off, off + 4, 'p', typ if len(ptr) == 1 else None))
                continue
            if typ in SCALAR and not arr and not fname.startswith(('_pad_', '_union_')):
                L.fields.append((off, off + SCALAR[typ], 'f' if typ in ('f32', 'f64') else 'i', typ))
                continue
            sub = build(typ, stack + (name,)) if typ not in SCALAR else None
            if sub is not None and not arr and sub.size is not None:
                for (o2, e2, k2, t2) in sub.fields:
                    L.fields.append((off + o2, off + e2, k2, t2))
                continue
            end = nxt
            if typ in SCALAR or (sub is not None and sub.size is not None):
                w = SCALAR.get(typ) or sub.size
                n = 1
                for a in re.findall(r'\[([^\]]*)\]', arr):
                    n *= int(a, 0)
                end = off + w * n
            L.fields.append((off, end if end is not None else off + 4, 'b', None))
        lay[name] = L
        return L

    for n in sorted(raw):
        build(n)
    return lay


# ------------------------------------------------------------------------------- dataflow
class TypedAnalyzer(flow.Analyzer):
    """flow.Analyzer whose loads of a word keep their address (see the module docstring)."""

    @staticmethod
    def _tag(bo, disp):
        if bo is None or disp is None:
            return None
        if bo[0] == 'P' and bo[2] is not None:
            return ('M', ('P', bo[1], 0), bo[2] + disp)
        if bo[0] == 'K':
            return ('G', (bo[1] + disp) & 0xFFFFFFFF)
        if bo[0] == 'C':
            return ('M', bo, disp)
        if bo[0] in TAGS and _depth(bo) < MAX_DEPTH:
            return ('M', bo, disp)
        return None

    def analyze(self, start):
        self._tst = set()
        self._icalls = {}
        self._tgt = None
        fi = super().analyze(start)
        fi.tstores = self._tst
        fi.icalls = self._icalls
        return fi

    def _exec_reads_only(self, fi, ins, g, f):
        if ins.br in ('call', 'callr', 'jmp') and ins.rd and ins.mn != 'bsr':
            self._tgt = g[ins.rd[0]]
        else:
            self._tgt = None
        super()._exec_reads_only(fi, ins, g, f)

    def _call(self, fi, pc, t, g, f, tail):
        if t is None and self._tgt is not None:
            args = {r: g[r] for r in (4, 5, 6, 7)}
            prev = self._icalls.get(pc)
            if prev is not None:
                args = {r: prev[1][r] | args[r] for r in args}
                tg = prev[0] | self._tgt
            else:
                tg = self._tgt
            self._icalls[pc] = (tg, args)
        super()._call(fi, pc, t, g, f, tail)

    def _exec(self, fi, ins, g, f, sz):
        if not hasattr(fi, 'tstores'):
            fi.tstores = self._tst
        m = ins.mem
        tag = dst = None
        if m is not None and not m[3] and not m[4] and m[2] == 4 and ins.wr and ins.mn.startswith('mov'):
            base, disp, width, store, isf, mode = m
            arr = None
            if mode == 'r0':
                c = self._single(g[0])
                disp = c[1] if c and c[0] == 'K' else None
                b_ = self._single(g[base])
                if disp is None and b_ and b_[0] == 'K':
                    arr = ('GA', b_[1] & 0xFFFFFFFF)       # element of a global array, index unknown
                elif disp is None and c and c[0] == 'K' and base != 0:
                    pass
            elif mode == 'inc':
                disp = 0
            dsts = [r for r in ins.wr if r != base] if mode == 'inc' else list(ins.wr)
            if dsts and mode in ('d', 'r0', 'inc'):
                if arr:
                    tag = frozenset([arr])
                else:
                    # every possible base (a merge of several origins gives several tags)
                    tl = [self._tag(b_ if isinstance(b_, tuple) else None, disp) for b_ in g[base]]
                    tag = frozenset(tl) if tl and None not in tl and len(tl) <= 4 else None
                dst = dsts[0]
        if m is not None and m[3] and not m[4] and m[2] == 4 and m[5] in ('d', 'r0') and ins.rd \
                and ins.mn.startswith('mov'):
            # word store of a value whose origin is known, at an address whose base is known
            base, disp = m[0], m[1]
            if m[5] == 'r0':
                c = self._single(g[0])
                disp = c[1] if c and c[0] == 'K' else None
            v = ins.rd[0]
            vo = self._single(g[v])
            bo = self._single(g[base])
            if disp is not None and v != base and vo and bo and \
                    (vo[0] == 'P' and vo[2] == 0 or vo[0] == 'C' and vo[1] is not None or
                     vo[0] == 'K' and (vo[1] & 0xFFFFFFFF) in self.funcs):
                if bo[0] == 'P' and bo[2] is not None:
                    fi.tstores.add((vo, ('P', bo[1], 0), bo[2] + disp))
                elif bo[0] in ('C', 'M', 'G'):
                    fi.tstores.add((vo, bo, disp))
                elif bo[0] == 'K':
                    fi.tstores.add((vo, ('K', 0), (bo[1] + disp) & 0xFFFFFFFF))
        sz = super()._exec(fi, ins, g, f, sz)
        if tag is not None and g[dst] == frozenset(['L']):
            g[dst] = tag
        return sz

    @staticmethod
    def _merge(a, b):
        if a == b:
            return a
        u = a | b
        has_l = 'L' in u or any(isinstance(x, tuple) and x[0] in TAGS for x in u)
        ks = [x for x in u if isinstance(x, tuple) and x[0] in ('K', 'S')]
        if ks and (has_l or len(ks) > 3):
            u = frozenset([x for x in u if x not in ks] + ['L'])
        ps = [x for x in u if isinstance(x, tuple) and x[0] == 'P' and x[2] not in (0, None)]
        if ps and any(isinstance(x, tuple) and x[0] == 'P' and x[2] is None for x in u):
            u = frozenset([x for x in u if x not in ps] + [('P', p[1], None) for p in ps])
        elif len(ps) > 3:
            u = frozenset([x for x in u if x not in ps] + [('P', p[1], None) for p in ps])
        if len(u) > flow.CAP:
            keep = set()
            for x in u:
                if isinstance(x, tuple) and x[0] == 'P':
                    keep.add(('P', x[1], None if x[2] != 0 else 0))
                elif isinstance(x, tuple) and x[0] in ('F', 'C', 'FC'):
                    keep.add(x)
            keep.add('L')
            u = frozenset(keep)
        return u


def _depth(o):
    d = 0
    while isinstance(o, tuple) and o[0] == 'M':
        d += 1
        o = o[1]
    return d


# ------------------------------------------------------------------------------- refinement
# scalar pointees (base.h): `char *` (strings), `f32 *` (vectors, colours), `u8 *`...
POINTEE_SCALARS = {'char': 1, 'u8': 1, 's8': 1, 'u16': 2, 's16': 2, 'u32': 4, 's32': 4, 'f32': 4}
USE_SCALARS = True    # pointers to the scalars of base.h (char *, f32 *, u32 *...)


def struct_of(t):
    """'TObjPlayer *' -> 'TObjPlayer', 'char *' -> 'char' (single pointer to a struct or to a
    scalar of base.h), else None ('void *', 'T **', integers)."""
    if t is None:
        return None
    m = re.fullmatch(r'(?:const\s+)?(\w+)\s*\*', t.strip())
    if not m or m.group(1) == 'void':
        return None
    if m.group(1) in SCALAR or m.group(1) == 'char':
        return m.group(1) if USE_SCALARS and m.group(1) in POINTEE_SCALARS else None
    return m.group(1)


class Refiner:
    def __init__(self, S):
        """S: the synth module (sigs, infos, sites, uses, funcs, impl_slots, params...)."""
        self.S = S
        self.lay = load_layouts(SIG_HEADERS)
        glay = self.lay
        # ---- class names: classes.h (previous pass) vs class-hierarchy.csv (current pass)
        cls_h = set()
        for line in open(os.path.join(TYPES, 'classes.h')):
            m = re.match(r'^struct (\w+) \{', line)
            if m:
                cls_h.add(m.group(1))
        self.vt_name = {}
        self.parent = {}
        rows = list(csv.DictReader(open(os.path.join(ROOT, 'symbols', 'class-hierarchy.csv'))))
        for r in rows:
            self.vt_name[r['vtable']] = r['class'] or 'vt' + r['vtable']
        for r in rows:
            pv = r['parent_vtable']
            if pv in self.vt_name:
                self.parent[self.vt_name[r['vtable']]] = self.vt_name[pv]
        current = set(self.vt_name.values())
        self.stale = sorted(n for n in cls_h if n not in current)
        self.usable = {n for n in self.lay if n not in self.stale}
        self.classes = (cls_h - set(self.stale)) | {'TObject'}
        # phase 19 (docs/86): classes.h also lays out the families outside TObject (TMaterialFade,
        # TWindowPart, exception...): they are classes but not TObject
        self.outside = set()
        for c in self.classes:
            x, seen = c, set()
            while x in self.parent and x not in seen:
                seen.add(x)
                x = self.parent[x]
            if x != 'TObject':
                self.outside.add(c)
        # ---- globals: address -> (type, element size, count) for usable pointer types
        self.globals = []
        for r in csv.DictReader(open(os.path.join(ROOT, 'symbols', 'globals.csv'))):
            t = r['type'].strip()
            a = int(r['address'], 16)
            m = re.fullmatch(r'(\w+)\s*\*\s*(?:\[(\d+)\])?', t)
            if m:
                self.globals.append((a, a + 4 * int(m.group(2) or 1), 'ptr', m.group(1)))
                continue
            m = re.fullmatch(r'(\w+)', t)
            if m and m.group(1) in glay:
                gl = glay[m.group(1)]
                if gl.size:
                    self.globals.append((a, a + gl.size, 'obj', m.group(1)))
        self.globals.sort()
        self.glay = glay
        # ---- `this` of vtable methods without a signature
        self.vt_funcs = collections.defaultdict(set)
        import struct as _st
        rom = S._rom
        for v, n in S.vt_n.items():
            for i in range(n):
                fn = _st.unpack_from('<I', rom, v - 0x8C000000 + 8 + 4 * i)[0]
                self.vt_funcs[fn].add('%08X' % v)
        self.sigs = dict(S.sigs)
        # ---- phase 11 (docs/48): pointer parameters declared by the SDK API (sdk_api.api_table, SDK
        # address range only) and by the decorated names (sdk_api.mangled_seeds, everywhere)
        self.seeds = {}
        api = sdk_api.api_table()
        for a in sorted(S.funcs):
            name = S.c_name(S.funcs[a]['name'])
            ent = {}
            if sdk_api.SDK_LO <= a < sdk_api.SDK_HI and name in api:
                ent.update(api[name])
            for r, v in sdk_api.mangled_seeds(S.funcs[a]['name']).items():
                ent.setdefault(r, v)
            if sdk_api.SDK_LO <= a < sdk_api.SDK_HI:
                h = katana_headers.lookup(a)
                if h is not None:
                    ints = [(t, pe) for t, pe, n in h[2] if t not in ('f32', 'f64')]
                    for j, (t, pe) in enumerate(ints[:4]):
                        if pe is None and t.endswith('*') and t != 'void *':
                            pe = t[:-1].strip()         # pointer to a scalar (Sint32 *...)
                        if pe:
                            ent.setdefault(4 + j, (pe, 'en-tete Katana SDK %s: %s, parametre r%d %s *'
                                                   % (h[0], name, 4 + j, pe)))
            for r, (t, note) in sorted(ent.items()):
                if self.ok_type(t) or self.ok_ptr2(t):
                    self.seeds[(a, r)] = (t, note)
        self.internal = {}        # (function without prototype, reg | 'ret') -> T (never emitted)
        self.an = None
        self.tinfo = {}

    # ---------------------------------------------------------------- class relations
    def isa(self, x, y):
        """x is y or a subclass of y (structs that are not classes: equality only)."""
        if x == y:
            return True
        if y == 'TObject':
            return x in self.classes and x not in self.outside
        seen = set()
        while x in self.parent and x not in seen:
            seen.add(x)
            x = self.parent[x]
            if x == y:
                return True
        return False

    def lca(self, types):
        """Nearest common ancestor class of several classes (usable in a signature), or None."""
        x = types[0]
        chain = [x]
        seen = {x}
        while x in self.parent and self.parent[x] not in seen:
            x = self.parent[x]
            seen.add(x)
            chain.append(x)
        if types[0] in self.classes and types[0] not in self.outside:
            chain.append('TObject')
        for c in chain:
            if self.ok_type(c) and all(self.isa(t, c) for t in types):
                return c
        return None

    def ok_type(self, t):
        return t is not None and (t in self.usable or (USE_SCALARS and t in POINTEE_SCALARS))

    def ok_ptr2(self, t):
        """Pointee 'T *' (a `T **` parameter, decorated names only): T scalar or usable struct."""
        m = re.fullmatch(r'(\w+) \*', t or '')
        return bool(m) and self.ok_type(m.group(1))

    # ---------------------------------------------------------------- typed values
    def ptype(self, a, reg):
        """Declared type of integer parameter rREG of a function with a prototype."""
        s = self.sigs.get(a)
        if not s:
            return None
        ints = [p for p in s[1] if p[0] not in ('f32', 'f64')]
        i = reg - 4
        return ints[i][0] if 0 <= i < len(ints) else None

    def this_of(self, c):
        """Class of r4 in a vtable method c (most general class whose vtable holds c), or None."""
        names = {self.vt_name.get(v) for v in self.vt_funcs.get(c, ())}
        names.discard(None)
        if not names:
            return None
        top = [n for n in names if all(self.isa(m, n) for m in names)]
        if len(top) != 1 or not self.ok_type(top[0]):
            return None
        return top[0]

    def prefix_this(self, a):
        """Class of r4 in a method without prototype named <Class>_<suffix> (synth.class_of, same
        rule as the prototypes: vtable-style suffix, or class prefix with r4 dereferenced in
        sizeof(Class); not for the weak 'propagation:ctor-init' names)."""
        S = self.S
        cls, how = S.class_of(a, S.funcs[a]['name'])
        if not cls or not self.ok_type(cls):
            return None
        fi = S.infos[a]
        if how == 'prefix':
            if S.fn_prov.get(a) == 'propagation:ctor-init' or 4 not in fi.iread or not fi.ptr.get(4):
                return None
        ok, err = self.access_ok(cls, fi.ptr.get(4, ()))
        return cls if ok else None

    def global_type(self, addr, load):
        for (lo, hi, kind, t) in self.globals:
            if lo <= addr < hi:
                if kind == 'ptr' and load and (addr - lo) % 4 == 0:
                    return t if self.ok_type(t) else None
                if kind == 'obj':
                    if not load:
                        return t if addr == lo and self.ok_type(t) else None
                    f = self.glay[t].field_at(addr - lo)
                    if f and f[2] == 'p' and f[0] == addr - lo:
                        return f[3] if self.ok_type(f[3]) else None
                return None
        return None

    def global_array_type(self, addr):
        """Element type of a global array of pointers `T *[N]` starting at addr."""
        for (lo, hi, kind, t) in self.globals:
            if lo == addr and kind == 'ptr' and hi - lo > 4:
                return t if self.ok_type(t) else None
        return None

    def local_type(self, c, o):
        """Type of the local object at stack address o of function c: the address is passed, at
        some call site of c, to a parameter of a prototype (not inferred here: synthesized or
        newserv/manual, e.g. `this` of a constructor) whose type is T *; every such use agrees."""
        key = (c, o)
        if key in self._local:
            return self._local[key]
        fi = self.tinfo.get(c)
        ts = set()
        if fi is not None:
            for pc in sorted(fi.calls):
                t, args, fargs, tail = fi.calls[pc]
                if t is None:
                    continue
                for reg in (4, 5, 6, 7):
                    if args[reg] == frozenset([o]):
                        if (t, reg) in self.node_set:
                            st = self.req.get((t, reg))      # rule (b) only: never the flow
                        elif t in self.base_sigs:
                            st = struct_of(self.ptype(t, reg))
                        else:
                            st = None
                        if st and self.ok_type(st):
                            ts.add(st)
        T = None
        if ts:
            T, err = self.choose([], sorted(ts))
        self._local[key] = T
        return T

    # ---------------------------------------------------------------- flow of typed values
    POISON = (frozenset(), True)
    NULL = (frozenset(), False)

    def fixed(self, c, j):
        """Value of parameter j (or 'ret') of c when it is not a node: its declared type."""
        if c not in self.sigs:
            return self.POISON
        t = self.sigs[c][0] if j == 'ret' else self.ptype(c, j)
        st = struct_of(t)
        if st is not None and self.ok_type(st):
            return (frozenset([st]), False)
        return self.POISON

    def node_value(self, n):
        if n in self.rb:
            return (frozenset([self.rb[n]]), False)
        if n in self.flowv:
            return self.flowv[n]
        return self.fixed(*n)

    def origin_flow(self, o, c):
        """(set of struct types, poisoned) of origin o in function c."""
        if not isinstance(o, tuple):
            return self.POISON
        k = o[0]
        if k == 'K':
            v = o[1] & 0xFFFFFFFF
            if v == 0:
                return self.NULL
            t = self.global_type(v, False)
            if t is None and USE_SCALARS and self.S.is_cstring(v):
                t = 'char'
            return (frozenset([t]), False) if t else self.POISON
        if k == 'G':
            t = self.global_type(o[1], True)
            return (frozenset([t]), False) if t else self.POISON
        if k == 'GA':
            t = self.global_array_type(o[1])
            return (frozenset([t]), False) if t else self.POISON
        if k == 'S':
            t = self.local_type(c, o)
            return (frozenset([t]), False) if t else self.POISON
        if k == 'P' and o[2] == 0:
            return self.node_value((c, o[1]))
        if k == 'P' and o[2] is not None and USE_SCALARS:
            # address of a scalar field of a typed object (&this->pos_x: f32 *)
            bs, bp = self.node_value((c, o[1]))
            if bp or not bs:
                return self.POISON
            out = set()
            for bt in bs:
                L = self.lay.get(bt)
                f = L.field_at(o[2]) if L else None
                if not (f and f[0] == o[2] and f[2] in ('f', 'i') and f[3] in POINTEE_SCALARS):
                    return self.POISON
                out.add(f[3])
            return (frozenset(out), False)
        if k == 'C' and o[1] is not None:
            v = self.node_value((o[1], 'ret'))
            if v[1]:
                # phase 17 (docs/77 R6): the value of a call whose callee says nothing (heap_alloc,
                # untyped return) is typed by its own use in the same function: passed unchanged to
                # a parameter T * (`new T`: the allocation goes to T_ctor as this, P4.26)
                T = self.local_call_type(o, c)
                if T:
                    return (frozenset([T]), False)
            return v
        if k == 'M':
            bs, bp = self.origin_flow(o[1], c)
            if bp:
                return self.POISON
            out = set()
            for bt in bs:
                L = self.lay.get(bt)
                f = L.field_at(o[2]) if L else None
                if not (f and f[2] == 'p' and f[0] == o[2] and self.ok_type(f[3])):
                    return self.POISON
                out.add(f[3])
            return (frozenset(out), False)
        return self.POISON

    def local_call_type(self, o, c):
        """Phase 17 (docs/77 R6): type of the result o = ('C', t, pc) of a call made by c, from the
        typed parameters (prototype, or type required of a node by rule (b)) it is passed to
        unchanged by c itself; None when it is passed to none. Never reads the flow (a)."""
        fi = self.tinfo.get(c)
        if fi is None:
            return None
        ts = set()
        for pc in sorted(fi.calls):
            t, args, fargs, tail = fi.calls[pc]
            if t is None or pc == o[2]:
                continue
            for reg in (4, 5, 6, 7):
                if args[reg] == frozenset([o]):
                    if (t, reg) in self.node_set:
                        # `this` of a method (vtable or class prefix: T_ctor) before the type its
                        # parent constructor requires (TMedicalCenterSequence, not TShopSequence)
                        st = (self.this_of(t) or self.prefix_this(t) if reg == 4 else None) or self.req.get((t, reg))
                    elif t in self.base_sigs:
                        st = struct_of(self.ptype(t, reg))
                    else:
                        st = None
                    if st and self.ok_type(st):
                        ts.add(st)
        if not ts:
            return None
        T, err = self.choose([], sorted(ts))
        return T

    def set_flow(self, origins, c):
        ts = set()
        for o in origins:
            s, p = self.origin_flow(o, c)
            if p:
                return self.POISON
            ts |= s
        return (frozenset(ts), False)

    def site_args(self, a, s, reg):
        c, pc = s[0], s[1]
        fi = self.tinfo.get(c)
        if fi is None or pc not in fi.calls or fi.calls[pc][0] != a or reg > 7:
            return None         # stack parameters (docs/77 R13): the pushes are not followed
        return fi.calls[pc][1][reg]

    def inflow(self, n):
        a, k = n
        S = self.S
        if n in self.seeds:
            return (frozenset([self.seeds[n][0]]), False)
        if k == 'ret':
            fi = self.tinfo.get(a)
            if fi is None or not fi.rts_r0:
                return self.POISON
            ts = set()
            for orig in fi.rts_r0:
                s, p = self.set_flow(orig, a)
                if p:
                    return self.POISON
                ts |= s
            return (frozenset(ts), False)
        if k == 4 and a not in self.sigs:
            t = self.this_of(a) or self.prefix_this(a)
            if t:
                return (frozenset([t]), False)
        sites = S.sites.get(a, [])
        if not sites:
            return self.POISON
        ts = set()
        for st in sites:
            orig = self.site_args(a, st, k)
            if orig is None:
                return self.POISON
            s, p = self.set_flow(orig, st[0])
            if p:
                return self.POISON
            ts |= s
        return (frozenset(ts), False)

    def compute_flow(self, nodes):
        self.flowv = {n: self.NULL for n in nodes}
        it = 0
        while True:
            it += 1
            changed = 0
            for n in nodes:
                old = self.flowv[n]
                if old[1]:
                    continue
                s, p = self.inflow(n)
                new = (old[0] | s, old[1] or p)
                if new != old:
                    self.flowv[n] = new
                    changed += 1
            if not changed or it > 200:
                break
        return it

    # ---------------------------------------------------------------- (c) accesses
    def access_ok(self, T, accesses):
        if T.endswith('*'):
            # pointer to pointers: every access is a word at a multiple of 4
            for (o, w, st, isf) in accesses:
                if w != 4 or isf or (o is not None and o % 4):
                    return False, 'acces %s/%d incompatible avec %s*' % ('?' if o is None else '+0x%X' % o, w, T)
            return True, ''
        if T in POINTEE_SCALARS:
            # pointer to a scalar (or an array of scalars): every access has its width and kind
            w0 = POINTEE_SCALARS[T]
            for (o, w, st, isf) in sorted(accesses, key=lambda x: (x[0] is None, x[0] or 0, x[1], x[2], x[3])):
                # a word copy of a float (mov.l) is allowed, as for the f32 fields of a struct
                if w != w0 or (isf and T != 'f32') or (STRICT_FLOAT and not isf and T == 'f32') \
                        or (o is not None and o % w0):
                    return False, 'acces %s/%d%s incompatible avec %s' % (
                        '?' if o is None else '+0x%X' % o, w, ' flottant' if isf else '', T)
            return True, ''
        L = self.lay.get(T)
        if L is None or L.bound is None:
            return False, 'taille de %s inconnue' % T
        for (o, w, st, isf) in sorted(accesses, key=lambda x: (x[0] is None, x[0] or 0, x[1], x[2], x[3])):
            if o is None:
                continue
            if o < 0 or o + w > L.bound:
                return False, 'acces +0x%X hors de %s (0x%X)' % (o, T, L.bound)
            f = L.field_at(o)
            if f is None:
                return False, 'acces +0x%X hors des champs de %s' % (o, T)
            fo, fe, kind, ft = f
            if kind == 'b':
                if o + w > fe:
                    return False, 'acces +0x%X/%d a cheval sur un champ de %s' % (o, w, T)
                continue
            if fo != o or fe - fo != w:
                return False, 'acces +0x%X/%d incompatible avec le champ +0x%X/%d de %s' % (o, w, fo, fe - fo, T)
            if isf and kind != 'f':
                return False, 'acces flottant +0x%X sur un champ entier de %s' % (o, T)
            if STRICT_FLOAT and not isf and kind == 'f':
                return False, 'acces entier +0x%X sur un champ flottant de %s' % (o, T)
        return True, ''

    # ---------------------------------------------------------------- choice
    def choose(self, lower, upper):
        """lower: types passed in (each must be a T or a subclass); upper: types T must be a
        subclass of. Return (T, None) or (None, reason)."""
        cands = set(lower) | set(upper)
        if lower:
            lca = self.lca(sorted(set(lower)))
            if lca is not None:
                cands.add(lca)
        cands = sorted(cands)
        ok = [t for t in cands if all(self.isa(x, t) for x in lower) and all(self.isa(t, y) for y in upper)]
        if not ok:
            return None, 'conflit %s' % '/'.join(cands)
        best = [t for t in ok if all(self.isa(t, u) for u in ok)]
        return best[0], None

    def upper_of(self, n):
        """Types of the callee parameters the value of node n is passed to unchanged (rule b)."""
        S = self.S
        a, k = n
        ups, why = [], []
        if n in self.seeds and not self.seeds[n][0].endswith('*'):
            ups.append(self.seeds[n][0])
            why.append('declare: %s' % self.seeds[n][1])
        if k == 'ret':
            passes = sorted({x[3] for x in S.uses.get(a, ()) if x[2] == 'pass'})
        else:
            passes = sorted(S.infos[a].passed.get(k, ()))
        # (b) also: stored unchanged into a typed pointer field (or a typed pointer global)
        if k == 'ret':
            stores = []
            for (c, pc, kind, d) in sorted(S.uses.get(a, ()), key=repr):
                if kind == 'store':
                    fi_c = self.tinfo.get(c)
                    for (vo, bo, d2) in sorted(fi_c.tstores if fi_c else (), key=repr):
                        if vo == ('C', a, pc):
                            stores.append((c, bo, d2))
        else:
            fi_a = self.tinfo.get(a)
            stores = [(a, bo, d2) for (vo, bo, d2) in sorted(fi_a.tstores if fi_a else (), key=repr)
                      if vo == ('P', k, 0)]
        for (c, bo, d2) in stores:
            if bo == ('K', 0):
                T = self.global_type(d2, True)
                if T:
                    ups.append(T)
                    why.append('global %08X (%s *)' % (d2, T))
                continue
            bs, bp = self.origin_flow(bo, c)
            if bp:
                continue
            for bt in sorted(bs):
                L = self.lay.get(bt)
                f = L.field_at(d2) if L else None
                if f and f[2] == 'p' and f[0] == d2 and self.ok_type(f[3]):
                    ups.append(f[3])
                    why.append('champ %s+0x%X (%s *)' % (bt, d2, f[3]))
        for (t, reg) in passes:
            m = (t, reg)
            if m in self.flowv:
                T = self.req.get(m)
            else:
                st = struct_of(self.ptype(t, reg)) if t in self.sigs else None
                T = st if st and self.ok_type(st) else None
            if T:
                ups.append(T)
                why.append('%s(r%d %s *)' % (S.funcs[t]['name'] if t in S.funcs else '%08X' % t, reg, T))
        return ups, why

    def accesses(self, n):
        a, k = n
        if k == 'ret':
            return [x[3] for x in self.S.uses.get(a, ()) if x[2] == 'deref' and x[3] is not None]
        return list(self.S.infos[a].ptr.get(k, ()))

    def strict_fields(self, T, accesses):
        """Every access of known offset hits exactly a declared scalar or pointer field of T (same
        offset, width, float kind); bytes of unknown layout (_pad_, arrays) do not count."""
        L = self.lay.get(T)
        if L is None or L.bound is None:
            return False
        for (o, w, st, isf) in accesses:
            if o is None:
                continue
            if o < 0 or o + w > L.bound:
                return False
            f = L.field_at(o)
            if f is None or f[2] == 'b' or f[0] != o or f[1] - f[0] != w or (isf and f[2] != 'f'):
                return False
        return True

    def shape_type(self, n):
        """Phase 17 (docs/77 R8): class of a `void *` parameter read from the fields it accesses.
        At least two distinct offsets; every struct of the headers whose declared fields take all
        the accesses exactly is a class (a single plain struct, or a mix, is ambiguous: refused);
        the result is their nearest common ancestor that still declares every accessed field
        (TObject only when the vptr +0x18 is read). Calibrated on the proofs: 120/121 equal to or
        an ancestor of the proved class (docs/77 §3)."""
        acc = [x for x in self.accesses(n) if x[0] is not None]
        offs = {x[0] for x in acc}
        if len(offs) < 2:
            return None
        if self._shape_names is None:
            # phase 19 (docs/86): not the classes outside TObject; their small fields from +0x0
            # match any structure (njDirectDrawD8 would read as a TWindowPartSprite)
            self._shape_names = sorted(t for t in self.lay if t in self.usable and t not in self.outside)
        cands = [t for t in self._shape_names if self.strict_fields(t, acc)]
        if not cands or not all(t in self.classes for t in cands):
            return None
        x = cands[0]
        chain = [x]
        seen = {x}
        while x in self.parent and self.parent[x] not in seen:
            x = self.parent[x]
            seen.add(x)
            chain.append(x)
        if 'TObject' not in chain and cands[0] not in self.outside:
            chain.append('TObject')
        for c in chain:
            if all(self.isa(t, c) for t in cands) and self.ok_type(c) and self.strict_fields(c, acc):
                if c == 'TObject' and 0x18 not in offs:
                    return None
                return c
        return None

    def verdict(self, n):
        lower, poison = self.flowv[n]
        upper, uwhy = self.upper_of(n)
        if (poison or not lower) and not upper:
            if n in self.shape_seed:
                T = self.shape_seed[n]
                if T:
                    offs = sorted({x[0] for x in self.accesses(n) if x[0] is not None})
                    return T, None, 'champs acces +%s: classes compatibles, ancetre commun %s (docs/77 R8)' % (
                        ','.join('0x%X' % o for o in offs[:8]), T)
            return None, None, None
        if n in self.tentative and (poison or not lower):
            return None, None, None
        T, err = self.choose(sorted(lower), upper)
        if T is None:
            return None, err, None
        if n[1] == 4 and n[0] in self.vt_funcs and T not in self.classes and n not in self.seeds:
            # phase 11 (docs/48 §5): r4 of a function of a vtable is `this`; a struct that is not a
            # class (vt8C275348::v06 passes this to njSetConstantMaterial: NjsArgb) would hide it
            return None, 'this d une methode virtuelle: %s n est pas une classe' % T, None
        acc = self.accesses(n)
        ok, err = self.access_ok(T, acc)
        if not ok:
            return None, err, None
        why = []
        if n in self.seeds:
            why.append('(api) %s' % self.seeds[n][1])
            uwhy = [w for w in uwhy if not w.startswith('declare: ')]
        elif not poison and lower:
            what = 'r0 a chaque retour' if n[1] == 'ret' else 'tous les appelants (%d sites)' % len(self.S.sites.get(n[0], []))
            why.append('(a) %s: %s' % (what, '/'.join(sorted(lower))))
        elif lower:
            why.append('appelants en partie connus: %s' % '/'.join(sorted(lower)))
        if uwhy:
            why.append('(b) passe a %s' % ', '.join(uwhy[:3]))
        offs = sorted({x[0] for x in acc if x[0] is not None})
        why.append('(c) %s' % ('acces +0x%X..+0x%X dans %s' % (offs[0], offs[-1], T) if offs else 'aucun acces direct'))
        return T, None, '; '.join(why)

    # ---------------------------------------------------------------- main
    def run(self, out):
        """out: addr -> (res, proto, ev) from synth; void * entries are refined in place."""
        S = self.S
        emitted = []
        self.tentative = set()
        for a in sorted(out):
            res = out[a][0]
            if not res:
                continue
            ret, plist = res
            ints = [p for p in plist if p[0] not in ('f32', 'f64')]
            for i, (t, nm) in enumerate(ints):
                if t == 'void *':
                    emitted.append((a, 4 + i))
                elif t == 'int' and (a, 4 + i) in getattr(S, 'UNTYPED', ()):
                    # phase 22 (docs/99 R25): a parameter only stored, `int` by default, is typed T *
                    # only by the flow (every caller passes a typed pointer), like R6's returns
                    emitted.append((a, 4 + i))
                    self.tentative.add((a, 4 + i))
            if ret == 'void *':
                emitted.append((a, 'ret'))
            elif ret == 'int' and not (out[a][2] and out[a][2][0].startswith(('prototype ISO', 'prototype de l en-tete'))):
                # phase 17 (docs/77 R6): an `int` return is typed T * only when every value it
                # returns is a typed pointer (rule (a), not poisoned; NULL neutral)
                emitted.append((a, 'ret'))
                self.tentative.add((a, 'ret'))
        # functions without prototype: internal types of their parameters and return, used as
        # typed values by their callees / callers (never written to the CSV)
        internal = []
        for a in sorted(S.infos):
            if a in self.sigs:
                continue
            fi = S.infos[a]
            for k in sorted(fi.iread):
                internal.append((a, k))
            internal.append((a, 'ret'))
        nodes = sorted(set(emitted) | set(internal), key=lambda n: (n[0], str(n[1])))
        self.emitted_set = set(emitted)
        self._shape_names = None
        self.shape_seed = {}
        self.node_set = set(nodes)
        self.base_sigs = set(self.sigs)
        self._local = {}
        self.tinfo = {}
        self.an = TypedAnalyzer(S._rom, S.funcs)
        self.an.params = S.params
        for c in sorted(S.infos):
            self.tinfo[c] = self.an.analyze(c)
        # phase 17 (docs/77 R8): classes read from the accessed fields, for the emitted `void *`
        # parameters and returns (not the tentative `int` returns); used only where the flow and
        # rule (b) say nothing, and never fed to the flow (as a lower bound it made 6 typed
        # parameters conflict: TItemMag * of 8C07EAF8...)
        for n in emitted:
            if n not in self.tentative:
                T = self.shape_type(n)
                if T:
                    self.shape_seed[n] = T
        # Rule (b) is propagated backwards only: req[n] = type required of node n by the typed
        # parameters it is passed to and the typed fields it is stored into (req of a callee node
        # included). Rule (a) is the forward flow of typed values (compute_flow). A node whose
        # flow is unknown (poisoned) but which has a required type enters the flow with that type
        # (rb). req never depends on the lower bounds of the flow, so the two cannot justify each
        # other in a cycle.
        self.rb = {}
        self.req = {}
        rounds = 0
        while True:
            rounds += 1
            self._local = {}
            self.compute_flow(nodes)
            for it in range(MAX_ROUNDS):
                req = {}
                for n in nodes:
                    ups, why = self.upper_of(n)
                    if ups:
                        T, err = self.choose([], ups)
                        if T:
                            req[n] = T
                if req == self.req:
                    break
                self.req = req
            # a node enters rb when its flow is poisoned or empty; phase 11 (docs/48): it never
            # leaves it (a node of rb feeds the flow, which could make its own flow non-empty and
            # drop it: period 2 seen on malloc9 / THeap_operator_new once the SDK allocators got
            # their header prototypes)
            rb = {n: self.req[n] for n in self.rb if n in self.req}
            rb.update({n: T for n, T in self.req.items() if n not in rb and (self.flowv[n][1] or not self.flowv[n][0])})
            stable = rb == self.rb
            self.rb = rb
            if stable or rounds >= MAX_ROUNDS:
                break
        resolved, notes, conflicts = {}, {}, {}
        for n in nodes:
            T, err, why = self.verdict(n)
            if T:
                resolved[n] = T
                notes[n] = why
            elif err:
                conflicts[n] = err
        self.resolved = resolved
        self.rounds = rounds
        state = {n: resolved[n] for n in emitted if n in resolved}
        conflicts = {n: e for n, e in conflicts.items() if n in set(emitted) and n not in self.tentative}
        # ---- write back into out
        for a in sorted({a for (a, k) in state}):
            res, proto, ev = out[a]
            ret, plist = res
            plist = list(plist)
            ev = list(ev)
            ints_idx = [j for j, p in enumerate(plist) if p[0] not in ('f32', 'f64')]
            for j_, j in enumerate(ints_idx):
                key = (a, 4 + j_)
                if key in state:
                    was_t = plist[j][0]
                    plist[j] = ('%s *' % state[key], plist[j][1])
                    lab = 'r%d' % (4 + j_) if j_ < 4 else 'pile +0x%X' % (4 * (j_ - 4))
                    pre = '%s %s:' % (lab, was_t)
                    ev = [e.replace(pre, '%s %s * (%s avant typage):' % (lab, state[key], was_t), 1)
                          if e.startswith(pre) else e for e in ev]
                    ev.append('%s %s * (pointeur type): %s' % (lab, state[key], notes[key]))
            if (a, 'ret') in state:
                was = ret
                ret = '%s *' % state[(a, 'ret')]
                ev.append('retour %s * (pointeur type%s): %s' % (
                    ret[:-2], ', int avant typage; docs/77 R6' if was == 'int' else '', notes[(a, 'ret')]))
            name = proto.split('(', 1)[0].split()[-1]
            proto = '%s %s(%s)' % (ret, name, ' | '.join('%s %s' % p for p in plist) if plist else 'void')
            out[a] = ((ret, plist), proto, ev)
        self.proof_added = self.proof_rows(out, resolved, notes)
        np_ = sum(1 for k in state if k[1] != 'ret')
        nr = sum(1 for k in state if k[1] == 'ret')
        ni = sum(1 for n in resolved if n not in state)
        print('pointers: %d parametres void * types, %d retours void * types, %d rondes, %d conflits/refus '
              '(%d candidats); %d types internes (fonctions sans prototype); '
              '%d classes de classes.h renommees depuis (non utilisees)'
              % (np_, nr, rounds, len(conflicts), len(emitted), ni, len(self.stale)), file=sys.stderr)
        self.notes = notes
        return state, conflicts

    # ---------------------------------------------------------------- phase 11: proved prototypes
    def proof_rows(self, out, resolved, notes):
        """Pointer types for the prototypes of the byte-identical recompilations (docs/48 §2.3).

        symbols/proof-signatures.csv (tools/proof_signatures.py, read-only input) gives the arity
        and the scalar types of the proved functions; gen_types.py merges it above every other
        source (FR-003) but keeps the pointer type of the existing signature at the same place, and
        writes `void *` where the proof's type is unknown to symbols/types/ (`Vec3f *`, `void *`).
        For a proved function that has no inferred prototype here (synth rejected it: a parameter
        only passed on is `opaque`...), its parameters are still nodes of the call graph (internal
        types). When such a node is resolved, a row with the proof's arity and the typed pointers is
        added to the candidates: gen_types.py then keeps the pointer types under the proof.
        Only `def` rows (not trivial), and `decl` rows that gen_types.py would accept on their own
        (outside the SDK, callee reading no more registers than declared)."""
        S = self.S
        path = os.path.join(ROOT, 'symbols', 'proof-signatures.csv')
        if not os.path.exists(path):
            return {}
        known = set(SCALAR) | {'void', 'char'}
        for h in sorted(os.listdir(TYPES)):
            if h.endswith('.h'):
                text = open(os.path.join(TYPES, h)).read()
                known |= set(re.findall(r'typedef\s+(?:struct|union|enum)\s+\w+\s+(\w+)\s*;', text))
                known |= set(re.findall(r'^\}\s*(\w+)\s*;', text, flags=re.M))
                known |= set(re.findall(r'^typedef\s+[\w\s\*]+?\b(\w+)\s*;', text, flags=re.M))
        added = {}
        for r in csv.DictReader(open(path)):
            a = int(r['address'], 16)
            flags = [x.strip() for x in r['note'].split(';')]
            kind = flags[0]
            if a not in S.funcs or a not in S.infos or 'triviale' in flags or kind not in ('def', 'decl'):
                continue
            if out.get(a, (None,))[0]:
                continue            # an inferred prototype exists: its void * nodes are typed above
            m = re.match(r'^(.*?)\b(\w+)\s*\((.*)\)\s*$', r['signature'])
            if not m:
                continue
            ret = m.group(1).strip()
            inner = m.group(3).strip()
            plist = [] if inner in ('', 'void') else [x.strip() for x in inner.split(' | ')]
            if any(x == '...' for x in plist):
                continue
            params = []
            for x in plist:
                mm = re.match(r'^(.*?)(\w+)$', x)
                params.append((mm.group(1).strip(), mm.group(2)) if mm else (x, 'arg'))
            fi = S.infos[a]
            ni = len([p for p in params if p[0] not in ('f32', 'f64')])
            nf = len(params) - ni
            if kind == 'decl':
                if sdk_api.SDK_LO <= a < sdk_api.SDK_HI:
                    continue
                ni_read = max(fi.iread) - 3 if fi.iread else 0
                nf_read = max(fi.fread) - 3 if fi.fread else 0
                nstack = max(fi.stack) // 4 + 1 if fi.stack else 0
                if ni_read > min(ni, 4) or nf_read > nf or nstack > max(0, ni - 4):
                    continue

            def norm(t):
                if t.endswith('*'):
                    base = t.replace('*', '').strip()
                    return t if base in known and base != 'void' else 'void ' + '*' * t.count('*')
                return t if t in known else 'int'
            newp, ev, n_typed = [], [], 0
            j = 0
            for t, pname in params:
                t2 = norm(t)
                if t not in ('f32', 'f64'):
                    reg = 4 + j
                    j += 1
                    if t2 == 'void *' and reg <= 7 and (a, reg) in resolved:
                        T = resolved[(a, reg)]
                        t2 = '%s *' % T
                        n_typed += 1
                        ev.append('r%d %s (pointeur type): %s' % (reg, t2, notes[(a, reg)]))
                newp.append((t2, pname))
            rt = norm(ret)
            if rt == 'void *' and (a, 'ret') in resolved:
                rt = '%s *' % resolved[(a, 'ret')]
                n_typed += 1
                ev.append('retour %s (pointeur type): %s' % (rt, notes[(a, 'ret')]))
            if not n_typed:
                continue
            name = S.c_name(S.funcs[a]['name'])
            proto = '%s %s(%s)' % (rt, name, ' | '.join('%s %s' % p for p in newp) if newp else 'void')
            ev.insert(0, 'prototype de la preuve mwshc (%s %s; arite et types scalaires de la preuve, '
                      'symbols/proof-signatures.csv)' % (kind, flags[2] if len(flags) > 2 else ''))
            out[a] = ((rt, newp), proto, ev)
            added[a] = n_typed
        print('pointers: %d prototypes de preuves completes par %d pointeurs types (docs/48)'
              % (len(added), sum(added.values())), file=sys.stderr)
        return added
