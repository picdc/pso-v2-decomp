#!/usr/bin/env python3
"""Search source variants of one near-miss function until mwshc or SHC emits the image bytes.

A near miss is a function whose best source form compiles to almost the right bytes (a few
registers permuted, an instruction scheduled elsewhere). Sub-agents stop after ~6 forms to save
usage; this tool tries thousands, for free, on the local CPU. Nothing it finds is trusted: a variant counts only when tools/mw_compare.py reports
MATCH, and the main agent then reads it and integrates it like any other proof (docs/171, docs/223).

The target function must be defined in FILE (its best form, without `@addr`). The tool copies FILE
into a work directory, removes the other `@addr` tags, inserts `// @addr ADDR SYM` before the
definition, mutates the function body and scores each variant by the number of differing bytes
(0 = MATCH). Search: parallel hill climbing over a pool of the best variants (ties accepted), with
random multi-mutation steps and de-duplication. A MATCH is checked again on the whole original file
(every `@addr` tag kept, relocations to the other functions checked): it is written to match.c|cpp
only when mw_compare.py confirms it and no function that matched before stops matching; otherwise
false-match.c|cpp, exit status 1. A size different from the gap to the next function of
symbols/functions.csv is reported.

Compilers (phase 119, docs/223): a file with `// @compiler shc-VERSION`, or any file of
tests/mwshc/shc/ (5.1r13 then), is compiled by Hitachi SHC (tools/shc.sh through mw_compare.py,
with its `// @flags`); the variants are `.c` files, the declarations stay at the top of the
function body (C89), and the search restarts from the start form one parent in ten. Any other
file is compiled by mwshc as before (`.cpp` variants).

Mutations (all textual, on the function only): swap two adjacent simple statements, commute the
operands of + * & | ^ == !=, mirror a comparison, change the type of a local (long/short/int/
unsigned...), add or drop an integer cast (never on a pointer), rewrite an increment (i++ / ++i /
i += 1), split or merge `T x = e;`, toggle `if (x)` / `if (x != 0)`, move an expression into a
typed temporary (types guessed from the declarations of the file; arrays as pointers; never `&x`),
replace a local used once by its value. SHC only: move a declaration in the top block, split or
merge `T a, b;` (P9.641), add or drop `register` on a scalar local (P9.640), `p[e]` <-> `*(p + e)`,
`x = x OP e` <-> `x OP= e`. No mutation introduces `volatile` (refused in a proof); none adds an
inline helper returning a constant (P9.946: admitted with a comment, to write by hand).
`--opt-pragmas` (mwshc only, off by default) also wraps the function in `#pragma opt_* off` ...
`reset` (and peephole, scheduling): forbidden in a proof (P8.326), a hint of the form to write.

A local LLM (mistral-small 24B through Ollama) was tried as a variant source and dropped: one call
takes ~30 s for four variants, against ~100 rule variants per second.

Usage:
  python3 tools/permute.py FILE ADDR --sym SYM --def TEXT [--iters N] [--jobs J] [--out DIR]
                           [--seed S] [--pool P] [--max-minutes M] [--opt-pragmas]
    SYM   substring of the symbol (as in an `@addr` tag), e.g. update__9TTecLukerFv, rc4_crypt
    TEXT  literal substring of the definition line, e.g. "void TTecLuker::update(" (prototypes
          `...);` are skipped; K&R definitions work: "int caseD_19(p)")
  Results in DIR (default build/permute/<ADDR>): best.c|cpp, log.csv, match.c|cpp when found
  (false-match.c|cpp when the check of the whole file refuses it).
  Example (SHC): python3 tools/permute.py tests/mwshc/shc/dricas_rc4.c 8C233ED0 --sym rc4_crypt
                   --def "void rc4_crypt(" --jobs 4 --iters 1000000 --max-minutes 10
  Exit status: 0 if a MATCH was found, 1 if not, 2 on a setup error.
"""
import argparse
import csv
import hashlib
import multiprocessing as mp
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MW = ROOT / "tools" / "mw_compare.py"

PRAGMAS = ["opt_common_subs", "opt_lifetimes", "opt_propagation", "opt_strength_reduction",
           "opt_loop_invariants", "opt_dead_code", "peephole", "scheduling"]
INT_TYPES = ["long", "int", "short", "unsigned long", "unsigned short", "unsigned int", "char",
             "signed char", "unsigned char"]
