"""Build prototypes from the dataflow of flow.py (phase 7, chantier signatures).

Reads build/signatures/flow.pkl (written by tools/infer_signatures.py) and writes
build/signatures/candidates.csv with every
candidate, its prototype, its evidence and the reason it is kept or rejected.
"""
import collections
import csv
import os
import pickle
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
BUILD = os.environ.get('SIG_BUILD') or os.path.join(ROOT, 'build', 'signatures')   # phase 20: overridable (parallel work)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from check_types import split_params, param_type, regs_read_before_write  # noqa: E402

params, infos = pickle.load(open(os.path.join(BUILD, 'flow.pkl'), 'rb'))
funcs = {int(r['address'], 16): r for r in csv.DictReader(open(os.path.join(ROOT, 'symbols', 'functions.csv')))}

# ------------------------------------------------------------------ types and classes
STRUCT_RE = re.compile(r'^\s*(?:typedef\s+)?(struct|union)\s+(\w+)\s*\{\s*(?://\s*size\s+0x([0-9A-Fa-f]+))?')
known_structs = {}
for h in ('base.h', 'objects.h', 'classes.h', 'commands.h'):
    for line in open(os.path.join(ROOT, 'symbols', 'types', h)):
        m = STRUCT_RE.match(line)
        if m:
            known_structs[m.group(2)] = int(m.group(3), 16) if m.group(3) else None
class_structs = set()
for line in open(os.path.join(ROOT, 'symbols', 'types', 'classes.h')):
    m = STRUCT_RE.match(line)
    if m:
        class_structs.add(m.group(2))
class_structs.add('TObject')

parent = {}
for r in csv.DictReader(open(os.path.join(ROOT, 'symbols', 'class-hierarchy.csv'))):
    pass
hier_cols = None
with open(os.path.join(ROOT, 'symbols', 'class-hierarchy.csv')) as f:
    rd = csv.DictReader(f)
    hier_cols = rd.fieldnames
    rows = list(rd)
# class-hierarchy.csv: vtable,class,parent_vtable,... -> class -> parent class
vt_class = {}
for r in rows:
    vt_class[r.get('vtable', '')] = r.get('class') or r.get('name')
for r in rows:
    c = r.get('class') or r.get('name')
    pv = r.get('parent_vtable') or r.get('parent')
    if c and pv and pv in vt_class and vt_class[pv]:
        parent.setdefault(c, vt_class[pv])



NARROW_EXT = {'extu.b': 'u8', 'extu.w': 'u16', 'exts.b': 's8', 'exts.w': 's16'}

def ancestors(c):
    out = [c]
    seen = {c}
    while c in parent and parent[c] not in seen:
        c = parent[c]
        seen.add(c)
        out.append(c)
    return out


method_class = {}
for r in csv.DictReader(open(os.path.join(ROOT, 'symbols', 'method-names.csv'))):
    method_class[int(r['address'], 16)] = (r['class'], r['slot'])
fn_prov = {}
for r in csv.DictReader(open(os.path.join(ROOT, 'symbols', 'function-names.csv'))):
    fn_prov[int(r['address'], 16)] = r['provenance']

existing = {}
for r in csv.DictReader(open(os.path.join(ROOT, 'symbols', 'signatures.csv'))):
    if r['provenance'] == 'analysis':
        continue        # our own previous output
    if r['provenance'] == 'proof' and not re.search(r'avant: .*\[(newserv|manual|solo-enhancement)\]', r['note']):
        # phase 10: prototypes of the recompilations are merged after this analysis by gen_types.py;
        # ignoring them keeps the analysis independent of the proofs, so that its agreement with
        # them can be measured (docs/43-proof-feedback.md). A proof row that replaced a newserv /
        # manual signature still counts as an existing signature.
        continue
    ret, name, ps = split_params(r['signature'])
    existing[int(r['address'], 16)] = (ret, [param_type(p) for p in ps])

# ------------------------------------------------------------------ call sites
sites = collections.defaultdict(list)
for a, fi in infos.items():
    for pc, (t, args, fargs, tail) in fi.calls.items():
        if t is not None:
            sites[t].append((a, pc, tail, args, fargs))
uses = collections.defaultdict(set)
fuses = collections.defaultdict(set)
for a, fi in infos.items():
    for (t, pc, kind, d) in fi.ret_use:
        if t is not None:
            uses[t].add((a, pc, kind, d))
    for (t, pc, kind, d) in fi.fret_use:
        if t is not None:
            fuses[t].add((a, pc, kind, d))

GARB = ('U', 'X')


def _relayed_uses():
    """Phase 24 (docs/107 V4): uses of r0 handed down to a callee whose r0 a function returns
    unchanged on a path (`return g();`, tail call or r0 left by the last call), when the callers of
    that function use its r0: on that path the value they use is the callee's, so the callee returns
    a value. Fixed point over chains of such returns."""
    out = collections.defaultdict(set)
    work = [t for t in uses if uses[t]]
    seen = set()
    while work:
        f_ = work.pop()
        if f_ in seen or f_ not in infos:
            continue
        seen.add(f_)
        u_ = uses.get(f_, set()) | out.get(f_, set())
        for o, fr in infos[f_].rts_fresh:
            if len(o) == 1:
                x = next(iter(o))
                if isinstance(x, tuple) and x[0] == 'C' and x[1] is not None and x[1] != f_ and x[1] in infos:
                    g_ = x[1]
                    new_ = {(c, pc, kind, d) for (c, pc, kind, d) in u_} - out[g_]
                    RUSES_VIA[g_].add(f_)
                    if new_:
                        out[g_] |= new_
                        seen.discard(g_)
                        work.append(g_)
    return out


RUSES_VIA = collections.defaultdict(set)
FORCE_RU = set()
RUSES = _relayed_uses()


def site_state(orig, r, flt=False):
    """'fresh', 'garbage', 'own' (passthrough of the caller's own parameter), 'mixed'."""
    own = ('F', r) if flt else ('P', r, 0)
    if flt:
        garb = {o for o in orig if o in GARB or o == 'FL' and False}
    else:
        garb = {o for o in orig if o in GARB}
    if not garb:
        if orig == frozenset([own]):
            return 'own'
        return 'fresh'
    if garb == set(orig):
        return 'garbage'
    return 'mixed'


SDK_QUAL = re.compile(r'^r\d+\.\w+\.a\.(\w+)$')


def c_name(name):
    """Phase 16 (docs/72 R5): C identifier of a library function named `rNN.<lib>.a._<symbol>`
    (sdk_names / sdk-matches): the Hitachi symbol without its leading underscore, a C++ decoration
    `__F...` dropped. The prototype carries this name; ApplyTypes.java never renames an `analysis`
    row (FunctionRenameOption.NO_CHANGE), Ghidra keeps the qualified name. Same rule in
    tools/gen_types.py (sdk_c_name)."""
    m = SDK_QUAL.match(name)
    if not m:
        return name
    n = m.group(1)
    mm = re.fullmatch(r'(_\w+?)__F\w*', n)
    if mm:
        n = mm.group(1)
    return n[1:] if n.startswith('_') and len(n) > 1 else n


def class_of(a, name):
    if a in method_class and method_class[a][0] in class_structs:
        return method_class[a][0], 'vtable'
    m = re.match(r'^(T[A-Za-z0-9_]+?)_v\d+$', name)
    k = len(name)
    while True:
        k = name.rfind('_', 0, k)
        if k <= 0:
            break
        cls = name[:k]
        if cls in class_structs:
            if name[k + 1:].startswith('create'):
                return None, None
            if re.fullmatch(r'v\d+|dtor|ctor\d*|run_task|render|render_shadows', name[k + 1:]):
                return cls, 'vtable'
            return cls, 'prefix'
    return None, None


# ------------------------------------------------------------------ virtual slots
import struct as _struct
_rom = open(os.path.join(ROOT, 'build', 'baserom.bin'), 'rb').read()


def _h16(pc):
    o = pc - 0x8C000000
    return int.from_bytes(_rom[o:o + 2], 'little') if 0 <= o < len(_rom) - 1 else None


def arg_area_copy(caller, pc):
    """Phase 40 (docs/141 AA3, docs/45 P2.13): size N of the argument area the caller reserves
    for the call at `pc` (`add #-N,r15` before, `add #N,r15` right after) when every word of it is
    written by a word store `@(d,r15)` / `@r15` between the two and nothing else moves r15; else None."""
    def is_branch(op):
        return op is None or op == 0x000B or op == 0x002B or (op & 0xF0FF) in (0x400B, 0x402B, 0x0003, 0x0023) or \
            (op & 0xF000) in (0xA000, 0xB000) or (op & 0xFF00) in (0x8900, 0x8B00, 0x8D00, 0x8F00)
    n = None
    for q in range(pc + 4, pc + 12, 2):
        op = _h16(q)
        if op is not None and (op & 0xFF00) == 0x7F00 and op & 0x80 == 0:
            n = op & 0xFF
            break
        if is_branch(op):
            op = _h16(q + 2)         # release in the delay slot (`bra ; add #N,r15`)
            if op is not None and (op & 0xFF00) == 0x7F00 and op & 0x80 == 0:
                n = op & 0xFF
            break
    if not n or n % 4:
        return None
    offs = set()
    shift = 0
    q = pc + 2
    k = 0
    while q >= caller and k < 64:
        op = _h16(q)
        if op is None:
            return None
        if q != pc + 2 and q != pc and is_branch(op):
            return None
        if (op & 0xFF00) == 0x7F00:
            v = op & 0xFF
            if not v & 0x80:
                return None
            shift += 0x100 - v       # an earlier `add #-k,r15`: the words stored before it lie k higher
            if shift == n:
                break
            if shift > n:
                return None
        elif (op & 0xF00F) in (0x2006, 0x2005, 0x2004, 0xF00B) and (op >> 8) & 0xF == 15:
            return None              # push: the area moves
        elif (op & 0xF000) == 0x1000 and (op >> 8) & 0xF == 15:
            offs.add((op & 0xF) * 4 + shift)     # mov.l Rm,@(d,r15)
        elif (op & 0xF00F) in (0x2002, 0xF00A) and (op >> 8) & 0xF == 15:
            offs.add(shift)                      # mov.l Rm,@r15 / fmov.s FRm,@r15
        q -= 2
        k += 1
    if shift != n or offs != set(range(0, n, 4)):
        return None
    return n


def vector_ops(a, size):
    """The body holds a vector instruction: fipr fvm,fvn (1111nnmm11101101) or ftrv xmtrx,fvn
    (1111nn0111111101), which read four float registers as one varnode."""
    o = a - 0x8C000000
    for k in range(o, o + size - 1, 2):
        op = _rom[k] | (_rom[k + 1] << 8)
        if (op & 0xF0FF) == 0xF0ED or (op & 0xF3FF) == 0xF1FD:
            return True
    return False
vt_n = {}
for r_ in csv.DictReader(open(os.path.join(ROOT, 'symbols', 'vtables.csv'))):
    vt_n[int(r_['vtable'], 16)] = int(r_['n_methods'])
vt_parent = {}
for r_ in rows:
    try:
        v = int(r_['vtable'], 16)
        p = int(r_['parent_vtable'], 16) if r_.get('parent_vtable') else None
    except ValueError:
        continue
    if p in vt_n:
        vt_parent[v] = p


def vt_slot(v, i):
    return _struct.unpack_from('<I', _rom, v - 0x8C000000 + 8 + 4 * i)[0]


def slot_root(v, i):
    while v in vt_parent and vt_n.get(vt_parent[v], 0) > i:
        v = vt_parent[v]
    return v


vt_children = collections.defaultdict(list)
for v, p in vt_parent.items():
    vt_children[p].append(v)
slot_impls = {}      # (root, i) -> set of functions
impl_slots = collections.defaultdict(set)   # function -> {(root, i)}
for v, n in vt_n.items():
    for i in range(n):
        f_ = vt_slot(v, i)
        if f_ in funcs:
            rt = slot_root(v, i)
            slot_impls.setdefault((rt, i), set()).add(f_)
            impl_slots[f_].add((rt, i))


_slot_family_cache = {}


def slot_family(a):
    """Phase 20 (docs/90 R15): (integer arity, float arity, {read integer arities}, {read float
    arities}, {return verdicts}, implementations) of the virtual slot(s) implemented by `a`: the
    union of the implementations of every (root vtable, slot) it fills. The arities are the largest
    read by an implementation decoded without trouble (each read arity is a lower bound of the
    slot's); None when no implementation is readable."""
    if a in _slot_family_cache:
        return _slot_family_cache[a]
    impls = set()
    for key in impl_slots[a]:
        impls |= slot_impls[key]
    res = _family(impls, a)
    _slot_family_cache[a] = res
    return res


def key_family(key):
    """Phase 24 (docs/107 V1): slot_family() of the (root vtable, slot) entry `key` itself, for a
    virtual call whose receiver's class is known (not from an implementation)."""
    ck = ('key', key)
    if ck not in _slot_family_cache:
        _slot_family_cache[ck] = _family(slot_impls.get(key, set()), None)
    return _slot_family_cache[ck]


def _family(impls, a):
    nis, nfs, rets = set(), set(), set()
    readers = collections.Counter()
    freaders = collections.Counter()
    genuine, fgenuine = {1}, {0}
    nclean = 0
    fstub = []
    vstub = []
    r27 = False
    for g_ in impls:
        fg = infos[g_]
        if fg.flags & SKIP_FLAGS:
            continue
        if int(funcs[g_]['size']) <= 6 and fg.rts_fr0 and all(o == frozenset(['FL']) for o in fg.rts_fr0) \
                and callee_verdict(fg) == 'void' and not fg.fread:
            fstub.append(g_)    # `rts ; fldi0 fr0`: the slot returns a float
        if not fg.indirect_live and int(funcs[g_]['size']) > 4:
            nclean += 1
        ni_ = max(1, max(fg.iread) - 3 if fg.iread else 0)
        nf_ = max(fg.fread) - 3 if fg.fread else 0
        nis.add(ni_)
        nfs.add(nf_)
        readers[ni_] += 1
        freaders[nf_] += 1
        k_ = ni_ + 3
        # a register only relayed to a callee may be garbage the callee reads (docs/45 P2.12):
        # the arity counts when an implementation uses it itself (deref, arithmetic, comparison,
        # extension, store, conversion)
        if fg.ptr.get(k_) or fg.intuse.get(k_) or fg.cmp.get(k_) or fg.ext.get(k_) or fg.stored.get(k_) \
                or k_ in fg.tofloat:
            genuine.add(ni_)
        if nf_ and (nf_ + 3) not in fg.fpassed:
            fgenuine.add(nf_)
        v_ = callee_verdict(fg)
        if v_ == 'unknown' and P23[0] and not fg.indirect_live and impl_void_paths(fg):
            # phase 23 (docs/103 R27): an implementation whose every return path re-reads r0 after
            # its last write or hands on the r0 of a void callee (docs/72 R1, docs/90 R19) returns
            # nothing; with the jump tables followed (flow.py), the `void` verdicts of the families
            # no longer come from switches mistaken for indirect tail calls
            v_ = 'void'
            r27 = True
        if v_ == 'void' and int(funcs[g_]['size']) <= 4:
            if not fg.fread and all('FL' not in o for o in fg.rts_fr0) and not fg.calls:
                vstub.append(g_)
            continue        # empty stub: says nothing about the slot's return type
        if fg.indirect_live and g_ != a:
            continue        # (phase 7) may return the value of the indirect call
        rets.add(v_)
    # arity supported by a use in one implementation at least (a relay alone, even repeated, may
    # be noise: TItemWpn*_on_draw_node relay fr4..fr11 to 8C3922D0)
    sup = {n_ for n_ in nis if n_ in genuine or n_ == min(nis)}
    fsup = {n_ for n_ in nfs if n_ in fgenuine or n_ == min(nfs)}
    if fstub:
        # phase 20 (docs/90 R16): r0 says nothing about a float slot (void / scratch verdicts)
        rets = {'f32'} | (rets & {'value', 'this'})
    elif vstub and P23[0] and not (rets - {'unknown'}):
        # phase 23 (docs/103 R30): no implementation decides, but the slot has an empty body
        # `rts ; nop` (r0 and fr0 left alone): the base `virtual void f() {}`; proofs: 729 void /
        # 3 value in the families with such a stub
        rets = {'void'}
        if a is not None:
            R30_HIT.add(a)
    if r27 and rets - {'unknown'} == {'void'} and a not in R30_HIT and a is not None:
        R27_HIT.add(a)
    return (max(sup) if sup else None, max(fsup) if fsup else None, nis, nfs, rets, impls, nclean)


def callee_verdict(fi):
    """'void' (r0 left unwritten on a return path), 'value' (r0 written by the function itself and
    not read again before every return, or tail value of a callee), 'this' (r0 = r4 everywhere),
    'unknown' (r0 used as a scratch register)."""
    if not fi.rts_fresh:
        return 'void'
    if all(o == frozenset([('P', 4, 0)]) for o, fr in fi.rts_fresh):
        return 'this'
    own = 0
    for o, fr in fi.rts_fresh:
        if any(x in GARB for x in o):
            return 'void'
    for o, fr in fi.rts_fresh:
        if all(isinstance(x, tuple) and x[0] == 'C' for x in o):
            continue
        if fr == frozenset([True]) and not any(isinstance(x, tuple) and x[0] == 'C' for x in o):
            own += 1
            continue
        return 'unknown'
    return 'value' if own else 'unknown'


def mixed_fresh_return(fi):
    """Phase 40 (docs/141 AA2): (number of paths, kind) when some return paths hold an r0 written by
    the function itself and not read again (fresh) made of constants only ('constante') or of a
    call's value ('valeur d appel'), none of these values re-read on another path, and no path
    holds garbage; None otherwise."""
    fresh = [o for o, fr in fi.rts_fresh if fr == frozenset([True])]
    if not fresh or any(x in GARB for o, fr in fi.rts_fresh for x in o):
        return None
    stale = set()
    for o, fr in fi.rts_fresh:
        if fr != frozenset([True]):
            stale |= set(o)
    if any(set(o) & stale for o in fresh):
        # the same value is re-read on another path: a loop-invariant hoisted before a loop that
        # may be skipped (ask_dic_cache_init 8C1F7446: r0 = 0x40C, read by the loop), not a result
        return None
    if all(all(isinstance(x, tuple) and x[0] == 'K' for x in o) for o in fresh):
        return len(fresh), 'constante'
    if any(any(isinstance(x, tuple) and x[0] == 'C' for x in o) for o in fresh):
        return len(fresh), 'valeur d appel'
    return None


