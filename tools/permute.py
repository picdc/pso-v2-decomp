#!/usr/bin/env python3
"""Search source variants of one near-miss function until mwshc emits the image bytes.

A near miss is a function whose best source form compiles to almost the right bytes (a few
registers permuted, an instruction scheduled elsewhere). Sub-agents stop after ~6 forms to save
usage; this tool tries thousands, for free, on the local CPU. Nothing it finds is trusted: a variant counts only when tools/mw_compare.py reports
MATCH, and the main agent then reads it and integrates it like any other proof (docs/171).

The target function must be defined in FILE (its best form, without `@addr`). The tool copies FILE
into a work directory, removes the other `@addr` tags, inserts `// @addr ADDR SYM` before the
definition, mutates the function body and scores each variant by the number of differing bytes
(0 = MATCH). Search: parallel hill climbing over a pool of the best variants (ties accepted), with
random multi-mutation steps and de-duplication.

Mutations (all textual, on the function only): swap two adjacent simple statements, commute the
operands of + * & | ^ == !=, mirror a comparison, change the type of a local (long/short/int/
unsigned...), add or drop an integer cast, rewrite an increment (i++ / ++i / i += 1), split or
merge `T x = e;`, toggle `if (x)` / `if (x != 0)`, move an expression into a typed temporary
(types guessed from the declarations of the file), replace a local used once by its value, wrap
the function in optimisation pragmas (`#pragma opt_* off` ... `reset`).

A local LLM (mistral-small 24B through Ollama) was tried as a variant source and dropped: one call
takes ~30 s for four variants, against ~100 rule variants per second.

Usage:
  python3 tools/permute.py FILE ADDR --sym SYM --def TEXT [--iters N] [--jobs J] [--out DIR]
                           [--seed S] [--pool P] [--max-minutes M]
    SYM   substring of the symbol (as in an `@addr` tag), e.g. update__9TTecLukerFv
    TEXT  literal substring of the definition line, e.g. "void TTecLuker::update("
  Results in DIR (default build/permute/<ADDR>): best.cpp, log.csv, match.cpp when found.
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


# ---------------------------------------------------------------- source handling
def split_function(src, deftext):
    """(head, body, tail): body is the text between the braces of the function whose definition
    line contains deftext."""
    i = src.find(deftext)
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


def _sub_random(body, pattern, repl, rng):
    ms = list(re.finditer(pattern, body))
    if not ms:
        return None
    m = rng.choice(ms)
    new = repl(m)
    if new is None or new == m.group(0):
        return None
    return body[:m.start()] + new + body[m.end():]


def m_commute(body, rng):
    pat = r"(?<![\w>.\]])(%s)\s*(\+|\*|&|\||\^|==|!=)\s*(%s)(?![\w(\[])" % (OPERAND, OPERAND)
    return _sub_random(body, pat, lambda m: "%s %s %s" % (m.group(3), m.group(2), m.group(1)), rng)


def m_mirror_cmp(body, rng):
    mirror = {"<": ">", ">": "<", "<=": ">=", ">=": "<="}
    pat = r"(?<![\w>.\]])(%s)\s*(<=|>=|<|>)\s*(%s)(?![\w(\[])" % (OPERAND, OPERAND)
    return _sub_random(body, pat, lambda m: "%s %s %s" % (m.group(3), mirror[m.group(2)], m.group(1)),
                       rng)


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
    return _sub_random(body, pat, lambda m: rng.choice(CASTS) + m.group(1), rng)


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


def m_split_decl(body, rng):
    types = "|".join(re.escape(t) for t in sorted(INT_TYPES + ["float", "double"], key=len, reverse=True))
    if rng.random() < 0.5:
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
        if t in ("return", "delete", "new", "else", "case", "goto", "sizeof") or n in INT_TYPES:
            continue
        out[n] = re.sub(r"\s*\*", "*", t)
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
            if t and not l.lstrip().startswith(t) and "=" not in l[m.end():m.end() + 2].replace("==", ""):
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


BODY_MUTATIONS = [m_swap_lines, m_swap_lines, m_commute, m_mirror_cmp, m_local_type, m_cast,
                  m_increment, m_split_decl, m_truth, m_hoist, m_hoist, m_inline_local]


# a variant = (pragmas: frozenset, body: str)
def mutate(var, rng):
    prag, body = var
    for _ in range(rng.choice([1, 1, 1, 2, 2, 3])):
        if rng.random() < 0.12:
            p = rng.choice(PRAGMAS)
            prag = prag ^ {p}
            continue
        for _ in range(8):
            nb = rng.choice(BODY_MUTATIONS)(body, rng)
            if nb is not None:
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
def main():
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
    a = ap.parse_args()
    addr = a.addr.upper()
    out = Path(a.out or ROOT / "build" / "permute" / addr)
    out.mkdir(parents=True, exist_ok=True)
    os.environ.setdefault("MWSHC_DIR", str(ROOT / "tools/external/codewarrior-dc/Command_Line_Tools"))
    os.environ.setdefault("WIBO", str(ROOT / "tools/external/wibo/wibo"))
    src = Path(a.file).read_text()
    TYPES.update(field_types(src))
    for inc in re.findall(r'#include\s+"(include/[^"]+)"', src):
        p = ROOT / "tests" / "mwshc" / inc
        if p.exists():
            TYPES.update({k: v for k, v in field_types(p.read_text()).items() if k not in TYPES})
    head, body, tail = prepare(src, addr, a.sym, a.deftext)
    work = Path(tempfile.mkdtemp(prefix="permute-%s-" % addr, dir=out))
    rng = random.Random(a.seed)
    start = (frozenset(), body)
    s0 = score(render(head, tail, start), addr, work, "base.cpp")
    if s0 is None:
        print("permute: la forme de départ ne compile pas ou %s est introuvable" % addr, file=sys.stderr)
        shutil.rmtree(work, ignore_errors=True)
        return 2
    print("permute %s : départ %d octets d'écart" % (addr, s0))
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
    best = s0
    with mp.Pool(a.jobs) as P:
        while tried < a.iters and best > 0:
            if a.max_minutes and time.time() - t0 > 60 * a.max_minutes:
                break
            rnd += 1
            batch = []
            while len(batch) < a.jobs * 2:
                parent = pool[min(int(rng.expovariate(0.5)), len(pool) - 1)][1]
                batch.append(mutate(parent, rng))
            texts, keep = [], []
            for v in batch:
                t = render(head, tail, v)
                h = hashlib.md5(t.encode()).hexdigest()
                if h in seen:
                    continue
                seen.add(h)
                texts.append((t, addr, str(work), "v%d_%d.cpp" % (rnd, len(texts))))
                keep.append(v)
            if not texts:
                continue
            for v, s in zip(keep, P.map(_worker, texts)):
                tried += 1
                if s is None:
                    continue
                if s < best:
                    best = s
                    print("  essai %d : %d octets" % (tried, s))
                    (out / "best.cpp").write_text(render(head, tail, v))
                pool.append((s, v))
            pool.sort(key=lambda x: x[0])
            pool = pool[:a.pool]
            w.writerow([rnd, tried, best])
            log.flush()
    log.close()
    shutil.rmtree(work, ignore_errors=True)
    if best == 0:
        (out / "match.cpp").write_text((out / "best.cpp").read_text())
        print("permute %s : MATCH après %d essais (%s)" % (addr, tried, out / "match.cpp"))
        return 0
    print("permute %s : meilleur écart %d octets après %d essais (%.0f s)" % (addr, best, tried,
                                                                           time.time() - t0))
    return 1


if __name__ == "__main__":
    sys.exit(main())