OPERAND = r"(?:[A-Za-z_]\w*(?:(?:->|\.)\w+|\[[^\[\]]{1,20}\])*|\d+(?:\.\d+)?f?|0x[0-9A-Fa-f]+)"
CASTS = ["(long)", "(short)", "(unsigned long)", "(unsigned short)", "(int)", "(char)"]
C89 = False    # SHC (C89): declarations stay at the top of the function body
DECL = re.compile(r"^\s*(?:register\s+)?(?:(?:const|unsigned|signed|struct|static)\s+)*[A-Za-z_]\w*"
                  r"[\s*]+[A-Za-z_]\w*\s*(?:\[[^\]]*\])?\s*(?:=[^;]*)?"
                  r"(?:,\s*\**\s*[A-Za-z_]\w*\s*(?:\[[^\]]*\])?\s*(?:=[^;]*)?)*;\s*$")
NOT_TYPE = ("return", "goto", "else", "case", "do", "delete", "new", "sizeof")


# ---------------------------------------------------------------- source handling
def _prototype(src, i):
    """True when the declarator at src[i] ends with `;` or `,` after its parameter list (a
    prototype, not the definition; K&R parameter declarations do not count)."""
    k = src.find("(", i)
    if k < 0:
        return False
    depth = 0
    while k < len(src):
        depth += {"(": 1, ")": -1}.get(src[k], 0)
        k += 1
        if depth == 0:
            break
    rest = src[k:].lstrip()
    return rest[:1] in (";", ",")


def split_function(src, deftext):
    """(head, body, tail): body is the text between the braces of the function whose definition
    line contains deftext."""
    i = src.find(deftext)
    # skip prototypes (`int f(...);`): the definition is the occurrence followed by `{`
    while i >= 0 and _prototype(src, i):
        i = src.find(deftext, i + 1)
    if i < 0:
        raise SystemExit("permute: definition %r not found" % deftext)
    j = src.index("{", i)
    depth, k = 0, j
    while k < len(src):
        c = src[k]
        if c == "/" and src.startswith("//", k):
            k = src.index("\n", k)
            continue
        if c == "/" and src.startswith("/*", k):
            k = src.index("*/", k) + 2
            continue
        if c in "\"'":
            q = c
            k += 1
            while src[k] != q:
                k += 2 if src[k] == "\\" else 1
        elif c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return src[:j + 1], src[j + 1:k], src[k:]
        k += 1
    raise SystemExit("permute: unbalanced braces after %r" % deftext)


def prepare(src, addr, sym, deftext):
    """Source with only the target tag; returns (head_with_tag, body, tail)."""
    src = re.sub(r"^[ \t]*//\s*@addr\s+[0-9A-Fa-f]{8}.*\n", "", src, flags=re.M)
    head, body, tail = split_function(src, deftext)
    i = head.rfind(deftext)
    line0 = head.rfind("\n", 0, i) + 1
    head = head[:line0] + "// @addr %s %s\n" % (addr, sym) + head[line0:]
    return head, body, tail


# ---------------------------------------------------------------- mutations (body -> body or None)
def _lines(body):
    return body.split("\n")


def _simple(line):
    s = line.strip()
    return s.endswith(";") and "{" not in s and "}" not in s and not s.startswith(("return", "//",
                                                                                  "#", "case", "break"))


def m_swap_lines(body, rng):
    L = _lines(body)
    cand = [k for k in range(len(L) - 1) if _simple(L[k]) and _simple(L[k + 1])]
    if not cand:
        return None
    k = rng.choice(cand)
    L[k], L[k + 1] = L[k + 1], L[k]
    return "\n".join(L)


def _line_at(body, i):
    a = body.rfind("\n", 0, i) + 1
    b = body.find("\n", i)
    return body[a:len(body) if b < 0 else b]


def _sub_random(body, pattern, repl, rng, plain_decl=True):
    """plain_decl=False: never inside a declaration without initializer (`char *d;` is not a
    product)."""
    ms = [m for m in re.finditer(pattern, body)
          if plain_decl or not (_is_decl(_line_at(body, m.start())) and "=" not in _line_at(body, m.start()))]
    if not ms:
        return None
    m = rng.choice(ms)
    new = repl(m)
    if new is None or new == m.group(0):
        return None
    return body[:m.start()] + new + body[m.end():]


