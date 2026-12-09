#!/usr/bin/env python3
"""Names of the SHC functions from the symbols of NETSDK104 (phase 130, docs/234-near-11-lot5.md).

A function of a NETSDK104 library (Hitachi SYSROF, tools/sysrof.py, $NETSDK104_DIR, default
tools/external/netsdk104) that is byte-identical to the image at a start of symbols/functions.csv
(literal pool included, relocated words masked; one place only in the image) is that module's
function: its symbol is its name, as for the R11b renamings of phase 127 (docs/231-near-8-lot5.md,
syMalloc_default_malloc). The name is the symbol without its leading "_" (as api_movekh, phase 129).

Rows written (provenance sdk-exact, confidence certain, note ending with TAG) in
symbols/sdk-analysis-names.csv, one per function where all of these hold:
  - the function is at least 8 bytes long and has an anchor of 8 unmasked bytes, single hit;
  - its start is in an SHC island or in sdk_text (tools/coverage.py);
  - the symbol is a C symbol ("@head:" static code before the first symbol and C++ names kept);
  - a proof of tests/mwshc tags the address (`// @addr`): the bytes are proved elsewhere too;
  - the name is not the applied name of another function (functions.csv) nor given to another
    address by this tool;
  - the applied name is not USER_DEFINED / IMPORTED (names of another library: dc-re-ghidra CRC
    signatures, sdk-matches.csv) and the module is not in EXCLUDE_MODULES;
  - the name given by the other name files (analysis-names.csv, rows of sdk-analysis-names.csv not
    written by this tool) differs from the symbol, or there is none (Ghidra name caseD_xx).
The row of the old name is replaced: its name and note are kept in the new note ("ancien nom").
The rows of analysis-names.csv at these addresses are removed (they would hide the row,
tools/name_functions.py source_analysis `keep`). Starts covered inside a library function (static
functions without a symbol) keep their names.

Usage: python3 tools/netsdk_names.py [--table FILE] [--write] [--check] [--pending FILE]
  (no option)     counts by library and decision
  --table FILE    every hit at a start: address, applied name, library name, library, module,
                  source of the applied name, kind of the applied name, decision, proof files
  --write         rewrite the rows of this tool in symbols/sdk-analysis-names.csv (and remove the
                  rows of symbols/analysis-names.csv at their addresses)
  --check         exit 1 if the rows of the files differ from the computed ones
  --pending FILE  the computed rows (format analysis-names.csv), for
                  tools/check_proofs_symbols.py --names / tools/sdk_library_proofs.py --names
Without the library the tool stops (nothing written).
"""
import bisect
import csv
import os
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import coverage  # noqa: E402
import sysrof  # noqa: E402

SYM = ROOT / "symbols"
BASE = 0x8C000000
PROV, CONF = "sdk-exact", "certain"
TAG = "; tools/netsdk_names.py"
MIN_SIZE = 8
TOOL_NAME = re.compile(r"^(FUN_|caseD_|switchD_|LAB_|DAT_|thunk_FUN_|SUB_)", re.I)
POSITION = re.compile(r"8C[0-9A-F]{6}", re.I)
# Modules whose identical functions keep the names of another library (phase 130, docs/234 lot 5):
EXCLUDE_MODULES = {
    ("IRC.LIB", "miniutil"): "8 fonctions sur 53 dans l image; 7 sont aussi identiques au module miniwave de "
                             "wave.lib (Katana R10.1) sous le nom waveMail_x deja applique (signatures CRC "
                             "r11.libwave.a); module de l image ni l un ni l autre: noms waveMail_ gardes",
}


def netsdk_dir():
    base = Path(os.environ.get("NETSDK104_DIR", ROOT / "tools" / "external" / "netsdk104"))
    sub = base / "iso" / "NETWOR~1" / "SHINOBI" / "LIB"
    return sub if sub.is_dir() else base


