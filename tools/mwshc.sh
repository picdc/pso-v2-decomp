#!/usr/bin/env bash
# Run Metrowerks CodeWarrior for Dreamcast (mwshc 2.4, Engineering Build, Mar 21 2000)
# under wibo. The compiler is NOT in this repository (Katana SDK, Sega/Metrowerks licence):
# see docs/11-mwshc-verification.md for how it was obtained and checked.
#   MWSHC_DIR  directory with mwshc.exe, lmgr326b.dll, license.dat
#              (default ../misc/codewarrior-dc/Command_Line_Tools)
#   WIBO       wibo binary (default ../misc/wibo/wibo, release 1.2.0)
# Another build of the compiler is selected with MWSHC_DIR alone, e.g. the mwshc of
# CodeWarrior for Dreamcast R3 (May 12 2000, docs/50-toolchain-search.md). A relative
# MWSHC_DIR is resolved against the current directory (mw_compare.py runs mwshc from a
# temporary directory, so the path must be absolute when wibo starts).
# Usage: tools/mwshc.sh [mwshc options...]
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
MWSHC_DIR="${MWSHC_DIR:-$here/../../misc/codewarrior-dc/Command_Line_Tools}"
WIBO="${WIBO:-$here/../../misc/wibo/wibo}"
[[ -d "$MWSHC_DIR" ]] && MWSHC_DIR="$(cd "$MWSHC_DIR" && pwd)"
exec timeout 120 "$WIBO" "$MWSHC_DIR/mwshc.exe" "$@"
