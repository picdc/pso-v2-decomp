#!/usr/bin/env python3
"""Rank the game functions by how easy they should be to recompile byte-identically
with mwshc 2.4 (phase 6, chantier US1, docs/24-matching.md).

Game function = a function of symbols/functions.csv that starts in the game text
(game_text or sinit_text of symbols/memory-map.csv), is not an exact SDK match
(symbols/sdk-matches.csv) and is not in a range of symbols/source-layout.csv that is
attributed to the C++ runtime or to a third-party (SHC) island.

Features (pure Python on build/baserom.bin, tools/sh4feat.py):
  size        Ghidra body size (bytes)
  extent      bytes up to the next function start (body + literal pool + padding)
  fpu         FPU instructions (opcode 0xFxxx)
  calls       call sites (jsr / bsr / tail-call jmp)
  named_calls direct callees (literal or bsr target) that have a non-default name
  vcalls      virtual calls (vptr at +0x18 then load from the vtable)
  branches    conditional branches (bt / bf / bt/s / bf/s)
  cls         class of the function: method-names.csv, ctor/dtor of class-hierarchy.csv,
              or the longest known class prefix of its name
  layout      1 if the class has a layout in symbols/types/classes.h or objects.h
  proved      1 if the address already has an @addr tag in tests/mwshc/

score (lower = easier): size + 24*fpu + 16*(calls - named_calls) + 6*branches
                        + 12*vcalls - 32*layout - 16*(name known); ties by address.

Output: build/match-candidates.csv (derived, not versioned), sorted by score then address.

--emit-dtors FILE writes a proof source for the destructors of symbols/class-hierarchy.csv
(docs/24-matching.md): for every class whose destructor is a game function of at most
--dtor-max-size bytes (default 50: the bare destructor, no member to destroy), the class
is declared with its parent (parent_vtable) and its destructor defined empty. mwshc then
emits the Metrowerks destructor (vptr = own vtable, parent destructor with r5 = 0, operator
delete of TObject = obj_heap->heap_free when the short flag in r5 is > 0). The relocations
are checked (@sym): own vtable address, parent destructor address, obj_heap, heap_free; a
match therefore proves the parent edge and the vtable of the class. Addresses listed with
--skip ADDR[,ADDR...] are left out (destructors that do not follow the pattern), and so are
the destructors already tagged in a unit source tests/mwshc/units/*.cpp (phase 7,
docs/28-units.md: a unit source holds every function of its unit, destructor included).

Usage: python3 tools/match_candidates.py [--max-size N] [--top N]
       python3 tools/match_candidates.py --emit-dtors FILE [--dtor-max-size N] [--skip A,B]
"""

import csv
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sh4feat  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SYM = ROOT / "symbols"


def read(name):
    with (SYM / name).open() as f:
        return list(csv.DictReader(f))


def game_ranges():
    rngs = [(int(r["start"], 16), int(r["end"], 16)) for r in read("memory-map.csv")
            if r["name"] in ("game_text", "sinit_text")]
    excl = []
    for r in read("source-layout.csv"):
        m = re.match(r"range:([0-9A-F]{8})-([0-9A-F]{8})$", r["pattern"])
        if m:
            excl.append((int(m.group(1), 16), int(m.group(2), 16)))
    return rngs, excl


def is_game(a, rngs, excl, sdk):
    return (any(lo <= a < hi for lo, hi in rngs) and not any(lo <= a <= hi for lo, hi in excl)
            and a not in sdk)


def game_functions():
    """[(address, size, name, source)] of the game functions, sorted by address."""
    rngs, excl = game_ranges()
    sdk = {int(r["address"], 16) for r in read("sdk-matches.csv")}
    out = []
    for r in read("functions.csv"):
        a = int(r["address"], 16)
        if is_game(a, rngs, excl, sdk):
            out.append((a, int(r["size"]), r["name"], r["source"]))
    return sorted(out)


