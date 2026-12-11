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
Dependence guards (phase 126, docs/230-near-7-lot6.md), from a conservative reading of each
statement (names read and written, named memory, access through a pointer, call):
  - m_swap_lines: two whole statements, no jump or label, neither writes what the other reads or
    writes, neither calls or writes through a pointer while the other touches memory, no named
    global/member written while the other goes through a pointer (`info.type = 9;` and a call
    reading `&info` stay in order);
  - m_inline_local: the local is declared once and written once (no `&x`); the initializer has no
    side effect (a call moves only into the very next statement, unconditionally evaluated);
    nothing that may run between the definition and the use (loops included) writes what it
    reads or, if it reads memory, calls or writes through a pointer; the conversion to the type
    of the local stays as a cast;
  - m_commute, m_mirror_cmp: only where both operands bind to the operator alone (not
    `x - a + b`, `a + b * c`, `-a + b`, `(long)a + b`); m_compound: `x = x OP e` -> `x OP= e`
    only when e binds tighter than OP; m_index_form: not before `[ . -> ++ -- (`;
  - m_cast: only a cast that keeps the value and the type after promotion of an operand of known
    integer type (no truncation, no change of sign; never a float, a pointer, a name of two types);
  - m_hoist: no copy of a name declared with two types in the file; C89 split and declaration
    moves: no initializer reordered with one it depends on.
Not guarded: a change of the type of a local (m_local_type may truncate), a C++ object whose
constructor moves with its declaration: read every result.
Types outside the body (phase 127, docs/231-near-8-lot6.md; --types, off by default): the return
type and the integer parameter types of the inline helpers, inline methods and inline
constructors of the file that the target calls (directly or through such a helper), and of the
prototypes of its callees, are search variables (one step in ten; each admitted type alone is
tried first; after a MATCH, every type change that is not needed is dropped). The declarations of one function (prototype, in-class declaration, inline
definition) change together. A type changes only when the value is kept: the returned expression
or every argument of known range fits both types (prototype return: widening only); no change of
promoted signedness where the value meets < > <= >= / %. Never for a function with an `@addr`
in the file, a non-inline definition, same-length overloads, the target itself, nor (C++) the
parameters of a prototype whose decorated name an `@sym` entry gives in full. A variant with type
edits that makes another function of the file stop matching is refused (each variant, not only
the final check). The order of the top declarations is already a mutation (m_decl_move,
m_decl_order).
`--opt-pragmas` (mwshc only, off by default) also wraps the function in `#pragma opt_* off` ...
`reset` (and peephole, scheduling): forbidden in a proof (P8.326), a hint of the form to write.

A local LLM (mistral-small 24B through Ollama) was tried as a variant source and dropped: one call
takes ~30 s for four variants, against ~100 rule variants per second.

Usage:
  python3 tools/permute.py FILE ADDR --sym SYM --def TEXT [--iters N] [--jobs J] [--out DIR]
                           [--seed S] [--pool P] [--max-minutes M] [--opt-pragmas] [--no-scope]
                           [--raw] [--types]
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


# ---------------------------------------------------------------- dependence guards (phase 126)
# Conservative effects of one statement (docs/230-near-7-lot6.md): the names it reads and writes,
# whether it reads or writes memory (a global, a member reached through a pointer or a non-local
# aggregate, an index, a dereference, a local whose address escapes) and whether it calls. Two
# statements commute only when neither writes what the other reads or writes, and when neither
# calls or writes memory while the other touches memory. Unknown names count as memory.
KEYWORDS = set("if else while for do switch case default return break continue goto sizeof struct union "
               "enum const volatile static register extern typedef unsigned signed long int short char "
               "float double void new delete operator throw true false NULL".split())
PARAMS = set()   # parameters of the target that are plain values (main; `T &r` excluded)
AMBIG = set()    # names declared with two different types in the file (field_types, main)
ASSIGN = re.compile(r"<<=|>>=|[-+*/%&|^]=|(?<![=!<>])=(?!=)")
TRANSFER = re.compile(r"\b(?:goto|continue|break|return|throw|asm)\b|^\s*[A-Za-z_]\w*\s*:(?!:)")
CAST_IN = re.compile(r"\s*(?:(?:const|volatile|unsigned|signed|struct)\s+)*[A-Za-z_]\w*"
                     r"(?:\s+(?:long|int|short|char))?\s*\**\s*")


class Eff:
    """r, w: names read and written; mr, mw: a named object in memory (global, member of this,
    field of a non-local aggregate, local whose address escapes) read or written; ir, iw: an
    access through a pointer, an index or a dereference; call."""
    __slots__ = ("r", "w", "mr", "mw", "ir", "iw", "call")

    def __init__(self):
        self.r, self.w = set(), set()
        self.mr = self.mw = self.ir = self.iw = self.call = False

    def mem(self):
        return self.mr or self.mw or self.ir or self.iw or self.call

    def __repr__(self):
        return "Eff(r=%s w=%s mr=%d mw=%d ir=%d iw=%d call=%d)" % (
            sorted(self.r), sorted(self.w), self.mr, self.mw, self.ir, self.iw, self.call)


def _decl_names(line):
    """(qualifiers, [names], [initializers], arrays) of a declaration line."""
    m = re.match(r"\s*(?:register\s+)?((?:(?:const|unsigned|signed|struct|static)\s+)*)[A-Za-z_]\w*"
                 r"(?:\s+(?:long|int|short|char)\b)?", line)
    rest = line[m.end():].rstrip().rstrip(";")
    parts, depth, cur = [], 0, ""
    for c in rest:
        depth += {"(": 1, "[": 1, "{": 1, ")": -1, "]": -1, "}": -1}.get(c, 0)
        if c == "," and depth == 0:
            parts.append(cur)
            cur = ""
        else:
            cur += c
    parts.append(cur)
    names, inits, arrs = [], [], set()
    for p in parts:
        d, _, init = p.partition("=")
        n = re.match(r"[\s*]*([A-Za-z_]\w*)\s*(\[)?", d)
        if n:
            names.append(n.group(1))
            if n.group(2):
                arrs.add(n.group(1))
        if init.strip():
            inits.append(init)
    return m.group(1), names, inits, arrs


_CTX = {}


def _body_ctx(body):
    """Names of the body that hold plain values: locals and parameters whose address never
    escapes (`&x`, a reference bound to it, an array); statics, references and the rest are
    memory."""
    if body in _CTX:
        return _CTX[body]
    mask = _mask(body)
    loc, mem = set(PARAMS) | {"this"}, set()
    for l in mask.split("\n"):
        if _is_decl(l):
            q, names, _, arrs = _decl_names(l)
            (mem if "static" in q else loc).update(names)
            mem.update(arrs)
    try:
        loc.update(d["name"] for d in _scope_info(body)[3])
    except Exception:
        pass
    # `&x` after an operator, or after `)` (a cast; also `(a) & x`, conservative)
    # (`&p->x`, `&p[i]`: the address of what p points to, p itself does not escape)
    esc = set(re.findall(r"(?:^|[(),=!?:;{}]|\breturn|&&|\|\|)\s*&\s*([A-Za-z_]\w*)\b(?!\s*(?:->|\[))",
                         mask, re.M))
    esc |= set(re.findall(r"\w\s*&\s*\w+\s*=\s*([A-Za-z_]\w*)", mask))
    if len(_CTX) > 256:
        _CTX.clear()
    _CTX[body] = loc - mem - esc
    return _CTX[body]


