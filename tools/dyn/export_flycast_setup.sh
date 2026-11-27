#!/usr/bin/env bash
# Export this machine's Flycast setup for another machine (docs/66-flycast-setup.md).
#
#   tools/dyn/export_flycast_setup.sh --dry-run                 # list what would be archived, write nothing
#   tools/dyn/export_flycast_setup.sh ~/transfer/flycast-setup.tar.gz
#   tools/dyn/export_flycast_setup.sh --with-images ~/transfer/flycast-setup.tar.gz   # + disc images
#
# Archive content:
#   config/      ~/.config/flycast (emu.cfg, emu.cfg.bak-*, mappings/)
#   share/       ~/.local/share/flycast (vmu_save_*.bin, dc_nvmem.bin, savestates, data/ = BIOS if any)
#   images/      disc images, only with --with-images
#   BUILD-INFO.txt   Flycast commit, local diff, CMake options of the build
#   IMAGES.txt       disc images found (path, size, sha1)
#   MANIFEST.sha1    sha1 of every archived file
#
# BIOS files (data/dc_boot.bin, dc_flash.bin), disc images and saves are proprietary or personal:
# move them only between your own machines, NEVER into the repository. The script refuses an
# output path inside a git work tree.
#
# Environment: FLYCAST_SRC (default tools/external/flycast next to the repository), FLYCAST_BUILD
# (default $FLYCAST_SRC/build-new), FLYCAST_IMAGE_DIRS (extra image directories, ':'-separated).
set -euo pipefail

REPO=$(cd "$(dirname "$0")/../.." && pwd)
FLYCAST_SRC=${FLYCAST_SRC:-$REPO/tools/external/flycast}
FLYCAST_BUILD=${FLYCAST_BUILD:-$FLYCAST_SRC/build-new}
CFG_DIR=${XDG_CONFIG_HOME:-$HOME/.config}/flycast
DATA_DIR=${XDG_DATA_HOME:-$HOME/.local/share}/flycast

dry=0; images=0; sha=1; out=""
for arg in "$@"; do
  case "$arg" in
    --dry-run|-n) dry=1 ;;
    --with-images) images=1 ;;
    --no-sha1) sha=0 ;;
    -h|--help) sed -n '2,24p' "$0"; exit 0 ;;
    -*) echo "unknown option $arg" >&2; exit 2 ;;
    *) out=$arg ;;
  esac
done
if [[ $dry -eq 0 && -z $out ]]; then
  echo "usage: $0 [--dry-run] [--with-images] [--no-sha1] OUTPUT.tar.gz" >&2; exit 2
fi

# --- what to take --------------------------------------------------------------------------------
files=()      # "archive_path<TAB>source_path"
add() { [[ -e $2 ]] && files+=("$1"$'\t'"$2"); return 0; }

if [[ -d $CFG_DIR ]]; then
  while IFS= read -r -d '' f; do add "config/${f#"$CFG_DIR"/}" "$f"; done \
    < <(find "$CFG_DIR" -type f -print0 | sort -z)
fi
if [[ -d $DATA_DIR ]]; then
  # boxart/ is a download cache: skipped. Everything else (VMUs, nvmem, states, data/ BIOS) is kept.
  while IFS= read -r -d '' f; do add "share/${f#"$DATA_DIR"/}" "$f"; done \
    < <(find "$DATA_DIR" -type f -not -path "$DATA_DIR/boxart/*" -print0 | sort -z)
fi

# Disc images: Dreamcast.ContentPath of emu.cfg, plus FLYCAST_IMAGE_DIRS (e.g. the patched image of
# tools/external/pso-solo-enhancement/cdi-work).
img_dirs=()
if [[ -f $CFG_DIR/emu.cfg ]]; then
  cp_line=$(grep -E '^Dreamcast\.ContentPath *=' "$CFG_DIR/emu.cfg" | head -1 | cut -d= -f2- | sed 's/^ *//')
  IFS=';' read -r -a cps <<< "$cp_line"
  for d in "${cps[@]}"; do [[ -n $d ]] && img_dirs+=("$d"); done
fi
IFS=':' read -r -a extra <<< "${FLYCAST_IMAGE_DIRS:-}"
for d in "${extra[@]}"; do [[ -n $d ]] && img_dirs+=("$d"); done
image_files=()
for d in "${img_dirs[@]}"; do
  [[ -d $d ]] || continue
  while IFS= read -r -d '' f; do image_files+=("$f"); done \
    < <(find "$d" -maxdepth 2 -type f \( -iname '*.gdi' -o -iname '*.cdi' -o -iname '*.chd' \) -print0 | sort -z)
done
# track files of a .gdi (5th field of each track line), copied with it
gdi_tracks() { awk 'NR > 1 && NF >= 5 { if (match($0, /"[^"]*"/)) print substr($0, RSTART + 1, RLENGTH - 2); else print $5 }' "$1" | while read -r t; do
  [[ -f "$(dirname "$1")/$t" ]] && echo "$(dirname "$1")/$t"; done; }

