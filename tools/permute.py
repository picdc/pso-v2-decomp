#!/usr/bin/env python3
"""Search source variants of one near-miss function until mwshc or SHC emits the image bytes.

A near miss is a function whose best source form compiles to almost the right bytes (a few
registers permuted, an instruction scheduled elsewhere). Sub-agents stop after ~6 forms to save
usage; this tool tries thousands, for free, on the local CPU. Nothing it finds is trusted: a variant counts only when tools/mw_compare.py reports
MATCH, and the main agent then reads it and integrates it like any other proof (docs/171, docs/223).

The target function must be defined in FILE (its best form, without `@addr`). The tool copies FILE
into a work directory, inserts `// @addr ADDR SYM` before the definition, mutates the function body
and scores each variant by the number of differing bytes (0 = MATCH). The other `@addr` tags of the
file stay (phase 125, docs/229-near-6-lot4.md): a relocation of the target to another tagged
function of the file is checked as in tools/mw_compare.py, so the score is the gap mw_compare.py
prints for the whole file (8C226054: 43; with --raw, the other tags removed as in phases 69 to 124,
those relocations are masked: 39). If the whole file does not compare, the tool falls back to --raw. Search: parallel hill climbing over a pool of the best variants (ties accepted), with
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
`x = x OP e` <-> `x OP= e`. Scopes (phase 124, docs/228-near-5-lot1, P8.2580; both compilers,
off with --no-scope): hoist the declaration of a block local (inner block, for-init, middle of
the body) to the top block, its initializer kept in place as an assignment (homonyms of sibling
blocks merged only when each block writes before reading; never a static, an initialized array,
a name of a parameter/member/global used elsewhere); sink a top declaration into the only block
that uses it; mwshc: move a top declaration without initializer (SHC: m_decl_order). No mutation introduces `volatile` (refused in a proof); none adds an
inline helper returning a constant (P9.946: admitted with a comment, to write by hand).

Meaning guards (phase 125, docs/229-near-6-lot4.md; forms refused by hand in phases 122 to 124),
checked before the compilation:
  - braceless if/else/loop: no statement swapped into or out of the controlled statement
    (m_swap_lines), no temporary inserted there (m_hoist);
  - temporaries `_tN` (every variant, _temps_ok): written once, by a plain `_tN = e` that starts a
    statement, before any read; read only after it in the same block and the same `case`; never
    incremented, reassigned or address-taken in place of the variable (the loop that no longer
    advances);
  - m_hoist: no copy of a written operand, none from a loop header, from the controlled part of a
    one-line `if (c) stmt;` or right of `&&` `||` `?`; the reuse of the copy stops at the end of
    its block, at a `case` label, before a write of the expression (or of a name it reads) and,
    for a member, a global or a parameter, before a call (read before the call that writes);
  - m_increment: `i++` <-> `++i` <-> `i += 1` only where the value is unused (statement or step of
    a for header).
Not guarded: a swap of two dependent statements (`info.type = 9;` and a call reading `info`), a
cast that truncates, a mirrored or inverted comparison: read every result.
`--opt-pragmas` (mwshc only, off by default) also wraps the function in `#pragma opt_* off` ...
`reset` (and peephole, scheduling): forbidden in a proof (P8.326), a hint of the form to write.

A local LLM (mistral-small 24B through Ollama) was tried as a variant source and dropped: one call
takes ~30 s for four variants, against ~100 rule variants per second.

Usage:
  python3 tools/permute.py FILE ADDR --sym SYM --def TEXT [--iters N] [--jobs J] [--out DIR]
                           [--seed S] [--pool P] [--max-minutes M] [--opt-pragmas] [--no-scope]
                           [--raw]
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


def prepare(src, addr, sym, deftext, keep_tags=True):
    """Source with the target tag in place of its `// near` line; returns (head_with_tag, body,
    tail). The other `@addr` tags stay (phase 125): their functions resolve the relocations of
    the target as in tools/mw_compare.py (a call to a tagged function of the file is checked, not
    masked), so the score is the gap that mw_compare.py prints for the whole file (8C226054: 43,
    not 39). keep_tags=False: every other tag removed (the measure of phases 69 to 124)."""
    if keep_tags:
        src = re.sub(r"^[ \t]*//\s*@addr\s+%s\b.*\n" % re.escape(addr), "", src, flags=re.M | re.I)
    else:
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


# ---------------------------------------------------------------- meaning guards (phase 125)
# A result of the search is read by hand before integration; the guards below refuse, before the
# compilation, the forms that were refused by hand in phases 122 to 124 (docs/229-near-6-lot4.md):
# a statement slipped under a braceless if/else/loop, a temporary incremented in place of the
# variable (the loop no longer advances), a copy read before it is written (other `case`, other
# block, before its assignment), a copy kept over a write of the variable.
WRITE_OP = re.compile(r"\s*(?:\+\+|--|(?:<<|>>|[-+*/%&|^])?=(?!=))")
CALL = re.compile(r"(?<![\w.>])([A-Za-z_]\w*)\s*\(")
NOT_CALL = ("if", "while", "for", "switch", "return", "sizeof", "case", "do", "else")
START_TEMPS = set()   # `_tN` names of the start form (main): not checked


def _code(line):
    """The line without its `//` comment, stripped."""
    return re.sub(r"//.*$", "", line).strip()


def _prev_code(L, k):
    """The previous line of code before L[k] (blank and comment lines skipped), stripped; ''."""
    j = k - 1
    while j >= 0:
        c = _code(L[j])
        if c and not c.startswith(("/*", "*")):
            return c
        j -= 1
    return ""


def _braceless_header(c):
    """True when the code line c opens a statement without braces: `if (...)`, `else`, a loop
    header, `do`, or any line ending with `)` (conservative: a multi-line condition)."""
    if not c or c.startswith("#"):
        return False
    return c.endswith(")") or bool(re.fullmatch(r"(?:\}\s*)?(?:else|do)", c))


def _is_write(mask, o, n):
    """True when the occurrence of the name at offset o (length n) is written or has its address
    taken: `x = `, `x += `, `x++`, `++x`, `&x`."""
    a = mask.rfind("\n", 0, o) + 1
    pre = mask[a:o]
    return bool(WRITE_OP.match(mask[o + n:])) or pre.rstrip().endswith(("++", "--")) \
        or bool(re.search(r"(?:^|[(,=!?:;{}]|\breturn)\s*&\s*$", pre))


def _temps_ok(body):
    """Every new temporary `_tN` (m_hoist) is written once, by a plain assignment at the start of
    a statement that is not under a braceless if/else/loop, before any read; its reads lie after
    it in the same block, with no `case`/`default` label of that block in between."""
    mask = _mask(body)
    names = set(re.findall(r"(?<![\w.>])(_t\d+)\b", mask)) - START_TEMPS
    if not names:
        return True
    depth, pairs = _blocks(mask)
    L = mask.split("\n")
    for n in names:
        occ = []
        for m in re.finditer(r"(?<![\w.>])%s\b" % n, mask):
            a = mask.rfind("\n", 0, m.start()) + 1
            b = mask.find("\n", m.start())
            line = mask[a:len(mask) if b < 0 else b]
            if re.fullmatch(r"\s*(?:register\s+)?[A-Za-z_][\w\s]*?\**\s*%s\s*;\s*" % n, line):
                continue   # C89 declaration without initializer
            occ.append(m.start())
        if not occ:
            continue
        o = occ[0]
        a = mask.rfind("\n", 0, o) + 1
        k = mask.count("\n", 0, o)
        if not re.match(r"\s*=(?!=)", mask[o + len(n):]) \
                or not re.fullmatch(r"\s*(?:(?:register|const|unsigned|signed|struct)\s+)*(?:[A-Za-z_]\w*\s*\**\s*)?",
                                    mask[a:o]) \
                or _braceless_header(_prev_code(L, k)):
            return False   # read before written, or written under a braceless statement
        if any(_is_write(mask, u, len(n)) for u in occ[1:]):
            return False   # incremented or reassigned in place of the variable
        encl = [p for p in pairs if p[0] < o < p[1]]
        blk = min(encl, key=lambda p: p[1] - p[0]) if encl else (-1, len(mask))
        if any(not (blk[0] < u < blk[1]) for u in occ[1:]):
            return False   # read in another block (not written on that path)
        d = depth[o]
        last = occ[-1]
        for m in re.finditer(r"(?m)^\s*(?:case\b|default\s*:)", mask[o:last]):
            if depth[o + m.end() - 1] == d:
                return False   # read in another case of the switch
    return True


def m_swap_lines(body, rng):
    L = _lines(body)
    # never the body of a braceless if/else/loop (phase 125: 8C168D64, `continue` made unconditional)
    cand = [k for k in range(len(L) - 1) if _simple(L[k]) and _simple(L[k + 1])
            and not _braceless_header(_prev_code(L, k))]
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
        # value unused only (phase 125): a whole statement or the step of a for header;
        # `a = i++` -> `a = ++i` would change a
        a = body.rfind("\n", 0, m.start()) + 1
        pre = body[a:m.start()]
        if not (pre.strip() == "" or pre.rstrip().endswith(";") and body[m.end():].lstrip().startswith(")")
                or pre.rstrip().endswith(",") and re.match(r"\s*for\s*\(", pre)):
            return None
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


def _hoist_site(l, s):
    """True when an expression at offset s of line l may be evaluated before the statement of
    the line (phase 125): not in a loop header (the copy would freeze the loop), not in an
    `else` line, not in the controlled part of a one-line `if (...) stmt;`, not right of
    `&&`, `||` or `?` (short-circuit: the copy would read what the condition guards)."""
    c = l.strip()
    if re.match(r"(?:\}\s*)?(?:for|while|do|else)\b", c) or c.startswith("}"):
        return False
    if re.search(r"&&|\|\||\?", l[:s]):
        return False
    m = re.match(r"\s*if\s*\(", l)
    if m:
        j, par = m.end(), 1
        while j < len(l) and par:
            par += {"(": 1, ")": -1}.get(l[j], 0)
            j += 1
        if s >= j or par:
            return False
    return True


def _rest_end(L, k, expr, local):
    """Last line (exclusive) of the reuse of a copy made at line k: the end of the block of
    line k, cut before a `case`/`default` label of that block, before the first write of the
    expression (or of a variable it reads) and, for a member, a global or a parameter, before the
    first call; a cut inside a nested statement moves to that statement's first line."""
    mask = _mask("\n".join(L))
    depth, pairs = _blocks(mask)
    offs, o = [], 0
    for l in L:
        offs.append(o)
        o += len(l) + 1
    ML = mask.split("\n")

    def dep(j):
        l = ML[j]
        return depth[offs[j] + len(l) - len(l.lstrip())] if l.strip() else depth[offs[j]]
    lk = offs[k] + len(ML[k]) - len(ML[k].lstrip())
    d = depth[lk]
    encl = [p for p in pairs if p[0] < lk < p[1]]
    stop = mask.count("\n", 0, min(encl, key=lambda p: p[1] - p[0])[1]) if encl else len(L)
    parts = [p for p in re.split(r"->|\.", expr) if p]
    end = k + 1
    while end < stop:
        l = ML[end]
        lead = offs[end] + len(l) - len(l.lstrip())
        if re.match(r"\s*(?:case\b|default\s*:)", l) and depth[lead] == d:
            break
        bad = any(_is_write(mask, offs[end] + m.start(1), len(m.group(1)))
                  for m in re.finditer(r"(?<![\w])(%s)\b" % "|".join(map(re.escape, set(parts))), l))
        if not local and any(m.group(1) not in NOT_CALL for m in CALL.finditer(l)):
            bad = True
        if bad:
            while end > k + 1 and (dep(end) > d or _braceless_header(_prev_code(L, end))):
                end -= 1
            break
        end += 1
    return end


