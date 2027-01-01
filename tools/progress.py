#!/usr/bin/env python3
"""Progress table of the decompilation (functions and bytes covered), for README.md.

Reads symbols/functions.csv, symbols/coverage-history.csv (last row) and the game/proof sets of
tools/coverage.py, then prints a Markdown table, or rewrites the block of README.md between
<!-- progress:begin --> and <!-- progress:end --> (--readme), or verifies it (--check).

  python3 tools/progress.py            # print the table
  python3 tools/progress.py --readme   # update README.md
  python3 tools/progress.py --check    # exit 1 if README.md is out of date
"""
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import coverage  # noqa: E402

BEGIN, END = "<!-- progress:begin -->", "<!-- progress:end -->"


def fr(n):
    """English thousands separator (comma)."""
    return f"{n:,}"


def pct(a, b):
    return f"{100 * a / b:.1f} %"


def table():
    funcs = list(csv.DictReader(open(ROOT / "symbols/functions.csv")))
    total_n = len(funcs)
    total_b = sum(int(r["size"]) for r in funcs)
    named = [r for r in funcs if r["source"] != "DEFAULT"]  # same rule as coverage.py
    named_n, named_b = len(named), sum(int(r["size"]) for r in named)
    hist = list(csv.DictReader(open(ROOT / "symbols/coverage-history.csv")))[-1]
    sem = int(hist["semantic"])
    typed = int(hist["typed"])
    m_n, m_b, game_b, units = coverage.matched_functions()
    import match_candidates
    game_n = len(match_candidates.game_functions())
    rows = [
        ("Detected functions (game + SDK)", fr(total_n), "100 %", fr(total_b), "100 %"),
        ("… named", fr(named_n), pct(named_n, total_n), fr(named_b), pct(named_b, total_b)),
        ("… of which semantic name (known role)", fr(sem), pct(sem, total_n), "", ""),
        ("… with signature (prototype)", fr(typed), pct(typed, total_n), "", ""),
        ("Game functions (excluding SDK and runtime)", fr(game_n), "100 %",
         fr(game_b), "100 %"),
        ("… recompiled byte for byte with `mwshc`", fr(m_n),
         pct(m_n, game_n), fr(m_b), pct(m_b, game_b)),
        ("Complete translation units", fr(units), "", "", ""),
    ]
    out = [f"_Measurement `{hist['step']}` of {hist['date']} (`tools/progress.py`, from "
           "`symbols/coverage-history.csv`)._", "",
           "| | Functions | % | Code bytes | % |", "|---|---:|---:|---:|---:|"]
    out += ["| " + " | ".join(r) + " |" for r in rows]
    out += ["", "\"Named\" counts every name other than `FUN_` (structural names included). "
            "Recompiled bytes are given against the bytes of the game functions, since the "
            "Katana SDK is a library compiled separately (Hitachi SHC)."]
    return "\n".join(out)


def readme_text(cur):
    i, j = cur.index(BEGIN) + len(BEGIN), cur.index(END)
    return cur[:i] + "\n" + table() + "\n" + cur[j:]


def main():
    import proof_sources
    proof_sources.guard("progress", "README.md")
    p = ROOT / "README.md"
    if "--readme" in sys.argv or "--check" in sys.argv:
        cur = p.read_text()
        new = readme_text(cur)
        if "--check" in sys.argv:
            if new != cur:
                print("README.md: progress table out of date (python3 tools/progress.py --readme)")
                sys.exit(1)
            print("README.md progress table: OK")
        else:
            p.write_text(new)
    else:
        print(table())


if __name__ == "__main__":
    main()