def _match_open(code, j):
    """Offset of the bracket that opens the one closing at code[j]."""
    close = code[j]
    opn = {")": "(", "]": "["}[close]
    depth = 0
    for i in range(j, -1, -1):
        if code[i] == close:
            depth += 1
        elif code[i] == opn:
            depth -= 1
            if depth == 0:
                return i
    return -1


def _lvalue_before(code, i):
    """The lvalue that ends right before offset i (an assignment or `++`/`--` operator)."""
    j = i
    while j > 0:
        c = code[j - 1]
        if c in ")]":
            o = _match_open(code, j - 1)
            if o < 0:
                break
            j = o
            continue
        if c.isalnum() or c in "_. \t*" or (c == ">" and code[j - 2:j - 1] == "-") \
                or (c == "-" and code[j:j + 1] == ">"):
            j -= 1
            continue
        break
    return code[j:i].strip()


def _lv_effect(lv, loc, E):
    lv = lv.strip()
    while lv.startswith("(") and lv.endswith(")") and _match_open(lv, len(lv) - 1) == 0:
        lv = lv[1:-1].strip()
    lv = re.sub(r"^this\s*->\s*", "", lv)   # a member of this, by name
    m = re.fullmatch(r"([A-Za-z_]\w*)((?:\s*\.\s*[A-Za-z_]\w*)*)", lv)
    if m and m.group(1) not in KEYWORDS:
        E.w.add(m.group(1))
        if m.group(1) not in loc:
            E.mw = True
    else:
        E.iw = True   # through a pointer, an index or a dereference


def _calls(code):
    """True when the masked code calls something (function, method, pointer, new/delete)."""
    if any(m.group(1) not in NOT_CALL and m.group(1) not in KEYWORDS for m in CALL.finditer(code)):
        return True
    if re.search(r"(?:\.|->)\s*[A-Za-z_]\w*\s*\(|\b(?:new|delete|throw)\b", code):
        return True
    for m in re.finditer(r"\)\s*\(", code):   # (expr)(args): a call, unless (type)(expr)
        o = _match_open(code, m.start())
        inner = code[o + 1:m.start()] if o >= 0 else ""
        if not (CAST_IN.fullmatch(inner) and (re.search(r"\*|\b(?:long|int|short|char|unsigned|signed|"
                                                         r"float|double|struct)\b", inner)
                                               or re.match(r"\s*[A-Z]", inner))):
            return True
    return False


def _effects(code, loc):
    """Eff of one statement or expression (masked code without comment)."""
    E = Eff()
    if "volatile" in code or re.search(r"\basm\b", code):
        E.ir = E.iw = True
    if _is_decl(code):
        _, names, inits, _ = _decl_names(code)
        E.w.update(names)
        E.mw = E.mw or any(n not in loc for n in names)
        code = " ; ".join(inits)
    E.call = _calls(code)
    code = re.sub(r"\bthis\s*->\s*", "", code)   # this->x: the member x, by name
    for m in ASSIGN.finditer(code):
        _lv_effect(_lvalue_before(code, m.start()), loc, E)
    for m in re.finditer(r"\+\+|--", code):
        lv = _lvalue_before(code, m.start())
        if lv and not lv.endswith(("+", "-")):
            _lv_effect(lv, loc, E)       # x++
        else:
            n = re.match(r"\s*([A-Za-z_]\w*(?:\s*(?:\.|->)\s*[A-Za-z_]\w*|\[[^\]]*\])*)", code[m.end():])
            if n and not code[m.end() + n.end():].lstrip().startswith(("(", "[")):
                _lv_effect(n.group(1), loc, E)   # ++x
            else:
                E.iw = True
    if re.search(r"->|\[", code):
        E.ir = True
    for m in re.finditer(r"\*", code):   # unary * (dereference), not a product
        pre = code[:m.start()].rstrip()
        if not pre or pre[-1] in "(=,;!?:&|+-*/%<>[{~" or re.search(r"\breturn$", pre):
            E.ir = True
    for m in re.finditer(r"(?<![\w])([A-Za-z_]\w*)\b", code):
        n = m.group(1)
        pre = code[:m.start()].rstrip()
        if n in KEYWORDS or n in INT_TYPES or pre.endswith((".", "->", "::")) \
                or code[m.end():].lstrip().startswith("(") or re.fullmatch(r"[A-Z][A-Z0-9_]+", n) \
                or n[:1].isdigit():
            continue
        if pre.endswith("(") and code[m.end():].lstrip().startswith(("*", ")")) and \
                (n[:1].isupper() or n in TYPE_WORDS):
            continue   # a cast to a type name
        E.r.add(n)
        if n not in loc:
            E.mr = True
    return E


TYPE_WORDS = set()   # type names of the file (main)


def _conflict(a, b):
    """True when two statements may not be reordered: one writes a name the other reads or
    writes; one calls, or writes through a pointer, while the other touches memory; one writes a
    named object while the other accesses memory through a pointer (it may point there). Two
    named objects of different names are distinct; two reads never conflict."""
    if a.w & (b.r | b.w) or b.w & (a.r | a.w):
        return True
    if (a.call or a.iw) and b.mem() or (b.call or b.iw) and a.mem():
        return True
    return bool(a.mw and (b.ir or b.iw) or b.mw and (a.ir or a.iw))


def _stmt_start(L, k):
    """True when L[k] starts a statement (previous code ends with `;`, `{`, `}` or a label)."""
    p = _prev_code(L, k)
    return not p or p.endswith((";", "{", "}", ":"))


def _swappable(L, ML, k, loc):
    """Lines k and k+1 (simple statements) may change places: whole statements, no jump or
    label, no dependence (phase 126)."""
    a, b = ML[k].strip(), ML[k + 1].strip()
    if not _stmt_start(L, k) or TRANSFER.search(a) or TRANSFER.search(b) or a.startswith("else") \
            or b.startswith("else"):
        return False
    return not _conflict(_effects(a, loc), _effects(b, loc))


def m_swap_lines(body, rng):
    L = _lines(body)
    # never the body of a braceless if/else/loop (phase 125: 8C168D64, `continue` made unconditional)
    cand = [k for k in range(len(L) - 1) if _simple(L[k]) and _simple(L[k + 1])
            and not _braceless_header(_prev_code(L, k))]
    if not cand:
        return None
    # never two dependent statements (phase 126: 8C168D64 `info.type = 9;` and the call reading info)
    ML = _mask(body).split("\n")
    loc = _body_ctx(body)
    cand = [k for k in cand if _swappable(L, ML, k, loc)]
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


PREC = {"*": 13, "/": 13, "%": 13, "+": 12, "-": 12, "<<": 11, ">>": 11, "<": 10, "<=": 10, ">": 10,
        ">=": 10, "==": 9, "!=": 9, "&": 8, "^": 7, "|": 6, "&&": 5, "||": 4}
BINOP = re.compile(r"(<<|>>|<=|>=|==|!=|&&|\|\||[-+*/%<>&^|])(?!=)")


