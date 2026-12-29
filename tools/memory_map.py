#!/usr/bin/env python3
"""Generate symbols/memory-map.csv: memory blocks and their permissions.

Why (specs/001-naming-typing-coverage/research.md R1): with a single writable
block, Ghidra's decompiler cannot treat literal-pool words as constants, so C
output is full of DAT_xxx / PTR_FUN_xxx. Marking code and vtables read-only
lets it fold constants and turn indirect calls into direct calls.

Danger: a writable variable inside a read-only block would be "frozen" to its
dump value by the decompiler. Guard rail: every word that differs between the
23 RAM dumps inside a would-be read-only range is carved out into a small
read-write block, except the known newserv patch sites (docs/01-source-image.md),
which are code in every dump and only differ because of patching.

Second guard rail (phase 3, docs/15-disc-image.md): a variable that holds the same
value in all 23 dumps escapes the first test. When the image decoded from the
disc (build/disc/disc-image.bin, tools/decode_disc_image.py) is present, every
word where it differs from the baserom inside a would-be read-only range is
carved out too: its initial value differs from its runtime value, so it is a
variable (120 such words were found in sdk_text).

Coarse ranges come from docs/02-memory-map.md:
  game text  8C010000-8C26C140 (last rts 8C26C13E)
  vtables    8C26C140-8C28D390 (end of the last vtable of symbols/vtables.csv)
  SDK text   8C34D000-8C418C84 (end of the last SDK function in symbols/functions.csv), minus
             the MAINANA payload 8C407A58-8C40B4FC (PAYLOAD_MAINANA below)

Usage: python3 tools/memory_map.py [DUMP_DIR]      -> writes symbols/memory-map.csv
       python3 tools/memory_map.py --check [DUMP_DIR]  -> exit 1 if a read-only block varies
"""

import csv
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
B = 0x8C000000
END = 0x8C5DDC20
# Code copied elsewhere before it runs (phase 19, docs/88-residue-2.md, [45] P1.16): the MAINANA
# loader (0x3AA4 bytes, "MAINANA Ver.1.00" and "syCbl Ver 1.10") is copied by mainana_launch
# 8C3FFF4E (from dp_program_launch, at exit, to start a Dream Passport program) to 8CE08300 and
# run there. Its branches and pools only make sense at 8CE08300: a non-executable block here, so
# that the auto-analysis finds no function in it. (load start, load end, run address)
PAYLOAD_MAINANA = (0x8C407A58, 0x8C40B4FC, 0x8CE08300)
COARSE = [
    (0x8C000000, 0x8C010000, "system", "rwx", "IP.BIN area and vectors; contains some Shinobi code"),
    (0x8C010000, 0x8C26C140, "game_text", "r-x", "game code; last rts at 8C26C13E (TObjCMCheck_update): its delay slot 8C26C140 and its pool from 8C26C144 lie in game_vtables (bound kept: shared by the tools)"),
    (0x8C26C140, 0x8C28D390, "game_vtables", "r--", "1147 vtables (symbols/vtables.csv; tools/find_vtables.py); first at 8C26C3F0"),
    (0x8C28D390, 0x8C28FB30, "sinit_text", "r-x", "static initializers called from __sinit_table 8C28FB30 (docs/19-open-points.md)"),
    (0x8C28FB30, 0x8C34D000, "game_data", "rw-", "rodata+data mixed: strings; tables; runtime-filled handler tables"),
    (0x8C34D000, PAYLOAD_MAINANA[0], "sdk_text", "r-x", "Katana SDK libraries; embedded data words carved out"),
    (PAYLOAD_MAINANA[0], PAYLOAD_MAINANA[1], "payload_mainana", "r--",
     "MAINANA loader (SHC; linked at 8CE08300): memcpy'd there and run by mainana_launch 8C3FFF4E; "
     "data here; no function (docs/88)"),
    (PAYLOAD_MAINANA[1], 0x8C418C84, "sdk_text", "r-x", "Katana SDK libraries; embedded data words carved out"),
    (0x8C418C84, END, "data_bss", "rw-", "SDK data; game .data/.bss"),
]
# Known newserv client-patch sites (docs/01-source-image.md): code that differs
# between dumps only because some dumps were patched. Half-open ranges.
PATCH_SITES = [
    (0x8C012980, 0x8C01298C), (0x8C01B6A4, 0x8C01B6A6), (0x8C0280AA, 0x8C0280B0),
    (0x8C02B258, 0x8C02B274), (0x8C02BBA0, 0x8C02BBA4), (0x8C02DB60, 0x8C02E030),
    (0x8C03B94E, 0x8C03B950), (0x8C0739B0, 0x8C0739B3), (0x8C0D9EE9, 0x8C0D9EEA),
    (0x8C16BDFE, 0x8C16BE00), (0x8C17F1DC, 0x8C1834D2), (0x8C195478, 0x8C19547B),
    (0x8C19BD4A, 0x8C19BD68), (0x8C21A28C, 0x8C21A302),
]
MERGE_GAP = 16  # merge carved words closer than this