def last_call_targets(fi):
    """Callees whose r0 reaches a return unchanged: tail calls (bra / jmp to a function) and
    return paths where r0 is exactly the value of the last call (None: indirect call)."""
    out = set()
    for o, fr in fi.rts_fresh:
        if len(o) == 1:
            x = next(iter(o))
            if isinstance(x, tuple) and x[0] == 'C':
                out.add(x[1])
        for x in o:
            if isinstance(x, tuple) and x[0] == 'C' and x[2] in fi.calls and fi.calls[x[2]][3]:
                out.add(x[1])
    return out


def r0_loaded_at_returns(a):
    """Phase 20 (docs/90 R17): True when, at every `rts` of the function (linear scan of its
    bytes), the last instruction that writes r0 before it, in the same block or in the delay slot,
    is a load from memory (`mov.l @(d,Rm),r0`, `mov.w @(r0,Rm),r0`...); False when one of them is
    something else (arithmetic, `add #k,r0` of a loop pointer, a call) or out of reach."""
    from sh4dec import decode as _dec
    size = int(funcs[a]['size'] or 0)
    n = 0
    for pc in range(a, a + size, 2):
        ins = _dec(_rom, pc)
        if ins is None or ins.br != 'ret':
            continue
        n += 1
        cand = [pc + 2]
        q = pc - 2
        while q >= a:
            cand.append(q)
            d_ = _dec(_rom, q)
            if d_ is None or d_.br:
                cand.pop()
                break
            q -= 2
        found = None
        for q in cand:
            d_ = _dec(_rom, q)
            if d_ is not None and 0 in d_.wr:
                found = d_
                break
        if found is None or found.mem is None or found.mem[3] or found.mem[4] or not found.mn.startswith('mov'):
            return False
    return n > 0


def copied_call_value(fi):
    """Phase 22 (docs/99 R23): return type when, on every return path, r0 was written by the function
    itself and not read again (g[17] True on every path) and at least one path hands on the value of
    a call (`p = heap_alloc(n); ...; return p;` : mov r8,r0 before rts). mwshc does not copy a dead
    value into r0: the function returns it (480/480 proofs). None otherwise."""
    if not fi.rts_fresh or any(fr != frozenset([True]) for o, fr in fi.rts_fresh):
        return None
    cts = set()
    ks = set()
    anyc = False
    for o, fr in fi.rts_fresh:
        for x in o:
            if x in GARB or x == 'X':
                return None
            if isinstance(x, tuple) and x[0] == 'C':
                anyc = True
                t = x[1]
                if t is not None and t in sigs and t not in WEAKVOID:
                    if sigs[t][0] == 'void':
                        return None
                    cts.add(sigs[t][0])
                else:
                    cts.add(None)
            elif isinstance(x, tuple) and x[0] == 'K':
                ks.add(x[1])
            elif isinstance(x, tuple) and x[0] == 'P':
                cts.add('P')
            else:
                cts.add(None)
    if not anyc:
        return None
    if len(cts) == 1:
        t = next(iter(cts))
        if t not in (None, 'P', 'f32', 'f64') and (not t.endswith('*') or ks <= {0}):
            return t
    return 'int'


P23 = [True]        # phase 23 (docs/103): rules R26- on (off for the reference pass of main())
NPASS = [3]         # synthesis passes of main() (callee prototypes propagate to callers)
NPASS_MAX = [12]    # phase 41 (docs/143 AB6): passes continue until no prototype changes (at most 12)
R28_HIT = set()     # phase 23: functions whose void paths need docs/103 R28
R30_HIT = set()     # phase 23: slot implementations whose family is void by its empty stub (docs/103 R30)
R27_HIT = set()     # phase 23: slot implementations whose family is void through docs/103 R27
_touch_cache = {}

# ------------------------------------------------------------------ virtual calls (phase 24)
P24 = [True]        # phase 24 (docs/107): rules V1- on (off for the reference pass of main())
class_vt = {}       # class -> its vtable (class-hierarchy.csv)
for r_ in rows:
    try:
        class_vt.setdefault(r_.get('class') or '', int(r_['vtable'], 16))
    except ValueError:
        pass
class_vt.pop('', None)
_vptr = {'TObject': 0x18}
_cur = None
for line in open(os.path.join(ROOT, 'symbols', 'types', 'classes.h')):
    m_ = re.match(r'#define FIELDS_(\w+)|struct (\w+) \{', line)
    if m_:
        _cur = m_.group(1) or m_.group(2)
    m_ = re.search(r'/\* 0x([0-9A-Fa-f]+) \*/ void \*\*vtable;', line)
    if m_ and _cur:
        _vptr.setdefault(_cur, int(m_.group(1), 16))


def vptr_offset(cls):
    """Offset of the vptr of class `cls`: the first ancestor (itself included) whose layout holds
    `void **vtable` (classes.h; +0x18 for the TObject family, docs/45 P4.14); None if unknown."""
    for c in ancestors(cls):
        if c in _vptr:
            return _vptr[c]
    return None


_vcalls_cache = {}
_van = [None]
VANY = [True]       # phase 24 (docs/107 V2): receiver of unknown class, vptr at +0x18 -> TObject
VMIN_CLEAN = [1]    # implementations of the family read without indirect call (as docs/90 R15)


def vcalls_of(a):
    """[(pc, args, (receiver, vptr offset, slot) or None)] of the indirect calls of `a`
    (vcalls.VAnalyzer: loads tagged by their address, docs/45 P4.13)."""
    if a not in _vcalls_cache:
        if _van[0] is None:
            import vcalls
            _van[0] = vcalls.VAnalyzer(_rom, funcs)
            _van[0].params = params
        import vcalls
        fi_ = _van[0].analyze(a)
        _vcalls_cache[a] = [(pc, args, vcalls.vcall(tg, args) or vcalls.local_vcall(_rom, a, pc))
                            for pc, (tg, args) in sorted(fi_.icalls.items())]
    return _vcalls_cache[a]


def vcall_family(a, name, v):
    """(lowest arity, highest arity, return verdicts, description) of the slot called by the virtual
    call `v` = (receiver, vptr offset, slot) made by `a`. Receiver `this` of a method of a known
    class whose vptr is read at that offset and whose vtable has that slot: the family of that
    slot. Receiver of unknown class whose vptr is read at +0x18 (docs/45 P4.14): every root family
    of the TObject classes that have that slot (all must be readable, docs/107 V2). None otherwise."""
    recv, vpoff, slot = v
    cls = None
    if recv == ('P', 4, 0):
        cls, how = class_of(a, name)
        if cls and (cls not in class_vt or vptr_offset(cls) != vpoff):
            return None
    keys = set()
    if cls is not None:
        vt = class_vt[cls]
        if slot >= vt_n.get(vt, 0):
            return None
        keys = {(slot_root(vt, slot), slot)}
        desc = cls
    else:
        if not VANY[0] or vpoff != 0x18:
            return None
        keys = TOBJ_ROOTS.get(slot, set())
        desc = 'classe inconnue (vptr +0x18: %d famille(s) de TObject)' % len(keys)
    if not keys:
        return None
    fams = [key_family(k) for k in sorted(keys)]
    if any(f[0] is None or f[6] < VMIN_CLEAN[0] for f in fams):
        return None
    rets = set()
    for f in fams:
        rets |= f[4]
    impls_ = set()
    for f in fams:
        impls_ |= f[5]
    return (min(f[0] for f in fams), max(f[0] for f in fams), rets,
            '%s, racine(s) %s, arite %s, %d implementations' % (
                desc, '/'.join('%08X' % k[0] for k in sorted(keys)[:3]),
                '/'.join(str(x) for x in sorted({f[0] for f in fams})), sum(len(f[5]) for f in fams)), impls_)


def _tobject_roots():
    """slot -> {(root vtable, slot)} over the vtables of the TObject classes (vptr +0x18)."""
    out = collections.defaultdict(set)
    tob = class_vt.get('TObject')
    for c_, v_ in class_vt.items():
        if 'TObject' not in ancestors(c_) or v_ not in vt_n:
            continue
        for i in range(vt_n[v_]):
            out[i].add((slot_root(v_, i), i))
    return out


TOBJ_ROOTS = _tobject_roots()


V3_HIT = set()
_foreign = []
for r_ in csv.DictReader(open(os.path.join(ROOT, 'symbols', 'source-layout.csv'))):
    m_ = re.match(r'range:([0-9A-Fa-f]{8})-([0-9A-Fa-f]{8})$', r_['pattern'])
    if m_ and r_['target'].startswith(('third_party/', 'runtime/')):
        _foreign.append((int(m_.group(1), 16), int(m_.group(2), 16)))


def is_mwshc_game(a):
    """Phase 24 (docs/107 V6): `a` lies in the game text compiled by mwshc (8C010000..8C290178,
    docs/15), outside the SHC / runtime islands of symbols/source-layout.csv and the SDK matches."""
    return 0x8C010000 <= a < 0x8C290178 and a not in sdk_lib and not any(lo <= a <= hi for lo, hi in _foreign)
WEAKVOID = set()    # phase 24 (docs/107 V6): `void` by the minimal reading of `return g();`, not a verdict
P29 = [True]        # phase 29 (docs/119): rules W1- on (off for the reference pass of main())
P32 = [True]        # phase 32 (docs/125): rules X1- on (off for the reference pass of main())
P34 = [True]        # phase 34 (docs/129): rules Y1- on (off for the reference pass of main())


def _ctx_scan(start, n=96):
    from sh4dec import decode as _dec
    lits, tg, q = {}, set(), start
    for _ in range(n):
        try:
            d = _dec(_rom, q)
        except (KeyError, IndexError):
            d = None
        if d is None:
            break
        if (d.op & 0xF08F) == 0x4083 and (d.op >> 8) & 0xF == 15:
            return True, tg         # stc.l Rm_BANK,@-r15: the banked registers are saved
        if d.lit is not None and d.wr:
            lits[d.wr[0]] = d.lit
        if d.br in ('jmp', 'callr') and d.rd and d.rd[0] in lits:
            tg.add(lits[d.rd[0]])
        if d.br in ('bra', 'call') and d.target:
            tg.add(d.target)
        if d.br in ('jmp', 'bra', 'ret'):
            break
        q += 2
    return False, tg


def context_save_reached(a, depth=6, seen=None):
    """Phase 40 (docs/141 AA4): a context save (`stc.l Rm_BANK,@-r15`, fiber switch) is reached
    from `a` through direct calls and jumps (literal targets included), at most `depth` levels."""
    seen = set() if seen is None else seen
    if a in seen or depth < 0:
        return False
    seen.add(a)
    bank, tg = _ctx_scan(a)
    if bank:
        return True
    fi = infos.get(a)
    if fi:
        tg |= {v[0] for v in fi.calls.values() if v[0]}
    return any(context_save_reached(t, depth - 1, seen) for t in sorted(tg))


def call_through(pc, reg):
    """Phase 40 (docs/141 AA9): the call at `pc` is `jsr @r<reg>` / `jmp @r<reg>`."""
    op = _h16(pc)
    return op is not None and (op & 0xF0FF) in (0x400B, 0x402B) and (op >> 8) & 0xF == reg


def float_last_touch(caller, pc, n, limit=64):
    """Phase 40 (docs/141 AA10): site_last_touch(strict) for the float register frN: 'dead' when
    the last instruction that touches it before the call writes it; 'read', 'edge' (start of the
    block, conditional branch included), 'fschg' (pair moves: not followed)."""
    from sh4dec import decode as _dec
    seq = []
    d = _dec(_rom, pc + 2)
    if d is not None:
        seq.append(d)
    q = pc - 2
    k = 0
    while q >= caller and k < limit:
        d = _dec(_rom, q)
        if d is None or d.br:
            break
        seq.append(d)
        q -= 2
        k += 1
    for d in seq:
        if d.fschg or d.mn == 'frchg':
            return 'fschg'
        if n in d.frd:
            return 'read'
        if n in d.fwr:
            return 'dead'
    return 'edge'


def all_dead_fext(allsites, nxtf):
    """Phase 40 (docs/141 AA10): float arity reached by the registers fr<nxtf>.. written for the
    call and read by nothing before the jsr at every site."""
    ext = nxtf - 4
    for reg in range(nxtf, 12):
        if not all(site_state(s_[4][reg], reg, True) in ('fresh', 'own') and
                   float_last_touch(s_[0], s_[1], reg) == 'dead' for s_ in allsites):
            break
        ext = reg - 3
    return ext


def all_dead_ext(allsites, nxt):
    """Phase 34 (docs/129 Y1): integer arity reached by the registers r<nxt>.. that every call site
    writes for the call (state 'fresh', or 'own': the caller's own rN written back, `mov r14,r4`
    after a call destroyed r4; last touch a write nothing reads before the jsr); nxt - 4
    when the register r<nxt> is not such a register."""
    from sh4dec import decode as _dec

    def target_reg(pc, reg):
        # `jsr @rN` / `jmp @rN`: rN read by the call itself (the address of the callee, not an
        # argument; TObjEneShark_init_variant 8C037DAC called through r5). The scan stops at a
        # conditional branch: a loop counter written above the call is read at the loop head
        # (TObjEZBoneRotBase_init_bone_table 8C08B704: `add #1,r5` in the loop before the jsr)
        try:
            d = _dec(_rom, pc)
        except (KeyError, IndexError):
            return True
        return d is None or reg in d.rd
    ext = nxt - 4
    for reg in range(nxt, 8):
        if any(target_reg(s_[1], reg) for s_ in allsites):
            break
        if not all(site_state(s_[3][reg], reg) in ('fresh', 'own') and site_last_touch(s_[0], s_[1], reg, strict=True) == 'dead'
                   for s_ in allsites):
            break
        ext = reg - 3
    return ext