def _binop_ok(s, a, b, prec):
    """True when the operands of the operator of precedence prec matched at s[a:b] bind to it
    alone (phase 126): `x - a + b`, `a + b * c`, `-a + b`, `(long)a + b`, `p + q->f` are left
    alone (the commuted form would regroup the operands, move a unary operator or a cast)."""
    pre = s[:a].rstrip()
    if pre.endswith("::"):
        return False
    if pre and not (pre[-1] in "([,;{?:" or pre[-1] == "=" and not re.search(r"[=!<>]=$", pre)
                    or re.search(r"\breturn$", pre)):
        m = re.search(r"(<<|>>|<=|>=|==|!=|&&|\|\||[-+*/%<>&^|])$", pre)
        if not m:
            return False
        before = pre[:m.start()].rstrip()
        if not before or not (before[-1].isalnum() or before[-1] in "_)]") or PREC[m.group(1)] >= prec:
            return False   # a unary operator, or an operator that binds as tight or tighter
    post = s[b:].lstrip()
    if post and post[0] not in "),;]}?:":
        m = BINOP.match(post)
        if not m or post.startswith(("++", "--", "->")) or PREC[m.group(1)] > prec:
            return False
    return True


def _min_prec(e):
    """Lowest precedence of a top-level binary operator of the expression e (99: none;
    3: `?:`, 2: an assignment, 1: a comma)."""
    low, depth, i, prev = 99, 0, 0, ""
    while i < len(e):
        c = e[i]
        if c.isspace():
            i += 1
            continue
        if c in "([)]":
            depth += 1 if c in "([" else -1
            prev, i = c, i + 1
            continue
        if e.startswith("->", i) or e.startswith("::", i):
            prev, i = ".", i + 2
            continue
        a = re.match(r"(?:<<|>>|[-+*/%&|^])?=(?!=)", e[i:])
        if a:
            if depth == 0:
                low = min(low, 2)
            prev, i = "=", i + a.end()
            continue
        if depth == 0 and c in "?,":
            low = min(low, 3 if c == "?" else 1)
        m = BINOP.match(e, i)
        if m:
            if depth == 0 and prev and (prev.isalnum() or prev in "_)]"):
                low = min(low, PREC[m.group(1)])
            prev, i = "op", m.end()
            continue
        prev, i = c, i + 1
    return low


def m_commute(body, rng):
    pat = r"(?<![\w>.\]])(%s)\s*(\+|\*|&|\||\^|==|!=)\s*(%s)(?![\w(\[])" % (OPERAND, OPERAND)
    return _sub_random(body, pat, lambda m: "%s %s %s" % (m.group(3), m.group(2), m.group(1))
                       if _binop_ok(m.string, m.start(), m.end(), PREC[m.group(2)]) else None, rng,
                       plain_decl=False)


def m_mirror_cmp(body, rng):
    mirror = {"<": ">", ">": "<", "<=": ">=", ">=": "<="}
    pat = r"(?<![\w>.\]+\-])(%s)\s*(<=|>=|<|>)\s*(%s)(?![\w(\[])" % (OPERAND, OPERAND)   # not --i
    return _sub_random(body, pat, lambda m: "%s %s %s" % (m.group(3), mirror[m.group(2)], m.group(1))
                       if _binop_ok(m.string, m.start(), m.end(), PREC[m.group(2)]) else None,
                       rng, plain_decl=False)


def m_local_type(body, rng):
    types = sorted(INT_TYPES, key=len, reverse=True)
    pat = r"(?m)^(\s*)(%s)(\s+[A-Za-z_]\w*\s*[=;,])" % "|".join(re.escape(t) for t in types)
    return _sub_random(body, pat, lambda m: m.group(1) + rng.choice([t for t in INT_TYPES
                                                                     if t != m.group(2)]) + m.group(3),
                       rng)


RANGE = {"char": (-128, 127), "signed char": (-128, 127), "unsigned char": (0, 255),
         "short": (-32768, 32767), "unsigned short": (0, 65535), "int": (-2 ** 31, 2 ** 31 - 1),
         "long": (-2 ** 31, 2 ** 31 - 1), "unsigned int": (0, 2 ** 32 - 1), "unsigned long": (0, 2 ** 32 - 1)}


def _promoted(t):
    return "int" if RANGE[t][1] <= 32767 or RANGE[t][1] == 65535 else ("unsigned" if RANGE[t][0] == 0 else "int")


def _cast_keeps(src, cast):
    """True when the integer cast `(cast)` keeps the value and the arithmetic type of an operand
    of type src (phase 126): no truncation, no change of signedness after promotion."""
    src = re.sub(r"\s+", " ", (src or "").strip())
    if src not in RANGE or cast not in RANGE:
        return False
    return RANGE[cast][0] <= RANGE[src][0] and RANGE[src][1] <= RANGE[cast][1] and \
        _promoted(src) == _promoted(cast)


def _operand_type(o):
    """Integer type of an operand: declared type of a name (None if unknown or ambiguous); `int`
    for a decimal or hexadecimal literal that fits."""
    if re.fullmatch(r"\d+|0x[0-9A-Fa-f]+", o):
        return "int" if int(o, 0) < 2 ** 31 else None
    last = re.sub(r"\[.*", "", re.split(r"->|\.", o)[-1])
    return None if last in AMBIG else _type_of(o)


def m_cast(body, rng):
    """Add or drop an integer cast. Phase 126: only a cast that keeps the value and the type
    after promotion of an operand of known integer type (never on a pointer, a float, a name of
    two types; `(short)` on a long is not tried)."""
    if rng.random() < 0.5:   # drop a cast
        pat = r"\(((?:unsigned |signed )?(?:long|short|int|char))\)\s*(%s)(?![\w(\[.]|->)" % OPERAND
        return _sub_random(body, pat, lambda m: m.group(2) if _cast_keeps(_operand_type(m.group(2)), m.group(1))
                           and not (re.fullmatch(r"\d+|0x[0-9A-Fa-f]+", m.group(2))
                                    and m.group(1) not in ("int", "long")) else None, rng)
    pat = r"(?<=[(=<>!+\-*,] )(%s)(?=\s*[)<>=!+\-*;,])" % OPERAND

    def repl(m):
        c = rng.choice(CASTS)
        o = m.group(1)
        if not _cast_keeps(_operand_type(o), c[1:-1]):
            return None
        if re.fullmatch(r"\d+|0x[0-9A-Fa-f]+", o) and not RANGE[c[1:-1]][0] <= int(o, 0) <= RANGE[c[1:-1]][1]:
            return None
        return c + o
    return _sub_random(body, pat, repl, rng)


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
    # phase 126: the assignment moves after the later declarations of the block; none of their
    # initializers may depend on it or be reordered with it
    loc = _body_ctx(body)
    me = _effects(_mask("%s = %s;" % (m.group(3), m.group(4))), loc)
    if any("=" in L[i] and _conflict(me, _effects(_mask(L[i]).strip(), loc)) for i in range(k + 1, end)):
        return None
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
        if n in out and _norm_type(out[n]) != _norm_type(t):
            AMBIG.add(n)   # two types for one name: no copy, no cast (phase 126)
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
            # phase 126: a name of two types in the file (8C196CA4 `short _t230 = d.y`, a float)
            t = None if re.split(r"->|\.", e)[-1] in AMBIG else _type_of(e)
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