def m_commute(body, rng):
    pat = r"(?<![\w>.\]])(%s)\s*(\+|\*|&|\||\^|==|!=)\s*(%s)(?![\w(\[])" % (OPERAND, OPERAND)
    return _sub_random(body, pat, lambda m: "%s %s %s" % (m.group(3), m.group(2), m.group(1)), rng,
                       plain_decl=False)


def m_mirror_cmp(body, rng):
    mirror = {"<": ">", ">": "<", "<=": ">=", ">=": "<="}
    pat = r"(?<![\w>.\]+\-])(%s)\s*(<=|>=|<|>)\s*(%s)(?![\w(\[])" % (OPERAND, OPERAND)   # not --i
    return _sub_random(body, pat, lambda m: "%s %s %s" % (m.group(3), mirror[m.group(2)], m.group(1)),
                       rng, plain_decl=False)


def m_local_type(body, rng):
    types = sorted(INT_TYPES, key=len, reverse=True)
    pat = r"(?m)^(\s*)(%s)(\s+[A-Za-z_]\w*\s*[=;,])" % "|".join(re.escape(t) for t in types)
    return _sub_random(body, pat, lambda m: m.group(1) + rng.choice([t for t in INT_TYPES
                                                                     if t != m.group(2)]) + m.group(3),
                       rng)


def m_cast(body, rng):
    if rng.random() < 0.5:   # drop a cast
        pat = r"\((?:unsigned |signed )?(?:long|short|int|char)\)\s*"
        return _sub_random(body, pat, lambda m: "", rng)
    pat = r"(?<=[(=<>!+\-*,] )(%s)(?=\s*[)<>=!+\-*;,])" % OPERAND
    # never an integer cast on a pointer (or array) operand
    return _sub_random(body, pat, lambda m: None if (_type_of(m.group(1)) or "").endswith("*")
                       else rng.choice(CASTS) + m.group(1), rng)


def m_increment(body, rng):
    pat = r"(?<![\w+])(\+\+|--)?([A-Za-z_]\w*)(\+\+|--)?(?![\w+\-=])(?=\s*[;)])"

    def repl(m):
        pre, v, post = m.group(1), m.group(2), m.group(3)
        op = pre or post
        if not op or (pre and post):
            return None
        sign = "+" if op == "++" else "-"
        return rng.choice(["%s%s" % (op, v), "%s%s" % (v, op), "%s %s= 1" % (v, sign)])
    return _sub_random(body, pat, repl, rng)


def _is_decl(line):
    s = line.strip()
    return bool(DECL.match(line)) and not s.startswith(NOT_TYPE)


def _decl_block(L):
    """(first, end): range of the declaration lines at the top of the body (blank lines and
    comments skipped), for C89 (SHC)."""
    k = 0
    while k < len(L) and (not L[k].strip() or L[k].strip().startswith(("//", "/*"))):
        k += 1
    first = k
    while k < len(L) and (_is_decl(L[k]) or not L[k].strip()):
        k += 1
    while k > first and not L[k - 1].strip():
        k -= 1
    return first, k


def _c89_split(body, rng):
    """C89: `T x = e;` in the top block -> `T x;` kept, `x = e;` after the block."""
    L = _lines(body)
    first, end = _decl_block(L)
    types = "|".join(re.escape(t) for t in sorted(INT_TYPES + ["float", "double"], key=len, reverse=True))
    pat = re.compile(r"^(\s*(?:register\s+)?)(%s|[A-Za-z_]\w*\s*\*+)\s*([A-Za-z_]\w*)\s*=\s*([^;{},]+);\s*$"
                     % types)
    cand = [k for k in range(first, end) if pat.match(L[k])]
    if not cand:
        return None
    k = rng.choice(cand)
    m = pat.match(L[k])
    ind = re.match(r"\s*", L[k]).group(0)
    L[k] = "%s%s %s;" % (m.group(1), m.group(2).strip(), m.group(3))
    L.insert(end, "%s%s = %s;" % (ind, m.group(3), m.group(4).strip()))
    return "\n".join(L)


def m_split_decl(body, rng):
    types = "|".join(re.escape(t) for t in sorted(INT_TYPES + ["float", "double"], key=len, reverse=True))
    if rng.random() < 0.5:
        if C89:
            return _c89_split(body, rng)
        pat = r"(?m)^(\s*)(%s|[A-Z]\w*\s*\*)\s*([A-Za-z_]\w*)\s*=\s*([^;{}]+);" % types
        return _sub_random(body, pat, lambda m: "%s%s %s;\n%s%s = %s;" % (
            m.group(1), m.group(2).strip(), m.group(3), m.group(1), m.group(3), m.group(4)), rng)
    pat = r"(?m)^(\s*)(%s|[A-Z]\w*\s*\*)\s*([A-Za-z_]\w*);\n\s*\3\s*=\s*([^;{}]+);" % types
    return _sub_random(body, pat, lambda m: "%s%s %s = %s;" % (m.group(1), m.group(2).strip(),
                                                            m.group(3), m.group(4)), rng)


