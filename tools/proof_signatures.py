#!/usr/bin/env python3
"""Prototypes established by the byte-identical recompilations -> symbols/proof-signatures.csv
(phase 10 US4, docs/43-proof-feedback.md).

Every source of tests/mwshc/ (except the xfail_*.cpp counter-proofs) compiled by mwshc 2.4 is
byte-identical to the image for each function tagged `// @addr ADDR symbol`
(tools/run_proofs.sh). This tool reads, without compiling, the C++ prototypes of those sources:

  def   the definition that follows an `// @addr` tag (the callee itself is proved): the types of
        the parameters it reads are proved (a `short` parameter is extended by the callee,
        docs/45 P2.4), its return value too (r0/fr0 written or not);
  decl  the declaration of a function called by a proved function and tied to an address by
        `// @sym ADDR name` (call site proved): the arguments passed (registers and stack words)
        are proved, their narrow types only through the caller's extensions (docs/45 P2.4).

Output: symbols/proof-signatures.csv, same columns as symbols/signatures.csv
(address,name,signature,provenance,confidence,note); provenance `proof`; confidence `certain` for
`def`, `probable` for `decl` (an argument computed by the caller does not prove the declared
type). Types are those of the proof normalised to the base.h vocabulary (s8/u8/s16/u16/int/u32/
f32/f64); pointer types keep the name used by the proof (`TObject *`, `Vec3 *`): tools/gen_types.py
resolves them against the types of symbols/types/ and the existing signature at merge time.
The name column is the proof's own name (export independent); gen_types.py replaces it by the
current name of the function at that address.

The note starts with machine-readable fields used by gen_types.py:
  `def` or `decl`; `lus=1/3` (1-based positions of the parameters read by the definition, `this`
  included; `-` if none; for `decl` every position is "passed"); `triviale` for an empty body or a
  body that only returns a constant (generated families: the bytes say nothing of the parameters);
  then the proof file and the source prototype.

Rows that cannot be read (macro-generated definitions, operators, function pointers in the
prototype) are counted and skipped. Deterministic, sorted by address.

Usage: tools/proof_signatures.py            write symbols/proof-signatures.csv, print stats
       tools/proof_signatures.py --check    exit 1 if the file on disk differs
"""
import collections
import csv
import glob
import io
import os
import re
import sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
TESTS = os.path.join(ROOT, 'tests', 'mwshc')
OUT = os.path.join(ROOT, 'symbols', 'proof-signatures.csv')
HEADER = 'address,name,signature,provenance,confidence,note'

SCALARS = [
    # (words of the C type, sorted) -> base.h vocabulary
    (('char', 'unsigned'), 'u8'), (('char', 'signed'), 's8'), (('char',), 's8'),
    (('short', 'unsigned'), 'u16'), (('int', 'short', 'unsigned'), 'u16'),
    (('short',), 's16'), (('short', 'signed'), 's16'), (('int', 'short'), 's16'),
    (('long', 'unsigned'), 'u32'), (('int', 'unsigned'), 'u32'), (('unsigned',), 'u32'),
    (('int', 'long', 'unsigned'), 'u32'),
    (('long',), 'int'), (('int',), 'int'), (('long', 'signed'), 'int'), (('int', 'signed'), 'int'),
    (('signed',), 'int'), (('int', 'long'), 'int'),
    (('float',), 'f32'), (('double',), 'f64'), (('bool',), 'u8'), (('void',), 'void'),
    (('long', 'long'), 's64'), (('long', 'long', 'unsigned'), 'u64'),
]
SCALAR = {tuple(sorted(k)): v for k, v in SCALARS}
QUALIFIERS = {'const', 'volatile', 'struct', 'class', 'union', 'enum', 'register', 'static',
              'inline', 'extern', 'virtual'}
ADDR_RE = re.compile(r'^\s*// @addr ([0-9A-F]{8}) (\S+)')
SYM_RE = re.compile(r'^\s*// @sym ([0-9A-F]{8}) (\S+)')
IDENT = re.compile(r'[A-Za-z_]\w*')


_ROM = {}


def rom_u32(a):
    """Word of build/baserom.bin at address a (0 when outside the image)."""
    if 'b' not in _ROM:
        _ROM['b'] = open(os.path.join(ROOT, 'build', 'baserom.bin'), 'rb').read()
    b, o = _ROM['b'], a - 0x8C000000
    return int.from_bytes(b[o:o + 4], 'little') if 0 <= o <= len(b) - 4 else 0


def strip_comments(text):
    text = re.sub(r'/\*.*?\*/', ' ', text, flags=re.S)
    return re.sub(r'//[^\n]*', '', text)


def scalar_or_ptr(ctype):
    """C type text -> (normalised type, is_pointer) or None when not readable."""
    t = ctype.replace('&', '*')
    if '(' in t or '[' in t:
        if re.search(r'\(\s*\*', t) or '[' in t:
            return 'void *', True        # function pointer or array parameter
        return None
    stars = t.count('*')
    words = [w for w in IDENT.findall(t) if w not in QUALIFIERS]
    if not words:
        return None
    key = tuple(sorted(words))
    if stars == 0:
        if key in SCALAR:
            return SCALAR[key], False
        return None                       # struct passed by value / unknown typedef
    if key == ('char',):
        return 'char ' + '*' * stars, True    # strings keep the `char *` of the other generators
    if key in SCALAR:
        base = SCALAR[key]
        if base == 'void':
            return 'void ' + '*' * stars, True
        return base + ' ' + '*' * stars, True
    if len(words) != 1:
        return None
    return words[0] + ' ' + '*' * stars, True


