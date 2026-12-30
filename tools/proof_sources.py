"""tests/mwshc/ (recompiled sources of the game, the proofs) is not distributed: absent from a public clone.

The tools that read it call guard() first: without it they would find no proof at all, and empty the
versioned tables of symbols/. guard() says so and ends the tool with status 0: the versioned files stay as they are."""
import pathlib
import sys

DIR = pathlib.Path(__file__).resolve().parent.parent / "tests" / "mwshc"


def present():
    return DIR.is_dir()


def guard(tool, kept=""):
    if present():
        return
    print(f"{tool}: tests/mwshc/ absent (not distributed, see README.md): skipped" + (f", {kept} kept as is" if kept else ""))
    sys.exit(0)
