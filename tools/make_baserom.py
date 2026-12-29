#!/usr/bin/env python3
"""Build the reference image ("baserom") of PSO Ver.2 Dreamcast USA (2OEF).

The game executable is encrypted on disc (1ST_READ.BIN / 2_DP.BIN) and only
exists in clear in RAM after PSO's own loader has run. We therefore rebuild
the image from RAM dumps taken with Flycast + GDB (see docs/01-source-image.md).

Choice of the reference dump: `pso-ram.bin` is the only dump in which no
newserv client patch (ExpShare, NoWeaponDrop, ItemLossPrevention,
RaresInQuests, RareDropNotifications, NpcRevive, ...) is applied to the code.
This was established by `tools/diff_dumps.py`.

Output:
  build/baserom.bin   static image 0x8C000000 .. 0x8C5DDC20 (code + data + bss)
  build/baserom.sha1  (expected: 3a01797301cbcefdb5b7d4c03ed677c96fbacecb)

Usage: python3 tools/make_baserom.py [DUMP_DIR]
       (DUMP_DIR defaults to dumps/)
"""

import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAM_BASE = 0x8C000000
STATIC_END = 0x8C5DDC20  # heap base, from malloc9 globals at 0x8C578230..38
REFERENCE_DUMP = "pso-ram.bin"


def main():
    dump_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "dumps"
    if not (dump_dir / REFERENCE_DUMP).exists():
        sys.exit(f"{dump_dir / REFERENCE_DUMP} missing: RAM dumps are not distributed (README.md, « Fichiers à fournir »)")
    ram = (dump_dir / REFERENCE_DUMP).read_bytes()
    if len(ram) != 0x1000000:
        sys.exit(f"{REFERENCE_DUMP}: expected 16 MiB, got {len(ram)} bytes")
    image = ram[: STATIC_END - RAM_BASE]
    out = ROOT / "build"
    out.mkdir(exist_ok=True)
    (out / "baserom.bin").write_bytes(image)
    sha1 = hashlib.sha1(image).hexdigest()
    (out / "baserom.sha1").write_text(f"{sha1}  baserom.bin\n")
    print(f"build/baserom.bin: {len(image):#x} bytes, sha1 {sha1}")


if __name__ == "__main__":
    main()
