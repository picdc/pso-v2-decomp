#!/usr/bin/env python3
"""Coverage snapshot (FR-009): how much of the image is named, and how well.

Reads symbols/functions.csv (exported by ExportFunctions.java) and the
phase-2 symbol files when they exist, prints the indicators and appends a row
to symbols/coverage-history.csv.

Indicators:
  functions        total functions
  named            functions whose name is not Ghidra's default (FUN_...)
  named_bytes_pct  share of code bytes covered by named functions
  structural       names that only encode a vtable position: <X>_vNN, vt<ADDR>_...
  semantic         named - structural
  vtables_named    vtables with a class name (class-hierarchy.csv if present, else vtables.csv)
  typed            entries of symbols/signatures.csv (if present)
  matched          game functions recompiled byte-identically with mwshc (phase 6,
                   docs/24-matching.md): distinct "// @addr" tags of the proof files
                   tests/mwshc/*.c|*.cpp, counter-proofs (@expect-fail) and runtime-library
                   comparisons (@library, except "@library katana:", phase 122) excluded, restricted to the game functions of
                   tools/match_candidates.py (game text, no SDK match, no runtime/third-party
                   range). Computed without mwshc. The pipeline stops when a proof fails
                   (tools/rebuild.sh), and a file reported FAILED or ERROR by
                   build/logs/00-proofs.log, when that log exists, is not counted.
  matched_bytes_pct  bytes of those functions / bytes of all game functions (sizes of
                   symbols/functions.csv, i.e. Ghidra bodies without literal pools)
  shc_matched      functions of the third-party islands compiled by Hitachi SHC
                   (access_ppp_tcp, dricas_auth, hitachi_libc, scif, shc_misc_*), proved / total;
                   they are not game functions, hence not in "matched" (phase 84, docs/186)
  shc_matched_bytes_pct  bytes of those proved functions / bytes of the islands
  sdk_matched      functions of sdk_text (8C34D000-8C418C84, MAINANA payload 8C407A58-8C40B4FC
                   excluded) proved / total; mostly identical to a member of a library of the
                   Katana SDK ("@library katana:", tests/mwshc/sdk/, tools/sdk_library_proofs.py,
                   phase 123, docs/227-near-4-lot6.md); neither in "matched" nor in "shc_matched"
  sdk_matched_bytes_pct  bytes of those proved functions / bytes of sdk_text (functions.csv sizes)
  sdk_equiv        (phase 132, docs/236-near-13-lot3.md) functions of sdk_text NOT in sdk_matched that
                   equal their library member up to calls and literals checked by name ("@equiv" of
                   tests/mwshc/sdk/equiv_*.equiv, tools/sdk_equiv.py) / total of sdk_text; a separate
                   indicator, never added to sdk_matched
  sdk_equiv_bytes_pct  bytes of those functions / bytes of sdk_text
  sdk_src          (phase 135, docs/239-sdksrc-1-lot1.md) functions of sdk_text proved byte-identical by a
                   C source compiled by Hitachi SHC (tests/mwshc/sdksrc/*.c, "// @compiler shc-...",
                   "@addr" tags of the passing files; written from the image, no library code copied)
                   and NOT in sdk_matched nor in sdk_equiv / total of sdk_text; a separate indicator:
                   the tags of tests/mwshc/sdksrc/ are never added to sdk_matched (nor to sdk_equiv,
                   computed without them), and they are outside the game functions ("matched") and
                   the SHC islands ("shc_matched")
  sdk_src_bytes_pct  bytes of those functions / bytes of sdk_text
  handwritten_asm  game functions written in assembly by hand (symbols/handwritten-asm.csv,
                   phase 123): no compiler emits them, they are not to be recompiled
  matched_writable_pct  matched / (game functions - handwritten_asm), and
  matched_writable_bytes_pct  the same in bytes: "matched" (numerator) is unchanged
  units_complete   translation units of symbols/translation-units.csv (gaps and islands
                   excluded) whose every game function is proved (phase 7,
                   tools/match_units.py, docs/28-units.md); proof files are searched in
                   tests/mwshc/ and its subdirectories (units/)

New columns are appended at the end of symbols/coverage-history.csv; when the file has an
older header, it is rewritten once with the new header and empty cells in the old rows.

Usage: python3 tools/coverage.py [STEP_LABEL] [--no-append] [--history=PATH]
"""

import csv
import datetime
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SYM = ROOT / "symbols"
STRUCTURAL = re.compile(r"(_v\d{2,3}(_[0-9a-fA-F]{8})?$)|(^vt[0-9A-F]{8}_)")


def read_csv(name):
    p = SYM / name
    if not p.exists():
        return None
    with p.open() as f:
        return list(csv.DictReader(f))


