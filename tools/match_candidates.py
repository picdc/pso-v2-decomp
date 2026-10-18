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

--emit-families FILE [--kinds K1,K2] [--skip A,B] writes a proof source for the families of
functions whose code bytes are identical to those of a hand-checked representative (phase 8,
docs/31-units-2.md). The members differ only by their literal pool; each pool word plays the
same role in every member (vtable, parent destructor, size, constructor, global...). The
generated source declares the classes and functions named after symbols/ and checks every
pool word by "@sym" (the relocations are verified, not masked). Kinds: see FAMILIES below.
Functions already tagged in another proof source are left out, and so are --skip addresses.

Usage: python3 tools/match_candidates.py [--max-size N] [--top N]
       python3 tools/match_candidates.py --emit-dtors FILE [--dtor-max-size N] [--skip A,B]
       python3 tools/match_candidates.py --emit-families FILE [--kinds K1,K2] [--skip A,B]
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


# ---------------------------------------------------------------------------------------------
# Families of identical code (phase 8, docs/31-units-2.md)

def literal_pool(rom, a, size):
    """[(literal address, value)] of the mov.l @(disp,pc) of a function, in order of first use."""
    import struct
    out, seen = [], set()
    for pc in range(a, a + size, 2):
        op, = struct.unpack_from("<H", rom, pc - 0x8C000000)
        if op >> 12 == 0xD:
            lit = (pc & ~3) + 4 + (op & 0xFF) * 4
            if lit not in seen:
                seen.add(lit)
                out.append((lit, struct.unpack_from("<I", rom, lit - 0x8C000000)[0]))
    return out