def split_top(s, sep=','):
    out, cur, depth = [], '', 0
    for c in s:
        if c in '([<':
            depth += 1
        elif c in ')]>':
            depth -= 1
        if c == sep and depth == 0:
            out.append(cur)
            cur = ''
        else:
            cur += c
    if cur.strip():
        out.append(cur)
    return out


def parse_param(p):
    """'unsigned short id' -> (type, name or None, is_pointer); None if unreadable."""
    p = p.split('=')[0].strip()
    if p in ('', 'void'):
        return 'VOID'
    if p == '...':
        return ('...', None, False)
    m = re.search(r'\(\s*\*\s*(\w*)\s*\)', p)       # function pointer
    if m:
        return ('void *', m.group(1) or None, True)
    m = re.match(r'^(.*?)(\w+)\s*(\[[^\]]*\])?\s*$', p)
    name = None
    tpart = p
    if m:
        cand = m.group(2)
        before = m.group(1).strip()
        if before and cand not in QUALIFIERS and not (before.endswith('unsigned') and cand in (
                'char', 'short', 'int', 'long')) and cand not in ('char', 'short', 'int', 'long',
                                                                 'float', 'double', 'unsigned',
                                                                 'signed', 'bool'):
            name = cand
            tpart = before + (' *' if m.group(3) else '')
    r = scalar_or_ptr(tpart)
    if r is None:
        return None
    return (r[0], name, r[1])


def parse_header(header):
    """'void TSwitch::f(unsigned short id)' -> dict or None."""
    h = re.sub(r'\bextern\s+"C"', ' ', header)
    h = ' '.join(h.split())
    # the parameter list is the first top-level parenthesis after the declarator name
    m = re.match(r'^(.*?)((?:\w+::)*~?\w+)\s*\(', h)
    if not m:
        return None
    ret_txt, qname = m.group(1).strip(), m.group(2)
    if 'operator' in qname or 'operator' in ret_txt:
        return None
    start = m.end() - 1
    depth, end = 0, None
    for i in range(start, len(h)):
        if h[i] == '(':
            depth += 1
        elif h[i] == ')':
            depth -= 1
            if depth == 0:
                end = i
                break
    if end is None:
        return None
    params_txt = h[start + 1:end]
    tail = h[end + 1:]
    parts = qname.split('::')
    cls = parts[-2] if len(parts) >= 2 else None
    fname = parts[-1]
    kind = 'func'
    if cls and fname == cls:
        kind = 'ctor'
    elif cls and fname == '~' + cls:
        kind = 'dtor'
    elif cls:
        kind = 'method'
    params = []
    for p in split_top(params_txt):
        r = parse_param(p)
        if r is None:
            return None
        if r == 'VOID':
            continue
        params.append(r)
    if kind in ('ctor', 'dtor'):
        ret = (cls + ' *', True)
    else:
        words = [w for w in IDENT.findall(ret_txt) if w not in QUALIFIERS]
        if not ret_txt or not words:
            return None
        r = scalar_or_ptr(ret_txt)
        if r is None:
            return None
        ret = r
    return {'cls': cls, 'name': fname, 'kind': kind, 'params': params, 'ret': ret[0],
            'const': ' const' in tail.split('{')[0].split(':')[0]}


def class_body(text, cls):
    """Body of `class cls ... {` in text, or None."""
    m = re.search(r'\b(?:class|struct)\s+%s\b[^;{]*\{' % re.escape(cls), text)
    if not m:
        return None
    depth, i = 1, m.end()
    while i < len(text) and depth:
        if text[i] == '{':
            depth += 1
        elif text[i] == '}':
            depth -= 1
        i += 1
    return text[m.end():i - 1]


def class_members(texts, cls, seen=None):
    """Identifiers declared in the body of `cls` and of its bases (searched in `texts`, in order),
    or None when a body is missing (members unknown). Over-approximation: every identifier of the
    class bodies (types included), which can only make `this` look read (phase 12, docs/56)."""
    seen = set() if seen is None else seen
    if cls in seen:
        return set()
    seen.add(cls)
    for text in texts:
        m = re.search(r'\b(?:class|struct)\s+%s\b([^;{]*)\{' % re.escape(cls), text)
        if m:
            break
    else:
        return None
    body = class_body(text[m.start():], cls) or ''
    # drop the inline bodies, then keep the declarator of each member declaration
    flat, depth = [], 0
    for c in body:
        if c == '{':
            depth += 1
            if depth == 1:
                flat.append(';')
        elif c == '}':
            depth -= 1
        elif depth == 0:
            flat.append(c)
    out = set()
    for decl in ''.join(flat).split(';'):
        decl = re.sub(r'\b(?:public|private|protected)\s*:', ' ', decl)
        if '(' in decl:
            m2 = re.search(r'(~?\w+)\s*\(', decl)
            if m2:
                out.add(m2.group(1))
            continue
        for part in split_top(decl):
            ids = IDENT.findall(re.split(r'[\[=:]', part)[0])
            if ids:
                out.add(ids[-1])
    for base in re.findall(r'(?:public|private|protected)?\s*(\w+)\s*(?:,|$)', m.group(1).split(':', 1)[1]
                           if ':' in m.group(1) else ''):
        if base in ('public', 'private', 'protected', 'virtual'):
            continue
        sub = class_members(texts, base, seen)
        if sub is None:
            return None
        out |= sub
    return out