def _region_end(mask, offs, k, j, u):
    """Last line (inclusive) whose statements may run between the definition at line k and the
    use at offset u (line j): up to j, extended to the end of the outermost block opened after
    the definition that holds the use (a loop runs it again), and to the end of the body of a
    loop whose header holds the use."""
    depth, pairs = _blocks(mask)
    dpos = offs[k]
    end = j
    outer = [p for p in pairs if p[0] < u < p[1] and not (p[0] < dpos < p[1])]
    if outer:
        end = max(end, mask.count("\n", 0, max(outer, key=lambda p: p[1] - p[0])[1]))
    a = offs[j]
    h = re.search(r"\b(?:for|while)\s*\(", mask[a:u])
    if h:
        o = a + h.end() - 1
        par, x = 0, o
        while x < len(mask):
            par += {"(": 1, ")": -1}.get(mask[x], 0)
            x += 1
            if par == 0:
                break
        rest = mask[x:]
        y = x + len(rest) - len(rest.lstrip())
        p = next((c for (q, c) in pairs if q == y), None)
        if p is not None:
            end = max(end, mask.count("\n", 0, p))
        else:
            s = mask.find(";", x)
            end = max(end, mask.count("\n", 0, s if s >= 0 else len(mask)))
    return end


def _inline_ok(body, k, j, n, e):
    """`T n = e;` at line k may be replaced by e at its only use (line j): n is written once
    (declared once, never reassigned nor address-taken), e has no side effect, and nothing that
    may run between the definition and the use writes a name e reads, or (e reads memory) calls
    or writes memory (phase 126)."""
    mask = _mask(body)
    ML = mask.split("\n")
    L = body.split("\n")
    loc = _body_ctx(body)
    if _braceless_header(_prev_code(L, k)) or re.search(r"\bgoto\b", mask):
        return False
    occ = [m.start() for m in re.finditer(r"(?<![\w.>:])%s\b" % re.escape(n), mask)]
    offs, o = [], 0
    for l in ML:
        offs.append(o)
        o += len(l) + 1
    decl_lines = [i for i, l in enumerate(ML) if _is_decl(l) and n in _decl_names(l)[1]]
    if decl_lines != [k] or n not in loc:
        return False   # several declarations (homonyms), or an address that escapes
    if any(_is_write(mask, u, len(n)) and not re.match(r"\s*(?:->|\[)", mask[u + len(n):])
           for u in occ if not (offs[k] <= u < offs[k] + len(ML[k]))):
        return False   # several writes
    Ee = _effects(_mask(e), loc)
    if Ee.w or Ee.mw or Ee.iw:
        return False   # side effect moved
    uses = [u for u in occ if offs[j] <= u < offs[j] + len(ML[j])]
    if len(uses) != 1:
        return False
    u = uses[0]
    if not Ee.r and not Ee.mem():
        return True    # a constant
    end = _region_end(mask, offs, k, j, u)
    if Ee.call:
        # a call moves only into the next statement, evaluated there unconditionally, and that
        # statement touches no memory but through the calls that take the value (the order of
        # evaluation of the other operands is not fixed: `pl->tp - t->cost` may read pl->tp first)
        if j != k + 1 or end != j or re.search(r"&&|\|\||\?", mask[offs[j]:u]):
            return False
        rest = _effects((mask[:u] + "0" + " " * (len(n) - 1) + mask[u + len(n):])
                        [offs[j]:offs[j] + len(ML[j])].strip(), loc)
        if rest.mr or rest.mw or rest.ir or rest.iw:
            return False
    for i in range(k + 1, end + 1):
        c = ML[i].strip()
        if not c:
            continue
        if i == j:
            # the use line: `lv = ... n ...;` writes lv after reading n; calls whose arguments
            # hold n run after them
            Ej = _effects(c, loc)
            m = re.match(r"\s*([^=;]*?)\s*(?<![=!<>])=(?!=)(.*);\s*$", ML[i])
            only = m and offs[i] + m.start(2) <= u and len(ASSIGN.findall(c)) == 1 and "++" not in c \
                and "--" not in c
            if Ee.r & Ej.w and not only:
                return False
            if Ee.mem() and (Ej.mw or Ej.iw) and not only:
                return False
            if Ee.mem():
                a = offs[i] + len(ML[i]) - len(ML[i].lstrip())
                for cm in list(CALL.finditer(c)) + list(re.finditer(r"(?:\.|->)\s*[A-Za-z_]\w*\s*\(", c)):
                    if cm.re is CALL and cm.group(1) in NOT_CALL + tuple(KEYWORDS):
                        continue
                    op = a + cm.end() - 1
                    par, x = 0, op
                    while x < len(mask):
                        par += {"(": 1, ")": -1}.get(mask[x], 0)
                        x += 1
                        if par == 0:
                            break
                    if not (op < u < x):
                        return False   # a call that does not take n as an argument
                if re.search(r"\b(?:new|delete|throw)\b", c):
                    return False
            if end == j:
                continue
            Ej = _effects(c, loc)   # in a loop: the use line runs again after its own writes
            if _conflict(Ee, Ej):
                return False
            continue
        if re.match(r"(?:case\b|default\s*:)", c):
            continue
        if _conflict(Ee, _effects(c, loc)):
            return False
    return True


def m_inline_local(body, rng):
    """Replace a local used once by its initializer (`T x = e; ... x ...` -> `... (T)(e) ...`).
    Meaning guards (phase 126): one write of x, no side effect in e, no write of what e reads
    and (e reads memory) no call or memory write between the definition and the use, loops
    included; the conversion to T is kept by a cast unless e has type T."""
    L = _lines(body)
    cand = []
    for k, l in enumerate(L):
        # phase 126: a separator between the type and the name (`id = p->x;` is not `i d = ...`)
        m = re.match(r"\s*((?:const\s+|unsigned\s+)?[A-Za-z_]\w*(?:\s+|\s*\*+\s*))([A-Za-z_]\w*)\s*=\s*([^;{}]+);\s*$", l)
        if m and not l.strip().startswith(("return", "else")) and m.group(1).strip() not in NOT_TYPE + ("goto", "throw"):
            n, e = m.group(2), m.group(3).strip()
            uses = [j for j in range(k + 1, len(L)) if re.search(r"\b%s\b" % re.escape(n), L[j])]
            if len(uses) == 1 and len(re.findall(r"\b%s\b" % re.escape(n), L[uses[0]])) == 1 and \
                    not re.search(r"\b%s\s*(=[^=]|\+\+|--|\+=|-=)" % re.escape(n), L[uses[0]]):
                cand.append((k, uses[0], n, e, _norm_type(m.group(1).replace("const ", ""))))
    if not cand:
        return None
    k, j, n, e, t = rng.choice(cand)
    if not _inline_ok(body, k, j, n, e):
        return None
    wrapped = e if re.fullmatch(r"[\w>.\-\[\]]+", e) else "(%s)" % e
    te = _type_of(e) if re.fullmatch(r"[\w>.\-\[\]]+", e) and e.split("->")[-1].split(".")[-1] not in AMBIG \
        else None
    if not (te and _norm_type(te) == t or re.fullmatch(r"\d+", e) and t in ("int", "long")):
        wrapped = "((%s)%s)" % (t, wrapped)   # the conversion of the initializer to T stays
    L[j] = re.sub(r"\b%s\b" % re.escape(n), lambda _: wrapped, L[j], count=1)
    del L[k]
    return "\n".join(L)


