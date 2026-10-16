#!/usr/bin/env bash
# Run Metrowerks CodeWarrior for Dreamcast (mwshc 2.4, Engineering Build, Mar 21 2000)
# under wibo. The compiler is NOT in this repository (Katana SDK, Sega/Metrowerks licence):
# see docs/11-mwshc-verification.md for how it was obtained and checked.
#   MWSHC_DIR  directory with mwshc.exe, lmgr326b.dll, license.dat
#              (default ../misc/codewarrior-dc/Command_Line_Tools)
#   WIBO       wibo binary (default ../misc/wibo/wibo, release 1.2.0)
# Usage: tools/mwshc.sh [mwshc options...]
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
MWSHC_DIR="${MWSHC_DIR:-$here/../../misc/codewarrior-dc/Command_Line_Tools}"
WIBO="${WIBO:-$here/../../misc/wibo/wibo}"
exec timeout 120 "$WIBO" "$MWSHC_DIR/mwshc.exe" "$@"
