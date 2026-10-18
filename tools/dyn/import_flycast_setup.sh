#!/usr/bin/env bash
# Install on this machine a Flycast setup made by export_flycast_setup.sh (docs/66-flycast-setup.md).
#
#   tools/dyn/import_flycast_setup.sh --dry-run ARCHIVE.tar.gz          # check + show, change nothing
#   tools/dyn/import_flycast_setup.sh ARCHIVE.tar.gz
#   tools/dyn/import_flycast_setup.sh --content-path ~/games/pso --images-to ~/games/pso ARCHIVE.tar.gz
#   tools/dyn/import_flycast_setup.sh --offline ARCHIVE.tar.gz          # network Enable = no
#
# Steps: verify MANIFEST.sha1; refuse while Flycast runs (it rewrites emu.cfg and the VMUs when it
# exits); back up the existing ~/.config/flycast and ~/.local/share/flycast to *.bak-YYYYmmdd-HHMMSS;
# copy config/ and share/; optionally rewrite Dreamcast.ContentPath, copy images/ and turn the
# network off; force Debug.GDBEnabled = yes, Debug.GDBPort = 3263.
set -euo pipefail

CFG_DIR=${XDG_CONFIG_HOME:-$HOME/.config}/flycast
DATA_DIR=${XDG_DATA_HOME:-$HOME/.local/share}/flycast
dry=0; content=""; images_to=""; offline=0; archive=""
while [[ $# -gt 0 ]]; do
  case "$1" in
    --dry-run|-n) dry=1 ;;
    --content-path) content=$2; shift ;;
    --images-to) images_to=$2; shift ;;
    --offline) offline=1 ;;
    -h|--help) sed -n '2,14p' "$0"; exit 0 ;;
    -*) echo "unknown option $1" >&2; exit 2 ;;
    *) archive=$1 ;;
  esac
  shift
done
[[ -n $archive && -f $archive ]] || { echo "usage: $0 [--dry-run] [--content-path DIR] [--images-to DIR] [--offline] ARCHIVE.tar.gz" >&2; exit 2; }

stage=$(mktemp -d "${TMPDIR:-/tmp}/flycast-import.XXXXXX")
trap 'rm -rf -- "$stage"' EXIT
tar -C "$stage" -xzf "$archive"
root="$stage/flycast-setup"
[[ -f $root/MANIFEST.sha1 ]] || { echo "not an export_flycast_setup.sh archive (no MANIFEST.sha1)" >&2; exit 1; }
(cd "$root" && sha1sum --quiet -c MANIFEST.sha1) || { echo "MANIFEST.sha1 mismatch: archive damaged" >&2; exit 1; }
echo "manifest OK ($(wc -l < "$root/MANIFEST.sha1") files)"
echo "--- BUILD-INFO.txt (source machine)"; sed 's/^/  /' "$root/BUILD-INFO.txt"
echo "--- IMAGES.txt (source machine)"; sed 's/^/  /' "$root/IMAGES.txt"
echo "--- would install:"
[[ -d $root/config ]] && (cd "$root/config" && find . -type f | sort | sed "s|^\.|  $CFG_DIR|")
[[ -d $root/share ]] && (cd "$root/share" && find . -type f | sort | sed "s|^\.|  $DATA_DIR|")
[[ -d $root/images && -n $images_to ]] && (cd "$root/images" && find . -type f | sort | sed "s|^\.|  $images_to|")
[[ -d $root/images && -z $images_to ]] && echo "  (images/ present in the archive: use --images-to DIR to copy them)"

if [[ $dry -eq 1 ]]; then echo "== dry run: nothing changed =="; exit 0; fi
if pgrep -x flycast >/dev/null; then echo "Flycast is running: close it first" >&2; exit 1; fi

stamp=$(date +%Y%m%d-%H%M%S)
for d in "$CFG_DIR" "$DATA_DIR"; do
  if [[ -d $d ]]; then cp -a -- "$d" "$d.bak-$stamp"; echo "backup: $d.bak-$stamp"; fi
  mkdir -p "$d"
done
[[ -d $root/config ]] && cp -a "$root/config/." "$CFG_DIR/"
[[ -d $root/share ]] && cp -a "$root/share/." "$DATA_DIR/"
if [[ -n $images_to && -d $root/images ]]; then
  mkdir -p "$images_to"; cp -a "$root/images/." "$images_to/"
fi

cfg="$CFG_DIR/emu.cfg"
if [[ -f $cfg ]]; then
  setkey() {   # setkey KEY VALUE: replace the first "KEY = ..." line of emu.cfg
    if awk -v k="$1" 'index($0, k) == 1 && substr($0, length(k) + 1) ~ /^ *=/ { f = 1 } END { exit !f }' "$cfg"; then
      awk -v k="$1" -v v="$2" '!done && index($0, k) == 1 && substr($0, length(k) + 1) ~ /^ *=/ { print k " = " v; done = 1; next } { print }' \
        "$cfg" > "$cfg.tmp" && mv -- "$cfg.tmp" "$cfg"
    else
      echo "warning: $1 not in emu.cfg; set it in Settings" >&2
    fi
  }
  setkey Debug.GDBEnabled yes
  setkey Debug.GDBPort 3263
  [[ -n $content ]] && setkey Dreamcast.ContentPath "$content"
  [[ $offline -eq 1 ]] && setkey Enable no
  echo "--- emu.cfg now:"
  grep -E '^(Debug\.GDB[A-Za-z]*|Dreamcast\.ContentPath|PerGameVmu|Enable|DNS) *=' "$cfg" | sed 's/^/  /'
fi
echo "done. Check with: python3 tools/dyn/vmu_convert.py --check $DATA_DIR/vmu_save_A1.bin"