def matched_functions():
    """(count, bytes, game bytes, complete units) of the game functions proved by
    tests/mwshc (see above; tools/match_units.py)."""
    sys.path.insert(0, str(ROOT / "tools"))
    import match_candidates
    import match_units
    game = {a: size for a, size, _n, _s in match_candidates.game_functions()}
    units, tags = match_units.status()
    hits = [a for a in tags if a in game]
    complete = sum(1 for u in units if u[3] == u[2])
    return len(hits), sum(game[a] for a in hits), sum(game.values()), complete


# Phase 84: third-party islands compiled by Hitachi SHC (docs/185, docs/186). They are outside
# the game functions (match_candidates.game_functions), so they are counted apart.
SHC_ISLANDS = ("access_ppp_tcp", "dricas_auth", "hitachi_libc", "scif")


def shc_functions():
    """(count, bytes, island functions, island bytes) of the functions of the SHC islands of
    symbols/translation-units.csv (names above and shc_misc_*) proved by tests/mwshc."""
    sys.path.insert(0, str(ROOT / "tools"))
    import match_units
    _units, tags = match_units.status()
    sizes = {int(r["address"], 16): int(r["size"] or 0) for r in read_csv("functions.csv")}
    spans = [(int(r["start"], 16), int(r["end"], 16)) for r in read_csv("translation-units.csv")
             if r["name"] in SHC_ISLANDS or r["name"].startswith("shc_misc_")]
    isl = {a: n for a, n in sizes.items() if any(s <= a <= e for s, e in spans)}
    hits = [a for a in isl if a in tags]
    return len(hits), sum(isl[a] for a in hits), len(isl), sum(isl.values())


# Phase 123 (docs/227-near-4-lot6.md): sdk_text and the MAINANA payload copied elsewhere (memory_map.py)
SDK_TEXT = (0x8C34D000, 0x8C418C84)
MAINANA = (0x8C407A58, 0x8C40B4FC)


# Phase 135 (docs/239-sdksrc-1-lot1.md): C sources of sdk_text functions (Hitachi SHC), counted in sdk_src only
SDK_SRC = "tests/mwshc/sdksrc/"


def sdk_text_functions():
    """{address: size} of the functions of sdk_text (MAINANA payload excluded)."""
    return {int(r["address"], 16): int(r["size"] or 0) for r in read_csv("functions.csv")
            if SDK_TEXT[0] <= int(r["address"], 16) < SDK_TEXT[1]
            and not MAINANA[0] <= int(r["address"], 16) < MAINANA[1]}


def sdk_tags():
    """({address: file} of the passing tags outside tests/mwshc/sdksrc/, set of the passing tags of
    tests/mwshc/sdksrc/) (tools/match_units.py rules). A tag of sdksrc/ is kept in the second set
    even when another file proves the same address (the first set wins in sdk_src)."""
    sys.path.insert(0, str(ROOT / "tools"))
    import match_units
    failed = match_units.failed_files()
    other, src = {}, set()
    for p in match_units.proof_files():
        rel = p.relative_to(ROOT).as_posix()
        text = p.read_text()
        if rel in failed or match_units.not_counted(text):
            continue
        for a in re.findall(r"//\s*@addr\s+([0-9A-Fa-f]{8})", text):
            if rel.startswith(SDK_SRC):
                src.add(int(a, 16))
            else:
                other.setdefault(int(a, 16), rel)
    return other, src


def sdk_functions():
    """(count, bytes, functions, bytes) of the functions of sdk_text proved by tests/mwshc, except
    the C sources of tests/mwshc/sdksrc/ (sdk_src, phase 135)."""
    tags, _src = sdk_tags()
    sdk = sdk_text_functions()
    hits = [a for a in sdk if a in tags]
    return len(hits), sum(sdk[a] for a in hits), len(sdk), sum(sdk.values())


def equiv_addresses():
    """Addresses tagged "@equiv" in tests/mwshc/sdk/equiv_*.equiv (tools/sdk_equiv.py)."""
    eq = set()
    for p in sorted((ROOT / "tests" / "mwshc" / "sdk").glob("equiv_*.equiv")):
        eq.update(int(a, 16) for a in re.findall(r"//\s*@equiv\s+([0-9A-Fa-f]{8})", p.read_text()))
    return eq


def sdk_equiv():
    """(count, bytes) of the functions of sdk_text tagged "@equiv" (tools/sdk_equiv.py, phase 132)
    and not proved byte-identical (those stay in sdk_matched only; tags of sdksrc/ not used)."""
    tags, _src = sdk_tags()
    sdk = sdk_text_functions()
    hits = [a for a in equiv_addresses() if a in sdk and a not in tags]
    return len(hits), sum(sdk[a] for a in hits)


def sdk_src():
    """(count, bytes) of the functions of sdk_text proved by a C source of tests/mwshc/sdksrc/ and
    neither in sdk_matched nor in sdk_equiv (phase 135)."""
    tags, src = sdk_tags()
    sdk = sdk_text_functions()
    eq = equiv_addresses()
    hits = [a for a in src if a in sdk and a not in tags and a not in eq]
    return len(hits), sum(sdk[a] for a in hits)