def is_virtual(texts, cls, name, seen=None):
    """Is `name` declared `virtual` in `cls` or one of its bases (None when a body is missing)?"""
    seen = set() if seen is None else seen
    if cls in seen:
        return False
    seen.add(cls)
    for text in texts:
        m = re.search(r'\b(?:class|struct)\s+%s\b([^;{]*)\{' % re.escape(cls), text)
        if m:
            break
    else:
        return None
    body = class_body(text[m.start():], cls) or ''
    if re.search(r'\bvirtual\b[^;{}]*\b%s\s*\(' % re.escape(name), body):
        return True
    bases = m.group(1).split(':', 1)[1] if ':' in m.group(1) else ''
    for base in IDENT.findall(bases):
        if base in ('public', 'private', 'protected', 'virtual'):
            continue
        v = is_virtual(texts, base, name, seen)
        if v is not False:
            return v
    return False


_SLOTS = {}


def vtable_slot_targets():
    """Addresses held by a slot of a vtable of symbols/vtables.csv (read on the image)."""
    if 'v' not in _SLOTS:
        out = set()
        with open(os.path.join(ROOT, 'symbols', 'vtables.csv')) as f:
            for r in csv.DictReader(f):
                v = int(r['vtable'], 16)
                for i in range(int(r['n_methods'])):
                    out.add(rom_u32(v + 8 + 4 * i))
        _SLOTS['v'] = out
    return _SLOTS['v']


def this_read(body, head, cls, texts):
    """Does a method body read `this`? Yes when it names `this` or a member of its class (bases
    included; a name after `->` or `.` belongs to another object). Unknown class body: yes.
    docs/45 P2.9: a method whose `this` is never read compiles like a free function
    (TWindowMeseta::get_meseta 8C1BD5A4, docs/49 contradiction 5)."""
    own = re.sub(r'(->|\.)\s*[A-Za-z_]\w*', ' ', body + ' ' + (head.split(')', 1)[-1] if ')' in head else ''))
    words = set(IDENT.findall(own))
    if 'this' in words:
        return True
    members = class_members(texts, cls)
    if members is None:
        return True
    return bool(words & members)


def class_statics(text):
    """{(class, method)} declared `static` inside a class body of this text."""
    out = set()
    for m in re.finditer(r'\b(?:class|struct)\s+(\w+)[^;{]*\{', text):
        cls = m.group(1)
        depth, i = 1, m.end()
        while i < len(text) and depth:
            if text[i] == '{':
                depth += 1
            elif text[i] == '}':
                depth -= 1
            i += 1
        body = text[m.end():i]
        for s in re.finditer(r'\bstatic\b[^;{]*?\b(\w+)\s*\(', body):
            out.add((cls, s.group(1)))
    return out


def body_after(text, pos):
    """Body text of the definition whose '{' is at pos."""
    depth, i = 0, pos
    while i < len(text):
        if text[i] == '{':
            depth += 1
        elif text[i] == '}':
            depth -= 1
            if depth == 0:
                return text[pos + 1:i]
        i += 1
    return text[pos + 1:]


def trivial(body):
    b = ' '.join(strip_comments(body).split())
    return b == '' or re.fullmatch(r'return\s+-?(0x[0-9A-Fa-f]+|\d+)[uUlL]*\s*;', b) is not None


def render_sig(name, info, this_type):
    params = []
    if this_type:
        params.append('%s this' % this_type)
    for i, (t, pname, isptr) in enumerate(info['params']):
        if t == '...':
            params.append('...')
            continue
        params.append('%s %s' % (t, pname or 'arg%d' % (len(params) + 1)))
    if info['kind'] == 'dtor':
        params.append('s16 flags')
    sep = ' * ' if info['ret'].endswith('*') else ' '
    ret = info['ret'][:-1].rstrip() + ' *' if info['ret'].endswith('*') else info['ret']
    return '%s %s(%s)' % (ret, name, ' | '.join(params) if params else 'void')


def sources():
    files = sorted(glob.glob(os.path.join(TESTS, '*.cpp')) + glob.glob(os.path.join(TESTS, 'units', '*.cpp')))
    return [f for f in files if not os.path.basename(f).startswith('xfail')]


def headers_text():
    return '\n'.join(open(f).read() for f in sorted(glob.glob(os.path.join(TESTS, 'include', '*.h'))))


def macros_of(text):
    """Function-like macros {name: (params, body)} of a text (backslash continuations joined)."""
    out = {}
    joined = re.sub(r'\\\n', ' ', text)
    for m in re.finditer(r'^\s*#define\s+(\w+)\(([^)]*)\)(.*)$', joined, flags=re.M):
        out[m.group(1)] = ([x.strip() for x in m.group(2).split(',') if x.strip()], m.group(3))
    return out