def m_hoist(body, rng):
    """Move an expression (a member chain or a variable) into a new local declared just before
    the statement that uses it; optionally reuse it for the rest of the block. Meaning guards
    (phase 125): never under a braceless if/else/loop, never a written operand, never from a
    loop header, a one-line if body or a short-circuit operand; the reuse stops at the end of the
    block, at a `case` label, at a write and (non-local expression) at a call."""
    L = _lines(body)
    cand = []
    for k, l in enumerate(L):
        if not l.strip() or l.strip().startswith(("//", "#", "case", "default")):
            continue
        if _braceless_header(_prev_code(L, k)):
            continue   # the copy would become the controlled statement (phase 125)
        for m in re.finditer(r"(?<![\w>.])([A-Za-z_]\w*(?:(?:->|\.)[A-Za-z_]\w*)+|[A-Za-z_]\w*)(?![\w(])", l):
            e = m.group(1)
            t = _type_of(e)
            if t and not l.lstrip().startswith(t) and "=" not in l[m.end():m.end() + 2].replace("==", "") \
                    and not l[:m.start()].rstrip().endswith("&") \
                    and not _is_write(l, m.start(), len(e)) and _hoist_site(l, m.start()):
                cand.append((k, m.start(), m.end(), e, t))
    if not cand:
        return None
    k, s, e_, expr, t = rng.choice(cand)
    name = "_t%d" % rng.randrange(1000)
    if re.search(r"\b%s\b" % name, body):
        return None
    ind = re.match(r"\s*", L[k]).group(0)
    if rng.random() < 0.5:
        L[k] = L[k][:s] + name + L[k][e_:]
    else:
        local = bool(re.fullmatch(r"[A-Za-z_]\w*", expr)) and \
            bool(re.search(r"(?m)^\s*(?:register\s+)?[A-Za-z_][\w\s]*?\**\s*\b%s\s*[=;,\[]" % re.escape(expr), body))
        end = _rest_end(L, k, expr, local)
        pat = r"(?<![\w>.])%s(?![\w(])" % re.escape(expr)
        L[k] = re.sub(pat, name, L[k])
        for j in range(k + 1, end):
            L[j] = re.sub(pat, name, L[j])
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


