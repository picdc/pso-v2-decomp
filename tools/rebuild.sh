#!/usr/bin/env bash
# Rebuild the whole analysis from scratch (see docs/04-pipeline.md).
#   1. baserom from the RAM dumps
#   2. class / vtable recovery and memory map (Python, no Ghidra needed)
#   3. Ghidra import + auto-analysis: memory blocks/permissions + FPSCR pinned first
#      (SetupMemory), then seeded with newserv + manual labels               (~15 min)
#   4. switch jump tables (phase 113, docs/217), vtable method naming, SDK signatures (dc-re-ghidra),
#      normal mutability back for the RAM variables that dc-re-ghidra marks constant (phase 115, docs/219),
#      VOLATILE for the MMIO registers marked constant and the polled RAM words (phase 117, docs/221),
#      class hierarchy (US1), pso-gc semantic names (US2), types and signatures (US4), calling
#      convention that keeps FPSCR.SZ/PR/FR (phase 14, docs/62), function export
#   5. full C export to build/decomp/                                       (long), translation units,
#      sources, proofs vs symbols check (phase 20, docs/89), bodies of the proved functions
#      (phase 114, docs/218)
# Env: DUMPS (default dumps/), GHIDRA (default tools/external/ghidra-12.1.2-official/..., else /opt/ghidra),
#      DCRE (default tools/external/dc-re-ghidra), SKIP_DECOMP=1 to skip step 5.
#      PSO_LOCAL_INPUTS=1: local stopgap when the inputs are not the reference ones (13 of the 23 dumps,
#      another edition of the Ives disc): check_globals.py turns those mismatches into warnings.
set -euo pipefail
cd "$(dirname "$0")/.."
ROOT=$PWD
DUMPS=${DUMPS:-$ROOT/dumps}
# Reference Ghidra is 12.1.2: the 12.2 decompiler dies on 11 floating-point functions and structures
# control flow differently (journal 2026-11-27). Default: the official release in tools/external/.
GHIDRA_REF=$ROOT/tools/external/ghidra-12.1.2-official/ghidra_12.1.2_PUBLIC
if [ -z "${GHIDRA:-}" ]; then
  if [ -d "$GHIDRA_REF" ]; then GHIDRA=$GHIDRA_REF; else GHIDRA=/opt/ghidra; fi
fi
ghidra_version=$(sed -n 's/^application.version=//p' "$GHIDRA/Ghidra/application.properties" 2>/dev/null || true)
if [ "$ghidra_version" != "12.1.2" ]; then
  echo "warning: Ghidra ${ghidra_version:-?} in $GHIDRA, not 12.1.2: build/decomp will not match the reference" >&2
fi
DCRE=${DCRE:-$ROOT/tools/external/dc-re-ghidra}
missing=0
for f in "$DUMPS/pso-ram.bin" "$GHIDRA/support/analyzeHeadless" "$DCRE" "$ROOT/tools/external/pso-gc" \
         "$ROOT/tools/external/pso-solo-enhancement/newserv"; do
  [ -e "$f" ] || { echo "missing: $f" >&2; missing=1; }
done
[ $missing -eq 0 ] || { echo "see README.md, « Fichiers à fournir »" >&2; exit 2; }
# tests/mwshc/ (recompiled sources of the game) is not distributed. Without it the tools that read it keep the
# versioned tables of symbols/ (tools/proof_sources.py), and neither the proofs nor the coverage are measured.
[ -d tests/mwshc ] || echo "warning: tests/mwshc/ absent (not distributed): versioned tables kept, proofs and coverage not checked" >&2
DCRE=$(realpath "$DCRE")
H="$GHIDRA/support/analyzeHeadless"
mkdir -p build/logs

python3 tools/make_baserom.py "$DUMPS"
# Image decoded from the disc (docs/15): initial values, used by memory_map.py's second guard
# rail. Optional: needs the extracted data track (ISO=..., default tools/external/pso-solo-enhancement/...).
python3 -I tools/decode_disc_image.py ${ISO:+--iso "$ISO"} > build/logs/00-disc-image.log 2>&1 \
  || echo "warning: disc image not decoded (see build/logs/00-disc-image.log)"
