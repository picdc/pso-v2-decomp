#!/usr/bin/env python3
"""Measure the FPSCR double branches of a Ghidra C export (phase 14 US1, docs/62-fpscr-render.md).

Ghidra models `fmov` by `if (FPSCR_SZ == 0) <32-bit move> else <64-bit move>`. When the value of
FPSCR_SZ is unknown (after a call, if the calling convention does not say it is preserved), the
decompiler turns the bit into a local `char cVarN = '\\0'` and keeps both branches (docs/45 P6.1).

A function is counted as "FPSCR-doubled" when a `cVarN` (or `bVarN`) variable is assigned a
character constant ('\\0' or '\\x01') and is compared to '\\0' somewhere in the same function. The
`in_FPSCR_*` inputs (bits read before being written) are counted apart.

Usage: fpscr_render.py DIR [DIR2]   (DIR = an export of ExportDecomp.java, e.g. build/decomp)
  one DIR : totals and the list of doubled functions on stdout (--list)
  two DIRs: before/after comparison, functions fixed and functions newly doubled
Output depends only on addresses (function headers "// 8C0BA3BC  size N ...").
"""
import re
import sys
from pathlib import Path

HDR = re.compile(r"^// (8C[0-9A-F]{6})  size (\d+)  name-source (\w+)$", re.M)
ASSIGN = re.compile(r"\b([cb]Var\d+) = '\\(?:0|x01)';")
CONST_RHS = re.compile(r"^(?:'\\(?:0|x01)'|!?\(?[cb]Var\d+(?: [!=]= '\\0')?\)?)$")


def functions(d):
    out = {}
    for f in sorted(Path(d).glob("8C*.c")):
        text = f.read_text(errors="replace")
        ms = list(HDR.finditer(text))
        for i, m in enumerate(ms):
            end = ms[i + 1].start() if i + 1 < len(ms) else len(text)
            out[m.group(1)] = text[m.end():end]
    return out


def mode_vars(body):
    """cVarN/bVarN that only ever receive the constants '\\0' / '\\x01' (or a test of another
    such variable): the decompiler's copies of the FPU mode bits. A real char variable also
    receives computed values (8C1CA46C: cVar2 = *(char *)(arg1 + 5)) and is not counted."""
    out = set()
    for v in set(ASSIGN.findall(body)):
        rhs = re.findall(r"(?<![\w.>])%s = ([^;]+);" % v, body)
        if rhs and all(CONST_RHS.match(r.strip()) for r in rhs):
            out.add(v)
    return out


def doubled(body, strict=True):
    """Number of tests of FPSCR copies in the body (0 = clean). strict: only mode_vars();
    otherwise every cVar/bVar given '\\0' or '\\x01' somewhere (a real char variable can
    then be counted, e.g. 8C1CA46C)."""
    n = 0
    for v in (mode_vars(body) if strict else set(ASSIGN.findall(body))):
        n += len(re.findall(r"\b%s [!=]= '\\0'" % v, body))
    return n


def measure(d):
    fs = functions(d)
    dbl = {a: doubled(b) for a, b in fs.items()}
    dbl = {a: n for a, n in dbl.items() if n}
    infp = {a for a, b in fs.items() if "in_FPSCR_" in b}
    return fs, dbl, infp


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        sys.exit(__doc__)
    fs, dbl, infp = measure(args[0])
    print(f"{args[0]}: {len(fs)} fonctions, {len(dbl)} a doubles branches FPSCR "
          f"({sum(dbl.values())} tests), {len(infp)} avec in_FPSCR_*")
    if len(args) == 1:
        if "--list" in sys.argv:
            for a in sorted(dbl):
                print(a, dbl[a])
        return
    fs2, dbl2, infp2 = measure(args[1])
    print(f"{args[1]}: {len(fs2)} fonctions, {len(dbl2)} a doubles branches FPSCR "
          f"({sum(dbl2.values())} tests), {len(infp2)} avec in_FPSCR_*")
    fixed = sorted(set(dbl) - set(dbl2))
    new = sorted(set(dbl2) - set(dbl))
    print(f"corrigees: {len(fixed)}, nouvelles: {len(new)}, restantes: {len(set(dbl) & set(dbl2))}"
          + (f", rapport {len(dbl) / len(dbl2):.1f}" if dbl2 else ""))
    if "--list" in sys.argv:
        for a in new:
            print("nouvelle", a, dbl2[a])
        for a in sorted(set(dbl) & set(dbl2)):
            print("restante", a, dbl[a], "->", dbl2[a])


if __name__ == "__main__":
    main()