def this_macros_of(text):
    """Object-like macros whose body names `this` (`#define PL (((PartsView *)this)->list)`,
    phase 66 TWindowSubStatusDisp): naming one in a method body reads `this`."""
    joined = re.sub(r'\\\n', ' ', text)
    return {m.group(1) for m in re.finditer(r'^\s*#define\s+(\w+)(?!\()\s(.*)$', joined, flags=re.M)
            if 'this' in IDENT.findall(m.group(2))}


def expand(text, macros):
    """Expand the function-like macro call that opens `text` (one level, enough for the proofs)."""
    m = re.match(r'\s*(\w+)\s*\(', text)
    if not m or m.group(1) not in macros:
        return text
    params, body = macros[m.group(1)]
    depth, i = 0, m.end() - 1
    while i < len(text):
        if text[i] == '(':
            depth += 1
        elif text[i] == ')':
            depth -= 1
            if depth == 0:
                break
        i += 1
    args = [x.strip() for x in split_top(text[m.end():i])]
    for pname, val in zip(params, args):
        # `#x` stringizes, but not the `##x` of a token paste (`v##n`, phase 77)
        body = re.sub(r'(?<!#)#(?!#)\s*\b%s\b' % pname, '"%s"' % val, body)
        body = re.sub(r'\b%s\b' % pname, val, body)
    return body.replace('##', '') + text[i + 1:]


def expand_all(text, macros):
    """Expand every macro call of text, nested ones included (macro-generated classes)."""
    if not macros:
        return text
    pat = re.compile(r'\b(%s)\s*\(' % '|'.join(sorted(map(re.escape, macros))))
    for _ in range(6):
        m = pat.search(text)
        if not m:
            break
        out, pos = [], 0
        while m:
            out.append(text[pos:m.start()])
            exp = expand(text[m.start():], macros)
            # expand() returns expansion + remaining text: split back
            rest_len = len(text) - m.start()
            consumed = _call_len(text, m)
            out.append(exp[:len(exp) - (rest_len - consumed)])
            pos = m.start() + consumed
            m = pat.search(text, pos)
        out.append(text[pos:])
        text = ''.join(out)
    return text


def _call_len(text, m):
    depth, i = 0, m.end() - 1
    while i < len(text):
        if text[i] == '(':
            depth += 1
        elif text[i] == ')':
            depth -= 1
            if depth == 0:
                return i + 1 - m.start()
        i += 1
    return len(text) - m.start()


def first_definition(text):
    """(header, body, skipped class text) of the first function definition of text, or None.
    Class definitions met before it (macro-generated classes) are skipped and returned."""
    i, depth, start, skipped = 0, 0, 0, ''
    while i < len(text):
        c = text[i]
        if c == '(':
            depth += 1
        elif c == ')':
            depth -= 1
        elif depth == 0 and c == ';':
            if text[start:i].strip():
                return None           # a declaration comes first: no definition here
            start = i + 1
        elif depth == 0 and c == '{':
            head = text[start:i]
            body = body_after(text, i)
            end = i + 1 + len(body) + 1
            if re.match(r'\s*(class|struct|union)\b', head) and '(' not in head.split(':')[0]:
                skipped += head + '{' + body + '}'
                j = text.find(';', end)
                start = i = (j + 1 if j >= 0 else end)
                continue
            return head, body, skipped
        i += 1
    return None