def m_truth(body, rng):
    if rng.random() < 0.5:
        pat = r"if \((!?)(%s)\)" % OPERAND
        return _sub_random(body, pat, lambda m: "if (%s %s 0)" % (m.group(2), "==" if m.group(1) else "!="),
                           rng)
    pat = r"if \((%s) (==|!=) 0\)" % OPERAND
    return _sub_random(body, pat, lambda m: "if (%s%s)" % ("!" if m.group(2) == "==" else "", m.group(1)),
                       rng)


TYPES = {}     # field or variable name -> declared type, from the whole file (see field_types)


def field_types(src):
    """{name: type} from the declarations of the file (members, globals, parameters, locals).
    Ambiguous names keep the last declaration: a wrong guess only fails to compile."""
    out = {}
    decl = re.compile(r"(?:^|[;{(,])\s*((?:const\s+|unsigned\s+|signed\s+|struct\s+)*[A-Za-z_]\w*"
                      r"(?:\s*\*+\s*|\s+))([A-Za-z_]\w*)\s*(?=[;,)=\[])", re.M)
    for m in decl.finditer(src):
        t, n = m.group(1).strip(), m.group(2)
        if t in ("return", "delete", "new", "else", "case", "goto", "sizeof") or n in INT_TYPES \
                or "volatile" in t:
            continue
        t = re.sub(r"\s*\*", "*", t)
        if src[m.end():m.end() + 1] == "[":   # an array decays to a pointer
            t += "*"
        out[n] = t
    return out


def _type_of(expr):
    last = re.split(r"->|\.", expr)[-1]
    last = re.sub(r"\[.*", "", last)
    return TYPES.get(last)


def m_hoist(body, rng):
    """Move an expression (a member chain or a variable) into a new local declared just before
    the statement that uses it; optionally reuse it for the rest of the body."""
    L = _lines(body)
    cand = []
    for k, l in enumerate(L):
        if not l.strip() or l.strip().startswith(("//", "#", "case", "default")):
            continue
        for m in re.finditer(r"(?<![\w>.])([A-Za-z_]\w*(?:(?:->|\.)[A-Za-z_]\w*)+|[A-Za-z_]\w*)(?![\w(])", l):
            e = m.group(1)
            t = _type_of(e)
            if t and not l.lstrip().startswith(t) and "=" not in l[m.end():m.end() + 2].replace("==", "") \
                    and not l[:m.start()].rstrip().endswith("&"):   # &x: a copy would change the meaning
                cand.append((k, m.start(), m.end(), e, t))
    if not cand:
        return None
    k, s, e_, expr, t = rng.choice(cand)
    name = "_t%d" % rng.randrange(1000)
    ind = re.match(r"\s*", L[k]).group(0)
    if rng.random() < 0.5:
        L[k] = L[k][:s] + name + L[k][e_:]
        rest = []
    else:
        L[k] = re.sub(r"(?<![\w>.])%s(?![\w(])" % re.escape(expr), name, L[k])
        rest = range(k + 1, len(L))
        for j in rest:
            L[j] = re.sub(r"(?<![\w>.])%s(?![\w(])" % re.escape(expr), name, L[j])
    sep = "" if t.endswith("*") else " "
    if C89:   # declaration at the end of the top block, assignment in place
        first, end = _decl_block(L)
        if k < end:   # an initializer of the block: no statement may come before a declaration
            return None
        L.insert(k, "%s%s = %s;" % (ind, name, expr))
        dind = re.match(r"\s*", L[first]).group(0) if first < len(L) else ind
        L.insert(end, "%s%s%s%s;" % (dind, t, sep, name))
        return "\n".join(L)
    L.insert(k, "%s%s%s%s = %s;" % (ind, t, sep, name, expr))
    return "\n".join(L)


