#!/usr/bin/env bash
# Decompile functions of the PSO v2 Ghidra project, headless, read-only.
# Usage: tools/ghidra/decomp.sh [xrefs] ADDR [ADDR...]
# GHIDRA_PROJ: project directory (default <repo>/build/ghidra). Subagents MUST point it at
# their own copy (e.g. build/ghidra-us1): a Ghidra project accepts a single opener at a time.
# Adapted from ../pso-solo-enhancement/scripts/ghidra/decomp.sh.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
GHIDRA_PROJ="$(realpath "${GHIDRA_PROJ:-$here/../../build/ghidra}")"
GHIDRA="${GHIDRA:-/opt/ghidra}"
"$GHIDRA/support/analyzeHeadless" "$GHIDRA_PROJ" psov2 -process baserom.bin -noanalysis -readOnly \
  -scriptPath "$here" -postScript DecompileAt.java "$@" 2>&1 \
  | sed -E 's/^INFO  DecompileAt.java> //; s/ \(GhidraScript\)  $//' \
  | awk '/^=+ /{p=1} p' | grep -v -E '^(INFO|WARN|ERROR)  '