def collect():
    defs, decls = {}, {}
    stats = {'addr': 0, 'def': 0, 'nodef': 0, 'unreadable': 0, 'decl': 0}
    unreadable = []
    hdr = headers_text()
    hdr_clean = strip_comments(hdr)
    statics_h = class_statics(hdr_clean)
    macros_h = macros_of(hdr)
    # declarations of the shared headers, tied by @sym
    decl_sources = [(os.path.join('tests', 'mwshc', 'include', os.path.basename(f)), open(f).read())
                    for f in sorted(glob.glob(os.path.join(TESTS, 'include', '*.h')))]
    for fn in sources():
        rel = os.path.relpath(fn, ROOT)
        text = open(fn).read()
        decl_sources.append((rel, text))
        macros = dict(macros_h)
        macros.update(macros_of(text))
        this_macros = this_macros_of(text)
        clean_x = expand_all(strip_comments(text), macros)
        statics = statics_h | class_statics(clean_x)
        lines = text.split('\n')
        offsets = [0]
        for ln in lines:
            offsets.append(offsets[-1] + len(ln) + 1)
        for li, ln in enumerate(lines):
            m = ADDR_RE.match(ln)
            if not m:
                continue
            stats['addr'] += 1
            addr = m.group(1)
            rest = text[offsets[li + 1]:]
            nxt = rest.find('// @addr')
            if nxt >= 0:
                rest = rest[:nxt]
            rest = re.sub(r'^\s*#.*$', '', strip_comments(rest), flags=re.M)
            rest = expand_all(rest, macros)
            found = first_definition(rest)
            if found is None:
                stats['nodef'] += 1
                continue
            head, body, skipped = found
            info = parse_header(head)
            if info is None:
                stats['unreadable'] += 1
                unreadable.append('%s %s: %s' % (addr, rel, ' '.join(head.split())[:100]))
                continue
            info['static'] = (info['cls'], info['name']) in (statics | class_statics(skipped))
            info['trivial'] = trivial(body)
            used = []
            idx = 0
            # constructor initialiser list (`: TObject(parent)`) reads parameters too
            words = set(IDENT.findall(body)) | set(IDENT.findall(head.split(')', 1)[-1] if ')' in head else ''))
            if info['cls'] and not info['static']:
                idx += 1
                # `this` is read unless the body is empty or returns a constant, or names neither
                # `this` nor a member (docs/45 P2.9; phase 12, docs/56)
                if info['kind'] in ('ctor', 'dtor') or (
                        not info['trivial'] and (words & this_macros
                                                 or this_read(body, head, info['cls'], [clean_x, hdr_clean]))):
                    used.append(idx)
            for (t, pname, isptr) in info['params']:
                idx += 1
                if t != '...' and pname and pname in words:
                    used.append(idx)
            if info['kind'] == 'dtor':
                idx += 1
                used.append(idx)      # the hidden flag is tested (exts.w r5 ; cmp/pl), docs/45 P2.6
            info['used'] = used
            # an unread `this` of a non-virtual method: the function compiles like a free function
            # (docs/45 P2.9); gen_types.py then drops a lone `this` (phase 12, docs/56)
            info['this_unread'] = bool(info['cls'] and not info['static'] and info['kind'] == 'method'
                                       and not info['trivial'] and 1 not in used
                                       and is_virtual([clean_x, hdr_clean], info['cls'], info['name']) is False)
            info['file'] = rel
            info['src'] = ' '.join(head.split())
            stats['def'] += 1
            defs.setdefault(addr, []).append(info)
    # declarations tied to an address by @sym (callee of a proved call site). A declaration only
    # proves something when the function is called: a callback referenced by its address only
    # (`(void *)FUN_8c1c65c0`) is declared `()` without meaning.
    all_clean = '\n'.join(strip_comments(t) for _, t in decl_sources)
    pending = []
    for rel, text in decl_sources:
        syms = {}
        for ln in text.split('\n'):
            m = SYM_RE.match(ln)
            if m:
                syms.setdefault(m.group(2), m.group(1))
        if not syms:
            continue
        clean = strip_comments(text)
        for m in re.finditer(r'(?:^|[;{}\n])\s*((?:extern\s+"C"\s+)?[A-Za-z_][\w\s\*&:,~]*?\b(\w+)\s*\(([^;{}]*)\)\s*(?:const\s*)?;)',
                             clean):
            name = m.group(2)
            if name not in syms:
                continue
            info = parse_header(m.group(1)[:-1])
            if info is None or info['cls']:
                continue
            info['file'] = rel
            info['src'] = ' '.join(m.group(1).split())
            info['static'] = False
            info['trivial'] = False
            info['used'] = list(range(1, len(info['params']) + 1))
            pending.append((syms[name], name, info))
        # member functions tied by `@sym ADDR Class::name` (or Class::__ct): declaration inside the
        # class body of this text or of the shared headers
        for sname, addr in syms.items():
            if '::' not in sname:
                continue
            cls, meth = sname.rsplit('::', 1)
            if meth == '__dt':
                continue          # destructors: (this, s16 flags), known from the definitions
            body = class_body(clean, cls) or class_body(hdr_clean, cls)
            if body is None:
                continue
            mname = cls if meth == '__ct' else meth
            m2 = re.search(r'(?:^|[;{}:\n])\s*((?:static\s+|virtual\s+|inline\s+)*(?:[A-Za-z_][\w\s\*&]*?\s*)?'
                           r'\b%s\s*\(([^;{}]*)\)\s*(?:const\s*)?;)' % re.escape(mname), body)
            if not m2:
                continue
            decl = m2.group(1)[:-1]
            if meth == '__ct':
                decl = '%s::%s' % (cls, decl.strip())
            else:
                decl = re.sub(r'\b%s\s*\(' % re.escape(mname), '%s::%s(' % (cls, mname), decl, count=1)
            info = parse_header(decl)
            if info is None:
                continue
            info['static'] = bool(re.match(r'\s*static\b', m2.group(1)))
            info['file'] = rel
            info['src'] = ' '.join(m2.group(1).split())
            info['trivial'] = False
            n = len(info['params']) + (0 if info['static'] else 1)
            info['used'] = list(range(1, n + 1))
            pending.append((addr, ('new ' + cls) if meth == '__ct' else mname, info))
    # virtual slots declared `virtual R vNN(...)` in a class tied to its vtable (class named
    # vt8CXXXXXX, or `@sym ADDR __vt__<n>Class`): the slot is called through the vtable by a proved
    # function, the implementation of that vtable is the word at vtable + 8 + 4 * NN (docs/45 P4.12)
    vt_of = {}
    for rel, text in decl_sources:
        for m in re.finditer(r'// @sym ([0-9A-F]{8}) __vt__\d+(\w+)', text):
            vt_of.setdefault(m.group(2), int(m.group(1), 16))
    for rel, text in decl_sources:
        clean = strip_comments(text)
        for cm in re.finditer(r'\b(?:class|struct)\s+(\w+)[^;{]*\{', clean):
            cls = cm.group(1)
            vt = int(cls[2:], 16) if re.fullmatch(r'vt8C[0-9A-F]{6}', cls) else vt_of.get(cls)
            if vt is None:
                continue
            body = class_body(clean[cm.start():], cls) or ''
            for vm in re.finditer(r'\bvirtual\s+([^;{}()]*?)\b(v(\d+))\s*\(([^;{}]*)\)\s*(?:const\s*)?(?:=\s*0\s*)?;', body):
                slot = int(vm.group(3))
                impl = rom_u32(vt + 8 + 4 * slot)
                if not impl or not (0x8C010000 <= impl < 0x8C26C140):
                    continue
                info = parse_header('%s %s::%s(%s)' % (vm.group(1).strip(), cls, vm.group(2), vm.group(4)))
                if info is None or (not info['params'] and info['ret'] == 'void'):
                    continue      # `virtual void vNN();` places the next slots: it proves nothing
                info.update(static=False, trivial=False, file=rel,
                            src='slot %d de la vtable %08X: %s' % (slot, vt, ' '.join(vm.group(0).split())))
                info['used'] = list(range(1, len(info['params']) + 2))
                pending.append(('%08X' % impl, vm.group(2), info))
    ndecl = {}
    for addr, name, info in pending:
        ndecl[name] = ndecl.get(name, 0) + 1
    ndef = {}
    for infos in defs.values():
        for info in infos:
            ndef[info['name']] = ndef.get(info['name'], 0) + 1
    # call counts read once (phase 82: one regex per declaration over all sources took ~28 min)
    name_calls = collections.Counter(m.group(1) for m in re.finditer(r'\b(\w+)\s*\(', all_clean))
    ctor_calls = collections.Counter()
    for m in re.finditer(r'(?:\bnew\s+|[:,]\s*)(\w+)\s*\(', all_clean):
        ctor_calls[m.group(1)] += 1
    for addr, name, info in pending:
        if name.startswith('new '):
            # constructor: `new C(` or a base initialiser `: C(` / `, C(`
            cls = name[4:]
            calls = (ctor_calls[cls] if re.fullmatch(r'\w+', cls) else
                     len(re.findall(r'(?:\bnew\s+|[:,]\s*)%s\s*\(' % re.escape(cls), all_clean)))
            ndecl[name] = 0
        else:
            calls = (name_calls[name] if re.fullmatch(r'\w+', name) else
                     len(re.findall(r'\b%s\s*\(' % re.escape(name), all_clean))) - ndecl[name] - ndef.get(name, 0)
        if calls <= 0:
            stats['decl_uncalled'] = stats.get('decl_uncalled', 0) + 1
            continue
        decls.setdefault(addr, []).append(info)
        stats['decl'] += 1
    return defs, decls, stats, unreadable