def _decl_move_ok(body, L, a, b):
    """Line a of the top block may move to index b: it does not cross a declaration it depends
    on or that depends on it (`int b = a;`), nor reorder two initializers with effects (phase 126)."""
    loc = _body_ctx(body)
    ea = _effects(_mask(L[a]).strip(), loc)
    lo, hi = (a + 1, b + 1) if b > a else (b, a)   # pop(a) then insert(b)
    return not any(L[i].strip() and _conflict(ea, _effects(_mask(L[i]).strip(), loc)) for i in range(lo, hi))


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
        if not _decl_move_ok(body, L, a, b):
            return None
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
        # phase 126: not before [ . -> ++ -- ( (`a[i][j]` -> `*(a + i)[j]` would index again)
        pat = r"(?<![\w>.\]])([A-Za-z_]\w*)\[(%s)\](?!\s*(?:\[|\.|->|\+\+|--|\())" % OPERAND
        nl = _sub_random(L[k], pat, lambda m: "*(%s + %s)" % (m.group(1), m.group(2)), rng)
    else:
        pat = r"\*\(([A-Za-z_]\w*) \+ (%s)\)(?!\s*(?:\[|\.|->|\+\+|--|\())" % OPERAND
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
        # phase 126: `x = x - a + b` is not `x -= a + b`: e must bind tighter than OP
        return _sub_random(body, pat, lambda m: "%s%s %s= %s;" % (m.group(1), m.group(2), m.group(3),
                                                                   m.group(4))
                           if _min_prec(m.group(4)) > PREC[m.group(3)] else None, rng)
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
    if not _decl_move_ok(body, L, a, b):
        return None
    line = L.pop(a)
    L.insert(b, line)
    return "\n".join(L)


# ---------------------------------------------------------------- types outside the body (phase 127)
# --types (docs/231-near-8-lot6.md): the return type and the integer parameter types of the inline
# helpers (and inline methods) of the file called by the target (directly or through another
# such helper), and of the prototypes of its callees, become search variables. A type changes only
# when the value is kept (no truncation, no change of sign of a value that may be negative); never
# for a function that has an `@addr` in the file, a name declared twice, the target itself, nor (C++)
# a parameter of a prototype whose decorated name is given in full by an `@sym` entry.
SLOT_TYPES = ["unsigned char", "signed char", "char", "unsigned short", "short", "unsigned long", "long",
              "int", "unsigned int"]
INT_RE = r"(?:(?:unsigned|signed)\s+(?:char|short|long|int)|unsigned|signed|char|short|long|int)"
SLOTS = []      # Slot list of the search (main, --types)
GLOBAL_TYPES = {}   # `extern`/`static` declarations of the file (find_slots; field_types skips them)
TYPE_P = 0.1    # share of the mutation steps that change a type slot
CMP_OPS = ("<", ">", "<=", ">=", "/", "%")   # where int and unsigned arithmetic differ


class Slot:
    """A type slot: key (name, role, arity), spans [(segment 'h'|'t', start, end)] of the same type
    in every declaration of the function, original type, admitted types, reason when none."""
    __slots__ = ("key", "spans", "orig", "alts", "why")

    def __init__(self, key, spans, orig, alts, why=""):
        self.key, self.spans, self.orig, self.alts, self.why = key, spans, orig, alts, why

    def __repr__(self):
        return "Slot(%s %r -> %s%s)" % ("/".join(map(str, self.key)), self.orig, self.alts,
                                        " ; " + self.why if self.why else "")


def _int_type(t):
    """Normalized integer type of a declaration text, or None (pointer, reference, other)."""
    t = re.sub(r"\s+", " ", re.sub(r"\bconst\b", "", t)).strip()
    t = {"unsigned": "unsigned int", "signed": "int", "signed int": "int", "signed short": "short",
         "signed long": "long", "short int": "short", "long int": "long"}.get(t, t)
    return t if t in RANGE else None


def _close_paren(s, o):
    depth = 0
    for k in range(o, len(s)):
        depth += {"(": 1, ")": -1}.get(s[k], 0)
        if depth == 0:
            return k
    return -1


def _split_args(s):
    out, depth, cur = [], 0, ""
    for c in s:
        if c in "([{":
            depth += 1
        elif c in ")]}":
            depth -= 1
        if c == "," and depth == 0:
            out.append(cur)
            cur = ""
        else:
            cur += c
    if cur.strip():
        out.append(cur)
    return out


def _expr_range(e, env):
    """(lo, hi) of an integer expression when its type or value is known from the text: literal,
    cast, `x & MASK`, a name, `*p`, `*p++`, `p[i]`, `p->f`, `s.f` of known integer type; else None."""
    e = e.strip()
    while e.startswith("(") and _close_paren(e, 0) == len(e) - 1:
        e = e[1:-1].strip()
    m = re.fullmatch(r"(0x[0-9A-Fa-f]+|\d+)[uUlL]*", e)
    if m:
        v = int(m.group(1), 0)
        return (v, v)
    top, depth = "", 0   # the operators outside parentheses
    for ch in e:
        depth += {"(": 1, "[": 1, ")": -1, "]": -1}.get(ch, 0)
        top += ch if depth == 0 else " "
    t2 = re.sub(r"<<|>>", "  ", top)
    if e.startswith("!") and not e.startswith("!=") and re.fullmatch(r"![\s\w.]*", re.sub(r"->", ".", top)) or (
            re.search(r"==|!=|<=|>=|[<>]|&&|\|\|", t2) and not re.search(r"[?,^]|(?<![&|])[&|](?![&|])|(?<![=!<>])=(?!=)", t2)
            or re.search(r"&&|\|\|", t2) and not re.search(r"[?,]|(?<![=!<>])=(?!=)", t2)):
        return (0, 1)   # comparison, logical operator or `!`: 0 or 1
    m = re.fullmatch(r"-\s*(0x[0-9A-Fa-f]+|\d+)[lL]?", e)
    if m:
        v = -int(m.group(1), 0)
        return (v, v)
    m = re.fullmatch(r"\((%s)\)\s*(.+)" % INT_RE, e, re.S)
    if m and _int_type(m.group(1)):
        return RANGE[_int_type(m.group(1))]
    if not re.search(r"[|^?=]|&&", e):
        m = re.fullmatch(r"(.+)&\s*(0x[0-9A-Fa-f]+|\d+)[uUlL]*", e, re.S)
        if m and _expr_range(m.group(1), env) is not None:
            return (0, int(m.group(2), 0))

    def typ(n):
        if n in env:
            return env[n]
        if n in GLOBAL_TYPES and n not in AMBIG:
            return GLOBAL_TYPES[n]
        return None if n in AMBIG else TYPES.get(n)
    m = re.fullmatch(r"\*\s*(?:\+\+|--)?\s*([A-Za-z_]\w*)\s*(?:\+\+|--)?|([A-Za-z_]\w*)\s*\[[^\[\]]*\]", e)
    if m:
        t = typ(m.group(1) or m.group(2)) or ""
        t = re.sub(r"\s*\*$", "", t.strip()) if t.strip().endswith("*") else None
        t = t and _int_type(t)
        return RANGE[t] if t else None
    m = re.fullmatch(r"[A-Za-z_]\w*(?:\s*(?:->|\.)\s*[A-Za-z_]\w*|\[[^\[\]]*\])*", e)
    if m:
        last = re.sub(r"\[.*", "", re.split(r"->|\.", e)[-1]).strip()
        t = _int_type(typ(last) or "")
        return RANGE[t] if t else None
    return None


def _inside(r, t):
    return r is not None and RANGE[t][0] <= r[0] and r[1] <= RANGE[t][1]


