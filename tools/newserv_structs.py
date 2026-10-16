#!/usr/bin/env python3
"""Minimal parser for the packed protocol structs of newserv (C++ headers).

Only the subset of C++ used by newserv's protocol headers is understood:
  - `struct Name [: Base] { fields... } __packed_ws__(Name, SIZE);` (and __packed_ws_be__ / packed)
  - `template <bool BE, TextEncoding Enc, size_t N...> struct ...` + `using Alias = T<args>;`
  - field types: (u)intN_t, le_*, be_*, U16T<BE>..., parray<T, N>, pstring<Enc, N>, other structs,
    anonymous unions, nested structs.
Methods, constructors, operators, static members and enums are skipped.

Every struct gets a computed packed size. A struct is "verified" when that size equals the size
newserv asserts with __packed_ws__ (static_assert in newserv). Anything that cannot be resolved
(std:: types, big-endian fields, bit fields...) makes the struct unusable (reason recorded).

Used by tools/gen_command_types.py. No third-party dependency.
"""
import re

PRIM = {
    'uint8_t': ('u8', 1), 'int8_t': ('s8', 1), 'char': ('char', 1), 'bool': ('u8', 1),
    'uint16_t': ('u16', 2), 'int16_t': ('s16', 2), 'uint32_t': ('u32', 4), 'int32_t': ('s32', 4),
    'uint64_t': ('u64', 8), 'int64_t': ('s64', 8), 'float': ('f32', 4), 'double': ('f64', 8),
    'le_uint16_t': ('u16', 2), 'le_int16_t': ('s16', 2), 'le_uint32_t': ('u32', 4),
    'le_int32_t': ('s32', 4), 'le_uint64_t': ('u64', 8), 'le_int64_t': ('s64', 8),
    'le_float': ('f32', 4), 'le_double': ('f64', 8),
}
BE_PRIM = {'be_uint16_t', 'be_int16_t', 'be_uint32_t', 'be_int32_t', 'be_uint64_t', 'be_int64_t',
           'be_float', 'be_double'}
ENDIAN_T = {'U16T': ('u16', 2), 'S16T': ('s16', 2), 'U32T': ('u32', 4), 'S32T': ('s32', 4),
            'F32T': ('f32', 4), 'U64T': ('u64', 8), 'S64T': ('s64', 8)}
WIDE_ENC = {'UTF16', 'UTF16_ALWAYS_MARKED', 'CHALLENGE16'}

TOKEN_RE = re.compile(r'\s+|(?P<tok>0[xX][0-9A-Fa-f]+|\d+\.\d*f?|\d+[uUlL]*|[A-Za-z_][A-Za-z0-9_]*'
                      r'|::|->|<=|>=|==|!=|&&|\|\||<<|>>|[{}()\[\]<>;:,=*&+\-/%!?.~|^#"\'])')


class Unresolved(Exception):
    pass


def strip_comments(text):
    """Remove comments and preprocessor lines, keeping newlines (line numbers stay valid)."""
    out = []
    i, n = 0, len(text)
    while i < n:
        c = text[i]
        if text.startswith('//', i):
            j = text.find('\n', i)
            i = n if j < 0 else j
        elif text.startswith('/*', i):
            j = text.find('*/', i + 2)
            seg = text[i:j + 2]
            out.append('\n' * seg.count('\n'))
            i = j + 2
        elif c == '"':
            j = i + 1
            while j < n and text[j] != '"':
                j += 2 if text[j] == '\\' else 1
            out.append('""')
            i = j + 1
        elif c == "'":
            j = i + 1
            while j < n and text[j] != "'":
                j += 2 if text[j] == '\\' else 1
            out.append("' '")
            i = j + 1
        elif c == '#' and (i == 0 or text[i - 1] == '\n'):
            # preprocessor line (with continuations)
            j = i
            while True:
                k = text.find('\n', j)
                if k < 0:
                    k = n
                    break
                if text[k - 1] == '\\':
                    j = k + 1
                    out.append('\n')
                    continue
                break
            i = k
        else:
            out.append(c)
            i += 1
    return ''.join(out)