def _table_families():
    """Phase 38 (docs/137 Z4): slot families of the C function tables. A pointer array whose
    consecutive words point to function tables (Sofdec SFTRN module tables `{Init, Finish,
    ExecServer, Create, ..., GetWrite, AddWrite, GetRead, AddRead, Seek}`, Ninja motion tables)
    makes those tables siblings: the functions at the same slot of sibling tables share one
    prototype type (one struct of function pointers). Not the vtables (their families are
    docs/90 R15-R16). Returns function -> list of frozensets of slot siblings (itself included)."""
    import struct as _st
    n_ = len(_rom) // 4
    words = _st.unpack_from('<%dI' % n_, _rom, 0)
    fset = set(funcs)
    vts = set()
    for r_ in csv.DictReader(open(os.path.join(ROOT, 'symbols', 'vtables.csv'))):
        vts.add((int(r_['vtable'], 16) - 0x8C000000) // 4)

    def isf(j):
        return 0 <= j < n_ and words[j] in fset

    def tptr(i):
        w = words[i]
        return 0x8C000000 <= w < 0x8C000000 + len(_rom) and not w & 3 and isf((w - 0x8C000000) // 4)
    starts = set()
    arrays = collections.defaultdict(set)
    for i in range(n_):
        if tptr(i):
            starts.add((words[i] - 0x8C000000) // 4)
    for i in range(n_):
        if tptr(i) and not (i > 0 and tptr(i - 1)):
            k = i
            while k < n_ and tptr(k):
                arrays[i].add((words[k] - 0x8C000000) // 4)
                k += 1
    out = collections.defaultdict(list)
    for aid, js in arrays.items():
        if len(js) < 2 or js & vts:
            continue
        slots = collections.defaultdict(set)
        for j in js:
            k = 0
            while isf(j + k) or (0 <= j + k < n_ and words[j + k] == 0):
                if isf(j + k):
                    slots[k].add(words[j + k])
                k += 1
                if j + k in starts:
                    break
        for k, fs in slots.items():
            if len(fs) >= 2:
                for t in fs:
                    out[t].append(frozenset(fs))
    return out


TFAM = _table_families()
Z4_HIT = set()


def table_family_ret(a):
    """Phase 38 (docs/137 Z4): the return of the slot siblings of `a` in the C function tables when
    every sibling with a return verdict of its own (not docs/107 V6, not this rule) agrees: 'void',
    or the common value type ('int' when the types differ); None otherwise."""
    kinds = set()
    for fs in TFAM.get(a, ()):
        for t in fs:
            if t == a or t in WEAKVOID or t in Z4_HIT or t not in sigs:
                continue
            kinds.add(sigs[t][0])
    if not kinds:
        return None
    if kinds == {'void'}:
        return 'void'
    if 'void' in kinds or 'f32' in kinds:
        return None
    return kinds.pop() if len(kinds) == 1 else 'int'


W5_HIT = set()      # phase 29 (docs/119 W5): r0 of an indirect call merged with other values, used by callers


def decorated_arity(a, ni, nf):
    """Phase 29 (docs/119 W1): (integer words, float words) declared by the C++ decoration of the
    name of `a` (`this` of a member included), when it covers the registers the function reads and
    fits in r4..r7 / fr4..fr11; else None. 559/562 signed decorated functions have this arity (the
    3 others read fewer registers than declared)."""
    import sdk_api
    d = sdk_api.demangle(funcs[a]['name'])
    if d is None:
        return None
    cls_, dps = d
    if any(t[0] == 'class' for t in dps):
        return None         # a struct passed by value: words not known here
    dnf = sum(1 for t in dps if t in (('scalar', 'f32'), ('scalar', 'f64')))
    if any(t == ('scalar', 'f64') for t in dps):
        return None
    dni = (1 if cls_ else 0) + len(dps) - dnf
    if dni > 4 or dnf > 8 or ni > dni or nf > dnf:
        return None
    if re.match(r'_?__dt__', funcs[a]['name'].split('.')[-1]) and dni < 2 and \
            any(site_state(s_[3][5], 5) == 'fresh' for s_ in sites.get(a, [])):
        return None         # a destructor may take a hidden flags word in r5 (docs/45 P2.x): left out
    return dni, dnf


def slot_value_paths(fi):
    """Phase 24 (docs/107 V2): return type when every return path of `fi` holds in r0 either a
    value the function wrote itself, or the r0 of a callee with a value prototype (not f32), or of a
    virtual call to a value slot; None when a path holds garbage, a void / float / unknown callee."""
    ts = set()
    for o, fr in fi.rts_fresh:
        for x in o:
            if x in GARB or x == 'X' or x == 'Svar':
                return None
            if isinstance(x, tuple) and x[0] == 'C':
                if x[1] is None:
                    if vcall_ret(fi.start, x[2]) != 'value':
                        return None
                    ts.add('int')
                    continue
                s_ = sigs.get(x[1])
                if not s_ or s_[0] in ('void', 'f32', 'f64'):
                    return None
                ts.add(s_[0])
            elif isinstance(x, tuple) and x[0] in ('F', 'S'):
                return None
            else:
                ts.add('int')
    if float_value_possible(fi):
        return None
    return ts.pop() if len(ts) == 1 else 'int'


def vcall_ret(a, pc):
    """Phase 24 (docs/107 V3): return verdict ('void', 'value', 'f32' or None) of the family of the
    slot called virtually at `pc` by `a`."""
    for pc_, args_, v_ in vcalls_of(a):
        if pc_ == pc and v_:
            r_ = vcall_family(a, c_name(funcs[a]['name']), v_)
            if r_ is None:
                return None
            rets_ = r_[2] - {'unknown'}
            return next(iter(rets_)) if len(rets_) == 1 else None
    return None


def vcall_regs(a, fi, name):
    """Phase 24 (docs/107 V1): the registers r5..r7 that `a` leaves untouched (its own parameter of
    the same rank) at an indirect call, sorted by what the call makes of them: ({relayed}, {garbage},
    evidence). At a virtual call of a known slot (family arity read in two implementations at least,
    docs/90 R15), a register within the slot's arity is an argument (the caller's own parameter,
    handed on without code, docs/45 P2.12); beyond it, garbage. A register live at any other
    indirect call stays undecided (in neither set)."""
    st = collections.defaultdict(set)
    ev = []
    for pc, args, v in vcalls_of(a):
        live = [k for k in (5, 6, 7) if ('P', k, 0) in args.get(k, ()) and args[k] <= {('P', k, 0), 'X', 'U'}]
        if not live:
            continue
        r = vcall_family(a, name, v) if v else None
        if r is None:
            for k in live:
                st[k].add('?')
            continue
        lo, hi, rets_, desc, impls_ = r
        for k in live:
            st[k].add('rel' if k - 3 <= lo else 'garb' if k - 3 > hi else '?')
        ev.append('appel virtuel %08X: slot %d, %s' % (pc, v[2], desc))
    rel = {k for k, s_ in st.items() if 'rel' in s_}
    garb = {k for k, s_ in st.items() if s_ == {'garb'}}
    return rel, garb, ev[:3]


def site_last_touch(caller, pc, n, limit=64, strict=False):
    """Phase 23 (docs/103 R26): how register rN reaches the call at `pc` (jsr / bsr / bra) of
    `caller`, scanning back from the delay slot through the straight-line code (conditional branches
    crossed by their fall-through): 'dead' when the last instruction that touches rN writes it and
    nothing reads it before the call (a value set for the call: mwshc leaves no dead write); 'read'
    when that instruction reads it; 'call' when an earlier call is reached first; 'edge' at the start
    of the block or of the function."""
    key = (pc, n) if not strict else (pc, n, 'strict')
    if key in _touch_cache:
        return _touch_cache[key]
    from sh4dec import decode as _dec0

    def _dec(rom, q):
        try:
            return _dec0(rom, q)
        except (KeyError, IndexError):
            return None
    seq = []
    d = _dec(_rom, pc + 2)
    if d is not None:
        seq.append(d)
    q = pc - 2
    k = 0
    stop = 'edge'
    while q >= caller and k < limit:
        d = _dec(_rom, q)
        if d is None:
            break
        if d.br == 'cond' and not strict:
            q -= 2
            k += 1
            continue
        if d.br == 'cond':
            break               # phase 34 (docs/129 Y1): not across a conditional branch (loops)
        if d.br:
            if len(seq) > 1:
                seq.pop()       # delay slot of that earlier branch
            stop = 'call' if d.br in ('call', 'callr') else 'edge'
            break
        seq.append(d)
        q -= 2
        k += 1
    res = stop
    for d in seq:
        if n in d.wr:
            res = 'read' if d.mem and d.mem[0] == n and d.mem[5] in ('inc', 'dec') else 'dead'
            break
        if n in d.rd:
            res = 'read'
            break
    _touch_cache[key] = res
    return res


def impl_void_paths(fi):
    """Phase 23 (docs/103 R27): True when every return path of `fi` re-reads r0 after its last write
    (g[17] False) and the paths that hand on the r0 of a call reach callees that are void (prototype
    or chain_void), and fr0 holds no float value."""
    if not fi.rts_fresh or any(fr != frozenset([False]) for o, fr in fi.rts_fresh):
        return False
    paths = void_paths(fi)
    if paths is None or (fr0_value_possible(fi) if P32[0] else float_value_possible(fi)):
        return False
    return all(chain_void(t_) for t_ in paths[1])


def chain_void(t, depth=0, seen=None):
    """Phase 20 (docs/90 R19): True when callee `t` returns nothing: its prototype says `void`, or,
    without prototype, r0 is left unwritten on one of its return paths (callee_verdict 'void'), or
    every return path of `t` itself only re-reads r0 or hands on the r0 of such a callee."""
    if t is None or t not in infos or depth > 6:
        return False
    if t in WEAKVOID:
        return False
    if t in sigs:
        return sigs[t][0] == 'void'
    seen = seen or set()
    if t in seen:
        return False
    seen = seen | {t}
    fi = infos[t]
    cv = callee_verdict(fi)
    if cv == 'void':
        return True
    if cv != 'unknown' or not fi.rts_fresh or any(fr != frozenset([False]) for o, fr in fi.rts_fresh):
        return False
    paths = void_paths(fi)
    if paths is None:
        return False
    plain, calls = paths
    return all(chain_void(x, depth + 1, seen) for x in calls)


def void_paths(fi):
    """Phase 20 (docs/90 R19): (number of return paths whose r0 is a value re-read after its last
    write, set of callees whose r0 reaches a return), when every path is one or the other; None
    when a path mixes them or holds garbage."""
    plain = 0
    calls = set()
    used = {(t_, pc_) for (t_, pc_, k_, d_) in fi.ret_use} if P23[0] else set()
    for o, fr in fi.rts_fresh:
        cs = [x for x in o if isinstance(x, tuple) and x[0] == 'C']
        if cs and len(cs) == len(o):
            for x in cs:
                if x[1] is None and P24[0] and vcall_ret(fi.start, x[2]) == 'void':
                    # phase 24 (docs/107 V3): r0 of a virtual call of a known slot whose family is void
                    plain += 1
                    V3_HIT.add(fi.start)
                elif (x[1], x[2]) in used:
                    # phase 23 (docs/103 R28): the function itself used the value of that call
                    # (switch subject, test) and left r0 unchanged since: re-read, as R1
                    plain += 1
                    R28_HIT.add(fi.start)
                else:
                    calls.add(x[1])
        elif cs or any(x in GARB for x in o):
            return None
        else:
            plain += 1
    return plain, calls


def float_value_possible(fi, depth=0):
    """fr0 holds, on a return path, a computed float, the fr0 of an indirect call, of a callee
    declared `f32`, or of a callee without prototype for which this is true (recursively)."""
    for o in fi.rts_fr0:
        for x in o:
            if x == 'FL':
                return True
            if isinstance(x, tuple) and x[0] == 'FC':
                t = x[1]
                if t is None or t not in infos or depth > 6:
                    return True
                if t in sigs:
                    if sigs[t][0] == 'f32':
                        return True
                elif float_value_possible(infos[t], depth + 1):
                    return True
    return False


def fr0_value_possible(fi, depth=0):
    """Phase 32 (docs/125 X1): fr0 holds a float value at a return: on some path fr0 was written and
    not read again before rts (mwshc leaves no dead write), or it is the fr0 of a callee declared
    `f32`, or of a callee without prototype for which this is true (recursively). The fr0 of an
    indirect call, or a computed float already read again (stored, compared, passed), is not."""
    if any(True in x for x in fi.rts_ffresh):
        return True
    for o in fi.rts_fr0:
        for x in o:
            if isinstance(x, tuple) and x[0] == 'FC' and x[1] is not None:
                t = x[1]
                if t not in infos or depth > 6:
                    return True
                if t in sigs:
                    if sigs[t][0] == 'f32':
                        return True
                elif fr0_value_possible(infos[t], depth + 1):
                    return True
    return False


def is_cstring(v):
    o = v - 0x8C000000
    if not (0x26C140 <= o < len(_rom)):
        return None
    end = _rom.find(b'\0', o, o + 256)
    if end <= o:
        return None
    b = _rom[o:end]
    return all(0x20 <= c < 0x7F or c in (9, 10, 13) for c in b) and len(b) >= 2


def is_ptr_type(t):
    return t.endswith('*')


# ------------------------------------------------------------------ prototype synthesis
SKIP_FLAGS = {'braf', 'sp-unknown', 'unknown-insn', 'badpc', 'timeout', 'runaway', 'badslot', 'other-branch'}
VARIADIC = re.compile(r'printf|njPrint$|^njPrintf|debug_print|^sprintf|^vsprintf|log_printf', re.I)

LIBC = {
    'strcat': 'char * strcat(char * dst | char * src)',
    'strchr': 'char * strchr(char * s | int c)',
    'strcmp': 'int strcmp(char * s1 | char * s2)',
    'strcpy': 'char * strcpy(char * dst | char * src)',
    'strlen': 'u32 strlen(char * s)',
    'strncat': 'char * strncat(char * dst | char * src | u32 n)',
    'strncmp': 'int strncmp(char * s1 | char * s2 | u32 n)',
    'strncpy': 'char * strncpy(char * dst | char * src | u32 n)',
    'strpbrk': 'char * strpbrk(char * s | char * accept)',
    'strtok': 'char * strtok(char * s | char * delim)',
    'strtol': 'int strtol(char * s | char * * end | int base)',
    'tolower': 'int tolower(int c)',
    'toupper': 'int toupper(int c)',
    'vsprintf': 'int vsprintf(char * buf | char * fmt | void * args)',
    'longjmp': 'void longjmp(void * env | int val)',
    'setjmp': 'int setjmp(void * env)',
    'memcpy': 'void * memcpy(void * dst | void * src | u32 n)',
    'memmove': 'void * memmove(void * dst | void * src | u32 n)',
    'memset': 'void * memset(void * s | int c | u32 n)',
    'memcmp': 'int memcmp(void * s1 | void * s2 | u32 n)',          # phase 32 (docs/125 X6)
    'rand': 'int rand(void)',
    'fabsf': 'f32 fabsf(f32 x)',
}
sdk_lib = {}
for r in csv.DictReader(open(os.path.join(ROOT, 'symbols', 'sdk-matches.csv'))):
    sdk_lib[int(r['address'], 16)] = r['library']
runtime = set()
for line in open(os.path.join(ROOT, 'symbols', 'compiler-runtime-labels.txt')):
    line = line.split('#', 1)[0].split()
    if line:
        runtime.add(int(line[0], 16))
# phase 38 (docs/137 Z3): C functions of the Metrowerks runtime linked byte-identical
# (MSLRuntimeDC.LIB, tests/mwshc/runtime_lib.c), compiled by mwshc with the standard convention:
# the prototypes of the CodeWarrior for Dreamcast runtime sources (CPlusLib.h, NMWException.h,
# abort_exit.c; ConstructorDestructor and CatchInfo * written void *, size_t u32, long int). The
# destructors of the exception classes take mwshc's hidden flags word (s16, exts.w r5 then
# cmp/pl; TObject_dtor proof) and hand back `this`. Not the assembler helpers (__ptmf_scall,
# __strcpy, __l_divs.., start)
MWRT = {
    '__copy': 'void * __copy(char * to | char * from | u32 size)',
    '__end__catch': 'void __end__catch(void * catchinfo)',
    '__unexpected': 'void __unexpected(void * catchinfo)',
    '__destroy_global_chain': 'void __destroy_global_chain(void)',
    '__call_static_initializers': 'void __call_static_initializers(void)',
    '__destroy_new_array': 'void __destroy_new_array(void * block | void * dtor)',
    '__destroy_arr': 'void __destroy_arr(void * block | void * dtor | u32 size | u32 n)',
    '__construct_new_array': 'void * __construct_new_array(void * block | void * ctor | void * dtor | u32 size | u32 n)',
    '__throw_catch_compare': 'char __throw_catch_compare(char * throwtype | char * catchtype | int * offset_result)',
    '__register_global_object': 'void * __register_global_object(void * object | void * destructor | void * regmem)',
    '__throw': 'void __throw(char * throwtype | void * location | void * dtor)',
    '__ptmf_test': 'int __ptmf_test(void * ptmf)',
    'exit': 'void exit(int status)',
    'abort': 'void abort(void)',
    '__dt__13bad_exceptionFv': 'void * __dt__13bad_exceptionFv(void * this | s16 flags)',
    '__dt__9exceptionFv': 'void * __dt__9exceptionFv(void * this | s16 flags)',
    '__dt__9bad_allocFv': 'void * __dt__9bad_allocFv(void * this | s16 flags)',
    '__dt__26__partial_array_destructorFv': 'void * __dt__26__partial_array_destructorFv(void * this | s16 flags)',
}
P38 = [True]        # phase 38 (docs/137): rules Z3- on
P40 = [True]        # phase 40 (docs/141): rules AA1- on
AA_HIT = collections.defaultdict(set)   # phase 40 (docs/141): rule -> functions it unblocked
VEC3 = {}           # phase 40 (docs/141 AA3): function -> number of 12-byte structures passed by value
P41 = [True]        # phase 41 (docs/143): rules AB1- on
AB5_ON = [True]
AB7_ON = [True]
STRUCT8 = {}        # phase 41 (docs/143 AB1): function -> type of the 8-byte structure passed by value
# phase 41 (docs/143 AB1): the 8-byte structures passed by value, by (root vtable, slot) of a family or
# by function. Attack {s32 type; f32 power}: units/TItemEffHeaven.cpp and the TTec*.cpp proofs
# (slot 25 receive_attack), handed on unchanged by receive_attack (8C048AA6, 8C048B3A) to the slots
# 60 / 61 and by player_add_status_effect (8C029DCC) to the same slots; newserv 6x0C
# {effect_type; amount}, copied from the command by sub6x0C_handler (8C029C3C) and sent by slot 85
# (8C029BF8). ChatOptions: tests/mwshc/units/gap_8C21C85C.cpp (decl, call 8C21CD02); PlayerTag:
# tests/mwshc/units/unit_8C217FD0.cpp (decl, call 8C21838A, TProtocol +0xA6C).
STRUCT8_TYPES = {(0x8C26D23C, 25): 'Attack', (0x8C26D23C, 60): 'Attack', (0x8C26D23C, 61): 'Attack',
                 (0x8C26D23C, 85): 'Attack', 0x8C029CF0: 'Attack', 0x8C029E24: 'Attack',
                 0x8C02E95C: 'ChatOptions', 0x8C02F304: 'PlayerTag'}
_vsites8 = [None]


def virtual_arg_areas():
    """Phase 41 (docs/143 AB1): (vptr offset, slot) -> Counter of the argument area sizes reserved
    by the virtual calls of the game code that copy one (arg_area_copy, docs/45 P2.13 / P2.53)."""
    if _vsites8[0] is None:
        out = collections.defaultdict(collections.Counter)
        for f_, r_ in funcs.items():
            if not is_mwshc_game(f_):
                continue
            pcs_ = []
            for pc_ in range(f_, f_ + int(r_['size'] or 0), 2):
                op_ = _h16(pc_)
                if op_ is not None and (op_ & 0xF0FF) == 0x400B:
                    k_ = arg_area_copy(f_, pc_)
                    if k_:
                        pcs_.append((pc_, k_))
            if not pcs_:
                continue
            vc_ = {pc_: v_ for pc_, args_, v_ in vcalls_of(f_)}
            for pc_, k_ in pcs_:
                v_ = vc_.get(pc_)
                if v_:
                    out[(v_[1], v_[2])][k_] += 1
        _vsites8[0] = out
    return _vsites8[0]


def fresh_and_garbage_paths(fi):
    """Phase 41 (docs/143 AB4): one return path leaves r0 written by the function and not read again
    (no garbage origin), another leaves only garbage in r0."""
    fresh_ = garb_ = False
    for o_, fr_ in fi.rts_fresh:
        if o_ and all(x_ in GARB for x_ in o_):
            garb_ = True
        elif True in fr_ and False not in fr_ and not any(x_ in GARB or x_ == 'X' for x_ in o_):
            fresh_ = True
    return fresh_ and garb_


def struct8_type(a, allsites):
    """Phase 41 (docs/143 AB1): (type, evidence) when `a` takes one 8-byte structure by value:
    every direct caller reserves an 8-byte argument area, fills both words and releases it after
    the call; for a slot implementation, the virtual calls of each of its slots (vptr +0x18) that
    reserve an area all reserve 8 bytes (at least one), and so do the direct calls of the family's
    implementations. The type comes from STRUCT8_TYPES (proofs, newserv); None otherwise."""
    if any(s_[2] for s_ in allsites):
        return None
    if any(arg_area_copy(s_[0], s_[1]) != 8 for s_ in allsites):
        return None
    keys_ = impl_slots.get(a)
    if not keys_:
        if not allsites or a not in STRUCT8_TYPES:
            return None
        return STRUCT8_TYPES[a], '%d appelant(s) direct(s)' % len(allsites)
    tps_ = {STRUCT8_TYPES.get(k_) for k_ in keys_}
    if len(tps_) != 1 or None in tps_:
        return None
    va_ = virtual_arg_areas()
    nv_ = nd_ = 0
    for (rt_, i_) in keys_:
        c_ = va_.get((0x18, i_), collections.Counter())
        if set(c_) != {8}:
            return None
        nv_ += c_[8]
        for g_ in slot_impls[(rt_, i_)]:
            for s_ in sites.get(g_, []):
                if s_[2] or arg_area_copy(s_[0], s_[1]) != 8:
                    return None
                nd_ += 1
            if infos[g_].stack and max(infos[g_].stack) >= 8:
                return None
    return tps_.pop(), '%d appel(s) virtuel(s) du slot %s et %d appel(s) direct(s) de la famille' % (
        nv_, '/'.join(str(k_[1]) for k_ in sorted(keys_)), nd_)
curated = {}
for a, lib in sdk_lib.items():
    if lib == 'sh4nlfzn.elf.lib' and a in funcs and funcs[a]['name'] in LIBC:
        curated[a] = LIBC[funcs[a]['name']]
    elif lib == 'sh4nlfzn.elf.lib' and a in funcs and c_name(funcs[a]['name']) in LIBC:
        # phase 32 (docs/125 X6): the library-qualified names of the C library
        # (`r11.libsh4nlfzn.a._strncpy`, homonyms of game functions) take the ISO prototype too
        curated[a] = LIBC[c_name(funcs[a]['name'])]

for a in runtime:
    if P38[0] and a in funcs and funcs[a]['name'] in MWRT and a not in sdk_lib:
        curated[a] = MWRT[funcs[a]['name']]

sigs = {}       # addr -> (ret, [(type, name)])  (filled iteratively for propagation)
for a, proto in curated.items():
    ret, nm, ps = split_params(proto)
    sigs[a] = (ret, [(param_type(p), p.split()[-1] if nm in MWRT and a in runtime else '') for p in ps])
for a, (ret, ts) in existing.items():
    sigs[a] = (ret, [(t, '') for t in ts])


P22 = [True]        # phase 22: rules R23-R25 on (off for the reference pass of main(), header priority)
REF_OK = set()      # phase 22: functions the flow types without R23-R25 (reference pass)
UNTYPED = set()     # phase 22 (docs/99 R24, R25): (function, register) whose type is not established


def callee_param_type(t, reg, flt=False):
    s = sigs.get(t)
    if not s:
        return None
    if not flt and (t, reg) in UNTYPED and P22[0]:
        return None     # phase 22: a default type (R24 / R25) says nothing to the callers
    if t not in existing and t not in curated and t in infos and \
            reg not in (infos[t].fread if flt else infos[t].iread):
        # phase 16 (docs/72 §4): a parameter the callee does not read was typed `int` by default
        # ('non lu'): it says nothing about what the caller passes
        return None
    ret, ps = s
    ints = [p for p in ps if p[0] not in ('f32', 'f64')]
    fls = [p for p in ps if p[0] in ('f32',)]
    if flt:
        i = reg - 4
        return fls[i][0] if i < len(fls) else None
    i = reg - 4
    return ints[i][0] if i < len(ints) else None


INTERIOR = set()


def site_r4_added(caller, pc):
    """Phase 24 (docs/107 V7): k when the last instruction that writes r4 before the call at `pc`
    (delay slot included, straight-line code) is `add #k,r4` with k != 0: the callee receives a
    pointer into an object (`&obj->member`), whatever the flow knows of the object (a load)."""
    from sh4dec import decode as _dec
    seq = []
    d = _dec(_rom, pc + 2)
    if d is not None:
        seq.append(d)
    q = pc - 2
    while q >= caller and len(seq) < 32:
        d = _dec(_rom, q)
        if d is None or d.br:
            break
        seq.append(d)
        q -= 2
    for d in seq:
        if 4 in d.wr:
            return d.imm if d.mn == 'add#' and d.imm else None
    return None


def interior_site(s_):
    """Phase 17 (docs/77 R10): 'k' when the call site passes in r4 the caller's own parameter plus
    a non-zero offset; 'relay' when it passes its own r4 unchanged and the caller is itself such a
    function (its r4 is the same interior pointer); else None."""
    o = s_[3][4]
    if len(o) != 1:
        return None
    x = next(iter(o))
    if not (isinstance(x, tuple) and x[0] == 'P'):
        return None
    if x[2] not in (0, None):
        return 'k'
    if x == ('P', 4, 0) and s_[0] in INTERIOR:
        return 'relay'
    return None


def narrow_sites(allsites, k):
    """Phase 17 (docs/77 R11): width (1 or 2) when, at every call site, rK holds a byte / word
    loaded without extension ('N' of flow.py) or a constant of that unsigned range, with at least
    one load; else None."""
    ws = set()
    ks = []
    for s_ in allsites:
        o = s_[3][k]
        if len(o) != 1:
            return None
        x = next(iter(o))
        if isinstance(x, tuple) and x[0] == 'N':
            ws.add(x[1])
        elif isinstance(x, tuple) and x[0] == 'K':
            ks.append(x[1])
        else:
            return None
    if len(ws) != 1:
        return None
    w = ws.pop()
    if not all(0 <= v < (1 << (8 * w)) for v in ks):
        return None
    return w


def narrow_load_return(fi):
    """Phase 17 (docs/77 R12): width when r0 at every return is a byte / word loaded without
    extension ('N' of flow.py), constants aside (at least one load); else None."""
    ws = set()
    for o, fr in fi.rts_fresh:
        for x in o:
            if isinstance(x, tuple) and x[0] == 'N':
                ws.add(x[1])
            elif isinstance(x, tuple) and x[0] == 'K' and -128 <= x[1] < 128:
                pass
            else:
                return None
    return ws.pop() if len(ws) == 1 else None


def stack_param_type(fi, k):
    """Phase 17 (docs/77 R13): type of the stack parameter k (8 = @r15 on entry), from the uses the
    callee makes of the word it loads (flow.py follows it as ('P', k, 0)); the callers' pushes
    are not followed: `int` unless the callee's own use decides."""
    ptr = fi.ptr.get(k, set())
    ex = fi.ext.get(k, set())
    nar = fi.stacknarrow.get(k, set())
    iu = fi.intuse.get(k, set())
    pts = set()
    for (t, reg) in fi.passed.get(k, ()):
        ct = callee_param_type(t, reg)
        if ct:
            pts.add(ct)
    if ptr and not ex and not nar and not (iu - {'extu.b', 'extu.w', 'exts.b', 'exts.w'}):
        pt = {p for p in pts if is_ptr_type(p)}
        if len(pt) == 1 and not (pts - pt):
            return pt.pop(), 'deref et passe a un parametre de ce type'
        if pts - pt:
            return 'int', ''
        offs = sorted({o for (o, w, st, fl) in ptr if o is not None})
        return 'void *', 'deref' + (' +%s' % '/'.join('0x%X' % o for o in offs[:6]) if offs else '')
    if ptr:
        return 'int', ''
    if len(ex) == 1 and not nar and not (iu - set(NARROW_EXT)):
        e = next(iter(ex))
        return NARROW_EXT[e], 'etendu par l appele (%s; docs/45 P2.4)' % e
    if nar and not ex and len(nar) == 1 and k not in fi.passed and not iu:
        w = next(iter(nar))
        # signedness unproved: unsigned, as R11 (the decorated names give u8/u16 for 16 of the 17
        # such parameters first typed signed)
        return {1: 'u8', 2: 'u16'}[w], 'lu par mov.%s dans son mot de pile, signe non prouve' % ('b' if w == 1 else 'w')
    if len(pts) == 1 and not fi.intuse.get(k) and not fi.cmp.get(k):
        return next(iter(pts)), 'passe tel quel a un parametre de ce type'
    cm = fi.cmp.get(k, set())
    if cm & {'hs', 'hi'} and not cm & {'ge', 'gt', 'pz', 'pl'}:
        return 'u32', 'comparaison non signee'
    if cm & {'ge', 'gt', 'pz', 'pl'} and not cm & {'hs', 'hi'}:
        return 's32', 'comparaison signee'
    return 'int', ''


NARROW_W = {'s8': 1, 'u8': 1, 'char': 1, 's16': 2, 'u16': 2}
EXT_WIDTH = {'extu.b': 1, 'exts.b': 1, 'extu.w': 2, 'exts.w': 2}


def narrow_return(u, passed):
    """Phase 17 (docs/77 R7): (extension, number of extending sites) when the callers that use r0
    extend it with one single kind of extension and never use the raw word; else None."""
    exts = {x[3] for x in u if x[2] == 'ext'}
    if len(exts) != 1:
        return None
    e = next(iter(exts))
    w = EXT_WIDTH[e]
    for x in u:
        if x[2] == 'deref' or (x[2] == 'store' and x[3] != w) or \
                (x[2] == 'cmp' and x[3] in ('hs', 'hi', 'ge', 'gt', 'pz', 'pl')):
            return None
    if any(t not in ('s8', 'u8', 's16', 'u16', 'char') or {'s8': 1, 'u8': 1, 'char': 1}.get(t, 2) != w
           for t in passed):
        return None
    return e, len({(x[0], x[1]) for x in u if x[2] == 'ext'})


def synth(a):
    fi = infos[a]
    r = funcs[a]
    name = c_name(r['name'])
    ev = []
    for k_ in range(4, 8):
        UNTYPED.discard((a, k_))     # phase 22: recomputed at each pass
    W5_HIT.discard(a)
    for h_ in AA_HIT.values():
        h_.discard(a)
    VEC3.pop(a, None)
    STRUCT8.pop(a, None)
    if a in HDR_FIRST:
        return HDR_FIRST[a]
    if name.startswith('FUN_'):
        if not P29[0]:
            return None, 'anonyme', ev
        # phase 29 (docs/119 W3): an anonymous function is synthesised like any other (its name is
        # its address; the rules do not read names)
        ev.append('fonction anonyme signee par les memes regles (docs/119 W3)')
    if a in existing:
        return None, 'deja signee', ev
    if a in curated:
        p = curated[a]
        ret_, nm_, ps_ = split_params(p)
        ni_c = len([x for x in ps_ if param_type(x) != 'f32'])
        nf_c = len(ps_) - ni_c
        ri = max(fi.iread) - 3 if fi.iread else 0
        rf = max(fi.fread) - 3 if fi.fread else 0
        if funcs[a]['name'] in MWRT and a in runtime:
            ev.append('prototype des sources du runtime CodeWarrior for Dreamcast (MSLRuntimeDC.LIB identique a l octet, '
                      'tests/mwshc/runtime_lib.c; docs/137 Z3); registres lus: %s' %
                      (' '.join(['r%d' % x for x in sorted(fi.iread)] + ['fr%d' % x for x in sorted(fi.fread)]) or 'aucun'))
            nst_ = max(fi.stack) // 4 + 1 if fi.stack else 0
            if ri > ni_c or rf > nf_c or nst_ > max(0, ni_c - 4):
                return None, 'runtime: plus de registres lus que le prototype des sources', ev
            return sigs[a], p, ev
        if funcs[a]['name'] not in LIBC:
            ev.append('nom qualifie de la bibliotheque C: prototype ISO par le nom C (docs/125 X6)')
        ev.append('prototype ISO C (bibliotheque C du SDK, sh4nlfzn); registres lus: %s' %
                  (' '.join(['r%d' % x for x in sorted(fi.iread)] + ['fr%d' % x for x in sorted(fi.fread)]) or 'aucun'))
        if ri > ni_c or rf > nf_c:
            lin = regs_read_before_write(a, int(r['size']))
            nl = max([int(x[1:]) - 3 for x in lin], default=0)
            if nl > ni_c or rf > nf_c:
                return None, 'libc: plus de registres lus que le prototype ISO', ev
            ev.append('r%d attribue a l appel d un assistant du runtime a convention non standard; '
                      'balayage lineaire: %s' % (ri + 3, ' '.join(sorted(lin))))
        return sigs[a], p, ev
    if sdk_lib.get(a) == 'sh4nlfzn.elf.lib' or a in runtime:
        if not (P32[0] and a in runtime and sdk_lib.get(a) != 'sh4nlfzn.elf.lib' and
                decorated_arity(a, max(fi.iread) - 3 if fi.iread else 0, max(fi.fread) - 3 if fi.fread else 0)):
            return None, 'runtime (convention non standard)', ev
        # phase 32 (docs/125 X7): a C++ function of the Metrowerks runtime (MSLRuntimeDC.LIB, proved
        # byte-identical by tests/mwshc/runtime_lib.c) whose decorated name declares its parameters:
        # compiled by mwshc with the standard convention (the non-standard helpers `_l_divs`,
        # `__ptmf_scall`, `__copy` carry no decoration); arity by docs/119 W1
        ev.append('fonction C++ du runtime Metrowerks au nom decore: convention standard (docs/125 X7)')
    if fi.flags & SKIP_FLAGS:
        return None, 'flags ' + ','.join(sorted(fi.flags & SKIP_FLAGS)), ev
    if VARIADIC.search(name):
        return None, 'variadique', ev
    if 'fschg' in fi.flags and fi.fread:
        return None, 'fschg + flottants', ev
    if fi.fread and vector_ops(a, int(r['size'] or 0)):
        # phase 23: fipr / ftrv read fv4 = fr4..fr7 (or fv8) as one vector; float parameters
        # declared on those registers make the decompiler fail ("Overlapping input varnodes",
        # njCnkEasyMultiVertexVNDepthQueue 8C3B3230)
        return None, 'fipr/ftrv + flottants', ev
    ni = max(fi.iread) - 3 if fi.iread else 0
    nf = max(fi.fread) - 3 if fi.fread else 0
    if P32[0] and nf:
        # phase 32 (docs/125 X9): the last float registers, read only because they reach callees whose
        # prototype does not take them (njRotateZ and the other fschg routines, docs/125 X10, whose
        # flow over-reads fr4..fr11), are not parameters (proofs: the 20 `on_draw_node` slot
        # implementations take `this` only)
        nf0 = nf
        while nf and fi.fpassed.get(nf + 3) and all(
                t_ in sigs and r_ - 3 > len([p_ for p_ in sigs[t_][1] if p_[0] in ('f32', 'f64')])
                for (t_, r_) in fi.fpassed[nf + 3]):
            nf -= 1
        if nf < nf0:
            ev.append('fr%d..fr%d seulement transmis a des appeles dont le prototype ne les prend pas (docs/125 X9)'
                      % (nf + 4, nf0 + 3))
    nstack = 0
    nvec = 0
    n8 = None
    if fi.stack:
        offs = sorted(fi.stack)
        dsites_ = [s_ for s_ in sites.get(a, []) if not s_[2]]
        if P40[0] and ni < 4 and is_mwshc_game(a) and a not in impl_slots and dsites_ and \
                len(dsites_) == len(sites.get(a, [])) and not any(o % 4 for o in offs):
            ns_ = {arg_area_copy(s_[0], s_[1]) for s_ in dsites_}
            if len(ns_) == 1 and None not in ns_ and next(iter(ns_)) in (12, 24) and \
                    offs[-1] < next(iter(ns_)):
                # phase 40 (docs/141 AA3, docs/45 P2.13): every caller reserves an argument area of
                # 12 (or 24) bytes, fills each word and releases it after the call; the callee reads
                # its incoming stack there while r%d.. stay free: structures passed by value, three
                # 32-bit words each (Vec3f of the proofs TObjNpcTown.cpp 8C044534 / 8C04467C)
                nvec = next(iter(ns_)) // 12
                AA_HIT['AA3'].add(a)
                ev.append('pile +0..+0x%X: %d structure(s) de 12 octets passee(s) par valeur, zone d arguments '
                          'remplie mot a mot par les %d appelant(s) (docs/45 P2.13; docs/141 AA3)'
                          % (12 * nvec - 4, nvec, len(dsites_)))
        if P41[0] and not nvec and ni < 4 and is_mwshc_game(a) and set(offs) <= {0, 4}:
            t8_ = struct8_type(a, sites.get(a, []))
            if t8_:
                # phase 41 (docs/143 AB1, docs/45 P2.13): one 8-byte structure passed by value; the
                # registers r%d.. stay free, the callee reads its incoming stack in the area
                n8 = t8_[0]
                AA_HIT['AB1'].add(a)
                ev.append('pile +0..+4: structure %s de 8 octets passee par valeur; zone d arguments de 8 octets '
                          'remplie mot a mot: %s (docs/45 P2.13; docs/143 AB1)' % t8_)
        if nvec or n8:
            pass
        elif ni != 4 or any(o % 4 for o in offs) or offs[-1] > 0x20:
            return None, 'pile atypique %s' % offs, ev
        if not nvec and not n8:
            nstack = offs[-1] // 4 + 1
            ev.append('pile lue +%s' % ','.join('0x%X' % o for o in offs))
    vrel, vgarb = set(), set()
    if P24[0] and fi.indirect_live and nstack == 0:
        vrel, vgarb, vev = vcall_regs(a, fi, name)
        if vrel and max(vrel) - 3 > ni:
            # phase 24 (docs/107 V1): own parameter handed on, untouched, to a virtual call whose
            # slot takes it (arity of the slot's family)
            ni = max(vrel) - 3
            ev.append('r%s relaye(s) a un appel virtuel de slot connu (docs/107 V1): %s'
                      % (','.join(map(str, sorted(vrel))), '; '.join(vev)))
    direct = [s for s in sites.get(a, []) if not s[2]]
    allsites = sites.get(a, [])
    # caller-side arity and contradictions
    ext_int = ni
    y1_ = y2_ = False
    if allsites:
        for reg in range(4, 8):
            st = [site_state(s[3][reg], reg) for s in allsites]
            if reg - 3 <= ni:
                if any(x == 'garbage' for x in st):
                    return None, 'r%d lu mais non fixe a un site d appel' % reg, ev
            elif nstack == 0:
                if len(allsites) >= 2 and all(x == 'fresh' for x in st):
                    ext_int = reg - 3
        ext_f = nf
        for reg in range(4, 12):
            st = [site_state(s[4][reg], reg, True) for s in allsites]
            if reg - 3 > nf and len(allsites) >= 2 and all(x == 'fresh' for x in st) and \
                    all(not any(isinstance(o, tuple) and o[0] == 'FC' for o in s[4][reg]) or True for s in allsites):
                ext_f = reg - 3
    else:
        ext_f = nf
    if not re.fullmatch(r'[A-Za-z_]\w*', name):
        return None, 'nom non C', ev
    cls, how = class_of(a, name)
    if how == 'vtable' and ni == 0:
        ni = 1
    # arity guard: a call site that leaves the next register unset proves there is no further
    # parameter; without any such site (or without call site) the arity is only a lower bound
    dec29 = decorated_arity(a, ni, nf) if P29[0] and nstack == 0 and '__' in r['name'] else None
    if dec29:
        # phase 29 (docs/119 W1): the C++ decoration declares every parameter; registers set by
        # the callers beyond it, or unread within it, do not change the arity
        if dec29 != (ni, nf):
            ev.append('arite %d+%df declaree par le nom decore, registres lus %d+%df (docs/119 W1)' % (dec29 + (ni, nf)))
        else:
            ev.append('arite %d+%df declaree par le nom decore (docs/119 W1)' % dec29)
        ni, nf = dec29
    if nstack == 0 and not dec29:
        nxt = ni + 4
        proof_i = nxt > 7 or any(site_state(s[3][nxt], nxt) == 'garbage' for s in allsites)
        if P40[0] and not proof_i and any(call_through(s_[1], nxt) for s_ in allsites):
            # phase 40 (docs/141 AA9): a caller reaches the function through `jsr @rN` with rN the next
            # argument register: rN holds the callee's address, no argument can be passed in it
            # (the parameters fill r4..r7 in order): the arity stops before it
            proof_i = True
            AA_HIT['AA9'].add(a)
            ev.append('r%d porte l adresse de l appele a un site (jsr @r%d): pas de parametre au-dela de r%d '
                      '(docs/141 AA9)' % (nxt, nxt, nxt - 1))
        nxtf = nf + 4
        proof_f = any(site_state(s[4][nxtf], nxtf, True) == 'garbage' for s in allsites) if nxtf < 12 else True
        # phase 16 (docs/72 R2): a register the callers never write themselves (at every site it
        # still holds the caller's own incoming parameter of the same rank, or garbage) is not an
        # argument they pass: 223/229 proved functions kept by this rule have the proof's arity
        # (not for a vtable slot implementation: its arity is the slot's; not for an empty stub,
        # whose body reads nothing and proves no arity)
        stub = int(r['size'] or 0) <= 4
        own_i = nxt <= 7 and allsites and a not in impl_slots and not stub and all(site_state(s[3][nxt], nxt) in ('own', 'mixed', 'garbage') for s in allsites)
        if P34[0] and stub and nxt <= 7 and allsites and a not in impl_slots and \
                all(site_state(s_[3][nxt], nxt) == 'own' and site_last_touch(s_[0], s_[1], nxt) != 'dead'
                    for s_ in allsites):
            # phase 34 (docs/129 Y2): docs/72 R2 for an empty stub too: at every site the register
            # still holds the caller's own incoming rN, never written for the call: not an argument
            # (callers' `decl` 2/2, decorated names 2/2, Katana headers 1/1; whole R2 domain without
            # dead write: decorated names 55/55, `decl` 162/166, headers 54/59)
            own_i = y2_ = True
        if P40[0] and not own_i and nxt <= 7 and allsites and a in impl_slots and not stub and \
                fi.iread and max(fi.iread) - 3 == ni and \
                all(site_state(s_[3][nxt], nxt) in ('own', 'mixed', 'garbage') or
                    P41[0] and site_last_touch(s_[0], s_[1], nxt) != 'dead' for s_ in allsites):
            # (phase 41, docs/143 AB2: a site whose register is never written for the call, docs/103
            # R26, counts like a site that leaves it untouched)
            fam_ = slot_family(a)
            if fam_ and fam_[0] == ni and fam_[1] is not None and fam_[1] >= nf:
                # phase 40 (docs/141 AA1): docs/72 R2 for a virtual slot implementation called
                # directly too: the callers never write the next register for the call AND the slot
                # family's arity (docs/90 R15) is the one read here (proofs: 33/33)
                own_i = True
                AA_HIT['AA1'].add(a)
        own_f = nxtf < 12 and allsites and a not in impl_slots and not stub and all(site_state(s[4][nxtf], nxtf, True) in ('own', 'mixed', 'garbage')
                                               for s in allsites)
        if P34[0] and stub and nxtf < 12 and allsites and a not in impl_slots and \
                all(site_state(s_[4][nxtf], nxtf, True) == 'own' for s_ in allsites):
            own_f = y2_ = True  # phase 34 (docs/129 Y2): same for the float registers of a stub
        if P40[0] and not own_f and nxtf < 12 and allsites and a in impl_slots and not stub and \
                (not fi.fread or max(fi.fread) - 3 == nf) and \
                all(site_state(s_[4][nxtf], nxtf, True) in ('own', 'mixed', 'garbage') for s_ in allsites):
            fam_ = slot_family(a)
            if fam_ and fam_[1] == nf and fam_[0] is not None and fam_[0] >= ni:
                # phase 40 (docs/141 AA1): same for the float registers
                own_f = True
                AA_HIT['AA1f'].add(a)
        if allsites and not proof_i:
            if own_i:
                ev.append('r%d non ecrit par les appelants (leur propre r%d a chaque site; docs/72 R2%s)'
                          % (nxt, nxt, '; souche vide: docs/129 Y2' if y2_ and stub else
                             '; slot virtuel d arite %d dans sa famille: docs/141 AA1' % ni if a in AA_HIT['AA1'] else ''))
            elif P23[0] and not stub and a not in impl_slots and \
                    not any(site_last_touch(s_[0], s_[1], nxt) == 'dead' for s_ in allsites):
                # phase 23 (docs/103 R26): at no call site is the register written for the call (its
                # last touch before the jsr is a read, or it was set in an earlier block): a value
                # left by the caller's own code, not an argument (proofs: 55/55 read arity)
                ev.append('r%d fixe a tous les sites mais jamais ecrit pour l appel (derniere ecriture relue '
                          'ou dans un bloc anterieur; %d sites; docs/103 R26)' % (nxt, len(allsites)))
            elif P34[0] and a not in impl_slots and all_dead_ext(allsites, nxt) > ni:
                # phase 34 (docs/129 Y1): at EVERY call site the register is written for the call and
                # read by nothing before the jsr (mwshc / SHC leave no dead write, docs/45 P2.46): an
                # argument the callee does not read. Byte-informative sources agree 51/51 (decorated
                # names 25/25, Katana headers 6/6, `decl` of proved callers 20/20); a `def` proof whose
                # body does not read the register is free to drop it (same bytes, as `triviale`)
                ext_ = all_dead_ext(allsites, nxt)
                ev.append('r%s ecrit(s) pour l appel et non relu(s) avant le jsr a chacun des %d sites: parametre(s) '
                          'non lu(s) (docs/129 Y1)' % (','.join(str(k_) for k_ in range(nxt, ext_ + 4)), len(allsites)))
                ni = ext_
                y1_ = True
            else:
                return None, 'r%d fixe a tous les sites (parametre non lu possible)' % nxt, ev
        if allsites and not proof_f:
            fext_ = all_dead_fext(allsites, nxtf) if P40[0] and not own_f and a not in impl_slots and \
                'fschg' not in fi.flags else nf
            if not own_f and fext_ > nf:
                # phase 40 (docs/141 AA10): docs/129 Y1 for the float registers: at every call site
                # frN is written for the call and read by nothing before the jsr (no dead write,
                # docs/45 P2.46): a float argument the callee does not read (proofs 2/2)
                ev.append('fr%s ecrit(s) pour l appel et non relu(s) avant le jsr a chacun des %d sites: parametre(s) '
                          'flottant(s) non lu(s) (docs/141 AA10)' % (','.join(str(k_) for k_ in range(nxtf, fext_ + 4)),
                                                                     len(allsites)))
                nf = fext_
                AA_HIT['AA10'].add(a)
            elif not own_f:
                return None, 'fr%d fixe a tous les sites (parametre non lu possible)' % nxtf, ev
            else:
                ev.append('fr%d non ecrit par les appelants (leur propre fr%d a chaque site; docs/72 R2%s)'
                      % (nxtf, nxtf, '; souche vide: docs/129 Y2' if y2_ and stub else
                         '; slot virtuel d arite %d+%df dans sa famille: docs/141 AA1' % (ni, nf)
                         if a in AA_HIT['AA1f'] else ''))
        if not allsites and ni == 0 and nf == 0 and r['size'] and int(r['size']) <= 8:
            if P32[0] and a not in impl_slots and not is_mwshc_game(a) and \
                    callee_verdict(fi) == 'value' and \
                    not any(isinstance(x, tuple) and x[0] == 'C' for o, fr in fi.rts_fresh for x in o):
                # phase 32 (docs/125 X8): a stub of the SHC / SDK code that reads no register, has no
                # direct caller and writes r0 before rts without reading it again (`rts ; mov.l @r3,r0`,
                # an accessor): no parameter (Katana headers: 8/8 such stubs declare none)
                ev.append('souche accesseur sans registre lu ni appelant direct, r0 ecrit avant rts: aucun '
                          'parametre (docs/125 X8)')
            elif not (P29[0] and is_mwshc_game(a) and a not in impl_slots):
                return None, 'souche sans appelant direct', ev
            # phase 29 (docs/119 W2): a stub of the game code (mwshc) that reads no register and has
            # no direct caller: no parameter (49/49 proofs; the minimal reading, same bytes)
            ev.append('souche du code du jeu sans registre lu ni appelant direct: aucun parametre (docs/119 W2)')
        if allsites:
            ev.append('r%d non fixe a un site d appel' % nxt if nxt <= 7 else '4 registres entiers')
    # indirect calls / tail jumps that may pass parameters through
    vfam = slot_family(a) if impl_slots.get(a) and not [s_ for s_ in allsites if not s_[2]] else None
    unsure = [rr for rr in fi.indirect_live if rr - 3 > ni]
    if unsure and vgarb and set(unsure) <= vgarb | vrel:
        # phase 24 (docs/107 V1): live only at virtual calls whose slot does not take them: garbage
        ev.append('r%s vivant(s) seulement a des appels virtuels de slot connu qui ne les prennent pas '
                  '(au-dela de l arite de la famille; docs/107 V1)' % ','.join(map(str, unsure)))
        unsure = []
    if unsure and vfam and vfam[0] is not None and vfam[0] >= ni and vfam[6] >= 2 and \
            ('jmp-indirect' not in fi.flags or vfam[4] - {'unknown'} == {'void'}):
        # phase 20 (docs/90 R15): a slot implementation takes the arity of its family, read in at
        # least two implementations without indirect call; a register live at an indirect call is
        # then a parameter passed on (within that arity) or garbage (beyond it)
        ev.append('r%s vivant(s) a un appel indirect: arite du slot lue dans %d implementations sans appel '
                  'indirect (docs/90 R15)' % (','.join(map(str, unsure)), vfam[6]))
        unsure = []
    if unsure and P40[0] and not vfam and impl_slots.get(a) and allsites and \
            all(site_state(s_[3][rr], rr) in ('own', 'mixed', 'garbage') for s_ in allsites for rr in unsure):
        fam_ = slot_family(a)
        if fam_ and fam_[0] == ni and fam_[6] >= 2 and \
                ('jmp-indirect' not in fi.flags or fam_[4] - {'unknown'} == {'void'}):
            # phase 40 (docs/141 AA1): docs/90 R15 for a slot implementation also called directly,
            # when no direct caller writes the live registers for the call: beyond the family's
            # arity they are garbage
            ev.append('r%s vivant(s) a un appel indirect: arite du slot lue dans %d implementations sans appel '
                      'indirect; non ecrit(s) par les appelants directs (docs/90 R15; docs/141 AA1)'
                      % (','.join(map(str, unsure)), fam_[6]))
            AA_HIT['AA1'].add(a)
            unsure = []
    if unsure and P38[0] and a in TFAM and not vfam and 'jmp-indirect' not in fi.flags:
        # phase 38 (docs/137 Z5): docs/90 R15 for the slot families of the C function tables (Z4):
        # the slot's arity is the largest one read by at least two siblings decoded without
        # indirect call; a register live at the indirect call is a parameter passed on within
        # that arity, garbage beyond it
        clean_ = [t_ for fs_ in TFAM[a] for t_ in fs_ if t_ != a and not infos[t_].indirect_live and
                  not infos[t_].flags & SKIP_FLAGS and int(funcs[t_]['size'] or 0) > 4]
        clean_ = sorted(set(clean_))
        if len(clean_) >= 2:
            tmax_ = max(max(infos[t_].iread) - 3 if infos[t_].iread else 0 for t_ in clean_)
            if tmax_ >= ni:
                ev.append('r%s vivant(s) a un appel indirect: arite %d du slot des tables de fonctions C lue dans %d '
                          'soeurs sans appel indirect (docs/137 Z5)' % (','.join(map(str, unsure)), tmax_, len(clean_)))
                ni = tmax_
                unsure = []
    if unsure and allsites and 'jmp-indirect' not in fi.flags and not any(s_[2] for s_ in allsites) and \
            all(site_state(s_[3][rr], rr) in ('garbage', 'own') for s_ in allsites for rr in unsure):
        # phase 20 (docs/90 R20): no caller writes the registers live at the indirect call (each
        # site leaves them destroyed by an earlier call, or still holding its own parameter of the
        # same rank, docs/72 R2): they are not parameters handed on (proofs: 40/40 read arity).
        # Not through a tail jump of a relay (syCalloc 8C379F78 reached from heap_calloc_8C011EB4),
        # nor for a function that ends with an indirect jump (its r0 is the jump target's)
        ev.append('r%s vivant(s) a un appel indirect mais ecrit(s) par aucun appelant (%d sites; docs/90 R20)'
                  % (','.join(map(str, unsure)), len(allsites)))
        unsure = []
    if unsure and dec29:
        # phase 29 (docs/119 W1): beyond the declared arity, a register live at an indirect call is
        # not a parameter handed on
        ev.append('r%s vivant(s) a un appel indirect au-dela de l arite declaree par le nom decore (docs/119 W1)'
                  % ','.join(map(str, unsure)))
        unsure = []
    if unsure and P32[0] and fi.iread and nstack == 0 and min(unsure) - 3 > max(fi.iread) - 3 \
            and 'jmp-indirect' not in fi.flags:
        # phase 32 (docs/125 X4): the function reads at least one parameter itself; a register beyond
        # the read arity, still holding its incoming value at an indirect call, is not a parameter
        # handed on (game proofs 234/235, Katana headers 10/10 read arity). Not for a function that
        # ends with an indirect jump (switch or relay: its r0 is the jump target's, as docs/90 R20)
        ev.append('r%s vivant(s) a un appel indirect au-dela de l arite lue %d (la fonction lit ses propres '
                  'parametres; docs/125 X4)' % (','.join(map(str, unsure)), max(fi.iread) - 3))
        unsure = []
    if unsure:
        return None, 'r%s vivant a un appel indirect' % ','.join(map(str, unsure)), ev
    vgroup = None
    if vfam is not None:
        nmax, nfmax, nis, nfs, rets, impls, nclean = vfam
        rets = set(rets)
        if nmax is None:
            return None, 'slot virtuel: aucune implementation lisible', ev
        if len(nis) > 1 or len(nfs) > 1:
            # phase 20 (docs/90 R15): every override of a virtual function has the parameters of the
            # slot; an implementation that reads fewer leaves the last ones unused. Arity = the
            # largest one read in the family (an implementation that reads more than the family is
            # impossible: rejected)
            if ni > nmax or nf > nfmax:
                return None, 'slot virtuel: arite lue au-dela de la famille', ev
            ev.append('slot virtuel: arites lues %s%s dans la famille, arite du slot %d+%df (docs/90 R15)' % (
                sorted(nis), (' / flottants %s' % sorted(nfs)) if len(nfs) > 1 else '', nmax, nfmax))
        elif ni < nmax or nf < nfmax:
            ev.append('slot virtuel: arite de la famille %d+%df (docs/90 R15)' % (nmax, nfmax))
        ni, nf = max(ni, nmax), max(nf, nfmax)
        if 'unknown' in rets:
            rets.discard('unknown')
        if len(rets) > 1:
            return None, 'slot virtuel: retours divergents (%s)' % '/'.join(sorted(rets)), ev
        vgroup = (len(impls), rets.pop() if rets else None, [], impls)
        ev.append('slot virtuel: %d implementations%s%s' % (
            len(impls), ', meme arite' if len(nis) == 1 and len(nfs) == 1 else '',
            ', retour %s' % vgroup[1] if vgroup[1] else ''))
    plist = []
    for k in range(4, 4 + ni):
        pos = k - 3
        used = k in fi.iread
        ptr = fi.ptr.get(k, set())
        tp = None
        why = ''
        interior = k == 4 and cls and how == 'prefix' and allsites and \
            not any(o == 0x18 and w == 4 and not st and not fl for (o, w, st, fl) in ptr) and all(
                interior_site(s_) or P24[0] and site_r4_added(s_[0], s_[1]) for s_ in allsites)
        if interior:
            INTERIOR.add(a)
            # phase 17 (docs/77 R10): every caller passes its own pointer + k (k != 0), an embedded
            # structure, not the object: the class prefix of the name does not type r4
            # (TObjBoss2Tunnel_profile_* 8C042EB4..: tunnel + 0x6C, field roles of US1)
            ks = sorted({next(iter(s_[3][4]))[2] for s_ in allsites if interior_site(s_) == 'k'})
            ev.append('r4: les appelants passent un pointeur interieur (%s), pas this (docs/77 R10)'
                      % ('parametre+%s' % '/'.join('0x%X' % x for x in ks) if ks else
                         'relais du r4 d une fonction qui le recoit deja ainsi'))
        if k == 4 and cls and not interior:
            offs = [o for (o, w, st, fl) in ptr if o is not None]
            size = known_structs.get(cls)
            weak = fn_prov.get(a) == 'propagation:ctor-init'
            beyond = (how == 'vtable' or (used and ptr and not weak)) and \
                size is not None and offs and max(o + 1 for o in offs) > size
            if beyond and not P40[0]:
                return None, 'acces this au-dela de sizeof(%s)' % cls, ev
            if beyond:
                # phase 40 (docs/141 AA8): r4 reaches beyond the class the name (or the vtable) gives:
                # `this` is a derived class or another object (docs/45 P4.29); the arity and the
                # return do not depend on it, r4 is typed like any other parameter
                AA_HIT['AA8'].add(a)
                ev.append('r4: acces jusqu a +0x%X au-dela de sizeof(%s) = 0x%X: classe %s non retenue pour r4 '
                          '(docs/141 AA8)' % (max(offs), cls, size, 'de la vtable' if how == 'vtable' else 'du prefixe'))
            elif how == 'vtable' or (used and ptr and not weak):
                tp = '%s *' % cls
                plist.append((tp, 'this'))
                ev.append('this %s (%s)%s' % (cls, 'vtable' if how == 'vtable' else 'prefixe',
                                              ', acces +0x%X..+0x%X' % (min(offs), max(offs)) if offs else ''))
                continue
            if how == 'prefix' and not used and P24[0] and y1_:
                # phase 34 (docs/129 Y1): r4 written for the call at every site but not read: an
                # argument, its class (name prefix) is not proved, `void *`
                plist.append(('void *', 'arg1'))
                UNTYPED.add((a, 4))
                ev.append('r4 void *: non lu, ecrit pour l appel a chaque site; classe du prefixe %s non prouvee '
                          '(docs/129 Y1)' % cls)
                continue
            if how == 'prefix' and not used and P24[0] and ni >= 2:
                # phase 24 (docs/107 V9): r4 not read, but a later argument register is: r4 is a
                # parameter (arity proved by the reads); its class (name prefix) is not, `void *`
                plist.append(('void *', 'arg1'))
                UNTYPED.add((a, 4))
                ev.append('r4 void *: non lu mais r%d lu (parametre de rang superieur); classe du prefixe %s non '
                          'prouvee (docs/107 V9)' % (max(fi.iread), cls))
                continue
            if how == 'prefix' and not used:
                return None, 'methode par prefixe sans this lu', ev
        if k == 5 and re.search(r'_dtor$', name) and 'exts.w' in fi.ext.get(5, set()):
            plist.append(('s16', 'flags'))
            ev.append('r5 s16 flags: drapeau de liberation du destructeur Metrowerks (exts.w r5, cmp/pl)')
            continue
        # docs/45 P2.4 (phase 10, proved by tests/mwshc/units/TSwitch.cpp 8C03D33C): mwshc extends a
        # short / unsigned short / char parameter in the CALLEE, when it uses it; an int parameter
        # is never re-extended. One kind of extension applied to the raw parameter -> narrow type.
        # (Rule of docs/30 section 1 before phase 10: "an exts.w in the callee means an int".)
        ex = fi.ext.get(k, set())
        # phase 16 (docs/72 §4): not when the raw register has other integer uses (Htonl 8C1FC3EE:
        # `extu.b r4,r0` extracts the low byte of a 32-bit word also masked by `and`)
        if used and not ptr and len(ex) == 1 and not (fi.intuse.get(k, set()) - set(NARROW_EXT)):
            e = next(iter(ex))
            tp = NARROW_EXT[e]
            plist.append((tp, 'arg%d' % pos))
            ev.append('r%d %s: etendu par l appele (%s; docs/45 P2.4)' % (k, tp, e))
            continue
        # pass-through typing
        pts = set()
        for (t, reg) in fi.passed.get(k, ()):
            ct = callee_param_type(t, reg)
            if ct:
                pts.add(ct)
        cptr, cint = set(), set()
        cstr = []
        for s_ in allsites:
            for o in s_[3][k]:
                if isinstance(o, tuple):
                    if o[0] == 'S':
                        cptr.add('adresse de pile')
                    elif o[0] == 'K' and 0x8C000000 <= (o[1] & 0xFFFFFFFF) < 0x8D000000:
                        cptr.add('adresse %08X' % (o[1] & 0xFFFFFFFF))
                        cstr.append(is_cstring(o[1] & 0xFFFFFFFF))
                    elif o[0] == 'P' and o[2] not in (0, None):
                        cptr.add('parametre+0x%X' % o[2])
                    elif o[0] == 'K' and o[1] != 0:
                        cint.add(o[1])
                    elif o[0] in ('E', 'N'):
                        cint.add(o[1])
        if not ptr and cptr and not cint and not fi.cmp.get(k) and k not in fi.tofloat:
            pt_ptr = {p for p in pts if is_ptr_type(p)}
            if P22[0] and pt_ptr and pts - pt_ptr:
                # phase 22 (docs/99): the callers pass addresses; an integer parameter it is also
                # passed to does not make it an integer (x509_parse_name 8C231102 r7: strings)
                pts = set(pt_ptr)
            if P22[0] and len(pt_ptr) == 2 and 'void *' in pt_ptr and not (pts - pt_ptr):
                # phase 22 (docs/99): `void *` is compatible with any pointer (ADXERR_ItoA2 8C359400
                # passes its r6 to strlen(char *) and to ADXERR_ItoA(void *))
                pts = pt_ptr = pt_ptr - {'void *'}
            tp = pt_ptr.pop() if len(pt_ptr) == 1 and not (pts - pt_ptr) else 'void *'
            if tp == 'void *' and cstr and all(cstr) and all(x.startswith('adresse') for x in cptr) and not pts:
                tp = 'char *'
            if pts - {tp}:
                return None, 'r%d: pointeur chez les appelants, passe a %s' % (k, '/'.join(sorted(pts))), ev
            why = 'les appelants passent %s' % ', '.join(sorted(cptr)[:3])
            if tp == 'char *':
                why += ' (chaines de caracteres)'
            plist.append((tp, 'arg%d' % pos))
            ev.append('r%d %s: %s' % (k, tp, why))
            continue
        if ptr:
            offs = sorted({o for (o, w, st, fl) in ptr if o is not None})
            allf = all(fl for (o, w, st, fl) in ptr)
            pt_ptr = {p for p in pts if is_ptr_type(p)}
            if len(pt_ptr) == 1:
                tp = pt_ptr.pop()
                why = 'deref et passe a un parametre %s' % tp
            elif allf and offs and offs[0] >= 0 and offs[-1] <= 8 and all(w == 4 for (o, w, st, fl) in ptr):
                tp = 'f32 *'
                why = 'flottants lus/ecrits en +%s' % ','.join('0x%X' % o for o in offs)
            else:
                tp = 'void *'
                why = 'deref' + (' +%s' % ','.join('0x%X' % o for o in offs[:6]) if offs else '')
        elif pts:
            pt_ptr = {p for p in pts if is_ptr_type(p)}
            pt_int = pts - pt_ptr
            if len(pts) == 1:
                tp = next(iter(pts))
                why = 'passe tel quel a un parametre %s' % tp
            elif pt_ptr and not pt_int:
                tp = 'void *'
                why = 'passe a des parametres pointeurs de types differents'
            else:
                tp = 'int'
                why = 'passe a %s' % '/'.join(sorted(pts))
        elif not used and k in vrel:
            # phase 24 (docs/107 V1): relayed to a virtual call; the type the implementations of
            # the slot that read it give (all agree), else not established
            st_ = set()
            for pc_, args_, v_ in vcalls_of(a):
                r_ = vcall_family(a, name, v_) if v_ and ('P', k, 0) in args_.get(k, ()) else None
                if r_ is None:
                    continue
                for g_ in r_[4]:
                    if g_ in sigs and k in infos[g_].iread:
                        ints_ = [p for p in sigs[g_][1] if p[0] not in ('f32', 'f64')]
                        if len(ints_) > pos - 1:
                            st_.add(ints_[pos - 1][0])
            if len(st_) == 1:
                tp = st_.pop()
                why = 'relaye a un appel virtuel; type des implementations du slot (docs/107 V1)'
            else:
                tp = 'void *'
                UNTYPED.add((a, k))
                why = 'relaye a un appel virtuel, type non etabli (docs/107 V1)'
        elif not used:
            tp = 'int'
            why = 'non lu'
            if vgroup:
                # phase 20 (docs/90 R15): the type an implementation of the same slot that reads it
                # gives this parameter (all such implementations agree)
                st_ = set()
                for g_ in vgroup[3]:
                    if g_ != a and g_ in sigs and k in infos[g_].iread:
                        ints_ = [p for p in sigs[g_][1] if p[0] not in ('f32', 'f64')]
                        if len(ints_) > pos - 1:
                            st_.add(ints_[pos - 1][0])
                if len(st_) == 1:
                    tp = st_.pop()
                    why = 'non lu; type de l implementation soeur du slot (docs/90 R15)'
        else:
            narrow = {w for w in fi.stored.get(k, ()) if w < 4}
            if not fi.intuse.get(k) and not fi.cmp.get(k) and k not in fi.tofloat and not cint and not narrow:
                # phase 16 (docs/72 R3): only passed on to callees (untyped parameter), never
                # stored nor used: a pointer for 381/390 such parameters of the proofs; typed
                # further by pointers.py when the call graph establishes the pointee. Not for the
                # last integer parameter: a register that only flows into a callee does not prove
                # the arity (TQuadSprite*_ctor, lineadd48_*: proofs with fewer parameters)
                stored_k = fi.stored.get(k)
                if fi.passed.get(k) and not stored_k and k < 3 + ni:
                    plist.append(('void *', 'arg%d' % pos))
                    ev.append('r%d void *: seulement transmis a des appeles non types (docs/72 R3)' % k)
                    continue
                if fi.passed.get(k) and not stored_k and k == 3 + ni and not allsites \
                        and a not in impl_slots and ni == max(fi.iread) - 3 and not re.search(r'_ctor\d*$', name):
                    # phase 20 (docs/90 R18): the last parameter only relayed, in a function without
                    # any call site that is not a virtual slot (reached through a table: `create`
                    # of the factories, handlers): a parameter for 127 of the 133 such proofs (the
                    # others are `tail6_*` wrappers, docs/45 P2.12); not a constructor, which relays
                    # registers to its parent's (TQuadSprite*_ctor 8C0405B0..: proofs (this, parent))
                    plist.append(('void *', 'arg%d' % pos))
                    ev.append('r%d void *: dernier parametre seulement transmis, fonction sans appel direct '
                              'hors vtable (docs/90 R18)' % k)
                    continue
                if P22[0] and not fi.passed.get(k) and not stored_k and not fi.ptr.get(k) and not fi.ext.get(k):
                    # phase 22 (docs/99 R24): read, but used only in ways that do not type it (a
                    # copy into a saved register nothing reads afterwards, `mov r4,r13` of the
                    # `create(void *rec)` factories; an addition `add r5,r0`; an equality test): a
                    # parameter for 184/184 such registers of the proofs, 160 of them pointers
                    plist.append(('void *', 'arg%d' % pos))
                    UNTYPED.add((a, k))
                    ev.append('r%d void *: lu sans usage qui le type (recopie, addition, test d egalite; docs/99 R24)' % k)
                    continue
                if P22[0] and stored_k == {4}:
                    # phase 22 (docs/99 R25): stored as a word (and possibly relayed), never used
                    # otherwise: a parameter (the store proves the read); its type is not
                    # established (proofs: 62 int / 62 pointers / 8 u32): `int`
                    plist.append(('int', 'arg%d' % pos))
                    UNTYPED.add((a, k))
                    ev.append('r%d int: seulement range en memoire (mot)%s; type non etabli (docs/99 R25)'
                              % (k, ' et transmis' if fi.passed.get(k) else ''))
                    continue
                if P23[0] and fi.passed.get(k) and any(rr != k for (t_, rr) in fi.passed[k]) and \
                        (not stored_k or stored_k == {4}):
                    # phase 23 (docs/103 R29): passed on in ANOTHER argument register (`mov r14,r5`
                    # after `mov r4,r14`): the function reads it explicitly, a relay without code
                    # (docs/45 P2.12) cannot do that; a parameter whose type is not established
                    plist.append(('void *', 'arg%d' % pos))
                    UNTYPED.add((a, k))
                    ev.append('r%d void *: transmis dans un autre registre d argument (%s; docs/103 R29)' % (
                        k, '/'.join(sorted({'r%d' % rr for (t_, rr) in fi.passed[k] if rr != k}))))
                    continue
                if P41[0] and AB7_ON[0] and fi.passed.get(k) and not stored_k and allsites and \
                        all(len(s_[3][k]) == 1 and isinstance(next(iter(s_[3][k])), tuple) and
                            next(iter(s_[3][k]))[0] == 'P' and next(iter(s_[3][k]))[1] != k and
                            next(iter(s_[3][k]))[2] == 0 for s_ in allsites) and \
                        all(t_ in sigs and t_ in infos and rr_ in infos[t_].iread and
                            len([p_ for p_ in sigs[t_][1] if p_[0] not in ('f32', 'f64')]) >= rr_ - 3
                            for (t_, rr_) in fi.passed[k]):
                    # phase 41 (docs/143 AB7): relayed unchanged to callees whose prototype takes it
                    # and that read it (a parameter there, even of unknown type), and moved into the
                    # register for the call at every call site from another of the caller's own
                    # parameters (`mov r4,r6` of the `create(rec)` factories): a parameter, type not
                    # established (proofs `def` 6/6; with a load at the site instead: 1/6, the
                    # TQuadSprite*_ctor proofs (this, parent) omit it)
                    plist.append(('void *', 'arg%d' % pos))
                    UNTYPED.add((a, k))
                    AA_HIT['AB7'].add(a)
                    ev.append('r%d void *: transmis a des appeles qui le lisent comme parametre; recopie d un autre '
                              'parametre de l appelant a chacun des %d site(s) (docs/143 AB7)' % (k, len(allsites)))
                    continue
                return None, 'r%d opaque (ni deref ni usage entier)' % k, ev
            cm = fi.cmp.get(k, set())
            if cm & {'hs', 'hi'} and not cm & {'ge', 'gt', 'pz', 'pl'}:
                tp = 'u32'
                why = 'comparaison non signee'
            elif cm & {'ge', 'gt', 'pz', 'pl'} and not cm & {'hs', 'hi'}:
                tp = 's32'
                why = 'comparaison signee'
            else:
                tp = 'int'
                why = 'entier'
            if k in fi.tofloat:
                why += ', converti en flottant'
            # phase 17 (docs/77 R11): every caller passes a byte / word loaded without extension
            # (or a small constant): mwshc would extend it to pass an `int` (docs/45 P2.4,
            # xfail_short_promotion.cpp); a narrow parameter the callee only stores or passes on
            # is not extended by the callee either. Signedness unproved: unsigned, the majority of
            # the proofs (u16 5/8, s16 1/8)
            nw = narrow_sites(allsites, k)
            if nw and not fi.intuse.get(k) and not fi.cmp.get(k) and fi.stored.get(k, set()) <= {nw} \
                    and k not in fi.tofloat:
                tp = {1: 'u8', 2: 'u16'}[nw]
                why = 'tous les appelants passent un %s charge sans extension (docs/77 R11)' % (
                    'octet' if nw == 1 else 'mot de 16 bits')
            # caller-side narrow widths
            elif allsites:
                kinds = []
                for s in allsites:
                    o = s[3][k]
                    if len(o) == 1:
                        x = next(iter(o))
                        if isinstance(x, tuple) and x[0] == 'E':
                            kinds.append(x[1])
                            continue
                        if isinstance(x, tuple) and x[0] == 'K':
                            kinds.append('K%d' % x[1])
                            continue
                    kinds.append('other')
                es = {x for x in kinds if not x.startswith('K')}
                ks = [int(x[1:]) for x in kinds if x.startswith('K')]
                if len(es) == 1 and next(iter(es)) in ('extu.b', 'extu.w', 'exts.b', 'exts.w'):
                    e = next(iter(es))
                    lim = {'extu.b': (0, 255), 'extu.w': (0, 65535), 'exts.b': (-128, 127), 'exts.w': (-32768, 32767)}[e]
                    if all(lim[0] <= v <= lim[1] for v in ks):
                        # docs/45 P2.4: the caller extends when it WIDENS a narrow value to an int
                        # parameter (contre-epreuve xfail_short_promotion.cpp); a short parameter is
                        # passed without extension and extended by the callee (rule above). Phase 7
                        # read this as a narrow parameter: kept only when the callee does nothing
                        # but store it with the same width (mov.w / mov.b), where both readings fit.
                        width = {'extu.b': 1, 'exts.b': 1, 'extu.w': 2, 'exts.w': 2}[e]
                        if fi.stored.get(k) == {width} and not fi.cmp.get(k) and not fi.intuse.get(k):
                            tp = NARROW_EXT[e]
                            why = 'tous les appelants etendent par %s, range en %d octet(s)' % (e, width)
                        else:
                            why += '; valeur etroite promue: les appelants etendent par %s (docs/45 P2.4)' % e
        plist.append((tp, 'arg%d' % pos))
        ev.append('r%d %s: %s' % (k, tp, why))
    if nvec:
        # (the structures stay out of the register parameters seen by the other rules: they are
        # spliced into the prototype text only, after the integer parameters; main())
        VEC3[a] = nvec
    if n8:
        STRUCT8[a] = n8      # phase 41 (docs/143 AB1): spliced like the 12-byte structures (main())
    for j in range(nstack):
        k = 8 + j
        tp, why = stack_param_type(fi, k)
        plist.append((tp, 'arg%d' % (5 + j)))
        if tp != 'int':
            ev.append('pile +0x%X %s: %s (docs/77 R13)' % (4 * j, tp, why))
    fl_params = []
    for k in range(4, 4 + nf):
        used = k in fi.fread
        fl_params.append(('f32', 'arg%d' % (len(plist) + len(fl_params) + 1)))
        if not used:
            ev.append('fr%d non lu' % k)
    if fl_params:
        ev.append('flottants fr4..fr%d' % (nf + 3))
    plist += fl_params
    # ---------------------------------------------------------------- return value
    rts = fi.rts_r0
    frts = fi.rts_fr0
    u = uses.get(a, set())
    fu = fuses.get(a, set())
    ru = False
    if a in FORCE_RU:
        # phase 24 (docs/107 V4): r0 handed on by `return g();` to callers that use it
        u = RUSES[a]
        ru = True
    dpcs = {s_[1] for s_ in sites.get(a, []) if not s_[2]}
    nsites = len(dpcs)
    used_sites = len({x[1] for x in u} & dpcs)
    fused_sites = len({x[1] for x in fu} & dpcs)

    def defined(orig_sets, flt=False):
        for s in orig_sets:
            for o in s:
                if o in GARB or o == 'X':
                    return False
                if isinstance(o, tuple) and o[0] in ('C', 'FC'):
                    t = o[1]
                    if t is None:
                        if flt or not P24[0] or len(s) != 1 and not P29[0]:
                            return False
                        if len(s) != 1:
                            W5_HIT.add(a)
                        # phase 24 (docs/107 V4): r0 of an indirect call returned to callers that
                        # use it: that call returns a value (phase 29, docs/119 W5: also when the
                        # path merges it with constants or loads, `x = p ? p->f() : 0; return x;`)
                        continue
                    cr = sigs.get(t) if t not in WEAKVOID else None
                    if cr is not None:
                        if (cr[0] == 'void') or (flt != (cr[0] == 'f32')):
                            return False
                    elif not (uses.get(t) if not flt else fuses.get(t)) and not (P24[0] and not flt and RUSES.get(t)):
                        return False
                if not flt and isinstance(o, tuple) and o[0] == 'F':
                    return False
        return True

    ret = None
    rwhy = ''
    p4 = ('P', 4, 0)
    is_ctor = re.search(r'_ctor\d*$', name) is not None
    ret_arg1 = bool(rts) and plist and all(s_ == frozenset([p4]) for s_ in rts)
    ctor_ret = is_ctor and bool(rts) and plist and all(
        all(o == p4 or (isinstance(o, tuple) and o[0] == 'C' and o[1] in funcs and
                        re.search(r'_ctor\d*$', funcs[o[1]]['name'])) for o in s_) for s_ in rts)
    if (ret_arg1 or ctor_ret) and not fu:
        ret = plist[0][0]
        rwhy = 'retourne arg1 (r0 = r4 a chaque retour)' if ret_arg1 else 'constructeur: retourne this'
        if u:
            rwhy += ', lu par %d/%d appelants' % (len({(x[0], x[1]) for x in u}), len({(s_[0], s_[1]) for s_ in direct}))
    elif is_ctor:
        return None, 'constructeur sans retour de this etabli', ev
    elif fu and not u:
        if not defined(frts, True):
            return None, 'fr0 utilise par un appelant mais non defini a chaque retour', ev
        ret = 'f32'
        rwhy = 'fr0 lu par %d/%d appelants' % (fused_sites, nsites)
    elif u:
        if fu:
            return None, 'r0 et fr0 tous deux utilises', ev
        aa7 = False
        if not defined(rts):
            rts_ng = [frozenset(o for o in s_ if o not in GARB and o != 'X') for s_ in rts]
            if not (P40[0] and all(rts_ng) and defined(rts_ng)):
                return None, 'r0 utilise par un appelant mais non defini a chaque retour', ev
            # phase 40 (docs/141 AA7): a caller uses r0 after the call; the paths where the flow
            # sees no value written leave garbage (`return;` of an old C value function, or a value
            # lost by the flow), every other origin is defined: a value (Katana headers 6/6)
            aa7 = True
            AA_HIT['AA7'].add(a)
        kinds = {x[2] for x in u}
        derefs = [x for x in u if x[2] == 'deref']
        passed = set()
        for x in u:
            if x[2] == 'pass':
                ct = callee_param_type(x[3][0], x[3][1])
                if ct:
                    passed.add(ct)
        this_ret = all(any(isinstance(o, tuple) and o[0] == 'P' and o[1] == 4 and o[2] == 0 for o in s) and
                       len(s) == 1 for s in rts) and rts
        cmps = {x[3] for x in u if x[2] == 'cmp'}
        if this_ret and plist and plist[0][1] == 'this':
            ret = plist[0][0]
            rwhy = 'retourne this'
        elif derefs or {p for p in passed if is_ptr_type(p)}:
            pp = {p for p in passed if is_ptr_type(p)}
            if len(pp) == 1 and not (passed - pp):
                ret = pp.pop()
                rwhy = 'r0 passe a un parametre %s' % ret
            elif passed - pp and not P22[0]:
                return None, 'r0 deref mais passe a un entier', ev
            elif passed - pp:
                # phase 22 (docs/99): dereferenced by a caller or passed to a pointer parameter, the
                # value is a pointer; an integer parameter it is also passed to is often a type
                # propagated from an `int` by default (ask_seg_length 8C1FA034: rejected before)
                ret = 'void *'
                rwhy = 'r0 %s (aussi passe a %s)' % ('deref par les appelants' if derefs else 'passe a un parametre pointeur',
                                                    '/'.join(sorted(passed - pp)))
            else:
                ret = 'void *'
                rwhy = 'r0 deref par les appelants'
        elif narrow_return(u, passed):
            # phase 17 (docs/77 R7): the callers extend the returned r0 (exts/extu right after the
            # call, docs/45 P2.4 and P8.12): the value is narrow; one kind of extension at every
            # extending site, no use of the raw 32-bit word (deref, word store, ordered comparison,
            # 32-bit parameter)
            e, nsite = narrow_return(u, passed)
            ret = NARROW_EXT[e]
            rwhy = 'r0 etendu par %s chez %d appelant(s) (docs/77 R7)' % (e, nsite)
        elif len(passed) == 1:
            ret = next(iter(passed))
            rwhy = 'r0 passe a un parametre %s' % ret
        elif cmps & {'hs', 'hi'} and not cmps & {'ge', 'gt', 'pz', 'pl'}:
            ret = 'u32'
            rwhy = 'r0 compare non signe'
        else:
            ret = 'int'
            rwhy = 'r0 lu (%s)' % '/'.join(sorted(kinds))
        rwhy += ' par %d/%d appelants' % (used_sites, nsites)
        if a in W5_HIT:
            rwhy += '; r0 d un appel indirect fusionne avec une constante ou un chargement (docs/119 W5)'
        if ru:
            rwhy += '; r0 rendu tel quel par %s dont les appelants l utilisent (docs/107 V4)' % '/'.join(
                sorted(funcs[x]['name'] for x in RUSES_VIA[a])[:3])
    else:
        cv = callee_verdict(fi)
        okinds = {x if isinstance(x, str) else x[0] for o, fr in fi.rts_fresh for x in o}
        if vgroup and vgroup[1] == 'f32':
            # phase 20 (docs/90 R16): an implementation of the slot only sets fr0 (`fldi0 fr0`)
            if not defined(frts, True):
                return None, 'slot virtuel f32 mais fr0 non defini a chaque retour', ev
            ret = 'f32'
            rwhy = 'slot virtuel flottant: une implementation ne fait que poser fr0 (docs/90 R16)'
        elif P24[0] and vgroup and vgroup[1] == 'value' and cv == 'unknown' and slot_value_paths(fi):
            # phase 24 (docs/107 V2): implementation of a slot whose family returns a value; every
            # return path hands on r0 unchanged from a callee that returns a value (`return g();`)
            # or keeps a value of its own: the value of the slot
            ret = slot_value_paths(fi)
            rwhy = 'slot virtuel a valeur; chaque chemin rend le r0 d un appele a valeur ou une valeur (docs/107 V2)'
        elif vgroup and vgroup[1] == 'void' and cv in ('void', 'unknown'):
            ret = 'void'
            rwhy = 'slot virtuel sans valeur de retour'
            if a in R30_HIT:
                rwhy += ' (corps vide rts ; nop dans la famille; docs/103 R30)'
            elif a in R27_HIT:
                rwhy += ' (implementation dont chaque chemin relit r0 ou rend un appele void; docs/103 R27)'
        elif P41[0] and cv == 'void' and not vgroup and fresh_and_garbage_paths(fi):
            # phase 41 (docs/143 AB4): a return path leaves a value written by the function and not
            # read again (constant, load, copy of a call result) while another leaves r0 untouched
            # (garbage: `return;` of an error path); Katana headers 18/18 declare a value for that form
            ret = 'int'
            rwhy = 'r0 ecrit par la fonction et non relu sur un chemin de retour; chemin de dechet ailleurs ' \
                   '(en-tetes Katana 18/18 a valeur; docs/143 AB4)'
            AA_HIT['AB4'].add(a)
        elif cv == 'void':
            ret = 'void'
            rwhy = 'r0 non ecrit sur un chemin de retour' + (' (%d appelants directs l ignorent)' % nsites if nsites else '')
        elif cv == 'value' and (okinds <= {'K', 'E', 'C', 'P'} or
                                okinds <= {'K', 'E', 'C', 'P', 'L', 'N'} and r0_loaded_at_returns(a) or
                                vgroup and vgroup[1] == 'value' and okinds <= {'K', 'E', 'C', 'P', 'L', 'N'} or
                                P24[0] and okinds <= {'K', 'E', 'C', 'P', 'L', 'N'}):
            # (phase 24, docs/107 V5: also a value computed in r0 by the function on every path and
            # not read again before rts, without other condition: proofs 176/177 values, Katana
            # headers 77/81)
            # (phase 20, docs/90 R16: or a value written before every return in an implementation of
            # a slot whose other implementations return a value)
            # phase 16 (docs/72 R4): also without direct caller (pointer, table, vtable): a value
            # written to r0 and never read again before rts is not dead code for mwshc.
            # Phase 20 (docs/90 R17): also a value loaded from memory (`mov.l @(d,r4),r0 ; rts`):
            # 112/112 such proofs return a value
            if vgroup and vgroup[1] not in ('value', None):
                return None, 'retour: valeur ecrite mais slot %s' % vgroup[1], ev
            pk = {x for o, fr in fi.rts_fresh for x in o if isinstance(x, tuple) and x[0] == 'P'}
            w4 = None
            if pk and not all(x[1] == 4 and x[2] not in (0, None) for x in pk) or pk and okinds - {'P', 'C'}:
                if not P29[0]:
                    return None, ('retour: parametre ou adresse indeterminee'
                                  if not all(x[1] == 4 and x[2] not in (0, None) for x in pk) else 'retour: adresse ou constante'), ev
                # phase 29 (docs/119 W4): r0 written on every path from a parameter (itself, plus a
                # constant, or mixed with constants / loads) and not read again before rts: a value
                # (no dead write, as docs/107 V5); the parameter's own type when every path returns
                # that very parameter, `int` otherwise (type not established)
                ks = {x[1] for x in pk}
                if okinds == {'P'} and len(ks) == 1 and all(x[2] == 0 for x in pk) and 4 <= min(ks) < 4 + len(plist) \
                        and plist[min(ks) - 4][0] not in ('f32', 'f64'):
                    w4 = plist[min(ks) - 4][0]
                    if w4.endswith('*') and w4 != 'void *' and plist[min(ks) - 4][1] == 'this':
                        w4 = 'void *'
                else:
                    w4 = 'int'
            ret = w4 if w4 else 'void *' if pk else 'int'
            rwhy = ('r0 = parametre (r%s) ou valeur calculee a partir de lui (docs/119 W4);'
                    % '/r'.join(str(k_) for k_ in sorted({x[1] for x in pk})) if w4 else
                    'r0 = this+0x%X' % min(x[2] for x in pk) if pk else 'r0 = constante' if okinds <= {'K', 'E', 'C'}
                    else 'r0 = valeur chargee (docs/90 R17)' if r0_loaded_at_returns(a)
                    else 'r0 = valeur calculee, slot virtuel a valeur (docs/90 R16)' if vgroup and vgroup[1] == 'value'
                    else 'r0 = valeur calculee par la fonction (docs/107 V5)') + \
                ' ecrit avant chaque retour (valeur ignoree par les %d appelants directs)' % nsites
        elif P22[0] and cv == 'unknown' and copied_call_value(fi) and not (vgroup and vgroup[1] not in ('value', None)):
            # phase 22 (docs/99 R23): r0 written by the function itself (copy of a call result kept
            # in a saved register, or a constant) and not read again before every return: the value
            # returned (`new T` of the `create` factories); 480/480 proofs return a value, the
            # scratch verdict below was wrong for 10 of them
            ret = copied_call_value(fi)
            rwhy = 'r0 recopie d un resultat d appel (ou constante) avant chaque retour, non relu (docs/99 R23)'
        elif P41[0] and not vgroup and impl_slots.get(a) and slot_family(a)[0] is not None and \
                slot_family(a)[4] == {'f32'} and fi.rts_fr0 and defined(frts, True):
            # phase 41 (docs/143 AB3): docs/90 R16 for a slot implementation also called directly
            # (its direct callers, the overrides, ignore fr0 and return their own value): the slot
            # returns a float and fr0 is written by the function on every return path
            ret = 'f32'
            rwhy = 'slot virtuel flottant (docs/90 R16); fr0 ecrit sur chaque chemin de retour; appelants directs: ' \
                   'implementations soeurs qui l ignorent (docs/143 AB3)'
            AA_HIT['AB3'].add(a)
        elif cv == 'unknown' and (nsites >= 2 or P41[0] and AB5_ON[0] and nsites == 1 and
                                  not (P40[0] and mixed_fresh_return(fi))) and \
                not (P24[0] and RUSES.get(a) and a not in impl_slots):
            # (phase 24, docs/107 V4: not when callers of a `return f();` use that r0)
            ret = 'void'
            rwhy = 'r0 registre de travail, ignore par les %d appelants directs' % nsites
            if nsites == 1:
                # phase 41 (docs/143 AB5): with one direct caller too (proofs `def` 785/786 void,
                # Katana headers 37/37); not when a path leaves a fresh value (docs/141 AA2)
                rwhy += ' (un seul appelant: docs/143 AB5)'
                AA_HIT['AB5'].add(a)
        elif cv == 'unknown' and fi.rts_fresh and all(fr == frozenset([False]) for o, fr in fi.rts_fresh) \
                and (nsites or all(sigs.get(t_, ('',))[0] == 'void' and t_ not in WEAKVOID for t_ in last_call_targets(fi))):
            # phase 16 (docs/72 R1): on every return path r0 was read after its last write (or
            # comes from a call): no value is produced for the caller; 728/729 proofs agree. A path
            # that returns the value of its last call (tail call or r0 untouched since the call)
            # counts only towards void when that callee is void or when direct callers ignore r0
            # (TObjEnemy_get_name, ADXRNA_GetSfreq, DSP_CallRouteDel: values)
            ret = 'void'
            rwhy = 'r0 relu apres sa derniere ecriture sur chaque chemin de retour (%d appelant(s) direct(s) l ignorent)' % nsites
        elif cv == 'unknown' and fi.rts_fresh and all(fr == frozenset([False]) for o, fr in fi.rts_fresh) \
                and void_paths(fi) is not None and \
                not (fr0_value_possible(fi) if P32[0] else float_value_possible(fi)) and (
                    void_paths(fi)[0] or all(chain_void(t_) for t_ in void_paths(fi)[1])):
            # phase 20 (docs/90 R19): without direct caller, the paths that hand on the r0 of a call
            # to a callee without prototype. (a) Another path returns a value re-read after its last
            # write (R1): the function produces no value (proofs: 66 void, 0 value); (b) every
            # such callee is itself void through its own paths (r0 left unwritten, chain_void).
            # Not when fr0 holds a computed float on a path (f32 return possible)
            plain_, calls_ = void_paths(fi)
            ret = 'void'
            rwhy = ('r0 relu apres sa derniere ecriture sur %d chemin(s); les autres rendent le r0 d appeles sans prototype '
                    '(docs/90 R19a)' % plain_ if plain_ else
                    'chaque chemin rend le r0 d un appele void par ses propres chemins (%s; docs/90 R19b)'
                    % '/'.join(funcs[t_]['name'] for t_ in sorted(calls_)[:3]))
            if a in R28_HIT:
                rwhy += '; r0 d un appel deja utilise par la fonction compte comme relu (docs/103 R28)'
            if a in V3_HIT:
                rwhy += '; r0 d un appel virtuel a un slot void compte comme relu (docs/107 V3)'
            if P32[0] and float_value_possible(fi):
                rwhy += '; fr0 sans valeur fraiche a chaque retour (docs/125 X11)'
        else:
            if P24[0] and RUSES.get(a) and a not in impl_slots and a not in FORCE_RU:
                # phase 24 (docs/107 V4): no verdict of its own; its r0 reaches callers that use it
                FORCE_RU.add(a)
                try:
                    return synth(a)
                finally:
                    FORCE_RU.discard(a)
            if P24[0] and (not impl_slots.get(a) or vgroup and vgroup[1] is None) and cv == 'unknown' and \
                    fi.rts_fresh and \
                    is_mwshc_game(a) and \
                    not re.search(r'_[cd]tor|adjustor', name) and \
                    (P32[0] or
                     not any(isinstance(x, tuple) and x[0] == 'C' and x[1] in funcs and
                            (re.search(r'_[cd]tor', funcs[x[1]]['name']) or
                             sigs.get(x[1], ('',))[0].endswith('*') and sigs[x[1]][0] != 'void *')
                            for o, fr in fi.rts_fresh for x in o)) and \
                    all(fr == frozenset([False]) and not any(x in GARB for x in o) and
                        (P32[0] or
                         not any(isinstance(x, tuple) and x[0] == 'C' and x[1] is None for x in o))
                        for o, fr in fi.rts_fresh) and \
                    not (fr0_value_possible(fi) if P32[0] else float_value_possible(fi)):
                # phase 24 (docs/107 V6): no caller uses r0 (none, or direct callers that ignore it),
                # every return path is `return g();` (r0 of
                # the last call left as is): `g();` and `return g();` give the same bytes; the minimal
                # reading `void` (proofs: 52 void / 1 value). Not propagated as a return verdict
                # (WEAKVOID: chain_void, R23, R1 and the callers' checks ignore it). Game code compiled
                # by mwshc only: in the SHC / SDK libraries the Katana headers give 65 void / 13 values
                WEAKVOID.add(a)
                ret = 'void'
                cn_ = sorted({funcs[x[1]]['name'] for o, fr in fi.rts_fresh for x in o
                              if isinstance(x, tuple) and x[0] == 'C' and x[1] in funcs})
                rwhy = ('r0 relu apres sa derniere ecriture ou laisse par un appel (%s) sur chaque chemin, aucun appelant '
                        'ne lit r0 (%d appelant(s) direct(s)): forme indecidable a l octet, lecture minimale void '
                        '(docs/107 V6)' % ('/'.join(cn_[:3]) or '-', nsites))
                xs_ = []
                if float_value_possible(fi):
                    xs_.append('X1 fr0 relu ou r0 d appel indirect, aucun fr0 frais')
                if any(isinstance(x, tuple) and x[0] == 'C' and x[1] is None for o, fr in fi.rts_fresh for x in o):
                    xs_.append('X2 r0 d un appel indirect')
                if any(isinstance(x, tuple) and x[0] == 'C' and x[1] in funcs and
                       (re.search(r'_[cd]tor', funcs[x[1]]['name']) or
                        sigs.get(x[1], ('',))[0].endswith('*') and sigs[x[1]][0] != 'void *')
                       for o, fr in fi.rts_fresh for x in o):
                    xs_.append('X3 r0 d un appele a pointeur type')
                if xs_:
                    rwhy += '; etendu par docs/125 (%s)' % '/ '.join(xs_)
            elif P38[0] and cv == 'unknown' and not nsites and table_family_ret(a):
                # phase 38 (docs/137 Z4): no caller reads r0 and every path hands on the r0 of a call
                # (`return g();` or `g();`): the return of the slot siblings of the C function tables
                # (SFADXT_GetRead: int, as SFMPV_GetRead / SFVOM_GetRead of the same SFTRN slot)
                ret = table_family_ret(a)
                Z4_HIT.add(a)
                rwhy = ('retour de la famille de slot des tables de fonctions C (%s; docs/137 Z4)'
                        % '/'.join(sorted({funcs[t_]['name'] for fs_ in TFAM[a] for t_ in fs_ if t_ != a})[:3]))
            elif P40[0] and cv == 'unknown' and mixed_fresh_return(fi):
                # phase 40 (docs/141 AA2): on at least one return path r0 was written by the function
                # itself (a constant, or a copy of a call's value) and not read again; on the others it
                # was read after its last write or comes from a call; no path leaves garbage. Neither
                # mwshc nor SHC leaves a dead write in r0 (docs/45 P2.46): the function returns a value
                # (proofs 395/397, Katana headers 70/70)
                ret = 'int'
                AA_HIT['AA2'].add(a)
                rwhy = ('r0 ecrit par la fonction et non relu sur %d chemin(s) de retour (%s), relu ou rendu par un '
                        'appel sur les autres: valeur (docs/141 AA2)' % mixed_fresh_return(fi))
            else:
                return None, 'retour indetermine (%s, %d appelant direct)' % (cv, nsites), ev
    if a in AA_HIT['AA7'] and ret is not None and ret != 'void':
        rwhy += '; chemins sans valeur ecrite (registre de travail): r0 lu par les appelants, valeur (docs/141 AA7)'
    if ret == 'int':
        nw = narrow_load_return(fi)
        if nw and not any(x[2] == 'deref' or (x[2] == 'store' and x[3] == 4) for x in u):
            # phase 17 (docs/77 R12): every return path ends with a byte / word loaded and not
            # extended (or a small constant): a `char` / `short` field returned; the proofs give
            # s8 / s16 in 10 of 12 cases (mov.b / mov.w extend the sign)
            ret = {1: 's8', 2: 's16'}[nw]
            rwhy += '; r0 = %s charge sans extension a chaque retour (docs/77 R12)' % ('octet' if nw == 1 else 'mot de 16 bits')
    proto = '%s %s(%s)' % (ret, name, ' | '.join('%s %s' % p for p in plist) if plist else 'void')
    ev.append('retour %s: %s' % (ret, rwhy))
    ev.insert(0, '%d site(s) d appel' % len(allsites))
    if getattr(fi, 'switches', 0):
        ev.append('%d table(s) de sauts suivie(s) par le flot (docs/103 S1)' % fi.switches)
    return (ret, plist), proto, ev


def header_one(a):
    """(res, proto, ev) of the Katana header prototype of SDK function `a` when the flow allows it
    (no more registers / stack words read than declared), else None (docs/48, header_prototypes)."""
    import katana_headers
    name = c_name(funcs[a]['name'])
    if name.startswith('FUN_') or not re.fullmatch(r'[A-Za-z_]\w*', name):
        return None
    h = katana_headers.lookup(a)
    fi = infos.get(a)
    if h is None or fi is None:
        return None
    ctx = False
    if P40[0] and {5, 6, 7} <= fi.iread and fi.fread == set(range(4, 12)) and not fi.stack and \
            context_save_reached(a):
        # phase 40 (docs/141 AA4): the flow reads every argument register (r5..r7, fr4..fr11) because
        # it reaches a context save (`stc.l Rn_BANK,@-r15` of the fiber switch syFbrSwitchToFiber,
        # 8C38631C), which stores them all: the header's arity is not contradicted by the bytes
        ctx = True
    elif fi.flags & SKIP_FLAGS:
        return None
    hfile, (rt, rpointee), plist = h
    ni = sum(1 for t, pe, n in plist if t not in ('f32', 'f64'))
    nf = len(plist) - ni
    ni_read = max(fi.iread) - 3 if fi.iread else 0
    nf_read = max(fi.fread) - 3 if fi.fread else 0
    nstack = max(fi.stack) // 4 + 1 if fi.stack else 0
    fsz = False
    if nf_read > nf and P32[0] and 'fschg' in fi.flags and ni_read <= min(ni, 4):
        # phase 32 (docs/125 X10): a function that switches FPSCR.SZ (fschg; often frchg too) moves
        # register pairs and banks: the flow over-reads fr4..fr11 (njRotateZ 8C38AF6C reads fr0..fr7
        # of the other bank after frchg). Integer arity checked; the floats are the header's
        fsz = True
        nf_read = nf
    if ctx and 'f64' not in [t for t, pe, n in plist] and ni <= 4:
        ni_read, nf_read = min(ni, 4), nf
    if ni_read > min(ni, 4) or nf_read > nf or nstack > max(0, ni - 4) or 'f64' in [t for t, pe, n in plist]:
        return None
    ret = '%s *' % rpointee if rpointee and not rpointee.endswith('*') else rt
    ps = []
    seen = set()
    for i, (t, pe, n) in enumerate(plist):
        n = n if n not in seen and n != 'this' else 'arg%d' % (i + 1)
        seen.add(n)
        ps.append((t, n))
    proto = '%s %s(%s)' % (ret, name, ' | '.join('%s %s' % p for p in ps) if ps else 'void')
    ev = ['prototype de l en-tete Katana SDK %s (symbols/sdk-prototypes.csv); registres lus: %s; arite verifiee par le flot'
          % (hfile, ' '.join(['r%d' % x for x in sorted(fi.iread)] + ['fr%d' % x for x in sorted(fi.fread)]) or 'aucun')
          + ('; flottants de l en-tete: fschg, lectures de paires non fiables (docs/125 X10)' if fsz else '')
          + ('; tous les registres lus par la sauvegarde de contexte atteinte (stc.l Rn_BANK; docs/141 AA4)'
             if ctx else '')]
    return (ret, ps), proto, ev


HDR_FIRST = {}      # phase 22: header prototypes given before the synthesis passes (not in REF_OK)


def header_prototypes(out):
    """SDK function (Hitachi SHC range) without existing or inferred prototype, whose name has a
    prototype in the headers of the Katana SDK R10.1 (katana_headers.py): the header's prototype,
    when the callee reads no more integer / float registers and stack words than it declares (the
    headers are older than the libraries linked, docs/50). Pointers to the structs of sdk.h are
    written `void *` here and typed by pointers.py (pointee checked by rule (c))."""
    import katana_headers
    if not katana_headers.prototypes():
        print('synth: AVERTISSEMENT symbols/sdk-prototypes.csv absent: prototypes du SDK non lus', file=sys.stderr)
        return {}
    added = {}
    for a in sorted(funcs):
        if not (0x8C34D000 <= a < 0x8C420000) or a in existing:
            continue
        if out[a][0] and a in REF_OK and a not in HDR_FIRST:
            continue        # phase 22: the header wins over a prototype that needs the rules of docs/99
        h = header_one(a)
        if h is None:
            continue
        out[a] = h
        sigs[a] = h[0]
        added[a] = h[2][0]
    print('synth: %d prototypes du SDK lus dans les en-tetes Katana (symbols/sdk-prototypes.csv)' % len(added), file=sys.stderr)
    return added


HDR_NARROW = ('s8', 'u8', 's16', 'u16', 'char', 's32', 'u32')


def header_precision(out):
    """Phase 17 (docs/77 R9): an SDK function whose prototype comes from the data flow keeps its
    arity and every type the flow established; a parameter or return the flow left at its default
    (`int`, `void *`) takes the type of the Katana header
    when the header has the same shape (integer, float and stack words): `int` -> s8/u8/s16/u16/char
    or s32/u32 (the header's Sint32/Uint32), `int` -> `void *`, `void *` -> `void *` with
    the header's pointee (seed of pointers.py, checked against the accesses)."""
    import katana_headers
    protos = katana_headers.prototypes()
    n = 0
    for a in sorted(out):
        res, proto, ev = out[a]
        if not res or a not in protos or (ev and ev[0].startswith(('prototype de l en-tete', 'prototype ISO'))):
            continue
        hfile, (hrt, hrpe), hpl = protos[a]
        ret, plist = res
        hi = [(t, pe) for t, pe, nm in hpl if t not in ('f32', 'f64')]
        hf = [t for t, pe, nm in hpl if t in ('f32', 'f64')]
        fi_ = [j for j, p in enumerate(plist) if p[0] not in ('f32', 'f64')]
        ff_ = [j for j, p in enumerate(plist) if p[0] in ('f32', 'f64')]
        if len(hi) != len(fi_) or len(hf) != len(ff_) or 'f64' in hf:
            continue
        plist = list(plist)
        changed = []
        r22 = False
        for (ht, hpe), j in zip(hi, fi_):
            t, nm = plist[j]
            new = None
            if t == 'int' and ht in HDR_NARROW:
                new = ht
            elif t == 'int' and ht.endswith('*') and not hpe:
                new = ht
            elif t in ('void *', 'int') and hpe and ht == 'void *':
                new = 'void *'          # typed by pointers.py from the seed of the header
            elif t == 'void *' and ht.endswith('*') and ht != 'void *' and not hpe:
                new = ht                # pointer to a scalar (char *, Sint32 *...)
            elif t == 'void *' and (ht in HDR_NARROW or ht == 'int') and fi_.index(j) < 4 and any(
                    e.startswith(('r%d void *: seulement transmis' % (4 + fi_.index(j)),
                                  'r%d void *: dernier parametre seulement transmis' % (4 + fi_.index(j)))) or
                    P24[0] and e.startswith('r%d void *: passe tel quel a un parametre void *' % (4 + fi_.index(j)))
                    for e in ev):
                # (phase 24, docs/107: also a parameter passed on unchanged to a callee's `void *`
                # parameter, itself a relay typed by docs/72 R3 more often than not)
                # phase 20 (docs/90 R22): a parameter only relayed was typed `void *` by docs/72 R3
                # (calibrated on the mwshc proofs); in the SHC libraries the header contradicts it 12
                # times out of 16 (ADXT_InsertHdrSfa nch / sfreq): the header's integer type wins
                new = ht
                r22 = True
            if new and new != t:
                plist[j] = (new, nm)
                jj = fi_.index(j)
                changed.append('%s %s->%s' % ('r%d' % (4 + jj) if jj < 4 else 'pile +0x%X' % (4 * (jj - 4)), t,
                                             new if not hpe else '%s (pointe %s)' % (new, hpe)))
        if ret == 'int' and hrt in HDR_NARROW:
            changed.append('retour int->%s' % hrt)
            ret = hrt
        elif ret == 'int' and hrpe and not hrpe.endswith('*') and hrt == 'void *':
            changed.append('retour int->%s *' % hrpe)
            ret = '%s *' % hrpe
        if not changed:
            continue
        name = proto.split('(', 1)[0].split()[-1]
        proto = '%s %s(%s)' % (ret, name, ' | '.join('%s %s' % p for p in plist) if plist else 'void')
        ev = list(ev) + ['types precises par l en-tete Katana SDK %s, meme forme que le flot: %s (docs/77 R9%s)'
                         % (hfile, ', '.join(changed), '; relais entier: docs/90 R22' if r22 else '')]
        out[a] = ((ret, plist), proto, ev)
        sigs[a] = (ret, plist)
        n += len(changed)
    print('synth: %d types precises par les en-tetes Katana (docs/77 R9)' % n, file=sys.stderr)


def mangled_precision(out):
    """Phase 17 (docs/77 R14): the C++ decoration of an SHC library name (`_read_dp_ram__FUsUc`)
    declares the scalar type of every parameter. When it has the shape of the flow's prototype
    (integer words, `this` of a member included, floats), a parameter the flow left at `int` /
    `s32` / `u32` takes the declared narrow / unsigned type, and an `int` / `void *` the declared
    pointer to a scalar (`u8 *`, `char *`...). Types the flow narrowed itself are kept."""
    import sdk_api
    n = 0
    for a in sorted(out):
        res, proto, ev = out[a]
        if not res or '__' not in funcs[a]['name']:
            continue
        d = sdk_api.demangle(funcs[a]['name'])
        if d is None:
            continue
        cls, dps = d
        dints = ([('ptr', ('class', cls))] if cls else []) + \
            [t for t in dps if t not in (('scalar', 'f32'), ('scalar', 'f64'))]
        dfl = [t for t in dps if t in (('scalar', 'f32'), ('scalar', 'f64'))]
        ret, plist = res
        fi_ = [j for j, p in enumerate(plist) if p[0] not in ('f32', 'f64')]
        ff_ = [j for j, p in enumerate(plist) if p[0] in ('f32', 'f64')]
        if len(dints) != len(fi_) or len(dfl) != len(ff_):
            continue
        plist = list(plist)
        changed = []
        for t, j in zip(dints, fi_):
            ft, nm = plist[j]
            new = None
            jj = fi_.index(j)
            lab = 'r%d' % (4 + jj) if jj < 4 else 'pile +0x%X' % (4 * (jj - 4))
            unsigned_only = any(e.startswith('%s %s: ' % (lab, ft)) and ('docs/77 R11' in e or 'docs/77 R13' in e)
                                for e in ev)
            if t[0] == 'scalar' and t[1] in ('s8', 'u8', 's16', 'u16', 'char', 'u32') and ft in ('int', 's32', 'u32'):
                new = t[1]
            elif t[0] == 'scalar' and unsigned_only and NARROW_W.get(t[1]) == NARROW_W.get(ft):
                new = t[1]      # width read at the call sites / in the stack word: the sign was not
            elif t[0] == 'ptr' and t[1][0] == 'scalar' and t[1][1] in ('s8', 'u8', 's16', 'u16', 'char', 'u32', 's32', 'int') \
                    and ft in ('int', 'void *'):
                new = '%s *' % ('s32' if t[1][1] == 'int' else t[1][1])
            if new and new != ft:
                plist[j] = (new, nm)
                changed.append('arg%d %s->%s' % (fi_.index(j) + 1, ft, new))
        if not changed:
            continue
        name = proto.split('(', 1)[0].split()[-1]
        proto = '%s %s(%s)' % (ret, name, ' | '.join('%s %s' % p for p in plist) if plist else 'void')
        ev = list(ev) + ['types declares par le nom decore %s: %s (docs/77 R14)' % (funcs[a]['name'], ', '.join(changed))]
        out[a] = ((ret, plist), proto, ev)
        sigs[a] = (ret, plist)
        n += len(changed)
    print('synth: %d types precises par les noms decores (docs/77 R14)' % n, file=sys.stderr)


def main():
    order = sorted(funcs)
    # phase 22 (docs/99): reference pass without the rules R23-R25. A Katana header prototype keeps
    # its priority over a flow prototype that only these rules make possible (directly, or through
    # the types they give to callees): the header names and types its parameters
    sigs0 = dict(sigs)
    P22[0] = False
    P23[0] = False
    P24[0] = False
    P29[0] = False
    P32[0] = False
    P34[0] = False
    P38[0] = False
    P40[0] = False
    P41[0] = False
    ref_ok = set()
    for it in range(3):
        newsigs = {}
        _slot_family_cache.clear()      # phase 23: the families' verdicts depend on sigs (R27)
        R30_HIT.clear()
        R27_HIT.clear()
        for a in order:
            res, proto, ev = synth(a)
            if res:
                newsigs[a] = res
        sigs.update(newsigs)
    ref_ok = set(newsigs)
    sigs.clear()
    sigs.update(sigs0)
    UNTYPED.clear()
    INTERIOR.clear()
    P22[0] = True
    P23[0] = True
    P24[0] = True
    P29[0] = True
    P32[0] = True
    P34[0] = True
    P38[0] = True
    P40[0] = True
    P41[0] = True
    global REF_OK
    REF_OK = ref_ok
    # the header prototypes that keep their priority are known before the passes: callers see them
    # (buLoadFile_wrap 8C010240 relays its r4 to buLoadFile(s32 drive))
    import katana_headers
    if katana_headers.prototypes():
        for a in order:
            if 0x8C34D000 <= a < 0x8C420000 and a not in existing and a not in ref_ok:
                h = header_one(a)
                if h is not None:
                    HDR_FIRST[a] = h
                    sigs[a] = h[0]
    out = {}
    for it in range(NPASS_MAX[0]):
        newsigs = {}
        _slot_family_cache.clear()
        R30_HIT.clear()
        R27_HIT.clear()
        Z4_HIT.clear()
        for a in order:
            res, proto, ev = synth(a)
            out[a] = (res, proto, ev)
            if res:
                newsigs[a] = res
        nchg = sum(1 for a, s in newsigs.items() if sigs.get(a) != s)
        print('synth: passe %d: %d prototypes nouveaux ou changes' % (it + 1, nchg), file=sys.stderr)
        for a, s in newsigs.items():
            sigs[a] = s
        if P41[0] and it + 1 >= NPASS[0] and nchg and it + 1 < NPASS_MAX[0]:
            continue
        if it + 1 >= NPASS[0]:
            break
    # phase 11 (US3, docs/48): prototypes of the Katana SDK R10.1 headers (out of the repository)
    # for the SDK functions left without a prototype
    hdr = header_prototypes(out)
    header_precision(out)
    mangled_precision(out)
    # phase 8 (US4): void * parameters / returns -> T * (tools/signatures/pointers.py)
    import pointers
    ref = pointers.Refiner(sys.modules[__name__])
    typed, conflicts = ref.run(out)
    with open(os.path.join(BUILD, 'pointers.csv'), 'w') as fp:
        wp = csv.writer(fp)
        wp.writerow(['address', 'name', 'what', 'verdict'])
        for (a, k) in sorted(set(typed) | set(conflicts), key=lambda x: (x[0], str(x[1]))):
            wp.writerow(['%08X' % a, funcs[a]['name'], 'r%d' % k if k != 'ret' else 'ret',
                         typed[(a, k)] + ' *' if (a, k) in typed else 'void * (%s)' % conflicts[(a, k)]])
    fo = open(os.path.join(BUILD, 'candidates.csv'), 'w')
    w = csv.writer(fo)
    w.writerow(['address', 'name', 'source', 'sites', 'kept', 'proto_or_reason', 'evidence'])
    stats = collections.Counter()
    for a in order:
        res, proto, ev = out[a]
        r = funcs[a]
        if (r['name'].startswith('FUN_') and a not in ref.proof_added and not res) or a in existing:
            continue
        stats[(bool(res), proto if not res else 'ok')] += 1
        if res and (VEC3.get(a) or STRUCT8.get(a)):
            # phase 40 (docs/141 AA3): the structures passed by value on the stack, after the integer
            # parameters (their place in the C list is not in the bytes; same order as the proofs
            # of TObjNpcTown.cpp, which put them after the pointer and before the float)
            head, body = proto[:-1].split('(', 1)
            ps_ = [] if body == 'void' else body.split(' | ')
            ni_ = len([p_ for p_ in res[1] if p_[0] not in ('f32', 'f64')])
            vs_ = ['NjsPoint3 vec%d' % (j + 1) for j in range(VEC3.get(a, 0))]
            if STRUCT8.get(a):
                # phase 41 (docs/143 AB1): the 8-byte structure, same place (TItemEffHeaven.cpp:
                # receive_attack(void *attacker, long sphere, Attack a))
                vs_.append('%s %s' % (STRUCT8[a], STRUCT8[a][0].lower() + STRUCT8[a][1:]))
            proto = '%s(%s)' % (head, ' | '.join(ps_[:ni_] + vs_ + ps_[ni_:]))
        w.writerow(['%08X' % a, r['name'], r['source'], len(sites.get(a, [])), int(bool(res)), proto, '; '.join(ev)])
    fo.close()
    for k, v in sorted(stats.items(), key=lambda kv: (-kv[1], str(kv[0])))[:40]:
        print('  %5d %s' % (v, k[1] if not k[0] else 'retenues'), file=sys.stderr)


if __name__ == '__main__':
    main()
