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

Optional annotations in the source (docs/14-proofs.md):
  // @flags -O4 ...            extra mwshc flags, appended after the default ones
  // @library LIB member.o     do not compile: compare the members of the Metrowerks
                               runtime library LIB (default directory
                               $MW_RUNTIME_DIR, else ../misc/codewarrior-dc/Runtime_DC)

Exit status: 0 if every tagged function matches, 1 if one differs, 2 if the
check could not run (compiler/library missing, compile error, unknown tag).

Usage: python3 tools/mw_compare.py [--diff] FILE.c|FILE.cpp [extra mwshc flags...]
  --diff  print the compiled and reference disassembly of each mismatching function
          ("*" marks differing words; relocated literals show as zeros on the left)
Requires: wibo + mwshc (outside the repo, see tools/mwshc.sh); sh-elf-objdump for --diff.
"""

import os
import re
import struct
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
    """Return {symbol: (bytes, masked offsets)} for every FUNC symbol of an ELF32 SH object.

    Parsed with struct (no readelf text parsing: an empty Flg column in `readelf -S`
    shifted the Inf column, so relocations were never masked before 2026-10-16)."""
    raw = obj.read_bytes()
    assert raw[:4] == b"\x7fELF" and raw[4] == 1 and raw[5] == 1, "ELF32 little-endian expected"
    shoff, = struct.unpack_from("<I", raw, 0x20)
    shentsize, shnum = struct.unpack_from("<HH", raw, 0x2E)
    sections = []
    for i in range(shnum):
        (_name, typ, flags, _addr, off, size, link, info, _align, entsize
         ) = struct.unpack_from("<IIIIIIIIII", raw, shoff + i * shentsize)
        sections.append(dict(type=typ, flags=flags, off=off, size=size, link=link, info=info,
                             entsize=entsize))
    masked = {i: set() for i in range(shnum)}
    for s in sections:
        if s["type"] in (4, 9):  # SHT_RELA, SHT_REL: patch section s["info"]
            for k in range(s["size"] // s["entsize"]):
                o, = struct.unpack_from("<I", raw, s["off"] + k * s["entsize"])
                masked[s["info"]].update(range(o, o + 4))
    syms = []  # (section index, value, name)
    for s in sections:
        if s["type"] != 2:  # SHT_SYMTAB
            continue
        strtab = sections[s["link"]]
        for k in range(s["size"] // 16):
            st_name, value, _size, st_info, _other, shndx = struct.unpack_from(
                "<IIIBBH", raw, s["off"] + k * 16)
            typ, bind = st_info & 0xF, st_info >> 4
            if not 0 < shndx < shnum:
                continue
            # STT_FUNC; or a global STT_NOTYPE label in an executable section
            # (hand-written assembly of the runtime library, e.g. __l_divs)
            if not (typ == 2 or (typ == 0 and bind == 1 and sections[shndx]["flags"] & 4)):
                continue
            n0 = strtab["off"] + st_name
            syms.append((shndx, value, raw[n0:raw.index(b"\0", n0)].decode()))
    funcs = {}  # symbol -> (bytes, masked offsets)
    for shndx, value, name in syms:
        sec = sections[shndx]
        # mwshc emits one .text section per function: the function's bytes run from
        # its symbol to the end of its section (code + literal pool + padding), or to
        # the next symbol of the same section (several functions per section).
        end = min([v for i, v, _ in syms if i == shndx and v > value] + [sec["size"]])
        data = raw[sec["off"] + value: sec["off"] + end]
        funcs[name] = (data, {o - value for o in masked[shndx] if value <= o < end})
    return funcs


def disasm(data, vma):
    with tempfile.NamedTemporaryFile(suffix=".bin") as f:
        f.write(data)
        f.flush()
        out = run(["sh-elf-objdump", "-D", "-b", "binary", "-m", "sh4", "-EL",
                   f"--adjust-vma={vma:#x}", f.name])
    return [l for l in out.splitlines() if re.match(r"^\s*[0-9a-f]+:", l)]


def fail(msg):
    print(msg, file=sys.stderr)
    sys.exit(2)


def compile_source(src, extra, tmp):
    text = src.read_text()
    flags = [f for m in re.finditer(r"//\s*@flags\s+(.+)", text) for f in m.group(1).split()]
    lang = ["-lang", "c++"] if src.suffix in (".cpp", ".cc") else []
    # mwshc parses an argument starting with "/" as an option (Windows-style):
    # copy the source next to the object and pass relative names only.
    name = "in" + src.suffix
    (Path(tmp) / name).write_bytes(src.read_bytes())
    cmd = [str(ROOT / "tools" / "mwshc.sh"), *FLAGS, *flags, *lang, *extra, "-o", "out.o", name]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, cwd=tmp)
    except OSError as e:
        fail(f"cannot run mwshc: {e}")
    obj = Path(tmp) / "out.o"
    if r.returncode or not obj.exists():
        fail(f"mwshc failed:\n{r.stdout}{r.stderr}")
    return parse_object(obj)


def ar_members(path):
    """Yield (name, data) for each member of a System V / GNU ar archive, in order."""
    raw = path.read_bytes()
    if raw[:8] != b"!<arch>\n":
        fail(f"not an ar archive: {path}")
    pos = 8
    while pos + 60 <= len(raw):
        name = raw[pos:pos + 16].decode("latin-1").rstrip()
        size = int(raw[pos + 48:pos + 58].decode().strip())
        data = raw[pos + 60:pos + 60 + size]
        pos += 60 + size + (size & 1)
        if name in ("/", "//", "/SYM64/"):  # symbol and long-name tables
            continue
        yield name.rstrip("/"), data


def library_members(libs, tmp):
    """Functions of the named members ('name', or 'name#N' for the N-th member of that
    name: MSLRuntimeDC.LIB truncates names to 16 characters and has duplicates).
    Keys: 'member:symbol', and 'symbol' for the first member that defines it."""
    funcs = {}
    lib_dir = Path(os.environ.get("MW_RUNTIME_DIR",
                                  ROOT.parent / "misc" / "codewarrior-dc" / "Runtime_DC"))
    for lib, member in libs:
        path = lib_dir / lib
        if not path.exists():
            fail(f"runtime library not found: {path} (set MW_RUNTIME_DIR)")
        want, _, nth = member.partition("#")
        found = [d for n, d in ar_members(path) if n == want]
        k = int(nth or 1)
        if len(found) < k:
            fail(f"member {member} not found in {path}")
        obj = Path(tmp) / f"member{len(funcs)}.o"
        obj.write_bytes(found[k - 1])
        for name, value in parse_object(obj).items():
            # "member:symbol" is always available (some symbols, e.g. the destructor
            # of std::exception, exist in several members with different code)
            funcs[f"{member}:{name}"] = value
            funcs.setdefault(name, value)
    return funcs


def main():
    args = sys.argv[1:]
    show = "--diff" in args  # print both disassemblies of every mismatching function
    args = [a for a in args if a != "--diff"]
    if not args:
        fail(__doc__)
    src = Path(args[0]).resolve()
    extra = args[1:]
    if not src.is_file():
        fail(f"no such file: {src}")
    rom_path = ROOT / "build" / "baserom.bin"
    if not rom_path.is_file():
        fail(f"missing {rom_path} (run tools/rebuild.sh)")
    text = src.read_text()
    tags = [(int(m.group(1), 16), m.group(2))
            for m in re.finditer(r"//\s*@addr\s+([0-9A-Fa-f]{8})\s+(\S+)", text)]
    libs = re.findall(r"//\s*@library\s+(\S+)\s+(\S+)", text)
    rom = rom_path.read_bytes()
    with tempfile.TemporaryDirectory() as tmp:
        funcs = library_members(libs, tmp) if libs else compile_source(src, extra, tmp)
    ok = 0
    for addr, want in tags:
        # exact symbol name first, else a unique substring of it
        found = [want] if want in funcs else [n for n in funcs if want in n]
        if len(found) != 1:
            fail(f"tag {addr:08X} {want}: matching symbols {found} among {sorted(funcs)}")
        data, mask = funcs[found[0]]
        ref = rom[addr - B: addr - B + len(data)]
        diff = [i for i in range(len(data)) if i not in mask and data[i] != ref[i]]
        status = "MATCH" if not diff else f"DIFF at +{diff[0]:#x} ({len(diff)} bytes)"
        ok += not diff
        print(f"{addr:08X} {found[0]:40} {len(data):4} bytes ({len(mask)} masked by relocs)  {status}")
        if diff and show:
            mine, theirs = disasm(data, addr), disasm(ref, addr)
            for i in range(max(len(mine), len(theirs))):
                a = mine[i] if i < len(mine) else ""
                b = theirs[i] if i < len(theirs) else ""
                mark = " " if a.split("\t")[1:2] == b.split("\t")[1:2] else "*"
                print(f"  {mark} {a.expandtabs(8)[:64]:64} | {b.expandtabs(8)[10:]}")
    print(f"{ok}/{len(tags)} functions match")
    sys.exit(0 if ok == len(tags) else 1)


if __name__ == "__main__":
    main()