# ---------------------------------------------------------------- scope mutations (phase 124, P8.2580)
# A local declared in an inner block (`if`, loop, `case` body, bare `{}`), in a `for (T i = ...)` header
# or in the middle of the body moves to the top block of the function (P8.2580: mwshc allocates the
# registers by the scope of the declarations); the inverse sinks a top declaration into the only block
# that uses it. Both keep the meaning: the names are bound with a scope analysis (comments and strings
# masked), and a merge of homonymous locals into one is allowed only when each block writes the
# variable before reading it.
SCOPE_DECL = re.compile(r"^(\s*)((?:register\s+)?(?:(?:unsigned|signed|struct)\s+)*[A-Za-z_]\w*"
                        r"(?:\s*\*+\s*|\s+))([A-Za-z_]\w*)\s*(\[[^\]=]*\])?\s*(?:=\s*([^;]+?))?\s*;\s*$")
FOR_DECL = re.compile(r"\bfor\s*\(\s*((?:(?:unsigned|signed)\s+)?[A-Za-z_]\w*(?:\s*\*+\s*|\s+))"
                      r"([A-Za-z_]\w*)\s*=")
NOT_SCOPE_TYPE = NOT_TYPE + ("static", "extern", "typedef", "const", "volatile", "if", "while", "switch")