def shape(t):
    return 'P' if t.endswith('*') else t


def sig_key(info):
    """Shape compared between sources: pointer types are all alike (their names differ between
    proof files: `void *`, `Vec3 *`, `Vec3f *`), scalar types must agree; integer and float
    parameters are compared apart (r4..r7 and fr4..fr11 are assigned independently, docs/45 P2.1)."""
    ints = tuple(shape(t) for t, n, p in info['params'] if t not in ('f32', 'f64'))
    flts = tuple(t for t, n, p in info['params'] if t in ('f32', 'f64'))
    return (ints, flts, shape(info['ret']), info['kind'], info['static'])


def build():
    defs, decls, stats, unreadable = collect()
    rows = []
    conflicts = []
    for addr in sorted(set(defs) | set(decls)):
        if addr in defs and not (all(c['trivial'] for c in defs[addr]) and addr in decls
                                 and all(not c['params'] for c in defs[addr])):
            cands = defs[addr]
            kind = 'def'
        else:
            # an empty definition `(void) {}` says nothing: the proved call sites are used instead
            cands = decls[addr]
            kind = 'decl'
        # several sources: the definition read the most often (families repeat a representative)
        keys = {}
        for c in cands:
            keys.setdefault(sig_key(c), []).append(c)
        if len(keys) > 1:
            # a non-trivial definition wins over a trivial one; otherwise most frequent, then first file
            # a call site proves a lower bound: among declarations, the longest one first
            best = sorted(keys.values(), key=lambda cs: (all(c['trivial'] for c in cs),
                                                         0 if kind == 'def' else -len(cs[0]['params']),
                                                         -len(cs), min(c['file'] for c in cs)))
            conflicts.append('%s %s: %s' % (addr, kind, ' / '.join(
                '%s (%s)' % (cs[0]['src'][:70], cs[0]['file']) for cs in best)))
            info = best[0][0]
        else:
            info = cands[0]
        this_type = None
        if info['cls'] and not info['static']:
            this_type = info['cls'] + ' *'
        name = (info['cls'] + '_' if info['cls'] else '') + info['name'].replace('~', 'dtor_')
        if info['kind'] == 'dtor':
            name = info['cls'] + '_dtor'
        elif info['kind'] == 'ctor':
            name = info['cls'] + '_ctor'
        sig = render_sig(name, info, this_type)
        used = '/'.join(str(u) for u in info['used']) or '-'
        flags = [kind, 'lus=' + used]
        if info['trivial']:
            flags.append('triviale')
        note = '%s; %s; source: %s' % ('; '.join(flags), info['file'],
                                       info['src'].replace(',', '/').replace('"', ''))
        if kind == 'def' and info.get('this_unread') and int(addr, 16) not in vtable_slot_targets():
            note += '; this-non-lu'
        conf = 'certain' if kind == 'def' else 'probable'
        rows.append((addr, name, sig, 'proof', conf, note))
    return rows, stats, unreadable, conflicts