def tokenize(text):
    toks = []
    line = 1
    pos = 0
    for m in TOKEN_RE.finditer(text):
        if m.start() != pos:
            raise ValueError('tokenizer gap at line %d: %r' % (line, text[pos:m.start()][:20]))
        pos = m.end()
        t = m.group('tok')
        if t is not None:
            toks.append((t, line))
        line += m.group(0).count('\n')
    return toks


def match_close(toks, i, open_t, close_t):
    """toks[i] is open_t; return index of matching close_t."""
    depth = 0
    for j in range(i, len(toks)):
        t = toks[j][0]
        if t == open_t:
            depth += 1
        elif t == close_t:
            depth -= 1
            if depth == 0:
                return j
    raise ValueError('unbalanced %s at line %d' % (open_t, toks[i][1]))


def match_angle(toks, i):
    """toks[i] == '<' in a template context; return index of matching '>' (parentheses are opaque)."""
    depth = 0
    paren = 0
    for j in range(i, len(toks)):
        t = toks[j][0]
        if t == '(':
            paren += 1
        elif t == ')':
            paren -= 1
        elif paren:
            continue
        elif t == '<':
            depth += 1
        elif t == '>':
            depth -= 1
            if depth == 0:
                return j
        elif t == '>>':
            depth -= 2
            if depth <= 0:
                return j
    raise ValueError('unbalanced < at line %d' % toks[i][1])


def split_top(toks, sep=','):
    """Split a token list on sep at depth 0 of (), [], {}, and <> outside parentheses."""
    parts, cur, depth, paren = [], [], 0, 0
    for t in toks:
        v = t[0]
        if v in ('(', '[', '{'):
            paren += 1
        elif v in (')', ']', '}'):
            paren -= 1
        elif paren == 0 and v == '<':
            depth += 1
        elif paren == 0 and v == '>':
            depth -= 1
        elif paren == 0 and v == '>>':
            depth -= 2
        if v == sep and depth == 0 and paren == 0:
            parts.append(cur)
            cur = []
        else:
            cur.append(t)
    parts.append(cur)
    return parts


def is_function(toks):
    """True if the statement has a '(' outside template argument lists (function/ctor/operator)."""
    depth = 0
    paren = 0
    for t, _ in toks:
        if t == '=' and depth == 0 and paren == 0:
            return False
        if depth > 0:
            if t == '(':
                paren += 1
            elif t == ')':
                paren -= 1
            elif paren == 0 and t == '<':
                depth += 1
            elif paren == 0 and t == '>':
                depth -= 1
            elif paren == 0 and t == '>>':
                depth -= 2
            continue
        if t == '<':
            depth += 1
        elif t == '(':
            return True
    return False


class StructDef:
    def __init__(self, name, file, line, params, base, body, size_decl, scope):
        self.name = name          # simple name
        self.file = file
        self.line = line
        self.params = params      # list of (kind, name) for templates, [] otherwise
        self.base = base          # token list or None
        self.body = body          # token list (inside braces)
        self.size_decl = size_decl
        self.scope = scope        # enclosing struct name or None

    @property
    def qname(self):
        return '%s::%s' % (self.scope, self.name) if self.scope else self.name