def proved_addresses(subdir=None):
    """@addr tags of tests/mwshc/ and tests/mwshc/units/ (or of one subdirectory only)."""
    tags = set()
    base = ROOT / "tests" / "mwshc"
    files = sorted(base.glob("*.c*")) + sorted((base / "units").glob("*.c*"))
    if subdir:
        files = sorted((base / subdir).glob("*.c*"))
    for p in files:
        for m in re.finditer(r"//\s*@addr\s+([0-9A-Fa-f]{8})", p.read_text()):
            tags.add(int(m.group(1), 16))
    return tags


def cxx_name(cls, vt, dup=()):
    """C++ name of a class: its name, or vtXXXXXXXX when unnamed or when several vtables
    carry the same name in class-hierarchy.csv (one C++ class per vtable)."""
    return cls if cls and cls not in dup else f"vt{vt}"


def emit_dtors(path, max_size, skip):
    hier = read("class-hierarchy.csv")
    by_vt = {r["vtable"]: r for r in hier}
    game = {a: size for a, size, _n, _s in game_functions()}
    root = next(r["vtable"] for r in hier if r["class"] == "TObject")
    names = [r["class"] for r in hier if r["class"]]
    dup = {n for n in names if names.count(n) > 1}

    def under_tobject(vt):  # the chain of parents reaches TObject (vptr at +0x18)
        seen = set()
        while vt and vt not in seen:
            if vt == root:
                return True
            seen.add(vt)
            vt = by_vt[vt]["parent_vtable"] if vt in by_vt else ""
        return False
    # destructors written in a unit source (tests/mwshc/units/, docs/28-units.md) are proved
    # there, in the order of their unit: not generated twice
    skip = set(skip) | proved_addresses("units")
    chosen = []
    for r in hier:
        d = r["dtor"]
        if not d or ";" in d or r["vtable"] == root or not r["parent_vtable"]:
            continue
        a = int(d, 16)
        par = by_vt.get(r["parent_vtable"])
        if a in skip or game.get(a, max_size + 1) > max_size or par is None:
            continue
        if not under_tobject(r["vtable"]):
            continue
        if par["vtable"] != root and (not par["dtor"] or ";" in par["dtor"]):
            continue
        chosen.append(r["vtable"])
    # every class used (proved class or parent) gets a declaration, parents first
    needed, order = set(), []
    for vt in chosen:
        needed |= {vt, by_vt[vt]["parent_vtable"]}

    def visit(vt):
        if vt in order or vt == root:
            return
        par = by_vt[vt]["parent_vtable"]
        if par in needed:
            visit(par)
        order.append(vt)
    for vt in sorted(needed):
        visit(vt)
    proved = set(chosen)
    out = [
        "// @hypothesis Destructeurs nus des classes de symbols/class-hierarchy.csv : pour chaque",
        "//   classe, le destructeur (Metrowerks : vptr = sa vtable, destructeur du parent avec",
        "//   r5 = 0, puis operator delete de TObject = obj_heap->heap_free si le drapeau short",
        "//   r5 > 0) se recompile a l'identique, et ses relocations designent la vtable de la",
        "//   classe, le destructeur de la classe mere (parent_vtable) et obj_heap/heap_free.",
        "//   Chaque correspondance prouve donc l'arete parent et l'adresse de la vtable.",
        "// @confirms symbols/class-hierarchy.csv parent_vtable",
        "// @confirms symbols/vtables.csv vtable",
        "// @flags -O4",
        "//",
        "// GENERE par python3 tools/match_candidates.py --emit-dtors (docs/24-matching.md) : ne",
        "// pas modifier a la main. Les noms vtXXXXXXXX designent les classes sans nom.",
        '#include "include/tobject.h"',
        "",
    ]
    # declarations parents first; definitions children first, so that a parent destructor
    # is never defined before its caller (mwshc would inline it, the game calls it)
    for vt in order:
        r = by_vt[vt]
        name = cxx_name(r["class"], vt, dup)
        par = r["parent_vtable"]
        base = "TObject" if par == root or par not in needed else cxx_name(by_vt[par]["class"], par, dup)
        out.append(f"class {name} : public {base} {{")
        out.append("public:")
        if vt in proved:
            out.append(f"    virtual ~{name}();")
        else:
            out.append(f"    virtual ~{name}();  // @sym {r['dtor']} {name}::__dt")
        out.append("};")
    out.append("")
    for vt in reversed(order):
        if vt in proved:
            r = by_vt[vt]
            name = cxx_name(r["class"], vt, dup)
            out.append(f"// @sym {vt} __vt__{len(name)}{name}")
            out.append(f"// @addr {r['dtor']} __dt__{len(name)}{name}")
            out.append(f"{name}::~{name}() {{}}")
    out.append("")
    Path(path).write_text("\n".join(out))
    print(f"{len(proved)} destructors, {len(order)} classes -> {path}")