def m_inline_local(body, rng):
    """Replace a local used once by its initializer (`T x = e; ... x ...` -> `... e ...`)."""
    L = _lines(body)
    cand = []
    for k, l in enumerate(L):
        m = re.match(r"\s*(?:const\s+|unsigned\s+)?[A-Za-z_]\w*\s*\**\s*([A-Za-z_]\w*)\s*=\s*([^;{}]+);\s*$", l)
        if m and not l.strip().startswith(("return", "else")):
            n, e = m.group(1), m.group(2).strip()
            uses = [j for j in range(k + 1, len(L)) if re.search(r"\b%s\b" % re.escape(n), L[j])]
            if len(uses) == 1 and len(re.findall(r"\b%s\b" % re.escape(n), L[uses[0]])) == 1 and \
                    not re.search(r"\b%s\s*(=[^=]|\+\+|--|\+=|-=)" % re.escape(n), L[uses[0]]):
                cand.append((k, uses[0], n, e))
    if not cand:
        return None
    k, j, n, e = rng.choice(cand)
    wrapped = e if re.fullmatch(r"[\w>.\-\[\]]+", e) else "(%s)" % e
    L[j] = re.sub(r"\b%s\b" % re.escape(n), wrapped, L[j], count=1)
    del L[k]
    return "\n".join(L)


def m_decl_order(body, rng):
    """SHC (P9.641): order of the local declarations. Move one declaration line elsewhere in the
    top block, split `T a, b;` into one line per name (random order), or merge two adjacent
    declarations of the same type."""
    L = _lines(body)
    first, end = _decl_block(L)
    decls = [k for k in range(first, end) if L[k].strip()]
    if not decls:
        return None
    op = rng.random()
    if op < 0.45 and len(decls) >= 2:
        a, b = rng.sample(decls, 2)
        line = L.pop(a)
        L.insert(b, line)
        return "\n".join(L)
    if op < 0.8:
        pat = re.compile(r"^(\s*(?:register\s+)?(?:(?:const|unsigned|signed|struct)\s+)*[A-Za-z_]\w*)\s+"
                         r"([A-Za-z_]\w*(?:\s*\[[^\]]*\])?(?:\s*,\s*[A-Za-z_]\w*(?:\s*\[[^\]]*\])?)+);\s*$")
        cand = [k for k in decls if pat.match(L[k])]
        if not cand:
            return None
        k = rng.choice(cand)
        m = pat.match(L[k])
        names = [n.strip() for n in m.group(2).split(",")]
        rng.shuffle(names)
        if rng.random() < 0.5:
            L[k] = "%s %s;" % (m.group(1), ", ".join(names))
        else:
            ind = re.match(r"\s*", L[k]).group(0)
            L[k:k + 1] = ["%s %s;" % (m.group(1), n) if i == 0 else "%s%s %s;" % (ind, m.group(1).strip(), n)
                          for i, n in enumerate(names)]
        return "\n".join(L)
    pat = re.compile(r"^(\s*(?:register\s+)?(?:(?:const|unsigned|signed|struct)\s+)*[A-Za-z_]\w*)\s+"
                     r"([A-Za-z_]\w*(?:\s*\[[^\]]*\])?(?:\s*,\s*[A-Za-z_]\w*(?:\s*\[[^\]]*\])?)*);\s*$")
    cand = [k for k in decls if k + 1 in decls and pat.match(L[k]) and pat.match(L[k + 1])
            and pat.match(L[k]).group(1).strip() == pat.match(L[k + 1]).group(1).strip()]
    if not cand:
        return None
    k = rng.choice(cand)
    m1, m2 = pat.match(L[k]), pat.match(L[k + 1])
    L[k:k + 2] = ["%s %s, %s;" % (m1.group(1), m1.group(2), m2.group(2))]
    return "\n".join(L)


def m_register(body, rng):
    """SHC (P9.640): add or drop `register` on a local declaration of the top block."""
    L = _lines(body)
    first, end = _decl_block(L)
    scalar = re.compile(r"\s*(?:register\s+)?(?:%s|float|double)\s|[^=]*\*" % "|".join(INT_TYPES))
    cand = [k for k in range(first, end) if scalar.match(L[k])]
    if not cand:
        return None
    k = rng.choice(cand)
    if re.match(r"\s*register\s", L[k]):
        L[k] = re.sub(r"^(\s*)register\s+", r"\1", L[k])
    else:
        L[k] = re.sub(r"^(\s*)", r"\1register ", L[k], count=1)
    return "\n".join(L)


