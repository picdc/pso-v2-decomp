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
    """French thousands separator (plain space)."""
    return f"{n:,}".replace(",", " ")


def pct(a, b):
    return f"{100 * a / b:.1f}".replace(".", ",") + " %"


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
        ("Fonctions détectées (jeu + SDK)", fr(total_n), "100 %", fr(total_b), "100 %"),
        ("… nommées", fr(named_n), pct(named_n, total_n), fr(named_b), pct(named_b, total_b)),
        ("… dont nom sémantique (rôle connu)", fr(sem), pct(sem, total_n), "", ""),
        ("… avec signature (prototype)", fr(typed), pct(typed, total_n), "", ""),
        ("Fonctions du jeu (hors SDK et runtime)", fr(game_n), "100 %",
         fr(game_b), "100 %"),
        ("… recompilées à l'octet avec `mwshc`", fr(m_n),
         pct(m_n, game_n), fr(m_b), pct(m_b, game_b)),
        ("Unités de traduction complètes", fr(units), "", "", ""),
    ]
    out = [f"_Mesure `{hist['step']}` du {hist['date']} (`tools/progress.py`, d'après "
           "`symbols/coverage-history.csv`)._", "",
           "| | Fonctions | % | Octets de code | % |", "|---|---:|---:|---:|---:|"]
    out += ["| " + " | ".join(r) + " |" for r in rows]
    out += ["", "« Nommées » compte tout nom autre que `FUN_` (structurel compris). Les octets "
            "recompilés sont rapportés aux octets des fonctions du jeu, le SDK Katana étant "
            "une bibliothèque compilée à part (Hitachi SHC)."]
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
