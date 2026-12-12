#!/usr/bin/env bash
# Relink A (phase 141, docs/246-relink-1.md): rebuild build/disc/dp_address.dec (sha1 cf11fa9e...)
# from the proof objects + blobs of the image, with sh-elf-as/ld. Output in build/relink/:
# dp_address.relink.bin, dp_address.relink.sha1, inventory.txt, pieces.csv.
# Same compiler environment as tools/run_proofs.sh (tools/external/, build/cw_plugin_host).
# Needs build/disc/dp_address.dec (tools/decode_disc_image.py) and sh-elf-as, sh-elf-ld, sh-elf-objcopy.
# Usage: tools/relink.sh [relink.py options: --jobs N, --image FILE, --no-link]
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
abs() { [[ -e "$1" ]] && (cd "$(dirname "$1")" && echo "$(pwd)/$(basename "$1")") || echo "$1"; }
export MWSHC_DIR="$(abs "${MWSHC_DIR:-$here/external/codewarrior-dc/Command_Line_Tools}")"
export WIBO="$(abs "${WIBO:-$here/external/wibo/wibo}")"
export MWSHC_R3_DIR="$(abs "${MWSHC_R3_DIR:-$here/external/dc-gcc-cw/x/CodeWarrior/SDK2.00/Tools/Command_Line_Tools}")"
export MWSHC_R3IDE_PLUGIN="$(abs "${MWSHC_R3IDE_PLUGIN:-$here/external/dc-gcc-cw/x/CodeWarrior/SDK2.00/bin/plugins/Compiler/MW C-C++ SH.dll}")"
export SHC_ROOT="$(abs "${SHC_ROOT:-$here/external/shc}")"
export KATANA_SDK_DIR="$(abs "${KATANA_SDK_DIR:-$here/external/katana-sdk-r10.1}")"
export NETSDK104_DIR="$(abs "${NETSDK104_DIR:-$here/external/netsdk104}")"
for t in sh-elf-as sh-elf-ld sh-elf-objcopy; do
    command -v "$t" >/dev/null || { echo "relink: $t missing" >&2; exit 2; }
done
exec python3 "$here/relink.py" "$@"