def m_index_form(body, rng):
    """SHC: `p[e]` <-> `*(p + e)` (outside the declarations)."""
    L = _lines(body)
    cand = [k for k, l in enumerate(L) if l.strip() and not _is_decl(l)]
    if not cand:
        return None
    k = rng.choice(cand)
    if rng.random() < 0.5:
        pat = r"(?<![\w>.\]])([A-Za-z_]\w*)\[(%s)\]" % OPERAND
        nl = _sub_random(L[k], pat, lambda m: "*(%s + %s)" % (m.group(1), m.group(2)), rng)
    else:
        pat = r"\*\(([A-Za-z_]\w*) \+ (%s)\)" % OPERAND
        nl = _sub_random(L[k], pat, lambda m: "%s[%s]" % (m.group(1), m.group(2)), rng)
    if nl is None:
        return None
    L[k] = nl
    return "\n".join(L)


def m_compound(body, rng):
    """SHC: `x = x OP e;` <-> `x OP= e;` (x a plain variable)."""
    ops = r"\+|-|\*|&|\||\^|<<|>>"
    if rng.random() < 0.5:
        pat = r"(?m)^(\s*)([A-Za-z_]\w*) = \2 (%s) ([^;]+);" % ops
        return _sub_random(body, pat, lambda m: "%s%s %s= %s;" % (m.group(1), m.group(2), m.group(3),
                                                                   m.group(4)), rng)
    pat = r"(?m)^(\s*)([A-Za-z_]\w*) (%s)= ([^;]+);" % ops

    def repl(m):
        e = m.group(4).strip()
        e = e if re.fullmatch(OPERAND, e) else "(%s)" % e
        return "%s%s = %s %s %s;" % (m.group(1), m.group(2), m.group(2), m.group(3), e)
    return _sub_random(body, pat, repl, rng)


BODY_MUTATIONS = [m_swap_lines, m_swap_lines, m_commute, m_mirror_cmp, m_local_type, m_cast,
                  m_increment, m_split_decl, m_truth, m_hoist, m_hoist, m_inline_local]
# SHC: the same rules, plus declaration order, `register`, index form and compound assignment
SHC_MUTATIONS = BODY_MUTATIONS + [m_decl_order, m_decl_order, m_register, m_index_form, m_compound]
MUTATIONS = BODY_MUTATIONS       # chosen in main()
OPT_PRAGMAS = False              # --opt-pragmas (mwshc only; forbidden in a proof, P8.326)


# a variant = (pragmas: frozenset, body: str)
def mutate(var, rng):
    prag, body = var
    for _ in range(rng.choice([1, 1, 1, 2, 2, 3])):
        if OPT_PRAGMAS and rng.random() < 0.12:
            p = rng.choice(PRAGMAS)
            prag = prag ^ {p}
            continue
        for _ in range(8):
            nb = rng.choice(MUTATIONS)(body, rng)
            # never introduce `volatile` (artificial re-reads are refused in a proof)
            if nb is not None and nb.count("volatile") <= body.count("volatile"):
                body = nb
                break
    return (frozenset(prag), body)


def render(head, tail, var):
    prag, body = var
    if not prag:
        return head + body + tail
    i = head.rfind("// @addr ")
    on = "".join("#pragma %s off\n" % p for p in sorted(prag))
    end = tail.index("}") + 1
    nl = tail.find("\n", end)
    nl = len(tail) if nl < 0 else nl
    off = "".join("\n#pragma %s reset" % p for p in sorted(prag))
    return head[:i] + on + head[i:] + body + tail[:nl] + off + tail[nl:]


# ---------------------------------------------------------------- scoring
def score(text, addr, workdir, name):
    path = Path(workdir) / name
    path.write_text(text)
    try:
        r = subprocess.run([sys.executable, str(MW), str(path)], capture_output=True, text=True,
                           timeout=120, env=os.environ)
    except subprocess.TimeoutExpired:
        return None
    for line in r.stdout.splitlines():
        if line.startswith(addr):
            if line.rstrip().endswith("MATCH"):
                return 0
            m = re.search(r"DIFF at \+0x[0-9a-f]+ \((\d+) bytes\)", line)
            if m:
                return int(m.group(1))
    return None


def _worker(args):
    text, addr, workdir, name = args
    return score(text, addr, workdir, name)


# ---------------------------------------------------------------- search
def shc_version(path, src):
    """SHC version of FILE: its `// @compiler shc-VERSION`, else 5.1r13 for a file of
    tests/mwshc/shc/; None for mwshc."""
    m = re.search(r"//\s*@compiler\s+shc-v?(\d\.\dr\d\d)", src)
    if m:
        return m.group(1)
    if Path(path).resolve().parent == ROOT / "tests" / "mwshc" / "shc":
        return "5.1r13"
    return None


