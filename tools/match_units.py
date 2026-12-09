#!/usr/bin/env python3
"""Translation units recompiled in full (phase 7, chantier US1, docs/28-units.md).

For every unit of symbols/translation-units.csv (islands excluded; gaps only with --gaps),
list the game functions of its range (symbols/functions.csv restricted to
tools/match_candidates.game_functions(): game text, no SDK match, no runtime/third-party
range) and tell which ones are "@addr" tags of a passing proof:
  - proof files tests/mwshc/**/*.c|*.cpp, counter-proofs (@expect-fail) and runtime-library
    comparisons (@library) excluded, except the Katana SDK libraries (@library katana:, phase 122);
  - a file that build/logs/00-proofs.log (when it exists) reports FAILED, ERROR or
    UNEXPECTED is not counted (same rule as tools/coverage.py; mwshc is not needed).
A unit is complete when every game function of its range is proved, partial when some are.

The "end" column of translation-units.csv is the address of the last function of the
unit; a function belongs to the unit when start <= address <= end.

Sources of complete units live in tests/mwshc/units/<unit>.cpp with "// @unit <name>";
--check exits 1 when a unit declared that way is not complete (otherwise always 0).

Output (deterministic): summary, complete units, partial units by decreasing share.
Usage: python3 tools/match_units.py [--gaps] [--all] [--min N] [--check] [--unit NAME]
  --all      list every partial unit (default: the 40 best)
  --min N    only partial units with at least N proved functions
  --unit N   detail of one unit (each function, proved or not, and the file proving it)
"""

import csv
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import match_candidates  # noqa: E402

PROOFS = ROOT / "tests" / "mwshc"


def proof_files():
    return sorted(p for p in PROOFS.rglob("*") if p.suffix in (".c", ".cpp")
                  and "include" not in p.relative_to(PROOFS).parts)


def failed_files():
    failed = set()
    log = ROOT / "build" / "logs" / "00-proofs.log"
    if log.exists():
        for line in log.read_text().splitlines():
            m = re.match(r"(tests/mwshc/\S+)\s+\S+\s+(FAILED|ERROR|UNEXPECTED)", line)
            if m:
                failed.add(m.group(1))
    return failed


def not_counted(text):
    """True for a counter-proof (@expect-fail) or a comparison with the Metrowerks runtime library
    (@library LIB). Phase 122 (docs/226-near-3-lot5.md): a file whose @library lines all name a
    library of the Katana SDK ("katana:PATH", the SHC C library) is counted: its functions belong
    to the SHC islands (tools/coverage.py shc_matched) or to sdk_text (tests/mwshc/sdk/, phase 123,
    tools/coverage.py sdk_matched), outside the game functions."""
    if re.search(r"//\s*@expect-fail\b", text):
        return True
    libs = re.findall(r"//\s*@library\s+(\S+)", text)
    # phase 129 (docs/233-near-10-lot5.md): "netsdk104:LIB" (network kit NETSDK104, Hitachi SYSROF) too
    return any(not lib.startswith(("katana:", "netsdk104:")) for lib in libs)


def passing_tags():
    """{address: proof file} of the @addr tags of the passing proofs (see above)."""
    failed = failed_files()
    tags = {}
    for p in proof_files():
        rel = p.relative_to(ROOT).as_posix()
        text = p.read_text()
        if rel in failed or not_counted(text):
            continue
        for a in re.findall(r"//\s*@addr\s+([0-9A-Fa-f]{8})", text):
            tags.setdefault(int(a, 16), rel)
    return tags


def declared_units():
    """{unit name: file} of the '// @unit NAME' annotations."""
    out = {}
    for p in proof_files():
        for m in re.finditer(r"//\s*@unit\s+(\S+)", p.read_text()):
            out[m.group(1)] = p.relative_to(ROOT).as_posix()
    return out