python3 tools/find_classes.py "$DUMPS"
python3 tools/find_vtables.py
python3 tools/memory_map.py "$DUMPS"
python3 tools/memory_map.py --check "$DUMPS"
python3 tools/function_bounds.py --check                # phase 4 US4: symbols/function-bounds.csv
python3 tools/jump_tables.py --check                    # phase 113: symbols/jump-tables.csv (switch tables)
python3 tools/data_writes.py --check                    # phase 115: symbols/data-writes.csv (written game_data)
python3 tools/volatile_vars.py --check                  # phase 117: symbols/volatile.csv (polled RAM words)
python3 tools/deadcode_delays.py --check                # phase 118: symbols/deadcode-delays.csv (per-function delays)
python3 tools/class_hierarchy.py --validate          # US1 -> symbols/class-hierarchy.csv
python3 tools/pso_gc_match.py                        # US2 -> symbols/method-names.csv
# Phase 3 US1 -> symbols/function-names.csv. Reads symbols/functions.csv of the previous run
# (fixed point: re-running on the new export gives the same CSV, docs/12-function-names.md).
python3 tools/name_functions.py > build/logs/00-name-functions.log 2>&1
# Phase 7 US3: prototypes inferred by data flow -> symbols/analysis-signatures.csv (merged by gen_types.py).
# Reads functions.csv and classes.h of the previous run (fixed point, docs/30-signatures.md).
python3 tools/infer_signatures.py > build/logs/00-infer-signatures.log 2>&1 \
  || { tail -20 build/logs/00-infer-signatures.log; exit 1; }
# Phase 14 US1 (docs/62): methods whose data flow reads only r4 -> declared (this), not (this, ...),
# by ApplyTypes.java step 3; phase 15 (docs/69 §3): also the methods whose register parameters
# (r5..r7, fr4..fr11) are all known -> (this, param_2.., fparam_1..). Intermediate file (flow.pkl).
python3 tools/ghidra/this_only.py --out build/signatures/this-only.csv 2>> build/logs/00-infer-signatures.log \
  || { tail -20 build/logs/00-infer-signatures.log; exit 1; }
# Phase 14 US1 (docs/62): FPU mode (FPSCR.SZ/PR/FR) restored by every function that changes it?
# -> symbols/fpscr-safety.csv (exceptions keep the default calling convention, ApplyFpscrConvention).
python3 tools/ghidra/fpscr_safety.py --out symbols/fpscr-safety.csv 2> build/logs/00-fpscr-safety.log \
  || { tail -20 build/logs/00-fpscr-safety.log; exit 1; }
# Phase 10 US4: prototypes of the byte-identical recompilations (tests/mwshc) -> symbols/proof-signatures.csv,
# merged by gen_types.py above every other source (docs/43-proof-feedback.md). Reads only tests/mwshc.
python3 tools/proof_signatures.py > build/logs/00-proof-signatures.log 2>&1 \
  || { tail -20 build/logs/00-proof-signatures.log; exit 1; }
# US4: commands.h/signatures.csv. Phase 7: regenerated here (proofs.csv promotes signatures to
# `certain`), then verified, so that adding a proof needs no manual step.
python3 tools/gen_types.py > build/logs/00-gen-types.log 2>&1 \
  || { tail -20 build/logs/00-gen-types.log; exit 1; }
python3 tools/gen_types.py --check                   # determinism: a second run is identical
python3 tools/check_types.py                         # US4: sizes, offsets, register counts
# Phase 4 US2: classes.h depends on functions.csv/function-names.csv of the previous run
# (fixed point, like name_functions.py): regenerate, then verify with gcc -m32.
# Phase 5 US1: field names (reads build/decomp of the previous run) are merged by class_layouts.py.
# Without build/decomp (fresh clone: the export is not distributed), keep the versioned field-names.csv; a second run
# of this script, with the export of the first, regenerates it.
field_names() {
  if [ -n "$(ls build/decomp/*.c 2>/dev/null)" ]; then python3 tools/field_names.py
  else echo "warning: no build/decomp yet: symbols/field-names.csv kept as is"; fi
}
{ field_names && python3 tools/class_layouts.py && python3 tools/class_layouts.py --check; } \
  > build/logs/00-class-layouts.log 2>&1 || { tail -20 build/logs/00-class-layouts.log; exit 1; }