def _mask(body):
    """body with comments and string/char literals blanked (same length, newlines kept)."""
    out, k, n = list(body), 0, len(body)
    while k < n:
        if body.startswith("//", k):
            e = body.find("\n", k)
            e = n if e < 0 else e
            out[k:e] = " " * (e - k)
            k = e
        elif body.startswith("/*", k):
            e = body.find("*/", k + 2)
            e = n if e < 0 else e + 2
            out[k:e] = ["\n" if c == "\n" else " " for c in body[k:e]]
            k = e
        elif body[k] in "\"'":
            q, e = body[k], k + 1
            while e < n and body[e] != q:
                e += 2 if body[e] == "\\" else 1
            out[k + 1:e] = " " * (e - k - 1)
            k = e + 1
        else:
            k += 1
    return "".join(out)


def _blocks(mask):
    """(depth per offset, list of (open, close) brace pairs of the body)."""
    depth, d, stack, pairs = [0] * (len(mask) + 1), 0, [], []
    for i, c in enumerate(mask):
        if c == "{":
            stack.append(i)
            d += 1
        depth[i] = d
        if c == "}":
            if stack:
                pairs.append((stack.pop(), i))
            d -= 1
    depth[len(mask)] = d
    return depth, pairs


def _scope_info(body):
    """Locals of the body: list of dicts {name, type, arr, init, kind, pos, line, end, depth}.
    kind: 'top' (depth 0), 'block' (inner block), 'for' (for-init); [pos, end) is the scope."""
    mask = _mask(body)
    depth, pairs = _blocks(mask)
    L = mask.split("\n")
    out, off = [], 0
    for k, l in enumerate(L):
        d = depth[off + len(l) - len(l.lstrip())] if l.strip() else depth[off]
        m = SCOPE_DECL.match(l)
        if m and not l.strip().startswith(NOT_SCOPE_TYPE) and m.group(2).strip() not in NOT_SCOPE_TYPE \
                and "(" not in m.group(2):
            pos = off + len(m.group(1))
            encl = [p for p in pairs if p[0] < pos < p[1]]
            end = min(encl, key=lambda p: p[1] - p[0])[1] if encl else len(body)
            out.append(dict(name=m.group(3), type=re.sub(r"\s*\*\s*", "*", m.group(2).strip()),
                            arr=m.group(4), init=m.group(5), kind="block" if encl else "top",
                            pos=pos, line=k, end=end, depth=len(encl)))
        for f in FOR_DECL.finditer(l):
            pos = off + f.start()
            # scope: the header and the braced body that follows `)`
            j, par = off + f.end(), 1
            while j < len(mask) and par:
                par += {"(": 1, ")": -1}.get(mask[j], 0)
                j += 1
            rest = mask[j:].lstrip()
            if not rest.startswith("{"):
                continue
            o = j + (len(mask[j:]) - len(rest))
            end = next((c for (a, c) in pairs if a == o), None)
            if end is None:
                continue
            encl = [p for p in pairs if p[0] < pos < p[1]]
            out.append(dict(name=f.group(2), type=re.sub(r"\s*\*\s*", "*", f.group(1).strip()), arr=None,
                            init="", kind="for", pos=pos, line=k, end=end, depth=len(encl)))
        off += len(l) + 1
    return mask, depth, pairs, out