def read_csv(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def region(spans, a):
    for s, e, n in spans:
        if s <= a <= e:
            return n
    if coverage.SDK_TEXT[0] <= a < coverage.SDK_TEXT[1] and not coverage.MAINANA[0] <= a < coverage.MAINANA[1]:
        return "sdk_text"
    return None


def anchor(code, mask):
    best, i = (0, 0), 0
    while i < len(code):
        if i in mask:
            i += 1
            continue
        j = i
        while j < len(code) and j not in mask and j - i < 24:
            j += 1
        if j - i > best[1] - best[0]:
            best = (i, j)
        i = j
    return best


def same(rom, code, mask, a):
    ref = rom[a - BASE:a - BASE + len(code)]
    return len(ref) == len(code) and all(i in mask or code[i] == ref[i] for i in range(len(code)))


def proof_tags():
    tags = {}
    for p in sorted((ROOT / "tests" / "mwshc").rglob("*")):
        if p.is_file() and p.suffix in (".c", ".cpp", ".s") and not p.name.startswith("xfail_"):
            for m in re.finditer(r"//\s*@addr\s+([0-9A-Fa-f]{8})\s", p.read_text(errors="replace")):
                tags.setdefault(int(m.group(1), 16), []).append(p.relative_to(ROOT).as_posix())
    return tags


def hits(rom, funcs, spans):
    """[(address, library, module, symbol, size)] of the identical functions at a start."""
    out = []
    for lib in sorted(netsdk_dir().glob("*.LIB")):
        for mname, data in sysrof.library_modules(lib):
            mod = sysrof.parse_module(data)
            for sym, (code, mask, _rels) in sysrof.functions(mod).items():
                s, e = anchor(code, mask)
                if len(code) < MIN_SIZE or e - s < MIN_SIZE:
                    continue
                found, pat = [], code[s:e]
                p = rom.find(pat)
                while p != -1:
                    a = BASE + p - s
                    if p >= s and a % 2 == 0 and same(rom, code, mask, a):
                        found.append(a)
                    p = rom.find(pat, p + 1)
                if len(found) == 1 and found[0] in funcs and region(spans, found[0]):
                    out.append((found[0], lib.name, mname, sym, len(code)))
    return sorted(out)


def compute():
    lib = netsdk_dir()
    if not any(lib.glob("*.LIB")):
        sys.exit(f"netsdk_names: pas de bibliotheque NETSDK104 dans {lib} (NETSDK104_DIR)")
    rom = (ROOT / "build" / "baserom.bin").read_bytes()
    funcs = {int(r["address"], 16): r for r in read_csv(SYM / "functions.csv")}
    starts = sorted(funcs)
    spans = [(int(r["start"], 16), int(r["end"], 16), r["name"]) for r in read_csv(SYM / "translation-units.csv")
             if r["name"] in coverage.SHC_ISLANDS or r["name"].startswith("shc_misc_")]
    an = {int(r["address"], 16): r for r in read_csv(SYM / "analysis-names.csv")}
    sdk_rows = read_csv(SYM / "sdk-analysis-names.csv")
    mine = {int(r["address"], 16): r for r in sdk_rows if r["note"].endswith(TAG)}
    sdk = {int(r["address"], 16): r for r in sdk_rows if not r["note"].endswith(TAG)}
    fnames = {int(r["address"], 16): r for r in read_csv(SYM / "function-names.csv")}
    tags = proof_tags()
    applied_at = {}
    for a, r in funcs.items():
        applied_at.setdefault(r["name"], set()).add(a)
    table, rows, given = [], {}, Counter()
    found = hits(rom, funcs, spans)
    for a, _lib, _mod, sym, _size in found:
        if not sym.startswith("@head:"):
            given[sym[1:] if sym.startswith("_") else sym] += 1
    for a, libname, mname, sym, size in found:
        f = funcs[a]
        applied = f["name"]
        name = sym[1:] if sym.startswith("_") else sym
        other = an.get(a) or sdk.get(a)
        old = mine[a]["note"] if a in mine else None
        if a in fnames:
            src = "%s %s %s" % (fnames[a]["source"], fnames[a]["provenance"], fnames[a]["confidence"])
        else:
            src = "functions.csv " + f["source"]
        kind = ("generique" if TOOL_NAME.match(applied) else "position" if POSITION.search(applied)
                else "bibliotheque" if f["source"] in ("USER_DEFINED", "IMPORTED") else "descriptif")
        inner = starts[bisect.bisect_right(starts, a):bisect.bisect_left(starts, a + size)]
        norm = applied.split(".")[-1].lstrip("_") == name.lstrip("_")
        if sym.startswith("@head:"):
            dec = "garde: code statique sans symbole"
        elif other is not None and other["name"].lstrip("_") == name.lstrip("_"):
            dec = "identique (%s)" % ("analysis-names.csv" if a in an else "sdk-analysis-names.csv " + other["provenance"])
        elif other is None and a not in mine and norm:
            dec = "identique (functions.csv %s)" % f["source"]
        elif "__" in name.strip("_"):
            dec = "garde: nom C++"
        elif (libname, mname) in EXCLUDE_MODULES:
            dec = "garde: " + EXCLUDE_MODULES[(libname, mname)]
        elif f["source"] in ("USER_DEFINED", "IMPORTED") and not norm:
            dec = "garde: nom %s d une autre bibliotheque (%s)" % (applied, f["source"])
        elif applied_at.get(name, set()) - {a}:
            dec = "garde: %s deja applique en %s" % (name, " ".join("%08X" % x for x in sorted(applied_at[name] - {a})))
        elif given[name] > 1:
            dec = "garde: symbole %s place a plusieurs debuts" % name
        elif a not in tags:
            dec = "garde: aucune preuve @addr"
        else:
            dec = "renomme"
            if old is None:
                if other is not None:
                    was = "ancien nom %s (%s %s %s: %s)" % (other["name"], "analysis-names.csv" if a in an
                                                          else "sdk-analysis-names.csv", other["provenance"],
                                                          other["confidence"], other["note"])
                else:
                    was = "ancien nom %s (nom Ghidra %s)" % (applied, f["source"])
                proof = " ".join(sorted(set(tags[a])))
                old = ("symbole %s du module %s de NETSDK104 %s identique a l octet (%d octets; preuve %s); %s%s"
                       % (sym, mname, libname, size, proof, was.replace(",", ";"), TAG))
            rows[a] = dict(address="%08X" % a, name=name, provenance=PROV, confidence=CONF, note=old)
        table.append(dict(address="%08X" % a, applied=applied, library_name=name if not sym.startswith("@head:") else sym,
                          library=libname, module=mname, size=size, applied_source=src, applied_kind=kind,
                          decision=dec, inner=" ".join("%08X" % x for x in inner),
                          proofs=" ".join(sorted(set(tags.get(a, []))))))
    return table, rows, mine, an


COLS = ["address", "name", "provenance", "confidence", "note"]


def write_csv(path, rows):
    with path.open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(COLS)
        for r in rows:
            w.writerow([r[c] for c in COLS])


def main():
    args = sys.argv[1:]
    table, rows, mine, an = compute()
    c = Counter((t["library"], t["decision"].split(":")[0].split(" (")[0]) for t in table)
    for k, v in sorted(c.items()):
        print(f"{k[0]:12} {k[1]:10} {v}")
    print(f"netsdk_names: {len(rows)} noms de bibliotheque ({len(mine)} lignes de l outil dans le fichier)")
    if "--table" in args:
        out = Path(args[args.index("--table") + 1])
        with out.open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(table[0]), lineterminator="\n")
            w.writeheader()
            w.writerows(table)
    if "--pending" in args:
        write_csv(Path(args[args.index("--pending") + 1]), [rows[a] for a in sorted(rows)])
    rc = 0
    if "--check" in args:
        want = {r["address"]: r for r in rows.values()}
        have = {"%08X" % a: r for a, r in mine.items()}
        bad = sorted(set(want) ^ set(have)) + sorted(a for a in set(want) & set(have)
                                                     if (want[a]["name"], want[a]["note"]) != (have[a]["name"], have[a]["note"]))
        left = sorted("%08X" % a for a in an if "%08X" % a in want)
        for a in bad:
            print(f"netsdk_names --check: {a} {'attendu ' + want[a]['name'] if a in want else 'ligne en trop'}"
                  f"{' ; fichier ' + have[a]['name'] if a in have else ''}")
        for a in left:
            print(f"netsdk_names --check: {a} encore dans analysis-names.csv")
        rc = 1 if bad or left else 0
        print(f"netsdk_names --check: {'OK' if not rc else 'ECARTS'}")
    if "--write" in args:
        p = SYM / "sdk-analysis-names.csv"
        cur = read_csv(p)
        done, out = set(), []
        for r in cur:
            a = int(r["address"], 16)
            if a in rows:
                if a not in done:
                    out.append(rows[a])
                    done.add(a)
            elif not r["note"].endswith(TAG):
                out.append(r)
        out += [rows[a] for a in sorted(set(rows) - done)]
        out.sort(key=lambda r: (r["address"], r["provenance"]))
        write_csv(p, out)
        p2 = SYM / "analysis-names.csv"
        cur2 = read_csv(p2)
        keep = [r for r in cur2 if int(r["address"], 16) not in rows]
        if len(keep) != len(cur2):
            with p2.open("w", newline="") as f:
                w = csv.DictWriter(f, fieldnames=list(cur2[0]), lineterminator="\n")
                w.writeheader()
                w.writerows(keep)
        print(f"netsdk_names --write: {len(rows)} lignes; {len(cur2) - len(keep)} lignes retirees de analysis-names.csv")
    return rc


if __name__ == "__main__":
    sys.exit(main())