# Phase 6 US4: parameter files of the disc (ItemPMT, BattleParam...) for the relations of check_globals.
python3 -I tools/data_tables.py --heap > build/logs/00-heap-files.log 2>&1 \
  || { tail -20 build/logs/00-heap-files.log; exit 1; }
python3 tools/check_globals.py > build/logs/00-check-globals.log 2>&1 \
  || { tail -20 build/logs/00-check-globals.log; exit 1; }            # phase 3: globals vs dumps
# Phase 7: notes of data-tables.csv count the named factories (names of the previous run):
# regenerate, then verify (no manual step).
python3 -I tools/data_tables.py > build/logs/00-data-tables-gen.log 2>&1 \
  || { tail -20 build/logs/00-data-tables-gen.log; exit 1; }
python3 -I tools/data_tables.py --check > build/logs/00-data-tables.log 2>&1 \
  || { tail -20 build/logs/00-data-tables.log; exit 1; }             # phase 5 US2: data tables
# Byte-identical proofs with mwshc (docs/14). Optional: exit 2 = compiler/wibo absent.
# Phase 114 (docs/218): verbose, the size of every proved function is read by check_bodies.py.
tools/run_proofs.sh -v > build/logs/00-proofs.log 2>&1 || { rc=$?; [ $rc -eq 2 ] \
  && echo "warning: proofs skipped (mwshc, wibo or tests/mwshc absent)" \
  || { grep -v ' MATCH$' build/logs/00-proofs.log; exit $rc; }; }

rm -rf build/ghidra && mkdir -p build/ghidra
"$H" build/ghidra psov2 -import build/baserom.bin \
  -processor "SuperH4:LE:32:default" -loader BinaryLoader -loader-baseAddr 0x8C000000 \
  -scriptPath "$ROOT/tools/ghidra" \
  -preScript SetupMemory.java "$ROOT/symbols/memory-map.csv" \
  -preScript ApplyBounds.java "$ROOT/symbols/function-bounds.csv" \
  -preScript ImportLabels.java "$ROOT/symbols/newserv-labels.txt" \
  -preScript ImportLabels.java "$ROOT/symbols/solo-enhancement-labels.txt" \
  -preScript ImportLabels.java "$ROOT/symbols/compiler-runtime-labels.txt" \
  -preScript ImportLabels.java "$ROOT/symbols/manual-labels.txt" \
  > build/logs/01-import-analyze.log 2>&1

# Phase 117 (docs/221 §5): dead-code delay of `ram` at 3 for every decompilation of this process and of
# the export (SetDeadcodeDelay.java: in memory only), so that RAM stores found late are kept.
# Phase 118 (docs/222): plus the per-function delays of symbols/deadcode-delays.csv (`stack 3`, functions
# read one by one), applied by a second decompiler in every script that decompiles (DeadcodeDelays.java).
"$H" build/ghidra psov2 -process baserom.bin -noanalysis -scriptPath "$ROOT/tools/ghidra;$DCRE" \
  -postScript SetDeadcodeDelay.java ram 3 functions "$ROOT/symbols/deadcode-delays.csv" \
  -postScript ApplyBounds.java "$ROOT/symbols/function-bounds.csv" post \
  -postScript ApplyJumpTables.java "$ROOT/symbols/jump-tables.csv" bornes \
  -postScript ApplyVtables.java "$ROOT/symbols/vtables.csv" \
  -postScript DreamcastRE.java \
  -postScript ApplyMutability.java "$ROOT/symbols/data-writes.csv" \
  -postScript ApplySdkMatches.java "$ROOT/symbols/sdk-matches.csv" "$ROOT/symbols/sdk-crc-overrides.txt" \
  -postScript ApplyHierarchy.java "$ROOT/symbols/class-hierarchy.csv" \
  -postScript ApplyMethodNames.java "$ROOT/symbols/method-names.csv" \
  -postScript ApplyFunctionNames.java "$ROOT/symbols/function-names.csv" \
  -postScript ApplyJumpTables.java "$ROOT/symbols/jump-tables.csv" noms \
  -postScript ApplyTypes.java "$ROOT/symbols/types" "$ROOT/symbols/signatures.csv" \
    "$ROOT/build/signatures/this-only.csv" \
  -postScript ApplyGlobals.java "$ROOT/symbols/globals.csv" "$ROOT/symbols/types" \
  -postScript ApplyDataTables.java "$ROOT/symbols/data-tables.csv" "$ROOT/symbols/types" \
  -postScript ApplyMutability.java "$ROOT/symbols/data-writes.csv" writable \
  -postScript ApplyMutability.java "$ROOT/symbols/volatile.csv" volatile \
  -postScript ApplyFpscrConvention.java "$ROOT/symbols/fpscr-safety.csv" \
  -postScript ApplyIndirectFpscr.java "$ROOT/symbols/fpscr-safety.csv" \
  -postScript ApplyJumpTables.java "$ROOT/symbols/jump-tables.csv" verif \
  -postScript ExportFunctions.java "$ROOT/symbols/functions.csv" \
  > build/logs/03-vtables-sdk.log 2>&1