DISC_IMAGE = ROOT / "build" / "disc" / "disc-image.bin"
BASEROM = ROOT / "build" / "baserom.bin"


def varying_words(dump_dir, lo, hi):
    files = sorted(p for p in dump_dir.glob("*.bin") if p.stat().st_size == 0x1000000)
    if not files:
        sys.exit(f"no 16 MiB RAM dump in {dump_dir}: not distributed (README.md, « Fichiers à fournir »)")
    S = np.stack([np.fromfile(p, dtype=np.uint8)[lo - B:hi - B] for p in files])
    diff = set((np.nonzero(~(S == S[0]).all(axis=0))[0] + lo).tolist())
    if DISC_IMAGE.exists():
        disc = np.fromfile(DISC_IMAGE, dtype=np.uint8)[lo - B:hi - B]
        rom = np.fromfile(BASEROM, dtype=np.uint8)[lo - B:hi - B]
        diff |= set((np.nonzero(disc != rom)[0] + lo).tolist())
    words = sorted({int(a) & ~3 for a in diff})
    return [w for w in words if not any(w < e and w + 4 > s for s, e in PATCH_SITES)]


def carve(lo, hi, words):
    """Group varying words into [start, end) islands (4-aligned)."""
    islands = []
    for w in words:
        if islands and w - islands[-1][1] < MERGE_GAP:
            islands[-1][1] = w + 4
        else:
            islands.append([w, w + 4])
    return [(max(s, lo), min(e, hi)) for s, e in islands]


def build(dump_dir):
    rows = []
    nvar = {}  # carved islands numbered per block name (sdk_text is split by the payload)
    for lo, hi, name, perms, note in COARSE:
        if perms == "rw-" or perms == "rwx":
            rows.append((lo, hi, name, perms, note))
            continue
        cur = lo
        for s, e in carve(lo, hi, varying_words(dump_dir, lo, hi)):
            if s > cur:
                rows.append((cur, s, name, perms, note))
            i = nvar[name] = nvar.get(name, -1) + 1
            rows.append((s, e, f"{name}_var{i}", "rw-", "carved: differs between RAM dumps"))
            cur = e
        if cur < hi:
            rows.append((cur, hi, name, perms, note))
    return rows


def main():
    if not DISC_IMAGE.exists():
        print(f"warning: {DISC_IMAGE.relative_to(ROOT)} absent: disc-vs-runtime guard rail skipped "
              "(run tools/decode_disc_image.py)", file=sys.stderr)
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    dump_dir = Path(args[0]) if args else ROOT / "dumps"
    out = ROOT / "symbols" / "memory-map.csv"
    if "--check" in sys.argv:
        bad = 0
        with out.open() as f:
            for r in csv.DictReader(f):
                if "w" not in r["perms"]:
                    v = varying_words(dump_dir, int(r["start"], 16), int(r["end"], 16))
                    bad += len(v)
                    for w in v[:5]:
                        print(f"varying word {w:08X} in read-only block {r['name']}")
        print(f"{bad} varying word(s) in read-only blocks")
        sys.exit(1 if bad else 0)
    rows = build(dump_dir)
    with out.open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["start", "end", "name", "perms", "note"])
        for lo, hi, name, perms, note in rows:
            w.writerow([f"{lo:08X}", f"{hi:08X}", name, perms, note])
    carved = sum(1 for r in rows if "_var" in r[2])
    print(f"{len(rows)} blocks ({carved} carved read-write islands); wrote {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