def _call_sites(text, name):
    """[(start, end, [args])] of the calls of name in a masked text (end: after the `)`)."""
    out = []
    for m in re.finditer(r"(?<![\w])%s\s*\(" % re.escape(name), text):
        o = m.end() - 1
        c = _close_paren(text, o)
        if c > 0:
            out.append((m.start(), c + 1, _split_args(text[o + 1:c])))
    return out


def _cmp_adjacent(text, s, e):
    """True when the operand text[s:e] is an operand of < > <= >= / % (int and unsigned differ)."""
    before = re.search(r"(<=|>=|[<>/%])\s*$", text[max(0, s - 4):s])
    after = re.match(r"\s*(<=|>=|<(?![<=])|>(?![>=])|/(?![/*])|%)", text[e:e + 4])
    if before and before.group(1) in ("<", ">") and text[max(0, s - 5):s].rstrip().endswith(("<<", ">>")):
        before = None
    return bool(before or after)


def _names_called(text):
    return {n for n in re.findall(r"(?<![\w])([A-Za-z_]\w*)\s*\(", text)
            if n not in KEYWORDS and n not in ("sizeof", "return", "if", "while", "for", "switch")}


DEF_RE = (r"(?m)^[ \t]*((?:(?:static|inline|extern|virtual|friend)\s+|extern\s+\"[^\"\n]*\"\s+)*)"
          r"((?:const\s+|unsigned\s+|signed\s+|struct\s+)*[A-Za-z_]\w*(?:\s+(?:char|short|long|int))?"
          r"(?:\s*[*&]+\s*|\s+))((?:\w+::)?)(%s)\s*\(")


def _in_class(masked, pos):
    """True when pos is inside the braces of a class/struct body (in-class definition: inline)."""
    depth = 0
    for k in range(pos - 1, -1, -1):
        c = masked[k]
        if c == "}":
            depth += 1
        elif c == "{":
            if depth == 0:
                pre = masked[max(0, k - 300):k]
                pre = pre[max(pre.rfind(";"), pre.rfind("}"), pre.rfind("{")) + 1:]
                return bool(re.search(r"\b(?:class|struct)\s+\w+", pre))
            depth -= 1
    return False


def find_slots(head, body, tail, target, tags, syms, cxx):
    """Type slots for --types: list of Slot (with an empty `alts` and a reason when no type is
    admitted). The declarations of one function (prototype, in-class declaration, inline
    definition) are grouped by name and number of parameters and change together; a group with two
    different parameter lists of the same length (overloads), or with a non-inline definition, is
    left alone. Inline constructors count (parameters only). The key (name, role, arity) finds the
    same slot again in the original file (full_source). tags: symbols of the `@addr` tags of the
    file; syms: names of the `@sym` entries (file and headers)."""
    segs = {"h": head, "t": tail}
    masked = {k: _mask(v) for k, v in segs.items()}
    mbody = _mask(body)
    for mt in masked.values():
        for g in re.finditer(r"(?m)^[ \t]*(?:extern|static)\s+((?:const\s+|unsigned\s+|signed\s+)*[A-Za-z_]\w*"
                             r"(?:\s+(?:char|short|long|int))?(?:\s*\*+\s*|\s+))([A-Za-z_]\w*)\s*(?=[;,=\[])", mt):
            t = re.sub(r"\s*\*", "*", g.group(1).replace("const", "").strip())
            if GLOBAL_TYPES.get(g.group(2), t) != t:
                AMBIG.add(g.group(2))
            GLOBAL_TYPES[g.group(2)] = t
    whole = masked["h"] + mbody + masked["t"]
    classes = set(re.findall(r"\b(?:class|struct)\s+([A-Za-z_]\w*)", whole))
    regs = [re.compile(DEF_RE % r"[A-Za-z_]\w*"),
            re.compile(r"(?m)^[ \t]*((?:(?:inline|explicit)\s+)*)()((?:\w+::)?)([A-Za-z_]\w*)\s*\(")]
    # every declaration of every name (definitions and prototypes) in head and tail
    decls = {}
    for sk, mt in masked.items():
        seen_at = set()
        for ri, reg in enumerate(regs):
            for m in reg.finditer(mt):
                n = m.group(4)
                if ri == 1 and (n not in classes or (m.group(3) and m.group(3)[:-2] != n)):
                    continue
                if m.start(4) in seen_at:
                    continue
                words = m.group(2).split()
                if words and words[0] in NOT_TYPE + ("else", "throw", "operator", "typedef", "using", "inline",
                                                     "static", "extern", "virtual", "explicit", "friend"):
                    continue
                o = m.end() - 1
                c = _close_paren(mt, o)
                if c < 0:
                    continue
                rest = re.match(r"\s*(?:const\s*)?(\{|;|:(?!:))", mt[c + 1:c + 40])
                if not rest:
                    continue
                kind = "proto" if rest.group(1) == ";" else "def"
                seen_at.add(m.start(4))
                decls.setdefault(n, []).append((sk, m, o, c, kind))

    def helper_body(sk, c):
        mt = masked[sk]
        j = mt.index("{", c)
        depth = 0
        for k in range(j, len(mt)):
            depth += {"{": 1, "}": -1}.get(mt[k], 0)
            if depth == 0:
                return j + 1, k
        return j + 1, len(mt)

    def is_inline(sk, m, kind):
        return kind == "def" and ("inline" in m.group(1).split() or
                                  (not m.group(3) and _in_class(masked[sk], m.start(4))))

    def params_of(sk, o, c):
        return _split_args(masked[sk][o + 1:c]) if masked[sk][o + 1:c].strip() not in ("", "void") else []

    def ptypes(sk, o, c):
        out = []
        for p in params_of(sk, o, c):
            p = re.sub(r"\s+", " ", re.sub(r"=.*", "", p)).strip()
            m = re.fullmatch(r"(.*[\s*&])\s*([A-Za-z_]\w*)", p)
            if m and m.group(1).strip() and m.group(2) not in KEYWORDS:
                p = m.group(1)
            out.append(re.sub(r"\s*([*&])\s*", r"\1", p.strip()))
        return tuple(out)
    # callees of the target, through the inline helpers it calls
    called, todo, scopes = set(), [mbody], [mbody]
    while todo:
        for n in _names_called(todo.pop()) - called:
            called.add(n)
            for sk, m, o, c, kind in decls.get(n, []):
                if is_inline(sk, m, kind):
                    b0, b1 = helper_body(sk, c)
                    todo.append(masked[sk][b0:b1])
                    scopes.append(masked[sk][b0:b1])

    def has_addr(n):
        for s in tags:
            s = s.split("[")[0]
            b = s.lstrip("_")
            if n in (s, b) or b.startswith(n + "__") or s.endswith("::" + n):
                return True
        return False
    slots = []
    for n in sorted(called):
        if n == target or not decls.get(n):
            continue
        ctor = n in classes
        if not ctor and has_addr(n):
            continue
        groups = {}
        for d in decls[n]:
            groups.setdefault(len(params_of(d[0], d[2], d[3])), []).append(d)
        for arity, ds in sorted(groups.items()):
            if len({ptypes(sk, o, c) for sk, m, o, c, kind in ds}) > 1:
                continue   # overloads of the same length
            if len({_int_type(m.group(2).rstrip()) or m.group(2).strip() for sk, m, o, c, kind in ds}) > 1:
                continue
            defs = [d for d in ds if d[4] == "def"]
            if any(not is_inline(d[0], d[1], d[4]) for d in defs) or len(defs) > 1:
                continue   # real code (maybe an @addr of the file): not a helper
            inline = bool(defs)
            sk, m, o, c, kind = defs[0] if defs else ds[0]
            mt = masked[sk]
            hb = mt[slice(*helper_body(sk, c))] if inline else ""
            sites = [s for s in _call_sites(whole, n) if len(_split_args(whole[s[0]:s[1]][whole[s[0]:s[1]].index("(") + 1:-1])) == arity]
            # return type
            rt = m.group(2).rstrip()
            t0 = _int_type(rt)
            if t0 and not ctor:
                alts, why = [], ""
                if inline:
                    env = _local_env(mt[o + 1:c], hb)
                    rets = re.findall(r"\breturn\b([^;]*);", hb)
                    rs = [_expr_range(r, env) for r in rets]
                    if not rets or any(r is None or not _inside(r, t0) for r in rs):
                        why = "valeur rendue inconnue ou tronquée par %s" % t0
                        rng = None
                    else:
                        rng = (min(r[0] for r in rs), max(r[1] for r in rs))
                else:
                    rng = RANGE[t0]   # prototype: widening only
                risky = any(_cmp_adjacent(whole, s, e) for s, e, _a in sites)
                if rng is not None:
                    alts = [t1 for t1 in SLOT_TYPES if t1 != t0 and _inside(rng, t1)
                            and not (risky and _promoted(t1) != _promoted(t0))]
                spans = [(d[0], d[1].start(2), d[1].start(2) + len(rt)) for d in ds]
                slots.append(Slot((n, "ret", arity), spans, t0, alts, why))
            # parameter types
            if not inline and cxx and any(s.lstrip("_").startswith(n + "__") for s in syms):
                continue   # decorated name checked by an @sym entry: parameters stay
            args_all = [a for sc in scopes for _s, _e, a in _call_sites(sc, n) if len(a) == arity]
            for i in range(arity):
                spans, t0, pname = [], None, None
                for d in ds:
                    off = d[2] + 1
                    ps = _split_args(masked[d[0]][d[2] + 1:d[3]])
                    off += sum(len(q) + 1 for q in ps[:i])
                    pm = re.match(r"(\s*)((?:const\s+)?%s)(\s+([A-Za-z_]\w*))?\s*$" % INT_RE, ps[i])
                    if not pm or not _int_type(pm.group(2)):
                        spans = []
                        break
                    tt = re.sub(r"^const\s+", "", pm.group(2))
                    s0 = off + pm.start(2) + pm.group(2).index(tt)
                    spans.append((d[0], s0, s0 + len(tt)))
                    t0 = _int_type(tt)
                    if d[4] == "def":
                        pname = pm.group(4)
                if not spans:
                    continue
                rs = [_expr_range(x[i], {}) for x in args_all]
                alts, why = [], ""
                if not args_all or any(r is None or not _inside(r, t0) for r in rs):
                    why = "argument inconnu ou tronqué par %s" % t0
                else:
                    rng = (min(r[0] for r in rs), max(r[1] for r in rs))
                    risky = bool(inline and pname and any(
                        _cmp_adjacent(hb, x.start(), x.end()) for x in re.finditer(r"(?<![\w.>])%s\b" % pname, hb)))
                    alts = [t1 for t1 in SLOT_TYPES if t1 != t0 and _inside(rng, t1)
                            and not (risky and _promoted(t1) != _promoted(t0))]
                slots.append(Slot((n, "par%d" % i, arity), spans, t0, alts, why))
    return slots