grep -E "SetDeadcodeDelay:|ApplyBounds:|ApplyJumpTables[(:]|ApplyMutability[(:]|ApplySdkMatches:|ApplyVtables:|ApplyHierarchy:|ApplyMethodNames:|ApplyFunctionNames:|ApplyTypes:|ApplyGlobals:|ApplyDataTables:|ApplyFpscrConvention:|ApplyIndirectFpscr:|ExportFunctions" build/logs/03-vtables-sdk.log
python3 tools/coverage.py "${COVERAGE_STEP:-rebuild}"
python3 tools/progress.py --readme                   # README.md "Avancement" table (functions, bytes)

if [ -z "${SKIP_DECOMP:-}" ]; then
  "$H" build/ghidra psov2 -process baserom.bin -noanalysis -readOnly -scriptPath "$ROOT/tools/ghidra" \
    -postScript SetDeadcodeDelay.java ram 3 functions "$ROOT/symbols/deadcode-delays.csv" \
    -postScript ExportDecomp.java "$ROOT/build/decomp" > build/logs/04-export-decomp.log 2>&1
  grep -E "ExportDecomp:" build/logs/04-export-decomp.log
  # Phase 23: a failed decompilation is a regression (8C008300, 8C3B3230): stop after the outputs.
  decomp_failed=$(grep -oE "ExportDecomp: [0-9]+ decompiled, [0-9]+ failed" build/logs/04-export-decomp.log \
    | grep -oE "[0-9]+ failed" | grep -oE "[0-9]+" || echo 0)
  # Phase 5 US3: translation units depend on the names/classes of this run.
  python3 tools/translation_units.py > build/logs/05-translation-units.log 2>&1 \
    || { tail -20 build/logs/05-translation-units.log; exit 1; }
  python3 tools/gen_sources.py --check > build/logs/05-gen-sources.log 2>&1 \
    || { tail -20 build/logs/05-gen-sources.log; exit 1; }           # phase 4 US3: build/src/
  tail -1 build/logs/05-gen-sources.log
  # Phase 20 US1 (docs/89): proofs vs symbols (names, this, units, prototypes); last, so that a
  # failure on the pass that applies new names still leaves every output written.
  python3 tools/check_proofs_symbols.py --check > build/logs/06-proofs-symbols.log 2>&1 \
    || { tail -20 build/logs/06-proofs-symbols.log; exit 1; }
  tail -1 build/logs/06-proofs-symbols.log
  # Phase 114 (docs/218): bodies of the proved functions (code reached from the entry inside the
  # proved extent) vs functions.csv, and no unproved start inside a proved extent.
  python3 tools/check_bodies.py --check > build/logs/06-check-bodies.log 2>&1 \
    || { tail -20 build/logs/06-check-bodies.log; exit 1; }
  tail -1 build/logs/06-check-bodies.log
  # Phase 132 (docs/236): sdk_equiv, same code as the library member up to calls and literals
  # checked by name; counted apart from sdk_matched. Skipped when the SDK is absent.
  python3 tools/sdk_equiv.py --check > build/logs/06-sdk-equiv.log 2>&1 \
    || { tail -20 build/logs/06-sdk-equiv.log; exit 1; }
  tail -1 build/logs/06-sdk-equiv.log
  if [ "${decomp_failed:-0}" != 0 ]; then
    grep -B3 "DECOMPILATION FAILED" build/decomp/*.c | grep -E "^build/decomp/[^:]+-// [0-9A-F]{8}" || true
    echo "error: $decomp_failed failed decompilation(s) in build/decomp"; exit 1
  fi
fi
