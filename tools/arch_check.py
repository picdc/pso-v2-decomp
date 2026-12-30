#!/usr/bin/env python3
"""Controle des citations de docs/arch/ (phase 138).

Regles :
- Chaque adresse 8CXXXXXX citee doit etre connue de symbols/ : debut de fonction, globale, table de
  donnees, vtable, nom de classe, ou adresse interne a une fonction (site d'appel, branche) ou a une
  zone de memory-map.csv. Une adresse interne a une fonction est admise ; une adresse hors de toute
  zone est une erreur.
- Une adresse suivie d'un nom entre accents graves (`8C34F32C `mwPlyGetDispZ``, ou 8C34F32C
  `mwPlyGetDispZ`) doit porter ce nom dans un des fichiers de noms (functions.csv, function-names.csv,
  method-names.csv, globals.csv, data-tables.csv, vtables.csv, classes.csv, build/src/index.csv).
  Le nom peut etre suivi de parentheses ou d'un champ (`nom(...)`, `nom.champ`, `nom[3]`).
- Chaque chemin cite entre accents graves qui commence par tests/, build/, symbols/, docs/ ou tools/
  doit exister (les motifs avec * ou ... sont ignores). Sans build/baserom.bin (clone sans rien de
  reconstruit), les chemins de build/ et tools/external/ sont seulement comptes.
- Le tas malloc9 (de malloc9_heap_start, lu dans globals.csv, a 8D000000, fin de la RAM) est une zone
  connue : une adresse du tas (tampon, destination d'une copie) n'est pas une erreur (lot 4).
- Un lien Markdown relatif vers un .md absent est signale en avertissement (les documents de
  docs/arch/ s'ecrivent en parallele) ; il ne compte pas comme erreur.

Usage : tools/arch_check.py [fichiers.md ...]   (defaut : docs/arch/*.md)
        tools/arch_check.py --where ADDR [ADDR ...]
          pour chaque adresse : zone de memory-map.csv, fonction englobante et decalage, noms,
          fichier de preuve (proofs.csv), fichier de build/src/, et mots de 32 bits de
          build/baserom.bin egaux a l'adresse (pools, vtables, tables : references a compter
          avant un patch). Code de sortie 1 si une adresse est hors de toute zone connue.
Code de sortie 1 s'il y a une erreur.
"""
import bisect
import csv
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S = os.path.join(ROOT, "symbols")

ADDR_RE = re.compile(r"(?<![0-9A-Fa-fx_])(8[Cc][0-9A-Fa-f]{6})(?![0-9A-Fa-f])")
NAME_AFTER_RE = re.compile(r"\s*`([A-Za-z_][A-Za-z0-9_:.~$<>]*)")
PATH_RE = re.compile(r"`((?:tests|build|symbols|docs|tools)/[^`\s]+)`")
LINK_RE = re.compile(r"\]\(([^)#:\s]+\.md)(?:#[^)]*)?\)")
RAM_END = 0x8D000000


def rows(name):
    p = os.path.join(S, name)
    if not os.path.exists(p):
        return []
    with open(p, newline="", encoding="utf-8", errors="replace") as f:
        return list(csv.DictReader(f))


def norm(n):
    """Variantes d'un nom : nom complet, suffixe apres le dernier '.', sans '_' de tete."""
    out = {n}
    if "." in n:
        t = n.rsplit(".", 1)[1]
        out.add(t)
        out.add(t.lstrip("_"))
    out.add(n.lstrip("_"))
    return out