# --- reports -------------------------------------------------------------------------------------
build_info() {
  echo "# Flycast build of $(hostname) on $(date -Iseconds)"
  echo "source: $FLYCAST_SRC"
  if [[ -d $FLYCAST_SRC/.git ]]; then
    echo "remote: $(git -C "$FLYCAST_SRC" remote get-url origin 2>/dev/null || echo '?')"
    echo "commit: $(git -C "$FLYCAST_SRC" rev-parse HEAD)"
    echo "describe: $(git -C "$FLYCAST_SRC" describe --tags --always 2>/dev/null || true)"
    echo "date: $(git -C "$FLYCAST_SRC" log -1 --format=%ci)"
    echo "local changes:"; git -C "$FLYCAST_SRC" status --short | sed 's/^/  /'
  fi
  echo "build: $FLYCAST_BUILD"
  if [[ -f $FLYCAST_BUILD/CMakeCache.txt ]]; then
    echo "cmake options:"
    grep -E '^(CMAKE_BUILD_TYPE|CMAKE_GENERATOR|ENABLE_GDB_SERVER|LIBRETRO|USE_[A-Z0-9_]+|ENABLE_LOG|ENABLE_CTEST|TEST_AUTOMATION):' \
      "$FLYCAST_BUILD/CMakeCache.txt" | sed 's/^/  /'
    grep -E '^CMAKE_(C|CXX)_COMPILER:' "$FLYCAST_BUILD/CMakeCache.txt" | sed 's/^/  /'
  fi
  [[ -x $FLYCAST_BUILD/flycast ]] && echo "binary: $FLYCAST_BUILD/flycast ($(stat -c %s "$FLYCAST_BUILD/flycast") bytes, $(date -r "$FLYCAST_BUILD/flycast" -Iseconds))"
}
image_report() {
  for f in "${image_files[@]}"; do
    if [[ $sha -eq 1 ]]; then s=$(sha1sum "$f" | cut -d' ' -f1); else s="(sha1 skipped)"; fi
    printf '%s\t%s\t%s\n' "$s" "$(stat -c %s "$f")" "$f"
    if [[ ${f,,} == *.gdi ]]; then
      while read -r t; do
        if [[ $sha -eq 1 ]]; then s=$(sha1sum "$t" | cut -d' ' -f1); fi
        printf '%s\t%s\t  track %s\n' "$s" "$(stat -c %s "$t")" "$t"
      done < <(gdi_tracks "$f")
    fi
  done
}

if [[ $dry -eq 1 ]]; then
  echo "== dry run: nothing is written =="
  echo "-- files that would be archived (${#files[@]}):"
  for e in "${files[@]}"; do
    src=${e#*$'\t'}; dst=${e%%$'\t'*}
    flag=""; case "$dst" in share/data/*) flag="  [BIOS / proprietary]";; share/vmu_save_*|share/*.state*) flag="  [personal save]";; esac
    printf '  %-45s %8s  <- %s%s\n' "$dst" "$(stat -c %s "$src")" "$src" "$flag"
  done
  echo "-- disc images found (archived only with --with-images, proprietary):"
  image_report | sed 's/^/  /'
  echo "-- build info:"; build_info | sed 's/^/  /'
  if [[ -f $CFG_DIR/emu.cfg ]]; then
    echo "-- emu.cfg settings that matter on the new machine:"
    grep -E '^(Debug\.GDB[A-Za-z]*|Dreamcast\.ContentPath|Dreamcast\.VMUPath|PerGameVmu|UsePhysicalVmuMemory|Dynarec\.Enabled|Enable|DNS|EmulateBBA) *=' \
      "$CFG_DIR/emu.cfg" | sed 's/^/  /'
  fi
  exit 0
fi

# --- write the archive ---------------------------------------------------------------------------
out_abs=$(realpath -m "$out")
if top=$(git -C "$(dirname "$out_abs")" rev-parse --show-toplevel 2>/dev/null); then
  echo "refusing: $out_abs is inside the git work tree $top (proprietary / personal data)" >&2; exit 1
fi
case "$out_abs" in "$REPO"/*) echo "refusing: output inside the repository" >&2; exit 1;; esac
if pgrep -x flycast >/dev/null; then
  echo "warning: Flycast is running; emu.cfg and VMU files are rewritten when it exits" >&2
fi

stage=$(mktemp -d "${TMPDIR:-/tmp}/flycast-export.XXXXXX")
trap 'rm -rf -- "$stage"' EXIT
root="$stage/flycast-setup"
mkdir -p "$root"
for e in "${files[@]}"; do
  src=${e#*$'\t'}; dst=${e%%$'\t'*}
  mkdir -p "$root/$(dirname "$dst")"; cp -p -- "$src" "$root/$dst"
done
if [[ $images -eq 1 ]]; then
  for f in "${image_files[@]}"; do
    d="images/$(basename "$(dirname "$f")")"   # one directory per source directory
    mkdir -p "$root/$d"; cp -p -- "$f" "$root/$d/"
    if [[ ${f,,} == *.gdi ]]; then
      while read -r t; do cp -p -- "$t" "$root/$d/"; done < <(gdi_tracks "$f")
    fi
  done
fi
build_info > "$root/BUILD-INFO.txt"
if [[ -d $FLYCAST_SRC/.git ]]; then git -C "$FLYCAST_SRC" diff > "$root/flycast-local.patch"; fi
image_report > "$root/IMAGES.txt"
(cd "$root" && find . -type f ! -name MANIFEST.sha1 -print0 | sort -z | xargs -0 sha1sum > MANIFEST.sha1)
mkdir -p "$(dirname "$out_abs")"
tar -C "$stage" -czf "$out_abs" flycast-setup
chmod 600 "$out_abs"
echo "archive: $out_abs ($(stat -c %s "$out_abs") bytes, ${#files[@]} files$([[ $images -eq 1 ]] && echo ", ${#image_files[@]} images"))"
echo "contains personal saves$([[ $images -eq 1 ]] && echo ' and proprietary disc images'): keep it private."