def _local_env(params, hbody):
    """{name: type} of the parameters and locals of a helper (masked texts)."""
    env = {}
    for p in _split_args(params):
        pm = re.match(r"\s*((?:const\s+)?(?:%s|[A-Za-z_]\w*)[\s*&]*?)\s*([A-Za-z_]\w*)\s*$" % INT_RE, p)
        if pm:
            env[pm.group(2)] = pm.group(1).replace("const", "").strip()
    for dm in re.finditer(r"(?:^|[;{])\s*((?:unsigned\s+|signed\s+|const\s+)*[A-Za-z_]\w*(?:\s+(?:char|short|long|int))?"
                          r"(?:\s*\*+\s*|\s+))([A-Za-z_]\w*)\s*(?==|;|,)", hbody):
        t = dm.group(1).strip()
        if t.split()[0] not in NOT_TYPE + ("else", "throw"):
            env[dm.group(2)] = t.replace("const", "").strip()
    return env


def apply_edits(head, tail, edits, slots):
    """head, tail with the type slots of edits ({(slot index, type)}) replaced in every span."""
    if not edits:
        return head, tail
    segs = {"h": head, "t": tail}
    spans = sorted(((sk, a, b, t1) for i, t1 in edits for sk, a, b in slots[i].spans), key=lambda x: -x[1])
    for sk, a, b, t1 in spans:
        segs[sk] = segs[sk][:a] + t1 + segs[sk][b:]
    return segs["h"], segs["t"]


def m_type_slot(edits, rng):
    """One step on the type slots: another admitted type for a slot, or back to the original."""
    i = rng.randrange(len(SLOTS))
    cur = dict(edits)
    choices = [t for t in SLOTS[i].alts + [None] if t != cur.get(i)]
    t = rng.choice(choices)
    cur.pop(i, None)
    if t is not None:
        cur[i] = t
    return frozenset(cur.items())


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


# a variant = (pragmas: frozenset, body: str, type edits: frozenset of (slot index, type))
def mutate(var, rng):
    prag, body, edits = var
    for _ in range(rng.choice([1, 1, 1, 2, 2, 3])):
        if OPT_PRAGMAS and rng.random() < 0.12:
            p = rng.choice(PRAGMAS)
            prag = prag ^ {p}
            continue
        if SLOTS and rng.random() < TYPE_P:   # --types (phase 127)
            edits = m_type_slot(edits, rng)
            continue
        for _ in range(8):
            nb = rng.choice(MUTATIONS)(body, rng)
            # never introduce `volatile` (artificial re-reads are refused in a proof); the new
            # temporaries keep the meaning (phase 125, _temps_ok)
            if nb is not None and nb.count("volatile") <= body.count("volatile") and _temps_ok(nb):
                body = nb
                break
    return (frozenset(prag), body, edits)


def render(head, tail, var):
    prag, body, edits = var
    head, tail = apply_edits(head, tail, edits, SLOTS)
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
def score(text, addr, workdir, name, keep=None):
    """Gap of the target in the mw_compare.py output. keep (phase 127, variants with type edits):
    the functions of the file that matched at the start; if one of them stops matching (an inline
    helper or a prototype shared with it changed), the variant is refused (None)."""
    path = Path(workdir) / name
    path.write_text(text)
    try:
        r = subprocess.run([sys.executable, str(MW), str(path)], capture_output=True, text=True,
                           timeout=120, env=os.environ)
    except subprocess.TimeoutExpired:
        return None
    if keep:
        now = {l.split()[0] for l in r.stdout.splitlines() if re.match(r"[0-9A-F]{8} .* MATCH$", l.rstrip())}
        if keep - now:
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
    text, addr, workdir, name, keep = args
    return score(text, addr, workdir, name, keep)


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