def units(gaps=False):
    """[(row, [(address, size, name)])] of the units having at least one game function."""
    game = match_candidates.game_functions()
    with (ROOT / "symbols" / "translation-units.csv").open() as f:
        rows = list(csv.DictReader(f))
    out = []
    import bisect
    addrs = [a for a, *_ in game]
    for r in rows:
        ev = r["evidence"]
        if ev == "island" or (ev.startswith("gap") and not gaps):
            continue
        lo, hi = int(r["start"], 16), int(r["end"], 16)
        i, j = bisect.bisect_left(addrs, lo), bisect.bisect_right(addrs, hi)
        fs = [(a, s, n) for a, s, n, _src in game[i:j]]
        if fs:
            out.append((r, fs))
    return out


def status(gaps=False):
    """[(name, start, n, n_proved, bytes, proved_bytes, functions)]; also used by
    tools/coverage.py (units_complete)."""
    tags = passing_tags()
    res = []
    for r, fs in units(gaps):
        k = [f for f in fs if f[0] in tags]
        res.append((r["name"], r["start"], len(fs), len(k), sum(f[1] for f in fs),
                    sum(f[1] for f in k), fs))
    return res, tags


def main():
    args = sys.argv[1:]
    gaps = "--gaps" in args
    res, tags = status(gaps)
    if "--unit" in args:
        want = args[args.index("--unit") + 1]
        for name, start, n, k, b, kb, fs in res:
            if name == want:
                print(f"{name} {start}: {k}/{n} functions, {kb}/{b} bytes")
                for a, s, fn in fs:
                    print(f"  {a:08X} {s:5} {'OK ' if a in tags else '-- '} {fn:40} {tags.get(a, '')}")
                return 0
        print(f"unknown unit {want}", file=sys.stderr)
        return 2
    complete = [x for x in res if x[3] == x[2]]
    partial = sorted((x for x in res if 0 < x[3] < x[2]),
                     key=lambda x: (-x[3] / x[2], -x[3], x[1]))
    mn = int(args[args.index("--min") + 1]) if "--min" in args else 1
    partial = [x for x in partial if x[3] >= mn]
    print(f"units: {len(res)}  complete: {len(complete)}  partial: "
          f"{sum(1 for x in res if 0 < x[3] < x[2])}  untouched: {sum(1 for x in res if x[3] == 0)}")
    print(f"functions in complete units: {sum(x[2] for x in complete)}, "
          f"bytes: {sum(x[4] for x in complete)}")
    print("complete:")
    for name, start, n, k, b, kb, _ in complete:
        print(f"  {start} {name:40} {n:4} functions {b:6} bytes")
    print("partial (proved/total):")
    for name, start, n, k, b, kb, _ in (partial if "--all" in args else partial[:40]):
        print(f"  {start} {name:40} {k:4}/{n:<4} {100 * k / n:5.1f} %  {kb}/{b} bytes")
    rc = 0
    if "--check" in args:
        # phase 11 (docs/49): a declared unit may be a gap of translation-units.csv
        allres = status(True)[0] if not gaps else res
        done = {x[0] for x in allres if x[3] == x[2]}
        names = {x[0] for x in allres}
        for unit, path in sorted(declared_units().items()):
            ok, note = unit in done, ""
            if unit not in names:
                # phase 12: unit names follow the class names (vt8C... -> TScreenFadeHalf) and
                # the heuristic grouping; resolve the declaration by the file's own @addr tags.
                mine = {a for a, f in tags.items() if f == path}
                hit = [x for x in allres if any(fa in mine for fa, _s, _n in x[6])]
                ok = bool(hit) and all(x[3] == x[2] for x in hit)
                note = " -> " + ",".join(x[0] for x in hit) if hit else " -> (no unit)"
            print(f"declared {unit:40} {path:50} {'complete' if ok else 'NOT COMPLETE'}{note}")
            rc |= not ok
    return rc


if __name__ == "__main__":
    sys.exit(main())