def full_source(src, deftext, addr, sym, body):
    """The original file (every `@addr` tag kept) with the body of the target replaced and its
    own tag in place of its `// near` line: what the main agent would integrate."""
    head, _, tail = split_function(src, deftext)
    i = head.rfind(deftext)
    line0 = head.rfind("\n", 0, i) + 1
    if not re.search(r"//\s*@addr\s+%s\b" % addr, head, flags=re.I):
        head = head[:line0] + "// @addr %s %s\n" % (addr, sym) + head[line0:]
    return head + body + tail


def verify(text, addr, workdir, name):
    """Recheck a MATCH with tools/mw_compare.py: (target matches, output lines)."""
    path = Path(workdir) / name
    path.write_text(text)
    r = subprocess.run([sys.executable, str(MW), str(path)], capture_output=True, text=True,
                       timeout=300, env=os.environ)
    lines = (r.stdout + r.stderr).strip().splitlines()
    ok = any(l.startswith(addr) and l.rstrip().endswith("MATCH") for l in lines)
    return ok, lines


def image_gap(addr):
    """Distance to the next function of symbols/functions.csv (size check of a MATCH)."""
    try:
        starts = sorted(int(l.split(",")[0], 16) for l in
                        (ROOT / "symbols" / "functions.csv").read_text().splitlines()[1:] if l)
    except (OSError, ValueError):
        return None
    a = int(addr, 16)
    nxt = [x for x in starts if x > a]
    return nxt[0] - a if nxt else None


