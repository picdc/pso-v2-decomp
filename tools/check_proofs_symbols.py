#!/usr/bin/env python3
"""Cohérence preuves <-> symboles (phase 20, US1, SC-001 ; docs/89-proof-consistency.md).

Contrôle chaque fonction prouvée à l'octet (étiquettes `// @addr ADDR symbole` des preuves de
tests/mwshc qui passent : mêmes règles que tools/match_units.py et tools/coverage.py) contre les
fichiers de symboles. Lecture seule, déterministe, sans Ghidra ni mwshc.

Contrôles (une catégorie par fonction et par contrôle) :

  nom      le symbole de la preuve (démanglé : `meth__<n>Classe`, `__ct`, `__dt`, `nom__F…`, C)
           contre le nom appliqué (symbols/functions.csv) :
             identique        même nom (`Classe_meth` ou nom C) ;
             meme-role        même classe (ou classe parente/fille) et un mot commun, ou
                              équivalence ctor/dtor/create ;
             preuve-generique la preuve ne nomme pas de rôle (`__sinit`, `FUN_…`, étiquettes de
                              famille `tail6_<ADDR>`, `gap_…`, slot `vNN`, `vt8C…_…`) ;
             role-different   noms descriptifs sans mot commun, classe cohérente (à relire,
                              non bloquant) ;
             CONTRADICTION    `nom-generique` : le nom appliqué est un nom d'outil (`FUN_`,
                              `caseD_`, `switchD_`, `LAB_`) alors que la preuve nomme un rôle ;
                              `classe` : la classe de la preuve et le préfixe `Classe_` du nom
                              appliqué sont deux classes connues sans lien de parenté.
  this     classe de la méthode prouvée contre le type de `this` de symbols/signatures.csv
           (classes de symbols/class-hierarchy.csv et analysis-classes.csv, hors TObject
           comprises, docs/86) ; CONTRADICTION si les deux classes sont sans lien.
  unite    chaque fichier `// @unit NOM` contre symbols/translation-units.csv :
             unite-absente    aucune ligne NOM (unité incomplète ou chevauchante) ;
             hors-unite       une fonction du fichier est rangée dans une autre ligne ;
             frontiere        deux lignes voisines dont l'une est prouvée portent la même
                              classe dominante (note `Classe:n`) : méthode séparée de son unité.
  proto    prototype de la preuve (symbols/proof-signatures.csv, lignes `def`) contre
           symbols/signatures.csv : arité, `this`, nombre de flottants.

Les contradictions justifiées sont listées dans symbols/proof-exceptions.csv
(address,check,justification ; `check` = nom, this, unite, proto ; adresse de la première
fonction pour une unité). Une exception qui ne correspond plus à aucune contradiction est
signalée (périmée) et fait échouer --check.

Usage
  python3 tools/check_proofs_symbols.py             résumé par catégorie et liste des contradictions
  python3 tools/check_proofs_symbols.py -v          + lignes à relire (role-different)
  python3 tools/check_proofs_symbols.py --check     code 0 si chaque contradiction est corrigée
                                                     ou justifiée, 1 sinon
  python3 tools/check_proofs_symbols.py --csv F     table complète (une ligne par fonction)
  python3 tools/check_proofs_symbols.py --names F   superpose des noms en attente de fusion
                                                     (format analysis-names.csv) aux noms appliqués
  python3 tools/check_proofs_symbols.py --units F   lit un autre translation-units.csv (essai)
"""
import argparse
import bisect
import collections
import csv
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SYM = ROOT / "symbols"
sys.path.insert(0, str(ROOT / "tools"))
import match_units as MU  # noqa: E402

EXCEPTIONS = SYM / "proof-exceptions.csv"
SINIT = (0x8C28D390, 0x8C28FB30)
CHECKS = ("nom", "this", "unite", "proto")