def _uses(mask, name):
    """Offsets of the identifier `name` (not a member: not after `.`, `->` or `::`)."""
    return [m.start() for m in re.finditer(r"(?<![\w.>:])%s\b" % re.escape(name), mask)
            if not mask[:m.start()].rstrip().endswith(("->", ".", "::"))]


def _binding(o, decls, name):
    """Innermost declaration of `name` whose scope contains offset o (None: parameter, member or
    global)."""
    inside = [d for d in decls if d["name"] == name and d["pos"] <= o < d["end"]]
    return max(inside, key=lambda d: d["pos"]) if inside else None


def _writes_first(mask, depth, pairs, uses, block):
    """True when the first use in `block` (open, close) is an unconditional `x = ...` statement
    directly in that block (not under a braceless if/else/loop): the variable is dead on entry."""
    inb = [o for o in uses if block[0] < o < block[1]]
    if not inb:
        return True
    o = inb[0]
    if depth[o] != depth[block[0]]:
        return False
    a = mask.rfind("\n", 0, o) + 1
    if not re.fullmatch(r"\s*(?:for\s*\(\s*)?", mask[a:o]) or not re.match(r"\w+\s*=[^=]", mask[o:]):
        return False
    prev = mask[:a].rstrip()
    return prev.endswith((";", "{", "}")) and not re.search(r"\belse\s*$", prev)