def main():
    global C89, MUTATIONS, OPT_PRAGMAS
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("file")
    ap.add_argument("addr")
    ap.add_argument("--sym", required=True)
    ap.add_argument("--def", dest="deftext", required=True)
    ap.add_argument("--iters", type=int, default=3000)
    ap.add_argument("--jobs", type=int, default=max(1, (os.cpu_count() or 2) - 2))
    ap.add_argument("--out")
    ap.add_argument("--seed", type=int, default=2026)
    ap.add_argument("--pool", type=int, default=12)
    ap.add_argument("--max-minutes", type=float, default=0)
    ap.add_argument("--opt-pragmas", action="store_true",
                    help="mwshc only: also toggle #pragma opt_*/peephole/scheduling around the "
                         "function (forbidden in a proof, P8.326: a hint only)")
    a = ap.parse_args()
    addr = a.addr.upper()
    out = Path(a.out or ROOT / "build" / "permute" / addr)
    out.mkdir(parents=True, exist_ok=True)
    os.environ.setdefault("MWSHC_DIR", str(ROOT / "tools/external/codewarrior-dc/Command_Line_Tools"))
    os.environ.setdefault("WIBO", str(ROOT / "tools/external/wibo/wibo"))
    src = Path(a.file).read_text()
    shc = shc_version(a.file, src)
    ext = ".cpp"
    if shc:
        root = Path(os.environ.get("SHC_ROOT", ROOT / "tools" / "external" / "shc"))
        bindir = root / ("shc-v" + shc) / "bin"
        if not any((bindir / e).is_file() for e in ("shc.exe", "SHC.EXE")):
            print("permute: SHC %s introuvable (%s)" % (shc, bindir), file=sys.stderr)
            return 2
        if a.opt_pragmas:
            print("permute: --opt-pragmas ne vaut que pour mwshc", file=sys.stderr)
            return 2
        if not re.search(r"//\s*@compiler\s+shc-", src):
            src = "// @compiler shc-%s\n" % shc + src
        C89, MUTATIONS, ext = True, SHC_MUTATIONS, ".c"
    OPT_PRAGMAS = a.opt_pragmas
    TYPES.update(field_types(src))
    for inc in re.findall(r'#include\s+"(include/[^"]+)"', src):
        p = ROOT / "tests" / "mwshc" / inc
        if p.exists():
            TYPES.update({k: v for k, v in field_types(p.read_text()).items() if k not in TYPES})
    head, body, tail = prepare(src, addr, a.sym, a.deftext)
    work = Path(tempfile.mkdtemp(prefix="permute-%s-" % addr, dir=out))
    rng = random.Random(a.seed)
    start = (frozenset(), body)
    s0 = score(render(head, tail, start), addr, work, "base" + ext)
    if s0 is None:
        print("permute: la forme de départ ne compile pas ou %s est introuvable" % addr, file=sys.stderr)
        shutil.rmtree(work, ignore_errors=True)
        return 2
    print("permute %s (%s) : départ %d octets d'écart" % (addr, "SHC " + shc if shc else "mwshc", s0))
    if s0 == 0:
        print("permute %s : la forme de départ correspond déjà" % addr)
        shutil.rmtree(work, ignore_errors=True)
        return 0
    pool = [(s0, start)]
    seen = {hashlib.md5(render(head, tail, start).encode()).hexdigest()}
    log = open(out / "log.csv", "w", newline="")
    w = csv.writer(log)
    w.writerow(["round", "tried", "best"])
    tried, rnd, t0 = 0, 0, time.time()
    best, best_var = s0, start
    idle = 0
    with mp.Pool(a.jobs) as P:
        while tried < a.iters and best > 0:
            if a.max_minutes and time.time() - t0 > 60 * a.max_minutes:
                break
            rnd += 1
            batch = []
            while len(batch) < a.jobs * 2:
                parent = pool[min(int(rng.expovariate(0.5)), len(pool) - 1)][1]
                if shc and rng.random() < 0.1:   # SHC: also restart from the start form
                    parent = start
                batch.append(mutate(parent, rng))
            texts, keep = [], []
            for v in batch:
                t = render(head, tail, v)
                h = hashlib.md5(t.encode()).hexdigest()
                if h in seen:
                    continue
                seen.add(h)
                texts.append((t, addr, str(work), "v%d_%d%s" % (rnd, len(texts), ext)))
                keep.append(v)
            if not texts:
                idle += 1
                if idle > 2000:   # every mutation of the pool already tried
                    print("permute %s : plus de variante nouvelle (mutations épuisées)" % addr)
                    break
                continue
            idle = 0
            for v, s in zip(keep, P.map(_worker, texts)):
                tried += 1
                if s is None:
                    continue
                if s < best:
                    best, best_var = s, v
                    print("  essai %d : %d octets" % (tried, s))
                    (out / ("best" + ext)).write_text(render(head, tail, v))
                pool.append((s, v))
            pool.sort(key=lambda x: x[0])
            pool = pool[:a.pool]
            w.writerow([rnd, tried, best])
            log.flush()
    log.close()
    dt = time.time() - t0
    if best == 0:
        # counter-check: the whole original file (all its tags, relocations to its other functions
        # checked) with the new body, through tools/mw_compare.py
        text = full_source(src, a.deftext, addr, a.sym, best_var[1])
        if best_var[0]:
            text = render(head, tail, best_var)   # --opt-pragmas: hint only, never a proof
        ok, lines = verify(text, addr, work, "check" + ext)
        _, before = verify(src, addr, work, "orig" + ext)
        shutil.rmtree(work, ignore_errors=True)
        for l in lines:
            print("  | " + l)
        was = {l.split()[0] for l in before if re.match(r"[0-9A-F]{8} .* MATCH$", l.rstrip())}
        now = {l.split()[0] for l in lines if re.match(r"[0-9A-F]{8} .* MATCH$", l.rstrip())}
        if was - now:
            print("  voisines cassées par la variante : %s" % " ".join(sorted(was - now)))
            ok = False
        if not ok:
            (out / ("false-match" + ext)).write_text(text)
            print("permute %s : MATCH non confirmé par mw_compare.py (%s)" % (addr, out / ("false-match" + ext)))
            return 1
        gap = image_gap(addr)
        size = next((int(m.group(1)) for l in lines if l.startswith(addr)
                     for m in [re.search(r"\s(\d+) bytes \(", l)] if m), None)
        if gap is not None and size is not None and size != gap:
            print("  taille %d octets, %d jusqu'à la fonction suivante de functions.csv "
                  "(alignement ou pool à vérifier)" % (size, gap))
        (out / ("match" + ext)).write_text(text)
        print("permute %s : MATCH après %d essais en %.0f s (%s)%s" % (
            addr, tried, dt, out / ("match" + ext),
            " ; pragmas opt_* : indice seulement, interdit dans une preuve (P8.326)" if best_var[0] else ""))
        return 0
    shutil.rmtree(work, ignore_errors=True)
    print("permute %s : meilleur écart %d octets après %d essais (%.0f s)" % (addr, best, tried, dt))
    return 1


if __name__ == "__main__":
    sys.exit(main())
