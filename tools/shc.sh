#!/usr/bin/env bash
# Run the Hitachi SH C compiler (SHC 5.0r10 ... 5.1r13) under wibo (phase 82, docs/185-units-79-lot1.md).
# The compilers are NOT in this repository: tools/external/shc/shc-vVERSION/bin/ (archives used by
# decomp.me, docs/journal.md 2026-11-29). The compiler writes a SYSROF object (not ELF); the
# proofs compare the object listing (-listfile -show=object, tools/mw_compare.py).
#   SHC_VERSION  compiler version, e.g. 5.1r13 (default), 5.0r10, 5.1r08 ...; or the first
#                argument "-V VERSION" (or "--version=VERSION")
#   SHC_ROOT     directory of the versions (default tools/external/shc)
#   WIBO         wibo binary (default tools/external/wibo/wibo)
# The compiler runs in the current directory: SHC_TMP is "." (the 5.0 versions reject a long
# SHC_TMP path with "3321 (F) Illegal environment variable"); SHC_LIB is the bin directory,
# SHC_INC its include/ directory when there is one.
# Usage: tools/shc.sh [-V VERSION] [shc options...] file.c
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
version="${SHC_VERSION:-5.1r13}"
if [[ "${1:-}" == "-V" ]]; then version="$2"; shift 2
elif [[ "${1:-}" == --version=* ]]; then version="${1#--version=}"; shift; fi
SHC_ROOT="${SHC_ROOT:-$here/external/shc}"
WIBO="${WIBO:-$here/external/wibo/wibo}"
bin="$SHC_ROOT/shc-v${version#v}/bin"
[[ -d "$bin" ]] || { echo "shc.sh: SHC $version not found ($bin)" >&2; exit 2; }
bin="$(cd "$bin" && pwd)"
exe=""
for e in shc.exe SHC.EXE; do [[ -f "$bin/$e" ]] && { exe="$bin/$e"; break; }; done
[[ -n "$exe" ]] || { echo "shc.sh: no shc.exe in $bin" >&2; exit 2; }
export SHC_LIB="$bin" SHC_TMP=.
if [[ -d "$bin/include" ]]; then export SHC_INC="$bin/include"; else unset SHC_INC; fi
exec timeout 120 "$WIBO" "$exe" "$@"
