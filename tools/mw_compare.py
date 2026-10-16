#!/usr/bin/env python3
"""Compile a C/C++ file with mwshc and compare functions to the baserom.

Every function to check is tagged in the source with a comment giving its
address and a substring of its (mangled) symbol name:
                // @addr 8C0E7640 get_count
The tool compiles the file (tools/mwshc.sh, flags of the PAL project, see
docs/11-mwshc-verification.md). mwshc emits one .text section per function, so
each function's bytes are its own section (code + literal pool + padding).
Bytes covered by relocations (call targets, global addresses: unknown before
linking) are masked; everything else must equal build/baserom.bin at the
tagged address.

Exit status 0 if every tagged function matches.

Usage: python3 tools/mw_compare.py FILE.c|FILE.cpp [extra mwshc flags...]
Requires: wibo + mwshc (outside the repo, see tools/mwshc.sh), sh-elf-binutils.
"""

import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
B = 0x8C000000
FLAGS = ["-proc", "SH4", "-endian", "little", "-mw_fp", "hardware", "-Cpp_exceptions", "off", "-O2"]


def run(cmd):
    return subprocess.run(cmd, check=True, capture_output=True, text=True).stdout


def parse_object(obj):
    raw = obj.read_bytes()
    sections = {}  # index -> dict(type, off, size, info)
    for line in run(["sh-elf-readelf", "-SW", str(obj)]).splitlines():
        m = re.match(r"\s*\[\s*(\d+)\]\s+(\S+)\s+(\S+)\s+[0-9a-f]+\s+([0-9a-f]+)\s+([0-9a-f]+)"
                     r"\s+[0-9a-f]+\s+\S*\s+\d+\s+(\d+)", line)
        if m:
            sections[int(m.group(1))] = dict(type=m.group(3), off=int(m.group(4), 16),
                                             size=int(m.group(5), 16), info=int(m.group(6)))
    masked = {i: set() for i in sections}
    # readelf -r prints the relocation tables in section-index order; the Inf
    # column of each RELA section is the index of the section it patches.
    rela_order = [i for i, s in sorted(sections.items()) if s["type"] == "RELA"]
    blocks = run(["sh-elf-readelf", "-rW", str(obj)]).split("Relocation section")[1:]
    for idx, block in zip(rela_order, blocks):
        for line in block.splitlines():
            m = re.match(r"^([0-9a-f]{8})\s+[0-9a-f]{8}\s+\S+", line)
            if m:
                o = int(m.group(1), 16)
                masked[sections[idx]["info"]].update(range(o, o + 4))
    funcs = {}  # symbol -> (bytes, masked offsets)
    for line in run(["sh-elf-readelf", "-sW", str(obj)]).splitlines():
        p = line.split()
        if len(p) >= 8 and p[3] == "FUNC" and p[6].isdigit():
            sec_idx = int(p[6])
            sec = sections[sec_idx]
            start = int(p[1], 16)
            data = raw[sec["off"] + start: sec["off"] + sec["size"]]
            funcs[p[7]] = (data, {o - start for o in masked[sec_idx] if o >= start})
    return funcs


def main():
    src = Path(sys.argv[1]).resolve()
    extra = sys.argv[2:]
    tags = [(int(m.group(1), 16), m.group(2))
            for m in re.finditer(r"//\s*@addr\s+([0-9A-Fa-f]{8})\s+(\S+)", src.read_text())]
    lang = ["-lang", "c++"] if src.suffix in (".cpp", ".cc") else []
    rom = (ROOT / "build" / "baserom.bin").read_bytes()
    with tempfile.TemporaryDirectory() as tmp:
        # mwshc parses an argument starting with "/" as an option (Windows-style):
        # copy the source next to the object and pass relative names only.
        name = "in" + src.suffix
        (Path(tmp) / name).write_bytes(src.read_bytes())
        r = subprocess.run([str(ROOT / "tools" / "mwshc.sh"), *FLAGS, *lang, *extra, "-o", "out.o", name],
                           capture_output=True, text=True, cwd=tmp)
        obj = Path(tmp) / "out.o"
        if r.returncode or not obj.exists():
            sys.exit(f"mwshc failed:\n{r.stdout}{r.stderr}")
        funcs = parse_object(obj)
    ok = 0
    for addr, want in tags:
        found = [n for n in funcs if want in n]
        if len(found) != 1:
            sys.exit(f"tag {addr:08X} {want}: matching symbols {found} among {sorted(funcs)}")
        data, mask = funcs[found[0]]
        ref = rom[addr - B: addr - B + len(data)]
        diff = [i for i in range(len(data)) if i not in mask and data[i] != ref[i]]
        status = "MATCH" if not diff else f"DIFF at +{diff[0]:#x} ({len(diff)} bytes)"
        ok += not diff
        print(f"{addr:08X} {found[0]:40} {len(data):4} bytes ({len(mask)} masked by relocs)  {status}")
    print(f"{ok}/{len(tags)} functions match")
    sys.exit(0 if ok == len(tags) else 1)


if __name__ == "__main__":
    main()
