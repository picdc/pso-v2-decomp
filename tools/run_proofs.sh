#!/usr/bin/env bash
# Replay the recompilation proof suite (docs/14-proofs.md).
#
# Every tests/mwshc/*.c|*.cpp, tests/mwshc/units/*.c|*.cpp and tests/mwshc/shc/*.c (Hitachi SHC) file (one source per translation
# unit, "// @unit NAME", docs/28-units.md) is checked with tools/mw_compare.py:
#   - a normal file passes when every "@addr" function is byte-identical to the baserom
#     (recompiled with mwshc, or taken from the runtime library for "// @library" files);
#   - a counter-proof ("// @expect-fail") passes when it compiles and NO function matches.
# Shared headers live in tests/mwshc/include/ (not run). Relocation targets named by
# "// @sym ADDR name" are checked instead of masked (docs/24-matching.md).
# Each file declares the hypothesis it tests ("// @hypothesis") and the symbols it confirms
# ("// @confirms <file> <address|type>"); symbols/proofs.csv lists them.
#
# Exit status: 0 if every file behaves as expected, 1 if one does not, 2 if the suite cannot
# run (mwshc/wibo/runtime library or baserom missing, compile error). The compiler is not in
# the repository (see docs/11-mwshc-verification.md): this step is optional in the pipeline.
#
# Usage: tools/run_proofs.sh [-v] [FILE...]      (-v: print mw_compare output of every file)
#   MWSHC_DIR, WIBO      see tools/mwshc.sh (MWSHC_DIR selects another compiler build,
#                        docs/50-toolchain-search.md; default unchanged: mwshc 2.4 of Mar 21 2000)
#   MW_RUNTIME_DIR       directory of MSLRuntimeDC.LIB (default tools/external/codewarrior-dc/Runtime_DC)
#   KATANA_SDK_DIR       Katana SDK R10.1 for "// @library katana:PATH" (default tools/external/katana-sdk-r10.1)
set -uo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
root="$(cd "$here/.." && pwd)"
MWSHC_DIR="${MWSHC_DIR:-$here/external/codewarrior-dc/Command_Line_Tools}"
WIBO="${WIBO:-$here/external/wibo/wibo}"
# exported as absolute paths: mw_compare.py runs mwshc from a temporary directory
[[ -d "$MWSHC_DIR" ]] && MWSHC_DIR="$(cd "$MWSHC_DIR" && pwd)"
[[ -f "$WIBO" ]] && WIBO="$(cd "$(dirname "$WIBO")" && pwd)/$(basename "$WIBO")"
export MWSHC_DIR WIBO

verbose=0
if [[ "${1:-}" == "-v" ]]; then verbose=1; shift; fi

