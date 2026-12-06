#!/usr/bin/env python3
"""Per-function dead-code delays of the decompiler: symbols/deadcode-delays.csv (phase 118,
specs/117-decomp-warnings-3 US1, docs/222).

Why: the decompiler removes dead code before every address space has been heritaged. A stack
location found late ("Heritage AFTER dead removal", "Exceeded maximum restarts with more pending")
can leave a read printed before the store that sets it (njCnkSimpleTextureBump* 8C3B041C: the
normal of the bump matrix is read from three stack floats computed only later). Phase 117 kept the
global delay of `ram` at 3 (tools/ghidra/SetDeadcodeDelay.java) and measured `stack 3` for every
function: 120 functions change, 37 of them in their C, with a mixed effect (docs/221 §5). This file
lists the functions where the delay is applied, each one read against the machine code (docs/222):
  - motif `plus-juste`: the C with the delay is more faithful (read before write fixed, parasitic
    `in_PR` gone, arguments recovered...);
  - motif `avertissement`: the C is identical without the warning lines, and a heritage warning
    ("Heritage AFTER dead removal" or "Exceeded maximum restarts") goes away.
Functions whose C changes in a neutral or worse way are not listed. The delay is the smallest that
gives the effect (3 for most; 4 to 6 for some Ninja clip functions whose Heritage stays at 3).

The file is written by hand (one row per decision); this tool only checks it.

CSV: address,space,delay,motif,provenance,confidence,note
  address  function entry (8 hex digits, upper case), sorted, unique
  space    address space of the decompiler (stack, ram, register)
  delay    dead-code delay for that space, 1..8
  motif    plus-juste | avertissement
  note     what changes in the C (no comma)

Use: tools/ghidra/SetDeadcodeDelay.java ... functions symbols/deadcode-delays.csv records the file for
the Ghidra process; tools/ghidra/DeadcodeDelays.java opens one more decompiler per distinct set of
delays, and the scripts that decompile (ExportDecomp, ApplyIndirectFpscr, ApplyJumpTables,
DecompileAt) use it for the listed functions.

Usage: tools/deadcode_delays.py           print the rows by motif and space
       tools/deadcode_delays.py --check   exit 1 on an invalid row (format, unknown function)
"""
import csv
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CSV = ROOT / "symbols" / "deadcode-delays.csv"
FUNCS = ROOT / "symbols" / "functions.csv"
FIELDS = ["address", "space", "delay", "motif", "provenance", "confidence", "note"]
SPACES = ("stack", "ram", "register")
MOTIFS = ("plus-juste", "avertissement")
PROVENANCES = ("analysis",)
CONFIDENCES = ("certain", "probable")
IMAGE = (0x8C010000, 0x8C5DDC20)


def read_rows():
    with CSV.open(newline="") as f:
        r = csv.reader(f)
        header = next(r)
        return header, [row for row in r]


def check():
    errors = []
    header, rows = read_rows()
    if header != FIELDS:
        errors.append("en-tete %s, attendu %s" % (",".join(header), ",".join(FIELDS)))
        return errors, rows
    with FUNCS.open() as f:
        funcs = {r["address"] for r in csv.DictReader(f)}
    prev = None
    for i, row in enumerate(rows, 2):
        if len(row) != len(FIELDS):
            errors.append("ligne %d: %d colonnes" % (i, len(row)))
            continue
        a, space, delay, motif, prov, conf, note = row
        where = "ligne %d (%s)" % (i, a)
        if not re.fullmatch(r"8C[0-9A-F]{6}", a):
            errors.append("%s: adresse invalide" % where)
            continue
        v = int(a, 16)
        if not IMAGE[0] <= v < IMAGE[1] or v % 2:
            errors.append("%s: adresse hors de l'image ou impaire" % where)
        if a not in funcs:
            errors.append("%s: pas un debut de fonction de symbols/functions.csv" % where)
        if prev is not None and a <= prev:
            errors.append("%s: adresses non triees ou en double" % where)
        prev = a
        if space not in SPACES:
            errors.append("%s: espace %s inconnu" % (where, space))
        if not re.fullmatch(r"[1-8]", delay):
            errors.append("%s: delai %s hors de 1..8" % (where, delay))
        if motif not in MOTIFS:
            errors.append("%s: motif %s inconnu" % (where, motif))
        if prov not in PROVENANCES:
            errors.append("%s: provenance %s" % (where, prov))
        if conf not in CONFIDENCES:
            errors.append("%s: confiance %s" % (where, conf))
        if not note or "," in note:
            errors.append("%s: note vide ou avec une virgule" % where)
    return errors, rows


def main():
    errors, rows = check()
    if "--check" in sys.argv:
        for e in errors:
            print("ERREUR " + e)
        print("deadcode_delays --check: %s (%d lignes, %d erreurs)"
              % ("OK" if not errors else "ECHEC", len(rows), len(errors)))
        return 1 if errors else 0
    c = Counter((r[3], r[1], r[2]) for r in rows if len(r) == len(FIELDS))
    print("deadcode-delays.csv: %d lignes" % len(rows))
    for (motif, space, delay), n in sorted(c.items()):
        print("  %-14s %s %s : %d" % (motif, space, delay, n))
    for e in errors:
        print("ERREUR " + e)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