class Registry:
    def __init__(self):
        self.structs = {}   # qname -> StructDef
        self.aliases = {}   # alias -> (token list of the aliased type, file, line)
        self.constants = {}
        self.enums = {}     # enum class name -> underlying primitive type
        self.size_checks = {}  # check_struct_size(Name, N) outside the struct

    # ------------------------------------------------------------------ parsing
    def parse_file(self, path, label):
        text = strip_comments(open(path, encoding='utf-8').read())
        toks = tokenize(text)
        self._parse_scope(toks, 0, len(toks), label, None)

    def _parse_scope(self, toks, i, end, file, scope):
        params = []
        while i < end:
            t = toks[i][0]
            if t == 'template' and i + 1 < end and toks[i + 1][0] == '<':
                j = match_angle(toks, i + 1)
                params = []
                for p in split_top(toks[i + 2:j]):
                    words = [x[0] for x in p if x[0] not in ('=',)]
                    if len(words) >= 2:
                        # "bool BE", "TextEncoding Encoding", "size_t N", "typename T" (+ default)
                        kind = words[0]
                        name = words[1]
                        params.append((kind, name))
                i = j + 1
                continue
            if t in ('struct', 'union', 'class') and i + 1 < end and re.match(r'[A-Za-z_]', toks[i + 1][0]):
                name = toks[i + 1][0]
                line = toks[i][1]
                j = i + 2
                base = None
                if j < end and toks[j][0] == ':':
                    k = j + 1
                    while k < end and toks[k][0] != '{' and toks[k][0] != ';':
                        k += 1
                    base = [x for x in toks[j + 1:k] if x[0] not in ('public', 'private', 'protected')]
                    j = k
                if j < end and toks[j][0] == '{':
                    close = match_close(toks, j, '{', '}')
                    body = toks[j + 1:close]
                    k = close + 1
                    size_decl = None
                    size_kind = None
                    while k < end and toks[k][0] != ';':
                        if toks[k][0] in ('__packed_ws__', '__packed_ws_be__') and toks[k + 1][0] == '(':
                            size_kind = toks[k][0]
                            pc = match_close(toks, k + 1, '(', ')')
                            args = split_top(toks[k + 2:pc])
                            try:
                                size_decl = self.eval_expr(args[1], {})
                            except Exception:
                                size_decl = None
                            k = pc
                        k += 1
                    if True:
                        sd = StructDef(name, file, line, params, base, body, size_decl, scope)
                        sd.size_kind = size_kind
                        self.structs.setdefault(sd.qname, sd)
                        # nested definitions
                        self._parse_scope(body, 0, len(body), file, sd.qname)
                    params = []
                    i = k + 1
                    continue
                params = []
                i = j
                continue
            if t == 'using' and i + 2 < end and toks[i + 2][0] == '=':
                name = toks[i + 1][0]
                k = i + 3
                while k < end and toks[k][0] != ';':
                    k += 1
                self.aliases.setdefault(name, (toks[i + 3:k], file, toks[i][1]))
                i = k + 1
                params = []
                continue
            if t == 'check_struct_size' and i + 1 < end and toks[i + 1][0] == '(':
                pc = match_close(toks, i + 1, '(', ')')
                args = split_top(toks[i + 2:pc])
                if len(args) == 2:
                    words = [x[0] for x in args[0]]
                    try:
                        self.size_checks.setdefault(''.join(words), self.eval_expr(args[1], {}))
                    except Exception:
                        pass
                i = pc + 1
                continue
            if t == 'constexpr' and i + 3 < end:
                # static constexpr size_t NAME = expr;
                k = i
                while k < end and toks[k][0] != ';':
                    k += 1
                seg = toks[i:k]
                if any(x[0] == '=' for x in seg):
                    eq = [x[0] for x in seg].index('=')
                    nm = seg[eq - 1][0]
                    try:
                        self.constants.setdefault(nm, self.eval_expr(seg[eq + 1:], {}))
                    except Exception:
                        pass
                i = k + 1
                continue
            if t == 'enum':
                words = [x[0] for x in toks[i:i + 6]]
                if len(words) >= 5 and words[1] == 'class' and words[3] == ':' and words[4] in PRIM:
                    self.enums.setdefault(words[2], words[4])
                k = i
                while k < end and toks[k][0] not in ('{', ';'):
                    k += 1
                if k < end and toks[k][0] == '{':
                    k = match_close(toks, k, '{', '}')
                i = k + 1
                continue
            if t == '{':
                i = match_close(toks, i, '{', '}') + 1
                params = []
                continue
            i += 1

    # ------------------------------------------------------------- evaluation
    def eval_expr(self, toks, env):
        s = []
        for t, _ in toks:
            if t in env:
                v = env[t]
                s.append(str(int(v)) if isinstance(v, (bool, int)) else '0')
            elif t in self.constants:
                s.append(str(self.constants[t]))
            elif re.match(r'0[xX][0-9A-Fa-f]+$', t):
                s.append(str(int(t, 16)))
            elif re.match(r'\d+[uUlL]*$', t):
                s.append(t.rstrip('uUlL'))
            elif t in ('+', '-', '*', '/', '(', ')', '<<', '>>', '%'):
                s.append(t.replace('/', '//'))
            elif t in ('true', 'false'):
                s.append('1' if t == 'true' else '0')
            else:
                raise Unresolved('cannot evaluate %r' % t)
        return int(eval(' '.join(s), {'__builtins__': {}}))

    def find_struct(self, name, scope):
        # innermost scope first
        sc = scope
        while sc:
            q = '%s::%s' % (sc, name)
            if q in self.structs:
                return self.structs[q]
            sc = sc.rsplit('::', 1)[0] if '::' in sc else None
        return self.structs.get(name)