def render(rows):
    out = io.StringIO()
    out.write(HEADER + '\n')
    for r in rows:
        assert all(',' not in x for x in r), r
        out.write(','.join(r) + '\n')
    return out.getvalue()


FAMILY_TAG = re.compile(r'[a-z]+\d+[a-z]?')
NAME_FIXES_HEADER = 'address,old_name,new_name,reason'
# global-name suffixes of an object's resources (globals.csv): <Class>_model, <Class>_texlist...
RES_SUFFIX = re.compile(r'_(model|models|texlist|tex|textures|texture|rel|pvm|motion|motions|anim|bml|data)$')
# manual rows (phase 15, docs/69): the proof ties the address to a role, not to a name
NAME_FIXES_MANUAL = [
    ('8C01BB78', 'LobbyPlayerData_ctor', 'tests/mwshc/sinit_TLobby.cpp (@sym 8C01BB78 LobbyPlayerData::__ct, '
     'MATCH du __sinit 8C28D3EC): constructeur hors ligne vide (rts seul) des 4 elements de game_lobby_players '
     '8C42D240 (LobbyPlayerData[4]); appele par __construct_array'),
    ('8C02CC68', 'entry14_ctor_clear', 'tests/mwshc/sinit_TObjPlayer_8C01E5C0.cpp (@sym 8C02CC68, MATCH du '
     '__sinit 8C28D430): constructeur des 12 elements de 20 octets du tableau 8C42D83C; ecrit 0 en +4 et 0.0 '
     'en +8/+0xC/+0x10 puis rend this; voisin de item_entry1C_ctor_clear 8C02CC60'),
    ('8C28E284', 'sinit_vmu_save_cipher', 'tests/mwshc/sinit_TAdVmuSaveCheck.cpp (@addr 8C28E284 __sinit, MATCH): '
     '__sinit de l unite TAdVmuSaveCheck (__sinit_table 8C28FB30[13]); construit l objet global '
     'PSOV2Encryption 8C4EC4F8 par jmp PSOV2Encryption_ctor 8C0380A0; le nom callgraph '
     'PSOV2Encryption_ctor_wrap passe devant sinit_save_data_cipher (speculative)'),
]