def load():
    names = {}      # adresse -> ensemble de noms
    starts = set()

    def add(a, n):
        a = a.upper()
        starts.add(a)
        if n:
            names.setdefault(a, set()).update(norm(n))

    ranges = []
    for r in rows("functions.csv"):
        add(r["address"], r["name"])
        try:
            ranges.append((int(r["address"], 16), int(r["size"])))
        except (ValueError, KeyError):
            pass
    for f in ("function-names.csv", "method-names.csv", "sdk-analysis-names.csv",
              "analysis-names.csv", "globals.csv", "data-tables.csv"):
        for r in rows(f):
            a = r.get("address")
            if a:
                add(a, r.get("name", ""))
    for r in rows("vtables.csv"):
        add(r["vtable"], r.get("class", ""))
    for r in rows("classes.csv"):
        add(r["vtable"], r["class"])
        add(r["name_addr"], r["class"])
    idx = os.path.join(ROOT, "build", "src", "index.csv")
    if os.path.exists(idx):
        with open(idx, newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                add(r["address"], r["name"])
                if r.get("class"):
                    names[r["address"].upper()].add(r["class"])
    zones = []
    for r in rows("memory-map.csv"):
        try:
            zones.append((int(r["start"], 16), int(r["end"], 16), r.get("name", "")))
        except (ValueError, KeyError):
            pass
    for r in rows("globals.csv"):
        if r.get("name") == "malloc9_heap_start":
            m = re.search(r"pso-ram\.bin=0x([0-9A-Fa-f]{8})", r.get("note", ""))
            if m:
                zones.append((int(m.group(1), 16), RAM_END, "heap_malloc9"))
    ranges.sort()
    return names, starts, ranges, zones


def inside(a, ranges):
    i = bisect.bisect_right(ranges, (a, 1 << 30)) - 1
    return i >= 0 and ranges[i][0] <= a < ranges[i][0] + ranges[i][1]


def where(addrs):
    names, starts, ranges, zones = load()
    import struct
    rom_path = os.path.join(ROOT, "build", "baserom.bin")
    rom = open(rom_path, "rb").read() if os.path.exists(rom_path) else b""
    proofs = {}
    for r in rows("proofs.csv"):
        proofs.setdefault(r["address"].upper(), set()).add(r["proof_file"])
    srcs = {}
    idx = os.path.join(ROOT, "build", "src", "index.csv")
    if os.path.exists(idx):
        with open(idx, newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                srcs[r["address"].upper()] = r["file"]
    fnames = {}
    for r in rows("functions.csv"):
        fnames[int(r["address"], 16)] = r["name"]
    bad = 0
    for a in addrs:
        try:
            v = int(a, 16)
        except ValueError:
            print(f"{a} : adresse illisible")
            bad += 1
            continue
        A = f"{v:08X}"
        zs = [n for s, e, n in zones if s <= v < e]
        print(f"{A} : zone {', '.join(zs) or 'inconnue'}")
        if A in names:
            print(f"  noms : {', '.join(sorted(names[A])[:8])}")
        i = bisect.bisect_right(ranges, (v, 1 << 30)) - 1
        if i >= 0 and ranges[i][0] <= v < ranges[i][0] + ranges[i][1]:
            f0, sz = ranges[i]
            F = f"{f0:08X}"
            print(f"  fonction {F} {fnames.get(f0, '?')} (+0x{v - f0:X} sur {sz} octets)")
            for p in sorted(proofs.get(F, ())):
                print(f"  preuve : {p}")
            if F in srcs:
                print(f"  source : build/src/{srcs[F]}")
        elif A in proofs:
            for p in sorted(proofs[A]):
                print(f"  preuve : {p}")
        if rom:
            w = struct.pack("<I", v)
            hits = []
            j = rom.find(w)
            while j != -1:
                hits.append(0x8C000000 + j)
                j = rom.find(w, j + 1)
            print(f"  mots de l'image egaux a {A} : {len(hits)}"
                  + (" : " + " ".join(f"{h:08X}" for h in hits[:12]) if hits else "")
                  + (" ..." if len(hits) > 12 else ""))
        if not zs:
            bad += 1
    return 1 if bad else 0


def main(argv):
    if argv and argv[0] == "--where":
        return where(argv[1:])
    files = argv or sorted(glob.glob(os.path.join(ROOT, "docs", "arch", "*.md")))
    names, starts, ranges, zones = load()
    warnings = 0
    errors = 0
    n_addr = n_named = n_inner = n_paths = n_unbuilt = 0
    proofs = os.path.isdir(os.path.join(ROOT, "tests", "mwshc"))
    built = os.path.exists(os.path.join(ROOT, "build", "baserom.bin"))
    for fn in files:
        with open(fn, encoding="utf-8") as f:
            text = f.read().split("\n")
        rel = os.path.relpath(fn, ROOT)
        for ln, line in enumerate(text, 1):
            for m in ADDR_RE.finditer(line):
                a = m.group(1).upper()
                n_addr += 1
                v = int(a, 16)
                if a not in starts:
                    if inside(v, ranges):
                        n_inner += 1
                    elif not any(s <= v < e for s, e, _ in zones):
                        print(f"{rel}:{ln}: {a} : adresse inconnue de symbols/")
                        errors += 1
                        continue
                # nom cite juste apres l'adresse (eventuellement apres un accent grave fermant)
                rest = line[m.end():]
                if rest.startswith("`"):
                    rest = rest[1:]
                nm = NAME_AFTER_RE.match(rest)
                if nm and (rest[:nm.start(1)].strip() in ("", "`")):
                    want = re.split(r"[(\[.]", nm.group(1))[0] if "::" not in nm.group(1) else nm.group(1)
                    got = names.get(a, set())
                    n_named += 1
                    if want not in got and want.lstrip("_") not in got:
                        if a not in starts:
                            print(f"{rel}:{ln}: {a} `{want}` : adresse interne, pas un debut de symbole nomme")
                        else:
                            print(f"{rel}:{ln}: {a} `{want}` : nom absent ; connus : {', '.join(sorted(got)[:6]) or '-'}")
                        errors += 1
            for m in PATH_RE.finditer(line):
                p = m.group(1).rstrip(".,;:)")
                if "*" in p or "..." in p or "…" in p or "<" in p or "{" in p:
                    continue
                p = p.split(":")[0].split("#")[0]
                n_paths += 1
                # clone sans build/ ni tools/external/ (jamais publies) : chemins comptes a part, pas des erreurs
                # tests/mwshc/ non plus (sources recompilees du jeu, non distribuees)
                if p.startswith("tests/mwshc") and not proofs:
                    n_unbuilt += 1
                    continue
                if p.startswith(("build/", "tools/external")) and not built and not os.path.exists(
                        os.path.join(ROOT, *p.split("/")[:2])):
                    n_unbuilt += 1
                    continue
                if not os.path.exists(os.path.join(ROOT, p)):
                    print(f"{rel}:{ln}: chemin absent : {p}")
                    errors += 1
            for m in LINK_RE.finditer(line):
                t = m.group(1)
                if t.startswith(("http", "/")):
                    continue
                if not os.path.exists(os.path.join(os.path.dirname(fn), t)):
                    print(f"{rel}:{ln}: avertissement : lien vers un document absent : {t}")
                    warnings += 1
    print(f"arch_check : {len(files)} fichiers, {n_addr} adresses ({n_named} nommees, "
          f"{n_inner} internes), {n_paths} chemins, {errors} erreur(s), {warnings} avertissement(s)"
          + (f", {n_unbuilt} chemin(s) non verifie(s) : build/, tools/external/ ou tests/mwshc/ absent" if n_unbuilt else ""))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