def _top_insert(L, rng):
    """(index, indentation) for a new declaration in the top block of the body."""
    first, end = _decl_block(L)
    k = rng.randint(first, end)
    ref = L[first] if first < len(L) and L[first].strip() else "    x"
    return k, re.match(r"\s*", ref).group(0) or "    "


def _merge_ok(body, name):
    """After a merge: every use of the top `name` lies in a child block of the body that writes
    it before reading it (no value flows between the blocks)."""
    mask, depth, pairs, decls = _scope_info(body)
    tops = [d for d in decls if d["kind"] == "top" and d["name"] == name]
    if len(tops) != 1:
        return False
    X = tops[0]
    xline = mask.count("\n", 0, X["pos"])
    bound = [o for o in _uses(mask, name) if _binding(o, decls, name) is X and mask.count("\n", 0, o) != xline]
    kids = [p for p in pairs if depth[p[0]] == 1]
    groups = {}
    for o in bound:
        g = next((p for p in kids if p[0] < o < p[1]), None)
        if g is None:
            return False
        groups.setdefault(g, []).append(o)
    return all(_writes_first(mask, depth, pairs, us, g) for g, us in groups.items())


def _norm_type(t):
    return re.sub(r"\s*(\*+)\s*$", r" \1", re.sub(r"\s+", " ", t.strip()))


def m_hoist_decl(body, rng):
    """P8.2580: move the declaration of a block local (or of a for-init, or a declaration in the
    middle of the body) to the top block; its initializer stays in place as an assignment. One
    time in two, the homonyms of the other blocks follow (one shared local, as 8C118EF0)."""
    r = _hoist(body, rng)
    if r is None:
        return None
    nb, name = r
    if rng.random() < 0.5:
        for _ in range(8):
            r = _hoist(nb, rng, only=name)
            if r is None:
                break
            nb = r[0]
    return nb


def _hoist(body, rng, only=None):
    """(new body, name) or None; only: hoist a homonym of `name` into the top local only."""
    mask, depth, pairs, decls = _scope_info(body)
    L0 = _lines(body)
    first, end = _decl_block(L0)
    cand = [d for d in decls if (d["kind"] != "top" or d["line"] >= end)
            and (only is None or d["name"] == only)]
    rng.shuffle(cand)
    for D in cand[:8]:
        if (D["arr"] is not None and D["init"]) or (D["init"] and "{" in D["init"]):
            continue                      # initialized array or aggregate: no assignment form
        name, uses = D["name"], _uses(mask, D["name"])
        tops = [d for d in decls if d is not D and d["name"] == name and d["kind"] == "top"]
        outer = [d for d in decls if d is not D and d["name"] == name and d["kind"] != "top"
                 and d["pos"] < D["pos"] < d["end"]]
        if outer or len(tops) > 1:
            continue                      # nested in a homonym: the hoist would rebind its uses
        X0 = tops[0] if tops else None
        if X0 is None and any(_binding(o, decls, name) is None for o in uses):
            continue                      # a parameter, member or global of that name is used
        if X0 is not None and (_norm_type(X0["type"]) != _norm_type(D["type"]) or X0["init"] is not None
                               or X0["arr"] != D["arr"] or X0["pos"] > D["pos"]):
            continue
        L = list(L0)
        k = D["line"]
        ind = re.match(r"\s*", L[k]).group(0)
        if D["kind"] == "for":
            f = next((f for f in FOR_DECL.finditer(L[k]) if f.group(2) == name), None)
            if f is None:
                continue
            L[k] = L[k][:f.start(1)] + L[k][f.start(2):]
        elif D["init"] is not None:
            if C89:
                # C89: the assignment goes after the other declarations of the inner block
                j = k + 1
                while j < len(L) and _is_decl(L[j]) and "=" not in L[j]:
                    j += 1
                if j < len(L) and _is_decl(L[j]):
                    continue
                L.insert(j, "%s%s = %s;" % (ind, name, D["init"].strip()))
                del L[k]
            else:
                L[k] = "%s%s = %s;" % (ind, name, D["init"].strip())
        else:
            del L[k]
        if X0 is None:
            i, tind = _top_insert(L, rng)
            t = _norm_type(D["type"])
            L.insert(i, "%s%s%s%s%s;" % (tind, t, "" if t.endswith("*") else " ", name, D["arr"] or ""))
        nb = "\n".join(L)
        if X0 is not None and not _merge_ok(nb, name):
            continue
        return nb, name
    return None