class Field:
    def __init__(self, name, ctype, size, dims=(), comment=None):
        self.name = name
        self.ctype = ctype   # C type name (u8, s16, struct C name)
        self.size = size     # total size in bytes
        self.dims = dims     # array dimensions
        self.comment = comment


class Layout:
    """A resolved (instantiated) struct."""

    def __init__(self, cname, sd, args):
        self.cname = cname
        self.sd = sd
        self.args = args
        self.fields = []
        self.size = 0
        self.deps = []     # cnames this layout depends on
        self.is_union = False


class Resolver:
    def __init__(self, reg):
        self.reg = reg
        self.layouts = {}   # cname -> Layout
        self.errors = {}    # cname -> reason
        self._union_counter = {}
        self.allow_be = True  # be_* fields keep their size (byte order noted in docs)
        self._ctx = []      # stack of (cname, env, qname) of the structs being resolved

    # names
    @staticmethod
    def c_ident(s):
        return re.sub(r'[^A-Za-z0-9_]', '_', s)

    def instance_name(self, sd, args):
        base = sd.qname.replace('::', '_')
        if not sd.params:
            return base
        # look for an alias naming exactly this instance
        for alias, (atoks, _, _) in sorted(self.reg.aliases.items()):
            words = [t for t, _ in atoks]
            if words and words[0] == sd.name and len(words) > 1 and words[1] == '<':
                try:
                    a = self._template_args(atoks, 1, {})[0]
                except Exception:
                    continue
                if tuple(a) == tuple(args):
                    return alias
        def argname(a):
            if isinstance(a, tuple):
                return '_'.join(a[1])
            return str(a).lower() if isinstance(a, bool) else str(a)
        return self.c_ident(base + '_' + '_'.join(argname(a) for a in args))

    def _template_args(self, toks, i, env):
        """toks[i] == '<'; return (list of evaluated args, index after '>')."""
        j = match_angle(toks, i)
        out = []
        for p in split_top(toks[i + 1:j]):
            words = [t for t, _ in p]
            if len(words) >= 3 and words[0] == 'TextEncoding' and words[1] == '::':
                out.append(words[2])
            elif len(words) == 1 and words[0] in env and isinstance(env[words[0]], str):
                out.append(env[words[0]])
            elif len(words) == 1 and words[0] in ('true', 'false'):
                out.append(words[0] == 'true')
            elif len(words) == 1 and words[0] in env and isinstance(env[words[0]], bool):
                out.append(env[words[0]])
            else:
                try:
                    out.append(self.reg.eval_expr(p, env))
                except Unresolved:
                    out.append(('type', tuple(words)))
        return out, j + 1

    def resolve(self, name, args=(), scope=None):
        """Resolve a struct (by name) into a Layout; returns cname. Raises Unresolved."""
        sd = self.reg.find_struct(name, scope)
        if sd is None:
            if name in self.reg.aliases:
                atoks, _, _ = self.reg.aliases[name]
                kind = self.type_of(atoks, {}, scope)
                if kind[0] == 'struct':
                    return kind[1]
                raise Unresolved('alias %s is not a struct' % name)
            raise Unresolved('unknown type %s' % name)
        args = tuple(args)
        if len(args) < len(sd.params):
            # default template args are not supported except BE
            raise Unresolved('missing template args for %s' % name)
        env = {}
        parent = self.reg.structs.get(sd.scope) if sd.scope else None
        if parent is not None and parent.params:
            # nested struct of a template: it lives in the enclosing instance (same template env)
            ctx = [c for c in self._ctx if c[2] == sd.scope]
            if not ctx:
                raise Unresolved('nested %s of template %s used outside it' % (name, sd.scope))
            cname = '%s_%s' % (ctx[-1][0], sd.name)
            env.update(ctx[-1][1])
        else:
            cname = self.instance_name(sd, args)
        if cname in self.layouts:
            return cname
        if cname in self.errors:
            raise Unresolved(self.errors[cname])
        for (kind, pname), a in zip(sd.params, args):
            env[pname] = a
        lay = Layout(cname, sd, args)
        self.layouts[cname] = lay  # provisional (recursion guard)
        try:
            if sd.base:
                bk = self.type_of(sd.base, env, sd.scope)
                if bk[0] != 'struct':
                    raise Unresolved('base of %s' % name)
                blay = self.layouts[bk[1]]
                lay.fields.append(Field('base', bk[1], blay.size, (), 'base %s' % bk[1]))
                lay.deps.append(bk[1])
                lay.size += blay.size
            self._ctx.append((cname, env, sd.qname))
            try:
                self._parse_body(lay, sd.body, env, sd.qname)
            finally:
                self._ctx.pop()
        except Unresolved as e:
            del self.layouts[cname]
            self.errors[cname] = '%s: %s' % (sd.qname, e)
            raise Unresolved(self.errors[cname])
        return cname

    def type_of(self, toks, env, scope):
        """Return ('prim', ctype, size) | ('struct', cname, size) | ('array', kind, dims)."""
        words = [t for t, _ in toks if t not in ('const', 'typename', 'struct', 'union', 'volatile')]
        toks = [t for t in toks if t[0] not in ('const', 'typename', 'struct', 'union', 'volatile')]
        if not words:
            raise Unresolved('empty type')
        w = words[0]
        if w in ('std', 'phosg', 'Episode3', 'Version', 'TextEncoding'):
            raise Unresolved('unsupported type %s' % ''.join(words))
        if '*' in words or '&' in words:
            raise Unresolved('pointer/reference field')
        if len(words) == 1:
            if w in PRIM:
                return ('prim', PRIM[w][0], PRIM[w][1])
            if w in self.reg.enums:
                p = PRIM[self.reg.enums[w]]
                return ('prim', p[0], p[1])
            if w in BE_PRIM:
                if self.allow_be:
                    p = PRIM['le_' + w[3:]]
                    return ('prim', p[0], p[1])
                raise Unresolved('big-endian field (%s)' % w)
            if w in env and isinstance(env[w], tuple) and env[w][0] == 'type':
                return self.type_of([(x, 0) for x in env[w][1]], {}, scope)
            if w in self.reg.aliases and self.reg.find_struct(w, scope) is None:
                atoks, _, _ = self.reg.aliases[w]
                return self.type_of(atoks, {}, scope)
            cname = self.resolve(w, (), scope)
            return ('struct', cname, self.layouts[cname].size)
        if len(words) >= 3 and words[1] == '::' and len(words) == 3:
            # Outer::Inner
            sd = self.reg.structs.get('%s::%s' % (words[0], words[2]))
            if sd is None:
                raise Unresolved('unknown type %s' % ''.join(words))
            cname = self.resolve(words[2], (), words[0])
            return ('struct', cname, self.layouts[cname].size)
        if words[1] == '<':
            args, nxt = self._template_args(toks, 1, env)
            if nxt != len(toks):
                raise Unresolved('trailing tokens in type %s' % ' '.join(words))
            if w in ENDIAN_T:
                if args[0] is True:
                    raise Unresolved('big-endian instance')
                return ('prim', ENDIAN_T[w][0], ENDIAN_T[w][1])
            if w == 'parray':
                inner_toks = split_top(toks[2:match_angle(toks, 1)])[0]
                inner = self.type_of(inner_toks, env, scope)
                n = args[1]
                if not isinstance(n, int):
                    raise Unresolved('parray count')
                if inner[0] == 'array':
                    return ('array', inner[1], (n,) + inner[2])
                return ('array', inner, (n,))
            if w == 'pstring':
                enc, n = args[0], args[1]
                if not isinstance(n, int):
                    raise Unresolved('pstring length')
                if enc in WIDE_ENC:
                    return ('array', ('prim', 'u16', 2), (n,))
                return ('array', ('prim', 'char', 1), (n,))
            if w in self.reg.aliases and self.reg.find_struct(w, scope) is None:
                raise Unresolved('templated alias %s' % w)
            cname = self.resolve(w, args, scope)
            return ('struct', cname, self.layouts[cname].size)
        raise Unresolved('unsupported type %s' % ' '.join(words))

    @staticmethod
    def kind_size(kind):
        if kind[0] in ('prim', 'struct'):
            return kind[2]
        n = 1
        for d in kind[2]:
            n *= d
        return n * Resolver.kind_size(kind[1])

    def _add_field(self, lay, name, kind):
        if kind[0] == 'array':
            base, dims = kind[1], kind[2]
        else:
            base, dims = kind, ()
        ctype = base[1]
        if base[0] == 'struct':
            if ctype not in lay.deps:
                lay.deps.append(ctype)
        size = self.kind_size(kind)
        lay.fields.append(Field(name, ctype, size, dims))
        if lay.is_union:
            lay.size = max(lay.size, size)
        else:
            lay.size += size

    def _parse_body(self, lay, body, env, scope):
        i, n = 0, len(body)
        stmt = []
        while i < n:
            t = body[i][0]
            if t in ('public', 'private', 'protected') and i + 1 < n and body[i + 1][0] == ':':
                i += 2
                continue
            if t == ';':
                if stmt and lay.is_union and any(x[0] in BE_PRIM for x in stmt):
                    stmt = []
                    i += 1
                    continue
                if stmt:
                    try:
                        self._declare(lay, stmt, env, scope)
                    except Unresolved as e:
                        # In a union, a big-endian alternate view of the same bytes is dropped.
                        if not (lay.is_union and 'big-endian' in str(e)):
                            raise
                stmt = []
                i += 1
                continue
            if t == '{':
                close = match_close(body, i, '{', '}')
                words = [x[0] for x in stmt]
                if words and words[0] in ('struct', 'union') and (len(words) == 1 or '(' not in words):
                    if words[0] == 'union' and len(words) == 1:
                        # anonymous union member
                        idx = self._union_counter.get(lay.cname, 0)
                        self._union_counter[lay.cname] = idx + 1
                        uname = '%s_union%d' % (lay.cname, idx)
                        ulay = Layout(uname, None, ())
                        ulay.is_union = True
                        self.layouts[uname] = ulay
                        self._parse_body(ulay, body[i + 1:close], env, scope)
                        # skip attributes until ';'
                        k = close + 1
                        while k < n and body[k][0] != ';':
                            k += 1
                        lay.deps.append(uname)
                        lay.fields.append(Field('u%d' % idx, uname, ulay.size, (), 'anonymous union'))
                        lay.size += ulay.size
                        stmt = []
                        i = k + 1
                        continue
                    if len(words) == 1 and words[0] == 'struct':
                        raise Unresolved('anonymous struct member')
                    # nested named type definition: skip it here (registered at parse time)
                    k = close + 1
                    while k < n and body[k][0] != ';':
                        if body[k][0] in ('__packed_ws__', '__packed_ws_be__', '__attribute__'):
                            k = match_close(body, k + 1, '(', ')')
                        k += 1
                    # "struct X {...} name;" (named member of nested type) is not used by newserv
                    stmt = []
                    i = k + 1
                    continue
                if is_function(stmt) or (words and words[0] in ('template', 'requires', 'static', 'inline', 'enum')):
                    # function body / enum / requires clause
                    stmt = []
                    i = close + 1
                    if i < n and body[i][0] == ';':
                        i += 1
                    continue
                # brace initializer: field = {...} or field{...}
                stmt.extend(body[i:close + 1])
                i = close + 1
                continue
            stmt.append(body[i])
            i += 1
        if stmt:
            words = [x[0] for x in stmt]
            if not is_function(stmt):
                self._declare(lay, stmt, env, scope)

    def _declare(self, lay, stmt, env, scope):
        words = [x[0] for x in stmt]
        if not words:
            return
        if words[0] in ('static', 'using', 'friend', 'template', 'typedef', 'enum', 'inline',
                        'constexpr', 'virtual', 'explicit', 'requires', 'operator', '~'):
            return
        if words[0] == 'struct' and len(words) == 2:
            return  # forward declaration
        # strip default initializers: cut each declarator at '=' or '{'
        # detect functions: '(' before any '='
        if is_function(stmt):
            return
        eq = words.index('=') if '=' in words else len(words)
        if 'operator' in words:
            return
        if ':' in words[:eq] and '::' not in words[:eq]:
            raise Unresolved('bit field')
        decl = stmt[:eq]
        # find split between type and declarators: declarators are separated by ',' at depth 0
        parts = split_top(decl)
        first = parts[0]
        # type = everything except last identifier (and an optional [N])
        k = len(first)
        dims = []
        while k > 0 and first[k - 1][0] == ']':
            o = k - 1
            while first[o][0] != '[':
                o -= 1
            dims.insert(0, self.reg.eval_expr(first[o + 1:k - 1], env))
            k = o
        name = first[k - 1][0]
        type_toks = first[:k - 1]
        kind = self.type_of(type_toks, env, scope)
        decls = [(name, dims)]
        for p in parts[1:]:
            pw = [x[0] for x in p]
            if '=' in pw:
                p = p[:pw.index('=')]
            k = len(p)
            d2 = []
            while k > 0 and p[k - 1][0] == ']':
                o = k - 1
                while p[o][0] != '[':
                    o -= 1
                d2.insert(0, self.reg.eval_expr(p[o + 1:k - 1], env))
                k = o
            decls.append((p[k - 1][0], d2))
        be = any(x[0] in BE_PRIM or (x[0] in ENDIAN_T) for x in type_toks) and any(x[0] in BE_PRIM for x in type_toks)
        for nm, dd in decls:
            kk = kind
            if dd:
                if kk[0] == 'array':
                    kk = ('array', kk[1], tuple(dd) + kk[2])
                else:
                    kk = ('array', kk, tuple(dd))
            self._add_field(lay, nm, kk)
            if be:
                lay.fields[-1].comment = 'big-endian'


C_RESERVED = {'auto', 'break', 'case', 'char', 'const', 'continue', 'default', 'do', 'double', 'else',
              'enum', 'extern', 'float', 'for', 'goto', 'if', 'int', 'long', 'register', 'return',
              'short', 'signed', 'sizeof', 'static', 'struct', 'switch', 'typedef', 'union',
              'unsigned', 'void', 'volatile', 'while', 'this'}


def c_field_name(n):
    return n + '_' if n in C_RESERVED else n


def expected_size(reg, lay):
    """Size asserted by newserv for this resolved layout, or None if newserv asserts nothing."""
    sd = lay.sd
    if sd is None:
        return None
    if lay.cname in reg.size_checks:
        return reg.size_checks[lay.cname]
    if not sd.params:
        return sd.size_decl
    if sd.size_kind == '__packed_ws_be__':
        return sd.size_decl
    return None