def main():
    args = sys.argv[1:]
    if "--emit-dtors" in args:
        mx = int(args[args.index("--dtor-max-size") + 1]) if "--dtor-max-size" in args else 50
        skip = {int(x, 16) for x in (args[args.index("--skip") + 1].split(",")
                                      if "--skip" in args else []) if x}
        emit_dtors(args[args.index("--emit-dtors") + 1], mx, skip)
        return
    max_size = int(args[args.index("--max-size") + 1]) if "--max-size" in args else 0x200
    top = int(args[args.index("--top") + 1]) if "--top" in args else 0
    img = sh4feat.Image()
    layouts = set(re.findall(r"^struct (\w+) \{", (SYM / "types" / "classes.h").read_text(), re.M))
    layouts |= set(re.findall(r"^(?:typedef )?struct (\w+) \{", (SYM / "types" / "objects.h").read_text(), re.M))
    classes = {r["class"] for r in read("class-hierarchy.csv") if r["class"]}
    method_cls = {int(r["address"], 16): r["class"] for r in read("method-names.csv") if r["class"]}
    for r in read("class-hierarchy.csv"):
        for k in ("ctor", "dtor"):
            for x in r[k].split(";") if r["class"] else ():
                if x:
                    method_cls.setdefault(int(x, 16), r["class"])
    by_len = sorted(classes, key=lambda c: (-len(c), c))
    proved = proved_addresses()
    rows = []
    for a, size, name, source in game_functions():
        if size > max_size or size < 2:
            continue
        ext = img.extent_of(a)
        ft = img.features(a, ext)
        fpu = calls = branches = 0
        for pc in range(a, a + size, 2):
            op = img.u16(pc)
            if op is None:
                continue
            if op >> 12 == 0xF:
                fpu += 1
            elif op & 0xF0FF in (0x400B, 0x402B) or op >> 12 == 0xB:  # jsr / jmp / bsr
                calls += 1
            elif op >> 8 in (0x89, 0x8B, 0x8D, 0x8F):
                branches += 1
        callees = [c for c in ft.calls if c != a]
        named_calls = sum(1 for c in callees if img.source_of(c) not in (None, "DEFAULT"))
        cls = method_cls.get(a, "")
        if not cls:
            cls = next((c for c in by_len if name.startswith(c + "_")), "")
        layout = int(cls in layouts)
        known = int(source != "DEFAULT")
        unnamed = max(0, calls - named_calls)
        score = (size + 24 * fpu + 16 * unnamed + 6 * branches + 12 * len(ft.vcalls)
                 - 32 * layout - 16 * known)
        rows.append(dict(address=f"{a:08X}", size=size, extent=ext, name=name, source=source,
                         cls=cls, layout=layout, fpu=fpu, calls=calls, named_calls=named_calls,
                         vcalls=len(ft.vcalls), branches=branches,
                         empty=int(ft.empty), proved=int(a in proved), score=score))
    rows.sort(key=lambda r: (r["score"], r["address"]))
    if top:
        rows = rows[:top]
    out = ROOT / "build" / "match-candidates.csv"
    with out.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows)} candidates -> {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