ADDR_TAG = re.compile(r"//\s*@addr\s+([0-9A-Fa-f]{8})\s+(\S+)")
HEXADDR = re.compile(r"8C[0-9A-F]{6}", re.I)
# names given by tools, not by a reading of the code
TOOL_NAME = re.compile(r"^(FUN_|caseD_|switchD_|LAB_|DAT_|thunk_FUN_|SUB_)", re.I)
# family tags of the generated proofs (tail6, run24, relnz28, clear4f34, vs2create60, retk...)
FAMILY = re.compile(r"^([a-z]+\d+[a-z]*\d*(_\d+)?|retk|empty\d*\w?|vt8C[0-9A-F]{6}(_\w+)?|gap|unit)$", re.I)
SLOT = re.compile(r"^v\d{2,3}$")
EQUIV = [  # groups of method words that name the same role
    {"ctor", "ct", "init", "construct", "constructor"},
    {"dtor", "dt", "destroy", "destructor"},
    {"create", "alloc", "malloc", "new", "spawn", "factory"},
    {"clear", "reset", "zero", "init"},
    {"render", "draw", "display"},
    {"update", "run", "task", "tick", "step"},
    {"release", "free", "unload"},
    {"load", "setup"},
]
STOP = {"the", "of", "and", "a", "to", "wrap", "stub", "fn", "func", "proc", "do", "f", "p",
        "get", "set", "is", "on", "in", "by"}