def handwritten_asm():
    """(count, bytes) of the game functions of symbols/handwritten-asm.csv (phase 123)."""
    sys.path.insert(0, str(ROOT / "tools"))
    import match_candidates
    rows = read_csv("handwritten-asm.csv") or []
    game = {a: size for a, size, _n, _s in match_candidates.game_functions()}
    asm = {int(r["address"], 16) for r in rows} & set(game)
    return len(asm), sum(game[a] for a in asm)


def main():
    # phase 36 (docs/133): --help used to be taken as a step name and wrote into symbols/
    if any(a in ("-h", "--help") for a in sys.argv[1:]):
        print(__doc__)
        return
    import proof_sources
    proof_sources.guard("coverage", "symbols/coverage-history.csv")
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    step = args[0] if args else "snapshot"
    funcs = read_csv("functions.csv")
    total = len(funcs)
    total_bytes = sum(int(r["size"]) for r in funcs)
    named = [r for r in funcs if r["source"] != "DEFAULT"]
    named_bytes = sum(int(r["size"]) for r in named)
    structural = sum(1 for r in named if STRUCTURAL.search(r["name"]))
    hier = read_csv("class-hierarchy.csv")
    if hier is not None:
        vt_total, vt_named = len(hier), sum(1 for r in hier if r["class"])
    else:
        vts = read_csv("vtables.csv")
        vt_total, vt_named = len(vts), sum(1 for r in vts if r["class"])
    sigs = read_csv("signatures.csv")
    typed = len(sigs) if sigs is not None else 0
    row = {
        "date": datetime.date.today().isoformat(),
        "step": step,
        "functions": total,
        "named": len(named),
        "named_pct": f"{100 * len(named) / total:.1f}",
        "named_bytes_pct": f"{100 * named_bytes / total_bytes:.1f}",
        "semantic": len(named) - structural,
        "structural": structural,
        "vtables_named": f"{vt_named}/{vt_total}",
        "typed": typed,
    }
    n_matched, matched_bytes, game_bytes, complete = matched_functions()
    row["matched"] = n_matched
    row["matched_bytes_pct"] = f"{100 * matched_bytes / game_bytes:.2f}"
    row["units_complete"] = complete
    n_asm, asm_bytes = handwritten_asm()
    n_shc, shc_bytes, n_isl, isl_bytes = shc_functions()
    row["shc_matched"] = f"{n_shc}/{n_isl}"
    row["shc_matched_bytes_pct"] = f"{100 * shc_bytes / isl_bytes:.2f}" if isl_bytes else ""
    n_sdk, sdk_bytes, n_sdk_all, sdk_all_bytes = sdk_functions()
    row["sdk_matched"] = f"{n_sdk}/{n_sdk_all}"
    row["sdk_matched_bytes_pct"] = f"{100 * sdk_bytes / sdk_all_bytes:.2f}" if sdk_all_bytes else ""
    n_eq, eq_bytes = sdk_equiv()
    row["sdk_equiv"] = f"{n_eq}/{n_sdk_all}"
    row["sdk_equiv_bytes_pct"] = f"{100 * eq_bytes / sdk_all_bytes:.2f}" if sdk_all_bytes else ""
    n_src, src_bytes = sdk_src()
    row["sdk_src"] = f"{n_src}/{n_sdk_all}"
    row["sdk_src_bytes_pct"] = f"{100 * src_bytes / sdk_all_bytes:.2f}" if sdk_all_bytes else ""
    n_game = len(__import__("match_candidates").game_functions())
    row["handwritten_asm"] = n_asm
    row["matched_writable_pct"] = f"{100 * n_matched / (n_game - n_asm):.2f}"
    row["matched_writable_bytes_pct"] = f"{100 * matched_bytes / (game_bytes - asm_bytes):.2f}"
    for k, v in row.items():
        print(f"{k:16} {v}")
    if "--no-append" not in sys.argv:
        hist = next((Path(a.split("=", 1)[1]) for a in sys.argv if a.startswith("--history=")),
                    SYM / "coverage-history.csv")
        if hist.exists():
            with hist.open() as f:
                header = next(csv.reader(f), [])
            if header != list(row):  # older header: new columns at the end, old cells empty
                with hist.open() as f:
                    old = list(csv.DictReader(f))
                fields = header + [k for k in row if k not in header]
                with hist.open("w", newline="") as f:
                    w = csv.DictWriter(f, fieldnames=fields, restval="")
                    w.writeheader()
                    w.writerows(old)
        else:
            header = []
        fields = (header + [k for k in row if k not in header]) if header else list(row)
        with hist.open("a", newline="") as f:
            w = csv.DictWriter(f, fieldnames=fields, restval="")
            if not header:
                w.writeheader()
            w.writerow(row)


if __name__ == "__main__":
    main()