# kind: (representative, size, literal roles, description)
FAMILIES = {
    "dtor62": ("TObjCollision_dtor", 62, ["vt", "call1", "call2", "pdtor", "obj_heap", "heap_free"],
               "destructeur d'entite : retrait de la liste des entites et liberation des spheres "
               "de collision (dans l'ordre du pool), puis destructeur du parent"),
    "dtor58": ("vt8C26C6A0_dtor", 58, ["vt", "pvt", "gdtor", "obj_heap", "heap_free"],
               "destructeur nu dont le parent a un destructeur vide INLINE : vtable de la classe, "
               "vtable du parent, destructeur du grand-parent"),
    "load46": ("TOMonumentAncient01_load_assets", 46, ["size", "malloc9", "files", "load_bml", "global"],
               "chargement d'un modele BML : malloc9(0x440), TBinModel_load_bml(m, 1, fichiers, 0, 0, 0), "
               "globale = m"),
    "create76": ("TObjEneShark_create", 76, ["obj_heap", "heap_alloc", "tl", "ctrl_ctor", "size", "ctor"],
                 "creation d'un ennemi : TObjControl (0x24) sous une tache tl_NN, puis new C(controle, "
                 "enregistrement)"),
    "create56": ("TItemMag_create", 56, ["obj_heap", "size", "heap_alloc", "parent", "ctor"],
                 "creation d'un objet : si l'enregistrement n'est pas nul, new C(item_object_parent, "
                 "enregistrement)"),
    "create44": ("TOContainerAncientItemRare_create", 44, ["obj_heap", "size", "heap_alloc", "ctor"],
                 "creation : new C(argument)"),
    "dtor56": ("vt8C26CF10_dtor", 56, ["vt", "call1", "pdtor", "obj_heap", "heap_free"],
               "destructeur d'entite a un seul appel (spheres de collision ou liste), puis destructeur "
               "du parent"),
    "dtor70a": ("TOWreckAncient01_dtor", 70, ["vt", "pvt", "call1", "call2", "gdtor", "obj_heap", "heap_free"],
                "destructeur nu dont le parent a un destructeur INLINE qui retire l'entite (deux appels), "
                "puis destructeur du grand-parent"),
    "dtor70b": ("TOMineTrap_dtor", 70, ["vt", "call1", "call2", "pvt", "gdtor", "obj_heap", "heap_free"],
                "destructeur d'entite (deux appels) dont le parent a un destructeur vide INLINE, puis "
                "destructeur du grand-parent"),
    "dtor84": ("vt8C2829B8_dtor", 84, ["vt", "pdtor", "obj_heap", "heap_free"],
               "destructeur qui detruit (drapeau 1) et oublie les taches +0x28 et +0x2C, parent TObject"),
    "dtorg56": ("TGameProtocol_dtor", 56, ["vt", "global", "pdtor", "obj_heap", "heap_free"],
                "destructeur qui remet a zero la globale de l'instance unique, parent TObject"),
    "create60": ("TObjEZBoneRotPlayer_create", 60, ["obj_heap", "size", "heap_alloc", "ctor"],
                 "creation : new C(a, b, c)"),
    "create62": ("TTecAnti_create", 62, ["obj_heap", "size", "heap_alloc", "ctor"],
                 "creation d'une technique : new C(a, b, c, d), resultat ignore"),
    # phase 9 (docs/36-units-3.md): code without literal pool, identical to a hand-written representative
    "empty4": ("vt8C26C7FC_v05", 4, [],
               "fonction vide (rts ; nop) : methode virtuelle ou rappel sans effet"),
    "ret0": ("vt8C26C7FC_v13", 4, [],
             "fonction qui rend 0 (rts ; mov #0,r0)"),
    # phase 12 (docs/52-units-5.md): compiled by the R3 IDE plug-in of June 2 2000 (// @compiler r3ide)
    "npc212": ("TObjNpcMaleTall_create", 212,
               ["obj_heap", "heap_alloc", "tl", "ctrl_ctor", "size", "pctor", "vt", "name", "s168",
                "s164", "s158", "s42c", "model", "setup"],
               "creation d'un PNJ : TObjControl (0x24) sous tl_04, puis constructeur INLINE (parent "
               "TObjNpcMale/Female/Force, nom, taille, slot +0x168 avec l'enregistrement, position "
               "+0x3C copiee en +0x164, +0x158, +0x164, +0x48, objet et textures du modele BML, "
               "npc_setup_common)"),
    "npc206": ("TObjNpcNHW00_create", 206,
               ["obj_heap", "heap_alloc", "tl", "ctrl_ctor", "size", "pctor", "vt", "name", "s168",
                "s164", "s158", "rel", "tex", "setup"],
               "creation d'un PNJ (variante 206 octets) : comme npc212, objet = premier mot du fichier "
               "REL charge, textures = PVM charge (deux globales)"),
}
PHASE9_KINDS = ("empty4", "ret0")
# phase 14 (docs/64-units-7.md): representatives renamed since their family was written (the name is
# only a key: the generated code depends on the address)
REP_FALLBACK = {"vt8C26C6A0_dtor": 0x8C015064, "vt8C26CF10_dtor": 0x8C03C798, "vt8C26C7FC_v05": 0x8C0104FC,
                "vt8C26C7FC_v13": 0x8C010510}
R3IDE_KINDS = ("npc212", "npc206")
NPC_PARENTS = {0x8C11FA20: "TObjNpcMale", 0x8C1241E0: "TObjNpcFemale", 0x8C1A4700: "TObjNpcForce"}