def scope_seeds(body, rng, cap=80):
    """Start variants of the scope search (P8.2580): every local hoisted with all its homonyms
    (one name), every pair of names, and all names at once; tried before the random steps."""
    mask, depth, pairs, decls = _scope_info(body)
    first, end = _decl_block(_lines(body))
    names = []
    for d in decls:
        if (d["kind"] != "top" or d["line"] >= end) and d["name"] not in names:
            names.append(d["name"])

    def hoist_all(b, ns):
        for n in ns:
            for _ in range(8):
                r = _hoist(b, rng, only=n)
                if r is None:
                    break
                b = r[0]
        return b
    combos = [[n] for n in names] + [[a, b] for i, a in enumerate(names) for b in names[i + 1:]]
    if len(names) > 2:
        combos.append(names)
    out, seen = [], {body}
    for ns in combos:
        b = hoist_all(body, ns)
        if b not in seen:
            seen.add(b)
            out.append(b)
        if len(out) >= cap:
            break
    return out


def m_sink_decl(body, rng):
    """Inverse of m_hoist_decl: a top declaration without initializer whose uses all lie in one
    inner block (written there before being read) moves to that block."""
    mask, depth, pairs, decls = _scope_info(body)
    L = _lines(body)
    cand = [d for d in decls if d["kind"] == "top" and d["init"] is None and d["arr"] is None]
    rng.shuffle(cand)
    for D in cand[:6]:
        uses = [o for o in _uses(mask, D["name"]) if mask.count("\n", 0, o) != D["line"]
                and _binding(o, decls, D["name"]) is D]
        if not uses:
            continue
        encl = [p for p in pairs if all(p[0] < o < p[1] for o in uses)]
        if not encl:
            continue
        g = min(encl, key=lambda p: p[1] - p[0])
        if not _writes_first(mask, depth, pairs, uses, g):
            continue
        o = uses[0]
        k = mask.count("\n", 0, o)
        t = _norm_type(D["type"])
        sep = "" if t.endswith("*") else " "
        if not C89 and rng.random() < 0.5 and re.match(r"\s*%s\s*=[^=;]*;\s*$" % re.escape(D["name"]), L[k]):
            L[k] = re.sub(r"^(\s*)", lambda m: m.group(1) + t + sep, L[k], count=1)
        else:
            gk = mask.count("\n", 0, g[0])
            if L[gk].rstrip()[-1:] != "{":
                continue
            ind = re.match(r"\s*", L[gk + 1] if gk + 1 < len(L) else "").group(0) or "    "
            L.insert(gk + 1, "%s%s%s%s;" % (ind, t, sep, D["name"]))
        del L[D["line"]]
        return "\n".join(L)
    return None


def m_decl_move(body, rng):
    """mwshc: move a declaration without initializer elsewhere in the top block (the declarations
    with an initializer keep their order: their side effects stay in sequence)."""
    L = _lines(body)
    first, end = _decl_block(L)
    plain = [k for k in range(first, end) if L[k].strip() and "=" not in L[k]]
    if not plain or end - first < 2:
        return None
    a = rng.choice(plain)
    b = rng.choice([k for k in range(first, end) if k != a] or [a])
    line = L.pop(a)
    L.insert(b, line)
    return "\n".join(L)