missing=()
[[ -x "$WIBO" ]] || missing+=("wibo ($WIBO)")
[[ -f "$MWSHC_DIR/mwshc.exe" ]] || missing+=("mwshc.exe ($MWSHC_DIR)")
[[ -f "$root/build/baserom.bin" ]] || missing+=("build/baserom.bin (run tools/rebuild.sh)")
command -v python3 >/dev/null || missing+=("python3")
if ((${#missing[@]})); then
    echo "run_proofs: cannot run the proof suite, missing:" >&2
    printf '  - %s\n' "${missing[@]}" >&2
    echo "The Metrowerks compiler is not distributed with this repository;" \
         "see docs/11-mwshc-verification.md to obtain it." >&2
    exit 2
fi

if (($#)); then
    files=("$@")
else
    mapfile -t files < <(cd "$root" && ls tests/mwshc/*.c tests/mwshc/*.cpp tests/mwshc/units/*.c tests/mwshc/units/*.cpp tests/mwshc/shc/*.c 2>/dev/null | LC_ALL=C sort)
fi

# Phase 11 (docs/49): files annotated "// @compiler r3" need the second build of mwshc 2.4
# (MWSHC_R3_DIR, default below); without it they are skipped, as the whole suite is without mwshc.
MWSHC_R3_DIR="${MWSHC_R3_DIR:-$here/external/dc-gcc-cw/x/CodeWarrior/SDK2.00/Tools/Command_Line_Tools}"
export MWSHC_R3_DIR
# Phase 11 (docs/50): files annotated "// @compiler r3ide" need the IDE compiler plug-in of
# CodeWarrior for Dreamcast R3 (June 2 2000) and the plug-in host (make -C tools/cw_plugin_host);
# without them they are skipped too.
MWSHC_R3IDE_PLUGIN="${MWSHC_R3IDE_PLUGIN:-$here/external/dc-gcc-cw/x/CodeWarrior/SDK2.00/bin/plugins/Compiler/MW C-C++ SH.dll}"
export MWSHC_R3IDE_PLUGIN
# Phase 82 (docs/185-units-79-lot1.md): files of tests/mwshc/shc/ annotated "// @compiler shc-VERSION"
# are compiled by Hitachi SHC (tools/shc.sh, $SHC_ROOT/shc-vVERSION/bin, default tools/external/shc);
# without that version they are skipped too.
SHC_ROOT="${SHC_ROOT:-$here/external/shc}"
[[ -d "$SHC_ROOT" ]] && SHC_ROOT="$(cd "$SHC_ROOT" && pwd)"
export SHC_ROOT
KATANA_SDK_DIR="${KATANA_SDK_DIR:-$here/external/katana-sdk-r10.1}"
[[ -d "$KATANA_SDK_DIR" ]] && KATANA_SDK_DIR="$(cd "$KATANA_SDK_DIR" && pwd)"
export KATANA_SDK_DIR
pass=0 fail=0 err=0 funcs=0 libfuncs=0 xfail=0 rchk=0 rtot=0 skipped=0
for f in "${files[@]}"; do
    path="$f"; [[ -f "$path" ]] || path="$root/$f"
    if grep -q '//[[:space:]]*@compiler[[:space:]]\+r3\([[:space:]]\|$\)' "$path" && [[ ! -f "$MWSHC_R3_DIR/mwshc.exe" ]]; then
        printf '%-40s %-14s %s\n' "${f#"$root/"}" "proof" "SKIPPED (mwshc R3 missing: $MWSHC_R3_DIR)"
        ((skipped++)); continue
    fi
    if grep -q '//[[:space:]]*@compiler[[:space:]]\+r3ide' "$path" &&
       { [[ ! -f "$MWSHC_R3IDE_PLUGIN" ]] || [[ ! -f "${CW_HOST_DIR:-$root/build/cw_plugin_host}/cwhost.exe" ]]; }; then
        printf '%-40s %-14s %s\n' "${f#"$root/"}" "proof" "SKIPPED (R3 IDE plug-in or plug-in host missing)"
        ((skipped++)); continue
    fi
    shcv="$(grep -o '//[[:space:]]*@compiler[[:space:]]\+shc-v\?[0-9.r]*' "$path" | head -n 1 | sed 's/.*shc-v\?//')"
    if [[ -n "$shcv" ]] && [[ ! -f "$SHC_ROOT/shc-v$shcv/bin/shc.exe" && ! -f "$SHC_ROOT/shc-v$shcv/bin/SHC.EXE" ]]; then
        printf '%-40s %-14s %s\n' "${f#"$root/"}" "proof" "SKIPPED (SHC $shcv missing: $SHC_ROOT)"
        ((skipped++)); continue
    fi
    # Phase 122 (docs/226-near-3-lot5.md): "// @library katana:PATH member" compares members of a
    # library of the Katana SDK ($KATANA_SDK_DIR); without it the file is skipped.
    klib="$(grep -o '//[[:space:]]*@library[[:space:]]\+katana:[^[:space:]]*' "$path" | head -n 1 | sed 's/.*katana://')"
    if [[ -n "$klib" ]] && [[ ! -f "$KATANA_SDK_DIR/$klib" ]]; then
        printf '%-40s %-14s %s\n' "${f#"$root/"}" "library" "SKIPPED (Katana SDK library missing: $KATANA_SDK_DIR/$klib)"
        ((skipped++)); continue
    fi
    out="$(cd "$root" && python3 tools/mw_compare.py "$path" 2>&1)"
    rc=$?
    summary="$(tail -n 1 <<<"$out")"
    nmatch="$(grep -c ' MATCH$' <<<"$out")"
    if grep -q '//[[:space:]]*@expect-fail' "$path"; then
        kind="counter-proof"
        if ((rc == 1 && nmatch == 0)); then status="OK (fails as expected: $summary)"; ((pass++)); ((xfail++))
        elif ((rc == 2)); then status="ERROR"; ((err++))
        else status="UNEXPECTED MATCH ($summary)"; ((fail++)); fi
    else
        kind="proof"
        if grep -q '//[[:space:]]*@library' "$path"; then kind="library"; fi
        if ((rc == 0)); then
            status="OK ($summary)"; ((pass++))
            # relocation targets checked against the image (@sym, docs/24-matching.md)
            while read -r a b; do ((rchk += a, rtot += b)); done < <(
                grep -o '[0-9]*/[0-9]* relocs checked' <<<"$out" | tr '/' ' ' | cut -d' ' -f1,2)
            if [[ $kind == library ]]; then ((libfuncs += nmatch)); else ((funcs += nmatch)); fi
        elif ((rc == 2)); then status="ERROR"; ((err++))
        else status="FAILED ($summary)"; ((fail++)); fi
    fi
    printf '%-40s %-14s %s\n' "${f#"$root/"}" "$kind" "$status"
    if ((verbose)) || [[ "$status" != OK* ]]; then sed 's/^/    /' <<<"$out"; fi
done

echo "---"
echo "files: ${#files[@]}  as expected: $pass  failed: $fail  errors: $err" \
     "$( ((skipped)) && echo " skipped (no mwshc R3 / R3 IDE plug-in / SHC / Katana SDK): $skipped")"
echo "byte-identical functions: recompiled $funcs, runtime library $libfuncs;" \
     "counter-proofs failing as expected: $xfail"
echo "relocations of the passing proofs: $rchk of $rtot checked against the image (@sym), the rest masked"
((err)) && exit 2
((fail)) && exit 1
exit 0