def read_csv(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def words(s):
    """lower-case words of an identifier (snake_case and CamelCase), addresses dropped."""
    s = HEXADDR.sub(" ", s)
    s = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", s)
    return [re.sub(r"(?<=[a-z])\d+$", "", w) for w in re.split(r"[^A-Za-z0-9]+", s.lower())
            if w and not w.isdigit()]


def demangle(sym):
    """(classe ou '', méthode ou nom C, genre) d'un symbole de preuve ; genre parmi member, ctor,
    dtor, free, sinit."""
    s = sym
    if s.startswith("_") and not s.startswith("__"):
        s = s[1:]
    if s == "__sinit" or s.startswith("__sinit_"):
        return "", "__sinit", "sinit"
    m = re.match(r"^(__ct|__dt|\w+?)__(\d+)(\w+)$", s)
    if m and len(m.group(3)) >= int(m.group(2)):
        n = int(m.group(2))
        cls, meth = m.group(3)[:n], m.group(1)
        kind = {"__ct": "ctor", "__dt": "dtor"}.get(meth, "member")
        return cls, meth, kind
    m = re.match(r"^(\w+?)__F\w*$", s)
    if m:
        return "", m.group(1), "free"
    if "::" in s:
        cls, _, meth = s.rpartition("::")
        return cls, meth, "member"
    return "", s, "free"


def generic_name(meth, kind):
    """True si le nom de la preuve ne dit pas de rôle."""
    if kind in ("sinit",):
        return True
    if kind in ("ctor", "dtor"):
        return False
    if TOOL_NAME.match(meth) or SLOT.match(meth) or re.match(r"^\w+_v\d{2,3}$", meth):
        return True                    # slot de vtable sans rôle : `v05`, `TItem_v41`
    stem = re.sub(r"_8C[0-9A-F]{6}$", "", meth, flags=re.I)
    stem = re.sub(r"^vt8C[0-9A-F]{6}_v\d+$", "vt8C000000", stem, flags=re.I)
    if FAMILY.match(stem) or stem.startswith("gap_") or re.match(r"^vt8C[0-9A-F]{6}_v\d+$", meth, re.I):
        return True
    return not words(stem)


class Classes:
    """Classes connues (class-hierarchy.csv, analysis-classes.csv) et parenté."""

    def __init__(self):
        self.by_vt, self.parent = {}, {}
        rows = read_csv(SYM / "class-hierarchy.csv")
        vt_parent = {}
        for r in rows:
            if r["class"] and r["confidence"] != "speculative":
                self.by_vt[r["vtable"]] = r["class"]
            vt_parent[r["vtable"]] = r["parent_vtable"]
        for r in read_csv(SYM / "analysis-classes.csv"):
            if r["class"] and r["confidence"] != "speculative":
                self.by_vt.setdefault(r["vtable"], r["class"])
        for vt, p in vt_parent.items():
            c, pc = self.by_vt.get(vt), self.by_vt.get(p)
            if c and pc and c != pc:
                self.parent.setdefault(c, pc)
        self.names = set(self.by_vt.values())
        self._sorted = sorted(self.names, key=len, reverse=True)

    def resolve(self, cls):
        """classe d'un nom de preuve (`vt8C2834DC` -> nom de la vtable s'il est connu)."""
        m = re.fullmatch(r"vt(8C[0-9A-F]{6})", cls or "", re.I)
        if m:
            return self.by_vt.get(m.group(1).upper(), cls)
        return cls

    def prefix(self, name):
        for c in self._sorted:
            if name.startswith(c + "_"):
                return c
        return ""

    def ancestors(self, c):
        out, seen = [c], {c}
        while c in self.parent and self.parent[c] not in seen:
            c = self.parent[c]
            out.append(c)
            seen.add(c)
        return out

    def related(self, a, b):
        return a == b or b in self.ancestors(a) or a in self.ancestors(b)

    def known(self, c):
        return c in self.names


def this_class(signature):
    m = re.search(r"\(\s*([A-Za-z_]\w*)\s*\*\s*this\b", signature)
    return m.group(1) if m else ""


def sig_shape(signature):
    """(arité, this présent, nombre de flottants, variadique) d'une signature `ret nom(a | b)`."""
    m = re.search(r"\((.*)\)\s*$", signature)
    if not m:
        return None
    inner = m.group(1).strip()
    if inner in ("", "void"):
        return 0, False, 0, False
    parts = [p.strip() for p in inner.split("|")] if "|" in inner else [p.strip() for p in inner.split(",")]
    var = any(p == "..." for p in parts)
    parts = [p for p in parts if p != "..."]
    has_this = bool(parts) and re.search(r"\bthis$", parts[0]) is not None
    floats = sum(1 for p in parts if re.match(r"(const\s+)?(f32|f64|float|double)\b(?!\s*\*)", p))
    return len(parts), has_this, floats, var


HEADER_TEXT = None


def struct_first_offset(name, text):
    """(décalage, déclaration) du premier membre de données de `struct name { … }` défini dans
    text ou dans les en-têtes de tests/mwshc/include, ou None (classe dérivée, non trouvée,
    illisible)."""
    global HEADER_TEXT
    if HEADER_TEXT is None:
        HEADER_TEXT = "\n".join(p.read_text() for p in sorted((MU.PROOFS / "include").glob("*.h")))
    for src in (text, HEADER_TEXT):
        m = re.search(r"\b(?:struct|class)\s+%s\s*(:[^{;]*)?\{" % re.escape(name), src)
        if not m:
            continue
        if m.group(1):
            return None                       # dérivée : l'en-tête vient de la base
        body = src[m.end():]
        off = None
        for stmt in re.sub(r"//[^\n]*", "", body).split(";"):
            st = " ".join(stmt.split())
            if not st or "(" in st or st.startswith(("public:", "private:")):
                if st.startswith(("public:", "private:")):
                    st = st.split(":", 1)[1].strip()
                if not st or "(" in st:
                    continue
            if st.startswith("}"):
                return None
            pm = re.match(r"char\s+_pad_\w+\s*\[([0-9A-Fa-fxX+\- ]+)\]$", st)
            if pm:
                if off is not None:
                    return None
                try:
                    off = eval(pm.group(1), {"__builtins__": {}})   # hex arithmetic only
                except Exception:
                    return None
                continue
            return (off or 0), st
    return None


def first_param(text, pos):
    """(type, fichier texte) du premier paramètre pointeur de la définition libre qui suit pos."""
    j = text.find("{", pos)
    head = text[pos:j] if j > 0 else ""
    if "::" in head or ";" in head:
        return None
    m = re.search(r"\(\s*(?:const\s+)?(?:struct\s+|class\s+)?([A-Za-z_]\w*)\s*\*", head)
    if not m:
        return None
    return m.group(1), struct_first_offset(m.group(1), text)


def load_proofs():
    """[(addr, symbole, fichier, unité)] de toutes les étiquettes des preuves qui passent, et
    {unité: (fichier, [adresses])}."""
    failed = MU.failed_files()
    tags, units = [], {}
    for p in MU.proof_files():
        rel = p.relative_to(ROOT).as_posix()
        text = p.read_text()
        if rel in failed or MU.not_counted(text):
            continue
        m = re.search(r"//\s*@unit\s+(\S+)", text)
        unit = m.group(1) if m else ""
        addrs = []
        for t in ADDR_TAG.finditer(text):
            a = int(t.group(1), 16)
            tags.append((a, t.group(2), rel, unit, first_param(text, t.end())))
            addrs.append(a)
        if unit:
            units[unit] = (rel, sorted(set(addrs)))
    return tags, units


SLICE = re.compile(r"^(.+)\[0x([0-9A-Fa-f]+):0x[0-9A-Fa-f]+\]$")


def check_name(a, sym, applied, sig, C):
    """(catégorie, détail) du contrôle nom. Une tranche `sym[0xS:0xE]` (phase 124,
    docs/228-near-5-lot6.md) nomme sym si S = 0 ; au-delà, c'est une fonction statique sans
    symbole dans le membre : la preuve ne nomme pas de rôle (preuve-generique)."""
    m = SLICE.match(sym)
    if m:
        # phase 128 (docs/232-near-9-lot5.md): "@head:sym[...]" is static code before sym
        if int(m.group(2), 16) or m.group(1).startswith("@head:"):
            return "preuve-generique", "tranche de %s, appliqué %s" % (m.group(1), applied)
        sym = m.group(1)
    cls, meth, kind = demangle(sym)
    pcls = C.resolve(cls)
    acls = C.prefix(applied)
    gen = generic_name(meth, kind)
    expect = {"ctor": "ctor", "dtor": "dtor"}.get(kind, meth)
    expect = {"__nw": "operator_new", "__dl": "operator_delete"}.get(expect, expect)
    full = "%s_%s" % (pcls, expect) if pcls else expect
    if applied == full or applied == meth or applied.lstrip("_") == meth.lstrip("_"):
        return "identique", ""
    if TOOL_NAME.match(applied):
        if gen:
            return "preuve-generique", "nom appliqué %s, preuve %s" % (applied, sym)
        return "CONTRADICTION:nom-generique", "nom appliqué %s ; la preuve nomme %s" % (applied, full)
    if pcls and acls and C.known(pcls) and not C.related(pcls, acls):
        return "CONTRADICTION:classe", "classe de la preuve %s (%s), préfixe du nom appliqué %s" % (pcls, sym, acls)
    if gen:
        return "preuve-generique", ""
    pw = set(words(expect)) - STOP - set(words(pcls))
    aw = set(words(applied[len(acls) + 1:] if acls else applied)) - STOP
    if pw & aw:
        return "meme-role", ""
    for g in EQUIV:
        if pw & g and aw & g:
            return "meme-role", ""
    if kind in ("ctor", "dtor") and (aw & {"ctor", "dtor", "create", "init"}):
        return "meme-role", ""
    return "role-different", "preuve %s, appliqué %s" % (sym, applied)


def tobject_header_ok(off, decl):
    """Le premier membre d'une structure locale est-il compatible avec l'en-tête de TObject ?"""
    if off >= 0x1C:
        return True
    ptr = "*" in decl
    if off in (0, 8, 0xC, 0x10, 0x14, 0x18):
        return ptr
    if off in (4, 6):
        return re.match(r"(unsigned\s+|signed\s+)?short\b|u16\b|s16\b", decl) is not None
    return False


def check_this(a, sym, sig, C, param=None):
    cls, meth, kind = demangle(sym)
    pcls = C.resolve(cls)
    tcls = this_class(sig)
    if param and not pcls and tcls and "TObject" in C.ancestors(tcls) and not C.known(param[0]) \
            and param[1] is not None and not tobject_header_ok(*param[1]):
        # objet de la preuve : structure locale dont un membre contredit l'en-tête de TObject
        # (nom +0, drapeaux +4, id +6, liens +8..+0x14, vptr +0x18) : ce n'est pas un `TClasse *`
        return "CONTRADICTION:this", ("objet de la preuve %s (membre `%s` en +0x%X, contraire à l'en-tête de "
                                      "TObject) ; this de signatures.csv %s" % (param[0], param[1][1], param[1][0], tcls))
    if not pcls or not tcls or not C.known(pcls) or not C.known(tcls):
        return None
    if C.related(pcls, tcls):
        return None
    return "CONTRADICTION:this", "classe de la preuve %s, this de signatures.csv %s" % (pcls, tcls)


def check_proto(a, prow, srow):
    if prow is None or srow is None or not prow["note"].startswith("def") or "triviale" in prow["note"]:
        return None
    p, s = sig_shape(prow["signature"]), sig_shape(srow["signature"])
    if p is None or s is None or p[3] or s[3]:
        return None
    m = re.search(r"lus=([\d/]+|-)", prow["note"])
    read = set(m.group(1).split("/")) if m and m.group(1) != "-" else set()
    if p[1] and not s[1] and p[0] == s[0] + 1 and "1" not in read:
        # `this` déclaré par la preuve mais jamais lu : retiré par gen_types.py (docs/56 §2, docs/69 §1.2)
        p = (p[0] - 1, False, p[2], p[3])
    diffs = []
    # une méthode et une fonction libre dont le premier paramètre est l'objet ont le même code
    # (r4) : `this` ne compte que si l'arité diffère
    if p[1] != s[1] and p[0] != s[0]:
        diffs.append("this %s/%s" % ("oui" if p[1] else "non", "oui" if s[1] else "non"))
    if p[0] != s[0]:
        diffs.append("arité %d/%d" % (p[0], s[0]))
    if p[2] != s[2]:
        diffs.append("flottants %d/%d" % (p[2], s[2]))
    if not diffs:
        return None
    return "CONTRADICTION:proto", "preuve %s ; signatures.csv %s (%s)" % (
        prow["signature"], srow["signature"], ", ".join(diffs))


def check_units(units, tu_rows):
    """[(adresse, catégorie, détail)] du contrôle unite."""
    out = []
    starts = [int(r["start"], 16) for r in tu_rows]
    by_name = collections.defaultdict(list)       # a unit and its static initializer share the name
    merged = collections.defaultdict(list)
    for r in tu_rows:
        by_name[r["name"]].append(r)
        for m in re.findall(r"@unit (\S+?)[,) ;]", r["note"]):
            if m != r["name"]:
                merged[m].append(r)

    def row_of(a):
        i = bisect.bisect_right(starts, a) - 1
        if i >= 0 and a <= int(tu_rows[i]["end"], 16):
            return tu_rows[i]
        return None

    for unit, (rel, addrs) in sorted(units.items()):
        text = [a for a in addrs if not SINIT[0] <= a < SINIT[1]]
        if not text:
            continue
        rows = [r for r in by_name.get(unit, ()) if not SINIT[0] <= int(r["start"], 16) < SINIT[1]]
        # unités voisines de la même classe fusionnées par translation_units.py (docs/89 §3)
        rows += [r for r in merged.get(unit, ()) if r not in rows]
        if not rows:
            out.append((text[0], "CONTRADICTION:unite-absente",
                        "@unit %s (%s, %d fonction(s)) sans ligne dans translation-units.csv" % (unit, rel, len(text))))
            continue
        bad = [a for a in text if not any(int(r["start"], 16) <= a <= int(r["end"], 16) for r in rows)]
        if bad:
            others = sorted({(row_of(a) or {"name": "?"})["name"] for a in bad})
            out.append((text[0], "CONTRADICTION:hors-unite",
                        "@unit %s : %s rangée(s) dans %s" % (unit, " ".join("%08X" % a for a in bad), " ".join(others))))
    # same dominant class on both sides of a boundary, one side proved
    def dom(r):
        m = re.findall(r"\b([A-Z]\w+):(\d+)", r["note"])
        return m[0][0] if m else ""
    for x, y in zip(tu_rows, tu_rows[1:]):
        if "island" in (x["evidence"], y["evidence"]):
            continue
        dx, dy = dom(x), dom(y)
        if dx and dx == dy and (x["provenance"].startswith("proof:") or y["provenance"].startswith("proof:")):
            out.append((int(y["start"], 16), "CONTRADICTION:frontiere",
                        "%s (%s..%s) et %s (%s..%s) : même classe dominante %s" % (
                            x["name"], x["start"], x["end"], y["name"], y["start"], y["end"], dx)))
    return out


def load_exceptions():
    if not EXCEPTIONS.exists():
        return {}
    return {(r["address"].upper(), r["check"]): r["justification"] for r in read_csv(EXCEPTIONS)}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true")
    ap.add_argument("-v", action="store_true")
    ap.add_argument("--csv")
    ap.add_argument("--names", action="append", default=[])
    ap.add_argument("--units", help="autre translation-units.csv (essai)")
    args = ap.parse_args()

    C = Classes()
    tags, units = load_proofs()
    fns = {int(r["address"], 16): r["name"] for r in read_csv(SYM / "functions.csv")}
    overlay = {}
    for path in args.names:
        for r in read_csv(path):
            overlay[int(r["address"], 16)] = r["name"]
    sigs = {int(r["address"], 16): r for r in read_csv(SYM / "signatures.csv")}
    psigs = {int(r["address"], 16): r for r in read_csv(SYM / "proof-signatures.csv")}
    tu_rows = read_csv(args.units or SYM / "translation-units.csv")
    exc = load_exceptions()

    per = collections.defaultdict(list)       # addr -> [(symbole, fichier)]
    for a, sym, rel, unit, param in tags:
        per[a].append((sym, rel, param))
    results = []                               # (addr, check, catégorie, détail, fichier)
    for a in sorted(per):
        applied = overlay.get(a, fns.get(a, ""))
        srow = sigs.get(a)
        if srow and a in overlay and srow["name"] != applied:
            srow = None                        # nom en attente : signature à régénérer (gen_types.py)
        sig = srow["signature"] if srow else ""
        # the most informative tag: a descriptive one when several files tag the address
        best = None
        for sym, rel, _ in per[a]:
            cat, det = check_name(a, sym, applied, sig, C)
            rank = 0 if cat.startswith("CONTRADICTION") else 1 if cat == "role-different" else 2
            if best is None or rank < best[0]:
                best = (rank, cat, det, rel, sym)
        _, cat, det, rel, sym = best
        results.append((a, "nom", cat, det, rel))
        t = None
        for s, r, param in per[a]:
            t = t or check_this(a, s, sig, C, param)
        results.append((a, "this", t[0] if t else ("ok" if this_class(sig) else "sans-objet"), t[1] if t else "", rel))
        p = check_proto(a, psigs.get(a), srow)
        results.append((a, "proto", p[0] if p else "ok", p[1] if p else "", rel))
    for a, cat, det in check_units(units, tu_rows):
        results.append((a, "unite", cat, det, ""))

    open_, justified, seen = [], [], set()
    for a, chk, cat, det, rel in results:
        if not cat.startswith("CONTRADICTION"):
            continue
        key = ("%08X" % a, chk)
        seen.add(key)
        (justified if key in exc else open_).append((a, chk, cat, det, rel))
    stale = sorted(k for k in exc if k not in seen)

    cnt = collections.Counter((chk, cat) for _, chk, cat, _, _ in results)
    print("check_proofs_symbols : %d fonctions prouvées, %d fichiers @unit" % (len(per), len(units)))
    for chk in CHECKS:
        line = ", ".join("%s %d" % (cat, n) for (c, cat), n in sorted(cnt.items()) if c == chk)
        print("  %-6s %s" % (chk, line))
    print("contradictions : %d, dont %d justifiées (symbols/proof-exceptions.csv), %d ouvertes ; "
          "%d exception(s) périmée(s)" % (len(open_) + len(justified), len(justified), len(open_), len(stale)))
    for a, chk, cat, det, rel in open_:
        print("  OUVERTE %08X %-5s %s : %s %s" % (a, chk, cat.split(":", 1)[1], det, rel))
    for k in stale:
        print("  PÉRIMÉE %s %s : %s" % (k[0], k[1], exc[k]))
    if args.v:
        for a, chk, cat, det, rel in results:
            if cat == "role-different":
                print("  À RELIRE %08X %s %s" % (a, det, rel))
    if args.csv:
        with open(args.csv, "w", newline="") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(["address", "check", "category", "detail", "proof_file"])
            for a, chk, cat, det, rel in results:
                w.writerow(["%08X" % a, chk, cat, det, rel])
    if args.check:
        return 1 if open_ or stale else 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