def emit_families(path, kinds, skip):
    import struct
    rom = (ROOT / "build" / "baserom.bin").read_bytes()
    game = game_functions()
    hier = read("class-hierarchy.csv")
    names = [r["class"] for r in hier if r["class"]]
    dup = {n for n in names if names.count(n) > 1}
    by_vt = {int(r["vtable"], 16): cxx_name(r["class"], r["vtable"], dup) for r in hier}
    by_ctor, by_dtor = {}, {}
    for r in hier:
        for k, d in (("ctor", by_ctor), ("dtor", by_dtor)):
            for x in r[k].split(";"):
                if x:
                    d.setdefault(int(x, 16), cxx_name(r["class"], r["vtable"], dup))
    funcs = {a: n for a, _s, n, _src in game}
    glob = {int(r["address"], 16): r["name"] for r in read("globals.csv")}
    target = Path(path).resolve()
    tagged = set()
    base = ROOT / "tests" / "mwshc"
    for p in sorted(base.glob("*.c*")) + sorted((base / "units").glob("*.c*")):
        if p.resolve() != target and "@expect-fail" not in p.read_text():
            tagged |= {int(m.group(1), 16) for m in re.finditer(r"//\s*@addr\s+([0-9A-Fa-f]{8})", p.read_text())}
    skip = set(skip) | tagged
    rep_addr = {n: a for a, _s, n, _src in game}
    decls, defs, used, count = [], [], set(), {}

    def ident(s):
        return re.sub(r"\W", "_", s)

    seen_text = {}

    def declare(key, text):
        """Declare once; False when the key was already declared with another text."""
        if key == ("cls", "TObject"):
            return True
        if key in used:
            return seen_text[key] == text
        used.add(key)
        seen_text[key] = text
        decls.append(text)
        return True

    def can_declare(key, text):
        return key == ("cls", "TObject") or key not in used or seen_text[key] == text

    def gname(v):
        return glob.get(v) or f"g_{v:08X}"
    for kind in kinds:
        rep, size, roles, _desc = FAMILIES[kind]
        ra = rep_addr.get(rep) or REP_FALLBACK[rep]
        code = rom[ra - 0x8C000000: ra - 0x8C000000 + size]
        members = [(a, n) for a, s, n, _src in game
                   if s == size and rom[a - 0x8C000000: a - 0x8C000000 + size] == code and a not in skip]
        count[kind] = 0
        for a, fname in members:
            pool = literal_pool(rom, a, size)
            if len(pool) != len(roles):
                continue
            L = {role: v for role, (_lit, v) in zip(roles, pool)}
            fn = ident(fname)
            ecalls = {0x8C052480: "entity_free_collision_spheres(this);",
                      0x8C0542B0: "entity_list_remove(this);"}
            if kind in ("dtor62", "dtor58", "dtor56", "dtor70a", "dtor70b", "dtor84", "dtorg56"):
                vt = L["vt"]
                cname = by_vt.get(vt) or f"vt{vt:08X}"
                if cname in used:
                    cname = f"vt{vt:08X}"
                if kind in ("dtor56", "dtor84", "dtorg56"):
                    pd = L["pdtor"]
                    pname = by_dtor.get(pd) or f"dt{pd:08X}"
                    if pname == cname:
                        continue
                    ptext = f"class {pname} : public TObject {{\npublic:\n    virtual ~{pname}();\n}};\n// @sym {pd:08X} {pname}::__dt"
                    if not can_declare(("cls", pname), ptext):
                        continue
                    declare(("cls", pname), ptext)
                    members = ""
                    if kind == "dtor56":
                        c1 = L["call1"]
                        if c1 in ecalls:
                            body = f"    {ecalls[c1]}\n"
                        elif c1 in funcs:  # another function of the game, called without argument
                            cn = ident(funcs[c1])
                            declare(("fn", c1), f"extern \"C\" void {cn}(void);\n// @sym {c1:08X} {cn}")
                            body = f"    {cn}();\n"
                        else:
                            continue
                    elif kind == "dtor84":
                        if pname != "TObject":
                            continue
                        members = "\n    char _pad_0020[0x28 - 0x20];\n    TObject *task1;                  // +0x28\n    TObject *task2;                  // +0x2C"
                        body = ("    if (task1) {\n        task1->m_flags |= 1;\n        task1 = 0;\n    }\n"
                                "    if (task2) {\n        task2->m_flags |= 1;\n        task2 = 0;\n    }\n")
                    else:
                        gl = L["global"]
                        gn = gname(gl)
                        declare(("glob", gl), f"extern void *{gn};\n// @sym {gl:08X} {gn}")
                        body = f"    {gn} = 0;\n"
                    if ("cls", cname) in used:
                        continue
                    declare(("cls", cname), f"class {cname} : public {pname} {{\npublic:\n    virtual ~{cname}();{members}\n}};\n// @sym {vt:08X} __vt__{len(cname)}{cname}")
                    defs.append(f"// @addr {a:08X} __dt__{len(cname)}{cname}\n{cname}::~{cname}() {{\n{body}}}")
                    count[kind] += 1
                    continue
                if kind in ("dtor70a", "dtor70b"):
                    if {L["call1"], L["call2"]} != {0x8C052480, 0x8C0542B0}:
                        continue
                    pvt, gd = L["pvt"], L["gdtor"]
                    gname_ = by_dtor.get(gd) or f"dt{gd:08X}"
                    pname = by_vt.get(pvt) or f"vt{pvt:08X}"
                    if pname in (cname, gname_):
                        continue
                    body2 = f"        {ecalls[L['call1']]}\n        {ecalls[L['call2']]}\n"
                    pbody = ("{\n" + body2 + "    }") if kind == "dtor70a" else "{}"
                    gtext = f"class {gname_} : public TObject {{\npublic:\n    virtual ~{gname_}();\n}};\n// @sym {gd:08X} {gname_}::__dt"
                    ptext = f"class {pname} : public {gname_} {{\npublic:\n    virtual ~{pname}() {pbody}\n}};\n// @sym {pvt:08X} __vt__{len(pname)}{pname}"
                    if not (can_declare(("cls", gname_), gtext) and can_declare(("cls", pname), ptext)):
                        continue
                    declare(("cls", gname_), gtext)
                    declare(("cls", pname), ptext)
                    body = "" if kind == "dtor70a" else body2.replace("        ", "    ")
                    if ("cls", cname) in used:
                        continue
                    declare(("cls", cname), f"class {cname} : public {pname} {{\npublic:\n    virtual ~{cname}();\n}};\n// @sym {vt:08X} __vt__{len(cname)}{cname}")
                    defs.append(f"// @addr {a:08X} __dt__{len(cname)}{cname}\n{cname}::~{cname}() {{\n{body}}}")
                    count[kind] += 1
                    continue
                if kind == "dtor62":
                    if {L["call1"], L["call2"]} != {0x8C052480, 0x8C0542B0}:
                        continue
                    pd = L["pdtor"]
                    pname = by_dtor.get(pd) or f"dt{pd:08X}"
                    if pname == cname:
                        continue
                    ptext = f"class {pname} : public TObject {{\npublic:\n    virtual ~{pname}();\n}};\n// @sym {pd:08X} {pname}::__dt"
                    if not can_declare(("cls", pname), ptext):
                        continue
                    declare(("cls", pname), ptext)
                    calls = {0x8C052480: "entity_free_collision_spheres(this);",
                             0x8C0542B0: "entity_list_remove(this);"}
                    body = f"    {calls[L['call1']]}\n    {calls[L['call2']]}\n"
                else:
                    pvt, gd = L["pvt"], L["gdtor"]
                    gname_ = by_dtor.get(gd) or f"dt{gd:08X}"
                    pname = by_vt.get(pvt) or f"vt{pvt:08X}"
                    if pname in (cname, gname_):
                        continue
                    gtext = f"class {gname_} : public TObject {{\npublic:\n    virtual ~{gname_}();\n}};\n// @sym {gd:08X} {gname_}::__dt"
                    ptext = f"class {pname} : public {gname_} {{\npublic:\n    virtual ~{pname}() {{}}\n}};\n// @sym {pvt:08X} __vt__{len(pname)}{pname}"
                    if not (can_declare(("cls", gname_), gtext) and can_declare(("cls", pname), ptext)):
                        continue
                    declare(("cls", gname_), gtext)
                    declare(("cls", pname), ptext)
                    body = ""
                if ("cls", cname) in used:
                    continue
                declare(("cls", cname), f"class {cname} : public {pname} {{\npublic:\n    virtual ~{cname}();\n}};\n// @sym {vt:08X} __vt__{len(cname)}{cname}")
                defs.append(f"// @addr {a:08X} __dt__{len(cname)}{cname}\n{cname}::~{cname}() {{\n{body}}}")
            elif kind in PHASE9_KINDS:
                if kind == "empty4":
                    defs.append(f"// @addr {a:08X} _{fn}\nextern \"C\" void {fn}(void) {{}}")
                else:
                    defs.append(f"// @addr {a:08X} _{fn}\nextern \"C\" long {fn}(void) {{\n    return 0;\n}}")
            elif kind in ("npc212", "npc206"):
                if (L["obj_heap"], L["heap_alloc"], L["tl"], L["ctrl_ctor"], L["setup"]) != (
                        0x8C4EA2E0, 0x8C122AC8, 0x8C45C994, 0x8C0130AC, 0x8C1214DC) or (
                        L["s168"], L["s164"], L["s158"]) != (0x168, 0x164, 0x158):
                    continue
                if kind == "npc212" and L["s42c"] != 0x42C:
                    continue
                pname = NPC_PARENTS.get(L["pctor"])
                vt = L["vt"]
                cname = by_vt.get(vt)
                if not pname or not cname or ("cls", cname) in used:
                    continue
                nm = L["name"]
                declare(("glob", nm), f"extern const char *{cname}_name;\n// @sym {nm:08X} {cname}_name")
                if kind == "npc212":
                    gm = gname(L["model"])
                    declare(("glob", L["model"]), f"extern BinModel *{gm};\n// @sym {L['model']:08X} {gm}")
                    mdl = f"        model = {gm}->entry->object;\n        texlist = {gm}->entry->texlist;\n"
                else:
                    gr, gt = gname(L["rel"]), gname(L["tex"])
                    declare(("glob", L["rel"]), f"extern void **{gr};\n// @sym {L['rel']:08X} {gr}")
                    declare(("glob", L["tex"]), f"extern void *{gt};\n// @sym {L['tex']:08X} {gt}")
                    mdl = f"        model = *{gr};\n        texlist = {gt};\n"
                declare(("cls", cname), (
                    f"class {cname} : public {pname} {{\npublic:\n"
                    f"    {cname}(TObject *ctrl, void *rec) : {pname}(ctrl) {{\n"
                    f"        m_name = {cname}_name;\n        m_size = sizeof({cname});\n        init(rec);\n"
                    f"        Vec3 *h = &f_0164;\n        Vec3 *p = &pos;\n        *h = *p;\n        f_0158 = *p;\n"
                    f"        *h = *p;\n        f_0048 = *p;\n{mdl}        npc_setup_common(this);\n    }}\n"
                    f"    virtual ~{cname}();\n    char _pad_0170[0x{L['size']:X} - 0x170];\n}};\n"
                    f"// @sym {vt:08X} __vt__{len(cname)}{cname}"))
                defs.append(f"// @addr {a:08X} _{fn}\nextern \"C\" {cname} *{fn}(void *rec) {{\n"
                            f"    TObjControl *ctrl = new TObjControl(tl_04);\n    return new {cname}(ctrl, rec);\n}}")
            elif kind == "load46":
                if L["size"] != 0x440 or L["malloc9"] != 0x8C011ECC or L["load_bml"] != 0x8C03D954:
                    continue
                files, gl = L["files"], L["global"]
                declare(("data", files), f"extern char data_{files:08X}[];\n// @sym {files:08X} data_{files:08X}")
                gn = gname(gl)
                declare(("glob", gl), f"extern void *{gn};\n// @sym {gl:08X} {gn}")
                defs.append(f"// @addr {a:08X} _{fn}\nextern \"C\" void {fn}() {{\n    void *m = malloc9(0x440);\n"
                            f"    if (m)\n        TBinModel_load_bml(m, 1, data_{files:08X}, 0, 0, 0);\n    {gn} = m;\n}}")
            else:
                if L["obj_heap"] != 0x8C4EA2E0:
                    continue  # alt_heap (8C4EA2E4): operator new of another base
                ct = L["ctor"]
                cname = by_ctor.get(ct) or f"ct{ct:08X}"
                if ("cls", cname) in used:
                    cname = f"ct{ct:08X}"
                    if ("cls", cname) in used:
                        continue
                sz = L["size"]
                if kind == "create76":
                    if L["ctrl_ctor"] != 0x8C0130AC:
                        continue
                    tl = gname(L["tl"])
                    declare(("glob", L["tl"]), f"extern TObject *{tl};\n// @sym {L['tl']:08X} {tl}")
                    declare(("cls", cname), f"class {cname} : public TObject {{\npublic:\n    {cname}(TObjControl *ctrl, void *rec);\n"
                            f"    char _pad[0x{sz:X} - 0x20];\n}};\n// @sym {ct:08X} {cname}::__ct")
                    defs.append(f"// @addr {a:08X} _{fn}\nextern \"C\" {cname} *{fn}(void *rec) {{\n"
                                f"    TObjControl *ctrl = new TObjControl({tl});\n    return new {cname}(ctrl, rec);\n}}")
                elif kind == "create56":
                    if L["parent"] != 0x8C4794E0:
                        continue
                    declare(("cls", cname), f"class {cname} : public TObject {{\npublic:\n    {cname}(TObject *parent, void *rec);\n"
                            f"    char _pad[0x{sz:X} - 0x20];\n}};\n// @sym {ct:08X} {cname}::__ct")
                    defs.append(f"// @addr {a:08X} _{fn}\nextern \"C\" {cname} *{fn}(void *rec) {{\n"
                                f"    if (rec)\n        return new {cname}(item_object_parent, rec);\n    return 0;\n}}")
                elif kind in ("create60", "create62"):
                    if kind == "create60":
                        declare(("cls", cname), f"class {cname} : public TObject {{\npublic:\n    {cname}(void *a, void *b, void *c);\n"
                                f"    char _pad[0x{sz:X} - 0x20];\n}};\n// @sym {ct:08X} {cname}::__ct")
                        defs.append(f"// @addr {a:08X} _{fn}\nextern \"C\" {cname} *{fn}(void *a, void *b, void *c) {{\n"
                                    f"    return new {cname}(a, b, c);\n}}")
                    else:
                        declare(("cls", cname), f"class {cname} : public TObject {{\npublic:\n    {cname}(void *a, void *b, void *c, void *d);\n"
                                f"    char _pad[0x{sz:X} - 0x20];\n}};\n// @sym {ct:08X} {cname}::__ct")
                        defs.append(f"// @addr {a:08X} _{fn}\nextern \"C\" void {fn}(void *a, void *b, void *c, void *d) {{\n"
                                    f"    new {cname}(a, b, c, d);\n}}")
                else:
                    declare(("cls", cname), f"class {cname} : public TObject {{\npublic:\n    {cname}(void *arg);\n"
                            f"    char _pad[0x{sz:X} - 0x20];\n}};\n// @sym {ct:08X} {cname}::__ct")
                    defs.append(f"// @addr {a:08X} _{fn}\nextern \"C\" {cname} *{fn}(void *arg) {{\n    return new {cname}(arg);\n}}")
            count[kind] += 1
    if all(k in PHASE9_KINDS for k in kinds):
        head = [
            "// @hypothesis Familles de fonctions sans literal pool au code identique a celui d'un representant",
            "//   ecrit a la main (phase 9, docs/36-units-3.md).",
        ] + [f"//   {k} ({count[k]} fonctions, representant {FAMILIES[k][0]}) : {FAMILIES[k][3]}." for k in kinds] + [
            "// @confirms symbols/functions.csv families",
            "// @flags -O4",
            "//",
            "// GENERE par python3 tools/match_candidates.py --emit-families FICHIER --kinds empty4,ret0",
            "// (docs/36-units-3.md) : ne pas modifier a la main. Comptees a part des fonctions ecrites a la main.",
            "",
        ]
        Path(path).write_text("\n".join(head + defs) + "\n")
        print(" ".join(f"{k}:{count[k]}" for k in kinds), "->", path)
        return
    head = [
        "// @hypothesis Familles de fonctions au code identique (phase 8, docs/31-units-2.md) : chaque",
        "//   membre ne differe du representant que par son literal pool ; chaque mot du pool (vtable,",
        "//   destructeur parent, taille, constructeur, globale) est verifie par @sym.",
    ] + [f"//   {k} ({count[k]} fonctions, representant {FAMILIES[k][0]}) : {FAMILIES[k][3]}." for k in kinds] + [
        "// @confirms symbols/functions.csv families",
        "// @confirms symbols/class-hierarchy.csv parent_vtable",
        "// @flags -O4",
    ] + (["// @compiler r3ide",
          "//   (phase 12, docs/52-units-5.md : ces familles ne correspondent qu'avec le plug-in R3 du 2 juin 2000 ;",
          "//   le constructeur inline des PNJ demande #pragma inline_depth(2), docs/45 P3.9)"]
         if any(k in R3IDE_KINDS for k in kinds) else []) + [
        "//",
        "// GENERE par python3 tools/match_candidates.py --emit-families (docs/31-units-2.md) : ne pas",
        "// modifier a la main. Comptees a part des fonctions ecrites a la main.",
    ] + (["#pragma inline_depth(2)"] if any(k in R3IDE_KINDS for k in kinds) else []) + [
        '#include "include/tobject.h"',
        "",
        "extern \"C\" {",
        "void entity_free_collision_spheres(void *e);   // 8C052480",
        "void entity_list_remove(void *e);              // 8C0542B0",
        "void *malloc9(unsigned long size);             // 8C011ECC",
        "void TBinModel_load_bml(void *m, long a, void *files, long b, long c, long d);   // 8C03D954",
        "}",
        "// @sym 8C052480 entity_free_collision_spheres",
        "// @sym 8C0542B0 entity_list_remove",
        "// @sym 8C011ECC malloc9",
        "// @sym 8C03D954 TBinModel_load_bml",
        "class TObjControl : public TObject {",
        "public:",
        "    TObjControl(TObject *parent);               // 8C0130AC",
        "    char _pad[0x24 - 0x20];",
        "};",
        "// @sym 8C0130AC TObjControl::__ct",
        "extern TObject *item_object_parent;",
        "// @sym 8C4794E0 item_object_parent",
        "",
    ]
    if any(k in ("npc212", "npc206") for k in kinds):
        virt = [f"    virtual void v{i:02d}();" for i in range(4, 88)]
        npc = ["struct Vec3 { float x, y, z; };",
               "struct BmlEntry { long f_0000, f_0004; void *object; void *texlist; };   // +8 object, +0xC texlist",
               "struct BinModel { char _pad_0000[0x42C]; BmlEntry *entry; };           // TBinModel, +0x42C models",
               "extern TObject *tl_04;",
               "// @sym 8C45C994 tl_04",
               "extern \"C\" void npc_setup_common(void *npc);   // 8C1214DC",
               "// @sym 8C1214DC npc_setup_common"]
        for ct, pn in sorted(NPC_PARENTS.items()):
            npc += [f"class {pn} : public TObject {{", "public:", f"    {pn}(TObject *ctrl);   // {ct:08X}",
                    f"    virtual ~{pn}();"] + virt + [
                    "    virtual void init(void *rec);                // vtable +0x168",
                    "    char _pad_0020[0x28 - 0x20];",
                    "    void *texlist;                               // +0x28",
                    "    char _pad_002C[0x38 - 0x2C];",
                    "    void *model;                                 // +0x38",
                    "    Vec3 pos;                                    // +0x3C",
                    "    Vec3 f_0048;                                 // +0x48",
                    "    char _pad_0054[0x158 - 0x54];",
                    "    Vec3 f_0158;                                 // +0x158",
                    "    Vec3 f_0164;                                 // +0x164",
                    "};", f"// @sym {ct:08X} {pn}::__ct"]
        head += npc + [""]
    Path(path).write_text("\n".join(head + decls + [""] + defs) + "\n")
    print(" ".join(f"{k}:{count[k]}" for k in kinds), "->", path)


def main():
    args = sys.argv[1:]
    if "--emit-dtors" in args:
        mx = int(args[args.index("--dtor-max-size") + 1]) if "--dtor-max-size" in args else 50
        skip = {int(x, 16) for x in (args[args.index("--skip") + 1].split(",")
                                      if "--skip" in args else []) if x}
        emit_dtors(args[args.index("--emit-dtors") + 1], mx, skip)
        return
    if "--emit-families" in args:
        kinds = (args[args.index("--kinds") + 1].split(",") if "--kinds" in args else list(FAMILIES))
        skip = {int(x, 16) for x in (args[args.index("--skip") + 1].split(",")
                                      if "--skip" in args else []) if x}
        emit_families(args[args.index("--emit-families") + 1], kinds, skip)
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