BODY_MUTATIONS = [m_swap_lines, m_swap_lines, m_commute, m_mirror_cmp, m_local_type, m_cast,
                  m_increment, m_split_decl, m_truth, m_hoist, m_hoist, m_inline_local]
# SHC: the same rules, plus declaration order, `register`, index form and compound assignment
SHC_MUTATIONS = BODY_MUTATIONS + [m_decl_order, m_decl_order, m_register, m_index_form, m_compound]
# scopes (phase 124, P8.2580): hoist a block local to the top block, sink it back, order of the
# declarations without initializer (mwshc; SHC has m_decl_order); off with --no-scope. The search
# also starts with scope_seeds(): each name hoisted with its homonyms, each pair, all.
SCOPE_MUTATIONS = [m_hoist_decl, m_hoist_decl, m_hoist_decl, m_sink_decl]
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
            # never introduce `volatile` (artificial re-reads are refused in a proof); the new
            # temporaries keep the meaning (phase 125, _temps_ok)
            if nb is not None and nb.count("volatile") <= body.count("volatile") and _temps_ok(nb):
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
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0], epilog=(
        "Meaning guards (phase 125, docs/229-near-6-lot4.md): no statement moved under or out of a "
        "braceless if/else/loop; a temporary _tN is written once before any read, read in its block "
        "and its case only, never incremented in place of the variable; no copy from a loop header, "
        "a one-line if body or a short-circuit operand; ++/-- rewritten only where the value is "
        "unused. Not guarded: dependent swaps, truncating casts, inverted comparisons: read every "
        "result. Score: gap of mw_compare.py on the whole file (other @addr tags kept; --raw: "
        "removed)."))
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
    ap.add_argument("--no-scope", action="store_true",
                    help="without the scope mutations of phase 124 (hoist a block local to the top "
                         "block, sink it back, order of the top declarations): the search of phase 123")
    ap.add_argument("--raw", action="store_true",
                    help="remove the other @addr tags of the file (measure of phases 69 to 124: "
                         "relocations to the functions of the file masked, e.g. 8C226054: 39 "
                         "instead of 43)")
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
    if not a.no_scope:
        MUTATIONS = MUTATIONS + SCOPE_MUTATIONS + ([] if shc else [m_decl_move, m_decl_move])
    OPT_PRAGMAS = a.opt_pragmas
    TYPES.update(field_types(src))
    for inc in re.findall(r'#include\s+"(include/[^"]+)"', src):
        p = ROOT / "tests" / "mwshc" / inc
        if p.exists():
            TYPES.update({k: v for k, v in field_types(p.read_text()).items() if k not in TYPES})
    head, body, tail = prepare(src, addr, a.sym, a.deftext, keep_tags=not a.raw)
    START_TEMPS.update(re.findall(r"(?<![\w.>])(_t\d+)\b", body))
    work = Path(tempfile.mkdtemp(prefix="permute-%s-" % addr, dir=out))
    rng = random.Random(a.seed)
    start = (frozenset(), body)
    s0 = score(render(head, tail, start), addr, work, "base" + ext)
    if s0 is None and not a.raw:
        # another tag of the file does not resolve (mw_compare.py stops): the measure of phase 124
        head, body, tail = prepare(src, addr, a.sym, a.deftext, keep_tags=False)
        start = (frozenset(), body)
        s0 = score(render(head, tail, start), addr, work, "base" + ext)
        if s0 is not None:
            print("permute %s : autres @addr retirées (le fichier complet ne se compare pas) ; "
                  "relocations vers ses fonctions masquées" % addr)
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
    seeds = [] if a.no_scope else [(frozenset(), b) for b in scope_seeds(body, rng)]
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
            batch = seeds[:a.jobs * 2]
            seeds = seeds[a.jobs * 2:]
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