def name_fixes():
    """Names of unnamed functions (DEFAULT `FUN_` in symbols/functions.csv, no analysis name) read
    from the proofs (phase 15, docs/69 §1): rows address,old_name,new_name,reason for the main agent
    (merged into analysis-names.csv). Export independent: globals and callees are resolved by
    address (`g_XXXXXXXX`, `// @sym`) against symbols/globals.csv.
      A  resource release / load of one object: every global named <Class>_<resource> in globals.csv
         with one <Class> -> <Class>_release_assets / <Class>_load_assets;
      B  a proof name that is not a generated-family tag (`npcrel22_8C...`) -> that name;
      C  a family member whose body equals (globals and addresses masked) the body of a rule-B
         function named <stem>_<ADDR> -> <stem>_<its ADDR>."""
    def read_csv(p):
        with open(os.path.join(ROOT, p)) as f:
            return list(csv.DictReader(f))
    fns = {r['address']: r['name'] for r in read_csv('symbols/functions.csv')}
    named = {r['address'] for r in read_csv('symbols/analysis-names.csv')}
    gname = {r['address']: r['name'] for r in read_csv('symbols/globals.csv')}
    taken = set(fns.values()) | {r['name'] for r in read_csv('symbols/analysis-names.csv')}
    items = []      # (addr, proof name, body, file, syms)
    for fn in sources():
        rel = os.path.relpath(fn, ROOT)
        text = open(fn).read()
        syms = {}
        for ln in text.split('\n'):
            m = SYM_RE.match(ln)
            if m:
                syms[m.group(2).split('::')[0] if '::__' in m.group(2) else m.group(2)] = m.group(1)
        parts = re.split(r'^\s*// @addr ([0-9A-F]{8}) (\S+)[^\n]*$', text, flags=re.M)
        for i in range(1, len(parts) - 2, 3):
            addr, sym, rest = parts[i], parts[i + 1], parts[i + 2]
            found = first_definition(re.sub(r'^\s*#.*$', '', strip_comments(rest), flags=re.M))
            if found is None:
                continue
            items.append((addr, sym.lstrip('_'), found[1], rel, syms))

    def norm(body, syms):
        b = ' '.join(strip_comments(body).split())
        b = re.sub(r'\bg_[0-9A-F]{8}\b', 'G', b)
        b = re.sub(r'\b[a-z]+\d+[a-z]?_(8C[0-9A-F]{6})\b', 'F', b)
        for s in sorted(syms, key=len, reverse=True):
            b = re.sub(r'\b%s\b' % re.escape(s), 'S', b)
        return b

    def globals_of(body, syms):
        out = set()
        for m in re.finditer(r'\bg_([0-9A-F]{8})\b', body):
            out.add(m.group(1))
        for w in set(IDENT.findall(strip_comments(body))):
            a = syms.get(w)
            if a and a in gname:
                out.add(a)
        return out

    rows, stems = {}, {}
    for addr, name, body, rel, syms in items:
        stem = re.sub(r'_8C[0-9A-F]{6}$', '', name)
        if not FAMILY_TAG.fullmatch(stem) and not re.match(r'(FUN_|vt8C|LAB_)', name, re.I) and \
                re.search(r'_8C[0-9A-F]{6}$', name) and '__' not in name and not trivial(body):
            stems.setdefault(norm(body, syms), (stem, addr, rel))
    for addr, name, body, rel, syms in items:
        if not fns.get(addr, '').startswith('FUN_') or addr in named or addr in rows:
            continue
        stem = re.sub(r'_8C[0-9A-F]{6}$', '', name)
        new, why = None, None
        gl = globals_of(body, syms)
        b = ' '.join(strip_comments(body).split())
        assigns = re.findall(r'(?<![=!<>])=\s*([^;]+);', b)
        if gl and all(g in gname and gname[g].split('_')[0] not in ('g', 'DAT') for g in gl):
            prefixes = {RES_SUFFIX.sub('', gname[g]) for g in gl}
            if len(prefixes) == 1 and all(RES_SUFFIX.search(gname[g]) for g in gl):
                p = prefixes.pop()
                if assigns and all(a.strip() == '0' for a in assigns) or not assigns:
                    kind = 'release_assets'
                elif all(re.match(r'\w+\(', a.strip()) for a in assigns):
                    kind = 'load_assets'
                else:
                    kind = None
                if kind:
                    new = '%s_%s' % (p, kind)
                    why = 'regle A: %s des globales %s' % (
                        'liberation' if kind == 'release_assets' else 'chargement',
                        ' '.join('%s %s' % (g, gname[g]) for g in sorted(gl)))
        if new is None and not FAMILY_TAG.fullmatch(stem) and not re.match(r'(FUN_|vt8C|LAB_)', name, re.I):
            m = re.fullmatch(r'(\w+?)__(\d+)(\w+)', name)      # mangled member: name__<n>Class
            if m and len(m.group(3)) == int(m.group(2)):
                new, why = '%s_%s' % (m.group(3), m.group(1)), 'regle B: nom de la preuve (%s demangle)' % name
            elif '__' not in name:
                new, why = name, 'regle B: nom de la preuve'
        if new is None and FAMILY_TAG.fullmatch(stem):
            hit = stems.get(norm(body, syms))
            if hit:
                new = '%s_%s' % (hit[0], addr)
                why = 'regle C: corps identique (globales masquees) a %s %s_%s (%s)' % (
                    hit[1], hit[0], hit[1], hit[2])
        if new is None or new in taken:
            continue
        taken.add(new)
        rows[addr] = (addr, fns[addr], new, 'preuve mwshc %s (@addr %s %s; MATCH); %s' % (rel, addr, name, why))
    for addr, new, why in NAME_FIXES_MANUAL:
        if addr not in rows and new not in taken:
            rows[addr] = (addr, fns.get(addr, ''), new, why)
    out = io.StringIO()
    w = csv.writer(out, lineterminator='\n')
    w.writerow(NAME_FIXES_HEADER.split(','))
    for a in sorted(rows):
        w.writerow(rows[a])
    return out.getvalue(), len(rows)


def main():
    import proof_sources
    proof_sources.guard('proof_signatures', 'symbols/proof-signatures.csv')
    if '--name-fixes' in sys.argv[1:]:
        path = sys.argv[sys.argv.index('--name-fixes') + 1]
        text, n = name_fixes()
        with open(path, 'w') as f:
            f.write(text)
        print('proof_signatures --name-fixes: %d propositions -> %s' % (n, path))
        return 0
    check = '--check' in sys.argv[1:]
    rows, stats, unreadable, conflicts = build()
    text = render(rows)
    nd = sum(1 for r in rows if r[5].startswith('def'))
    print('proof_signatures: %d etiquettes @addr, %d definitions lues, %d sans definition '
          '(bibliotheque), %d illisibles; %d declarations @sym' %
          (stats['addr'], stats['def'], stats['nodef'], stats['unreadable'], stats['decl']))
    print('proof_signatures: %d declarations jamais appelees ignorees (callbacks references par adresse)'
          % stats.get('decl_uncalled', 0))
    print('proof_signatures: %d lignes (%d def, %d decl), %d conflits entre sources' %
          (len(rows), nd, len(rows) - nd, len(conflicts)))
    if '-v' in sys.argv[1:]:
        for u in unreadable:
            print('  illisible', u)
        for c in conflicts:
            print('  conflit', c)
    if check:
        same = os.path.exists(OUT) and open(OUT).read() == text
        print('proof_signatures --check:', 'identique' if same else 'DIFFERENT')
        return 0 if same else 1
    with open(OUT, 'w') as f:
        f.write(text)
    return 0


if __name__ == '__main__':
    sys.exit(main())