def param_names(head, deftext):
    """Names of the parameters of the definition that hold plain values (not `T &r`, not an
    array): the dependence guards treat them as locals (phase 126). K&R: the names of the list."""
    i = head.rfind(deftext)
    o = head.find("(", i)
    if i < 0 or o < 0:
        return set()
    depth, k = 0, o
    while k < len(head):
        depth += {"(": 1, ")": -1}.get(head[k], 0)
        k += 1
        if depth == 0:
            break
    out = set()
    for p in _mask(head[o + 1:k - 1]).split(","):
        if "&" in p or "[" in p or "(" in p:
            continue
        m = re.search(r"([A-Za-z_]\w*)\s*(?:=[^,]*)?$", p.strip())
        if m and m.group(1) not in KEYWORDS and m.group(1) not in INT_TYPES:
            out.add(m.group(1))
    return out


def full_source(src, deftext, addr, sym, body, edits=frozenset(), slot_args=None):
    """The original file (every `@addr` tag kept) with the body of the target replaced and its
    own tag in place of its `// near` line: what the main agent would integrate. edits (--types):
    the same type slots, found again in this file by their key."""
    head, _, tail = split_function(src, deftext)
    i = head.rfind(deftext)
    line0 = head.rfind("\n", 0, i) + 1
    if not re.search(r"//\s*@addr\s+%s\b" % addr, head, flags=re.I):
        head = head[:line0] + "// @addr %s %s\n" % (addr, sym) + head[line0:]
    if edits:
        mine = find_slots(head, body, tail, *slot_args)
        where = {s.key: k for k, s in enumerate(mine)}
        head, tail = apply_edits(head, tail, frozenset((where[SLOTS[k].key], t) for k, t in edits), mine)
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
        "unused. Phase 126 (docs/230-near-7-lot6.md): no swap of dependent statements, no inlining "
        "across a write of what the value reads, no commutation that regroups operands, casts that "
        "keep the value only. Not guarded: m_local_type (may truncate), C++ constructors moved with "
        "their declarations: read every result. Score: gap of mw_compare.py on the whole file (other @addr tags kept; --raw: "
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
    ap.add_argument("--types", action="store_true",
                    help="phase 127: also mutate the return and integer parameter types of the inline "
                         "helpers called by the target and of the prototypes of its callees, when the "
                         "value is kept (no truncation, no change of sign); never a function with an "
                         "@addr in the file; a variant that breaks another @addr of the file is refused")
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
            ft = field_types(p.read_text())
            AMBIG.update(k for k, v in ft.items() if k in TYPES and _norm_type(TYPES[k]) != _norm_type(v))
            TYPES.update({k: v for k, v in ft.items() if k not in TYPES})
    TYPE_WORDS.update(re.sub(r"[\s*]+$", "", v).split()[-1] for v in TYPES.values() if v.strip("* "))
    head, body, tail = prepare(src, addr, a.sym, a.deftext, keep_tags=not a.raw)
    PARAMS.update(param_names(head, a.deftext))
    START_TEMPS.update(re.findall(r"(?<![\w.>])(_t\d+)\b", body))
    work = Path(tempfile.mkdtemp(prefix="permute-%s-" % addr, dir=out))
    rng = random.Random(a.seed)
    start = (frozenset(), body, frozenset())
    s0 = score(render(head, tail, start), addr, work, "base" + ext)
    if s0 is None and not a.raw:
        # another tag of the file does not resolve (mw_compare.py stops): the measure of phase 124
        head, body, tail = prepare(src, addr, a.sym, a.deftext, keep_tags=False)
        start = (frozenset(), body, frozenset())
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
    guard = None
    slot_args = None
    if a.types:
        # type slots (phase 127): helpers and prototypes of the callees, admitted types only
        tags = re.findall(r"//\s*@addr\s+[0-9A-Fa-f]{8}\s+(\S+)", src)
        sym_text = src
        for inc in re.findall(r'#include\s+"(include/[^"]+)"', src):
            ip = ROOT / "tests" / "mwshc" / inc
            if ip.exists():
                sym_text += ip.read_text()
        syms = re.findall(r"//\s*@sym\s+[0-9A-Fa-f]{8}\s+(\S+)", sym_text)
        tname = re.findall(r"([A-Za-z_]\w*)\s*\(", a.deftext)
        slot_args = (tname[-1] if tname else "", tags, syms, not shc and ext == ".cpp")
        found = find_slots(head, body, tail, *slot_args)
        SLOTS[:] = [x for x in found if x.alts]
        for x in found:
            print("  type %s %s : %r -> %s%s" % (x.key[0], x.key[1], x.orig, ", ".join(x.alts) or "aucun",
                                                (" (" + x.why + ")") if x.why else ""))
        _, lines = verify(render(head, tail, start), addr, work, "keep" + ext)
        guard = {l.split()[0] for l in lines if re.match(r"[0-9A-F]{8} .* MATCH$", l.rstrip())}
        print("permute %s : %d emplacements de type, %d types admis ; %d autres fonctions gardées" % (
            addr, len(SLOTS), sum(len(x.alts) for x in SLOTS), len(guard)))
    pool = [(s0, start)]
    seen = {hashlib.md5(render(head, tail, start).encode()).hexdigest()}
    seeds = [] if a.no_scope else [(frozenset(), b, frozenset()) for b in scope_seeds(body, rng)]
    # each admitted type alone first (phase 127)
    seeds = [(frozenset(), body, frozenset({(k, t)})) for k, x in enumerate(SLOTS) for t in x.alts][:120] + seeds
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
                texts.append((t, addr, str(work), "v%d_%d%s" % (rnd, len(texts), ext), guard if v[2] else None))
                keep.append(v)
            if not texts:
                idle += 1
                if idle > 2000:   # every mutation of the pool already tried
                    print("permute %s : plus de variante nouvelle (mutations épuisées)" % addr)
                    break
                continue
            idle = 0
            late = False
            for v, s in zip(keep, P.imap(_worker, texts)):   # deadline checked per result (phase 133)
                if a.max_minutes and time.time() - t0 > 60 * a.max_minutes:
                    late = True
                    break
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
            if late:
                break
    log.close()
    dt = time.time() - t0
    if best == 0 and best_var[2]:
        # --types: drop every type change that the MATCH does not need (fewer changes to review)
        for e in sorted(best_var[2]):
            v = (best_var[0], best_var[1], best_var[2] - {e})
            if score(render(head, tail, v), addr, work, "reduce" + ext, guard) == 0:
                best_var = v
                print("  type inutile retiré : %s %s -> %s" % (SLOTS[e[0]].key[0], SLOTS[e[0]].key[1], e[1]))
        for k, t in sorted(best_var[2]):
            print("  type changé : %s %s %r -> %r" % (SLOTS[k].key[0], SLOTS[k].key[1], SLOTS[k].orig, t))
    if best == 0:
        # counter-check: the whole original file (all its tags, relocations to its other functions
        # checked) with the new body, through tools/mw_compare.py
        text = full_source(src, a.deftext, addr, a.sym, best_var[1], best_var[2], slot_args)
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
    for k, t in sorted(best_var[2]):
        print("  type de la meilleure forme : %s %s %r -> %r" % (SLOTS[k].key[0], SLOTS[k].key[1], SLOTS[k].orig, t))
    print("permute %s : meilleur écart %d octets après %d essais (%.0f s)" % (addr, best, tried, dt))
    return 1


if __name__ == "__main__":
    sys.exit(main())
