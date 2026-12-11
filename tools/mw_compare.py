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
  #include "include/x.h"      shared declarations of tests/mwshc/include/ (copied
                               next to the source before compiling)
  // @sym ADDR name            address of an external symbol (callee, global), in the
                               source or in an included header: a relocation against
                               it is checked against the image instead of masked
  // @compiler r3              compile with the second build of mwshc 2.4 (CodeWarrior for
                               Dreamcast R3, May 12 2000, docs/50-toolchain-search.md),
                               directory $MWSHC_R3_DIR (default
                               tools/external/dc-gcc-cw/x/CodeWarrior/SDK2.00/Tools/Command_Line_Tools);
                               "@compiler mars" (or no annotation) keeps the default build
                               (Engineering Build of March 21 2000, $MWSHC_DIR); docs/49
  // @compiler r3ide           compile with the IDE compiler plug-in of CodeWarrior for
                               Dreamcast R3 ("MW C-C++ SH.dll", June 2 2000), through the
                               plug-in host tools/cw_plugin_host/ (docs/50): plug-in
                               $MWSHC_R3IDE_PLUGIN (default tools/external/dc-gcc-cw/x/CodeWarrior/
                               SDK2.00/bin/plugins/Compiler/MW C-C++ SH.dll), host
                               build/cw_plugin_host/ (make -C tools/cw_plugin_host).
                               A global $MWSHC_PLUGIN (tools/mwshc.sh) overrides every
                               annotation
  // @compiler shc-5.1r13      compile with Hitachi SHC 5.1r13 (or another version of
                               tools/external/shc/shc-vVERSION/bin, e.g. shc-5.0r31) through
                               tools/shc.sh; flags "-cpu=sh4 -endian=little" then @flags (phase 82,
                               docs/185-units-79-lot1.md). The object listing (-show=object) is
                               compared: a function runs from its label to the next one of its
                               section (literal pool included); "#pragma section NAME" gives one
                               section, hence one pool, per object file of the original library.
                               Relocations ("_name" in the pool) are checked against @addr tags
                               (C names) and @sym entries, those to labels of the same section
                               against the function's address, the others (strings, other
                               sections) are masked
  // @library LIB member.o     do not compile: compare the members of the Metrowerks
                               runtime library LIB (default directory
                               $MW_RUNTIME_DIR, else tools/external/codewarrior-dc/Runtime_DC)
  // @library katana:PATH m.o  phase 122 (docs/226-near-3-lot5.md): a library of the Katana SDK,
                               PATH relative to $KATANA_SDK_DIR (default
                               tools/external/katana-sdk-r10.1), e.g. katana:Gnu/libsh4nlfzn.a
                               (C library of SHC, ELF members). Relocations to the same section
                               are checked against the function's address; a relocation "_x"
                               also matches "// @sym ADDR x" (SHC C name, one "_" less).
                               Phase 123 (docs/227-near-4-lot6.md): PATH may be a plain object
                               (katana:Gnu/strt2.obj strt2.obj); a named R_SH_DIR32 adds the word
                               in place to its addend (GNU as for SH: "_CMD_BUF+2")
  // @library katana:VERSION:PATH m.o  phase 126 (docs/230-near-7-lot5.md): another release of
                               the Katana SDK (e.g. katana:r11b:Gnu/libninja.a), PATH relative to
                               $KATANA_SDK_DIR_<VERSION> (e.g. KATANA_SDK_DIR_R11B; default
                               tools/external/katana-sdk-<version>)
  // @library netsdk104:LIB module  phase 129 (docs/233-near-10-lot5.md): a Hitachi SYSROF
                               library of the network kit NETSDK104 (1999), read by
                               tools/sysrof.py; LIB (e.g. TCP.LIB) in $NETSDK104_DIR (default
                               tools/external/netsdk104), else in its subdirectory
                               iso/NETWOR~1/SHINOBI/LIB; module: name of the library directory
                               (e.g. os). Relocations as for katana: (same section checked,
                               externals by @sym, other sections masked)
  // @addr ADDR sym[0xS:0xE]  phase 124 (docs/228-near-5-lot6.md): a slice of a function: bytes S
                               to E (hexadecimal offsets from the symbol) of the member function
                               sym, compared at ADDR (sym itself is at ADDR - S). For a member of
                               the Katana SDK whose symbol also covers static functions without a
                               symbol (other starts of symbols/functions.csv): each start is
                               proved by its own slice, from it to the next start, so that the
                               proved extent (printed size E - S) cuts no start. All the slices
                               of a symbol must agree on its address. Relocations inside the
                               slice only; "@rel" ones are resolved against the symbol's address
  // @addr ADDR @head:sym[0xS:0xE]  phase 128 (docs/232-near-9-lot5.md): a slice of the static
                               code that precedes sym, the first symbol of its section in a Katana
                               SDK member (bytes 0 to the offset of sym; stripped static functions).
                               Excluded from the lookup by substring

Exit status: 0 if every tagged function matches, 1 if one differs, 2 if the
check could not run (compiler/library missing, compile error, unknown tag).

Usage: python3 tools/mw_compare.py [--diff] FILE.c|FILE.cpp [extra mwshc flags...]
  --diff  print, for each mismatching function, one line per halfword aligned by address
          (phase 126): address, image bytes, compiled bytes (".." masked by a relocation),
          mark ("*" differs, "r" masked), image instruction | compiled instruction
Requires: wibo + mwshc (outside the repo, see tools/mwshc.sh); sh-elf-objdump for --diff.
"""

import os
import re
import shutil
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


def parse_object(obj, local_relocs=False, data_labels=False):
    """Return {symbol: (bytes, masked offsets, relocations)} for every FUNC symbol of an
    ELF32 SH object; a relocation is (offset in the function, symbol, type, addend).
    local_relocs (libraries of the Katana SDK, phase 122): a relocation against a section
    symbol or a local label of the patched section becomes "@rel:<target - function>", its
    addend the RELA addend plus the word in place (GNU as for SH keeps the addend in place),
    so that it is checked against the function's address instead of masked.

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
    def symname(symtab, k):
        st = sections[symtab]
        st_name, = struct.unpack_from("<I", raw, st["off"] + k * 16)
        n0 = sections[st["link"]]["off"] + st_name
        return raw[n0:raw.index(b"\0", n0)].decode()

    masked = {i: set() for i in range(shnum)}
    relocs = {i: [] for i in range(shnum)}  # section -> [(offset, symbol, type, addend)]
    for s in sections:
        if s["type"] in (4, 9):  # SHT_RELA, SHT_REL: patch section s["info"]
            for k in range(s["size"] // s["entsize"]):
                o, r_info = struct.unpack_from("<II", raw, s["off"] + k * s["entsize"])
                addend = struct.unpack_from("<i", raw, s["off"] + k * s["entsize"] + 8)[0] \
                    if s["type"] == 4 else 0
                masked[s["info"]].update(range(o, o + 4))
                name = symname(s["link"], r_info >> 8)
                if local_relocs:
                    st = sections[s["link"]]
                    _n, value, _sz, st_info, _ot, shndx = struct.unpack_from(
                        "<IIIBBH", raw, st["off"] + (r_info >> 8) * 16)
                    if shndx == s["info"] and (st_info & 0xF == 3 or st_info >> 4 == 0):
                        tgt = sections[shndx]
                        inplace, = struct.unpack_from("<i", raw, tgt["off"] + o)
                        name, addend = f"@sec:{value}", addend + inplace
                    elif r_info & 0xFF == 1 and sections[s["info"]]["type"] != 8:
                        # phase 123 (docs/227-near-4-lot6.md): a named R_SH_DIR32 keeps its addend
                        # in place too ("_CMD_BUF+2": RELA addend 0, word 2)
                        inplace, = struct.unpack_from("<i", raw, sections[s["info"]]["off"] + o)
                        addend += inplace
                relocs[s["info"]].append((o, name, r_info & 0xFF, addend))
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
    funcs = {}  # symbol -> (bytes, masked offsets, relocations relative to the symbol)
    for shndx, value, name in syms:
        sec = sections[shndx]
        # mwshc emits one .text section per function: the function's bytes run from
        # its symbol to the end of its section (code + literal pool + padding), or to
        # the next symbol of the same section (several functions per section).
        end = min([v for i, v, _ in syms if i == shndx and v > value] + [sec["size"]])
        data = raw[sec["off"] + value: sec["off"] + end]
        funcs[name] = (data, {o - value for o in masked[shndx] if value <= o < end},
                       [(o - value, f"@rel:{int(n[5:]) - value}" if n.startswith("@sec:") else n, t, a)
                        for o, n, t, a in relocs[shndx] if value <= o < end])
    if local_relocs:
        # phase 128 (docs/232-near-9-lot5.md): the static code before the first symbol of an
        # executable section of a Katana SDK member (static functions whose local symbols were
        # stripped) becomes the pseudo-function "@head:<first symbol>" (bytes 0 to the symbol)
        for shndx in sorted({i for i, _v, _n in syms}):
            sec = sections[shndx]
            value, first = min((v, n) for i, v, n in syms if i == shndx)
            if value > 0 and sec["flags"] & 4 and sec["type"] != 8:
                funcs[HEAD + first] = (raw[sec["off"]: sec["off"] + value],
                                       {o for o in masked[shndx] if o < value},
                                       [(o, f"@rel:{int(n[5:])}" if n.startswith("@sec:") else n, t, a)
                                        for o, n, t, a in relocs[shndx] if o < value])
    if local_relocs and data_labels:
        # phase 135 (docs/239-sdksrc-1-lot4.md): a global label of a non-executable PROGBITS section
        # of a Katana SDK object becomes the pseudo-function "@data:<label>" (from the label to the
        # next global label of the section, or its end). The startup strt1.obj puts the program
        # entry _START_SYS (code, literal pool, string) in its data section DSGLH. Only a tag that
        # names "@data:..." uses it (library_members only: not tools/sdk_library_proofs.py).
        dsyms = []
        for s in sections:
            if s["type"] != 2:
                continue
            strtab = sections[s["link"]]
            for k in range(s["size"] // 16):
                st_name, value, _size, st_info, _other, shndx = struct.unpack_from(
                    "<IIIBBH", raw, s["off"] + k * 16)
                if not 0 < shndx < shnum or st_info != 0x10:  # STB_GLOBAL, STT_NOTYPE
                    continue
                sec = sections[shndx]
                if sec["type"] != 1 or sec["flags"] & 4 or not sec["flags"] & 2:
                    continue
                n0 = strtab["off"] + st_name
                dsyms.append((shndx, value, raw[n0:raw.index(b"\0", n0)].decode()))
        for shndx, value, name in dsyms:
            sec = sections[shndx]
            end = min([v for i, v, _ in dsyms if i == shndx and v > value] + [sec["size"]])
            funcs[DATA + name] = (raw[sec["off"] + value: sec["off"] + end],
                                  {o - value for o in masked[shndx] if value <= o < end},
                                  [(o - value, f"@rel:{int(n[5:]) - value}" if n.startswith("@sec:") else n, t, a)
                                   for o, n, t, a in relocs[shndx] if value <= o < end])
    return funcs


HEAD = "@head:"   # pseudo-function of the static code before the first symbol (phase 128)
DATA = "@data:"   # pseudo-function of a global label of a data section (phase 135)


SHC_DATA = {".DATA.B": 1, ".DATA.W": 2, ".DATA.L": 4}


def parse_shc_listing(lis):
    """Return {C name: (bytes, masked offsets, relocations)} for every function of the
    program sections (P, or P<name> after "#pragma section <name>") of a SHC object listing
    (-listfile -show=object, phase 82, docs/185-units-79-lot1.md).

    SHC writes a SYSROF object (elfcnv only converts linked modules: "Unknown relocation
    type"); the listing gives the same bytes: an instruction is a 16-bit word, ".DATA.W/.L/.B"
    a little-endian value of its size, ".SDATA" its bytes, ".RES.W n" 2n zero bytes (the
    linker fills them with zeros, as the image does). A relocated word is shown "<00000000>":
    it becomes a relocation (offset, symbol, 1 = R_SH_DIR32, addend) on the operand of the
    ".DATA.L" ("_name", "L123" for a local label, "+k" for an addend). A relocation to a label
    of the same program section is named "@rel:<label offset - function offset>" (resolved
    against the function's @addr). A function runs from its label (comment "; function: NAME";
    a static function has a local label "L123") to the next function label of its section, or
    to the end of the section: the literal pool of a section is counted with its last function
    (one section per function with "#pragma section", as the libraries built one object per
    function)."""
    sect, data, masked, relocs, labels = None, {}, {}, {}, {}
    order = []  # (section, offset, C name) of the function labels
    for line in Path(lis).read_text(errors="replace").splitlines():
        sm = re.match(r"^([A-Z$][A-Za-z0-9_$]*)\s+(?:[0-9A-F]{8} |;)", line)
        if sm:  # first line of a section (with code, a label or a "; File" comment at -optimize=0)
            # the SCT column is 3 characters wide ("Pvs" for Pvs1 and Pvs2): each section
            # start gets its own key
            sect = f"{sm.group(1)}#{len(data)}"
            data[sect], masked[sect], relocs[sect] = bytearray(), set(), []
        m = re.match(r"^\S*\s+([0-9A-F]{8}) (\S*)\s*(.*)$", line)
        if not m or sect is None:
            continue
        off, code, rest = int(m.group(1), 16), m.group(2), m.group(3)
        if not code:  # a label line (no code)
            lm = re.match(r"(\S+):", rest)
            if lm:
                labels[lm.group(1)] = (sect, off)
                fm = re.search(r";\s*function:\s*(\S+)", rest)
                if fm and sect.startswith("P"):
                    order.append((sect, off, fm.group(1)))
            continue
        op = rest.split()
        buf = data[sect]
        if len(buf) < off:
            buf.extend(b"\0" * (off - len(buf)))
        del buf[off:]
        if op and op[0] in (".RES.B", ".RES.W", ".RES.L"):
            buf += b"\0" * ({"B": 1, "W": 2, "L": 4}[op[0][-1]] * int(op[1]))
        elif code.startswith("<"):
            buf += struct.pack("<I", int(code[1:-1], 16))
            target = op[1] if len(op) > 1 else "?"
            # "_sym", "L123", "_sym+4", "_sym+H'10" or "H'00003FFC+_sym" (constant first)
            name, addend = target, 0
            for term in re.findall(r"[+\-]?[^+\-]+", target):
                v = term.lstrip("+-")
                k = -1 if term.startswith("-") else 1
                if v.startswith("H'"):
                    addend += k * int(v[2:], 16)
                elif v.isdigit():
                    addend += k * int(v)
                else:
                    name = v
            masked[sect].update(range(off, off + 4))
            relocs[sect].append((off, name, 1, addend))
        elif op and op[0] in (".DATAB.B", ".DATAB.W", ".DATAB.L"):
            # ".DATAB.B 2,0": a block of COUNT copies of VALUE (padding of an initialised
            # structure, docs/45 P9.149, phase 85)
            size = {"B": 1, "W": 2, "L": 4}[op[0][-1]]
            cnt, val = [v.strip() for v in rest.split(None, 1)[1].split(";")[0].split(",")[:2]]
            num = lambda v: int(v[2:], 16) if v.startswith("H'") else int(v, 0)
            buf += (num(val) & ((1 << (8 * size)) - 1)).to_bytes(size, "little") * num(cnt)
        elif op and op[0] in SHC_DATA:
            # several values on one line (".DATA.L H'1,H'2,H'10000", ".DATA.B H'0D,H'0A,H'00"):
            # the CODE column is truncated, read the operand (phase 83)
            size = SHC_DATA[op[0]]
            operand = rest.split(None, 1)[1].split(";")[0].strip() if len(op) > 1 else ""
            vals = [v.strip() for v in operand.split(",") if v.strip()]
            if len(vals) > 1 or (vals and len(code) > 2 * size):
                for v in vals:
                    n = int(v[2:], 16) if v.startswith("H'") else int(v, 0)
                    buf += (n & ((1 << (8 * size)) - 1)).to_bytes(size, "little")
            else:
                buf += int(code, 16).to_bytes(size, "little")
        elif op and op[0] in (".SDATA", ".DATA"):
            buf += bytes.fromhex(code)
        else:  # an instruction: one 16-bit word
            if len(code) != 4:
                fail(f"SHC listing: unexpected code {code!r} in {line!r}")
            buf += int(code, 16).to_bytes(2, "little")
    funcs = {}
    order.sort()
    for k, (sec, off, name) in enumerate(order):
        p = bytes(data[sec])
        end = order[k + 1][1] if k + 1 < len(order) and order[k + 1][0] == sec else len(p)
        rels = []
        for o, n, t, a in relocs[sec]:
            if off <= o < end:
                if n in labels and labels[n][0] == sec:
                    n = f"@rel:{labels[n][1] - off}"
                rels.append((o - off, n, t, a))
        funcs[name] = (p[off:end], {o - off for o in masked[sec] if off <= o < end}, rels)
    return funcs


SLICE = re.compile(r"^(.+)\[0x([0-9A-Fa-f]+):0x([0-9A-Fa-f]+)\]$")


def parse_slice(token):
    """(symbol, start, end) of an @addr token "sym[0xS:0xE]" (phase 124), else (token, None, None)."""
    m = SLICE.match(token)
    if not m:
        return token, None, None
    return m.group(1), int(m.group(2), 16), int(m.group(3), 16)


def slice_func(func, s, e):
    """The bytes s..e of a function (data, masked offsets, relocations), offsets relative to s;
    a "@rel:k" relocation (relative to the symbol) becomes "@rel:(k - s)" (relative to the slice).
    A relocation is kept when its word lies inside the slice."""
    data, mask, rels = func
    if not 0 <= s < e <= len(data):
        return None
    return (data[s:e], {o - s for o in mask if s <= o < e},
            [(o - s, f"@rel:{int(n[5:]) - s}" if n.startswith("@rel:") else n, t, a)
             for o, n, t, a in rels if s <= o and o + 4 <= e])


def disasm(data, vma):
    with tempfile.NamedTemporaryFile(suffix=".bin") as f:
        f.write(data)
        f.flush()
        out = run(["sh-elf-objdump", "-D", "-b", "binary", "-m", "sh4", "-EL",
                   f"--adjust-vma={vma:#x}", f.name])
    return [l for l in out.splitlines() if re.match(r"^\s*[0-9a-f]+:", l)]


def disasm_map(data, vma):
    """{address: instruction text} of every halfword (zeros included: objdump -z), for --diff."""
    with tempfile.NamedTemporaryFile(suffix=".bin") as f:
        f.write(data)
        f.flush()
        out = run(["sh-elf-objdump", "-D", "-z", "-b", "binary", "-m", "sh4", "-EL",
                   f"--adjust-vma={vma:#x}", f.name])
    res = {}
    for l in out.splitlines():
        m = re.match(r"^\s*([0-9a-f]+):\t(?:[0-9a-f]{2} ){2}\s*\t?(.*)$", l)
        if m:
            res[int(m.group(1), 16)] = re.sub(r"\s+", " ", m.group(2)).strip()
    return res


def aligned_diff(data, ref, addr, mask, diff, dis_mine=None, dis_ref=None):
    """Lines of the --diff table, aligned by address (phase 126, docs/230-near-7-lot6.md): one
    line per halfword: address, image bytes, compiled bytes ("..": masked by a relocation),
    mark ("*" differs, "r" masked, " " same), image instruction | compiled instruction. The
    address keys both sides, so a masked pool or a run of zeros cannot shift a column."""
    bad = set(diff)
    out = [f"  {'address':8}  {'image':5}  {'ours':5}  m  {'image':34}| ours"]  # bytes in memory order
    for i in range(0, len(data) - 1, 2):
        a = addr + i
        img = f"{ref[i]:02x} {ref[i + 1]:02x}" if i + 1 < len(ref) else "-- --"
        mine = " ".join(".." if j in mask else f"{data[j]:02x}" for j in (i, i + 1))
        mark = "*" if i in bad or i + 1 in bad else ("r" if i in mask or i + 1 in mask else " ")
        ti = (dis_ref or {}).get(a, "")
        tm = "(relocation)" if i in mask or i + 1 in mask else (dis_mine or {}).get(a, "")
        out.append(f"  {a:08X}  {img:5}  {mine:5}  {mark}  {ti[:34]:34}| {tm[:40]}")
    if len(data) % 2:
        i = len(data) - 1
        out.append(f"  {addr + i:08X}  {ref[i]:02x}     {data[i]:02x}     {'*' if i in bad else ' '}")
    return out


def fail(msg):
    print(msg, file=sys.stderr)
    sys.exit(2)


def include_dir(src):
    """Shared headers: tests/mwshc/include/, also for the unit sources of
    tests/mwshc/units/ (phase 7, docs/28-units.md); else the source's own include/."""
    own = src.parent / "include"
    if own.is_dir():
        return own
    return ROOT / "tests" / "mwshc" / "include"


def compiler_of(text):
    """'r3', 'r3ide' or 'mars' (default) from a '// @compiler NAME' annotation."""
    m = re.search(r"//\s*@compiler\s+(\S+)", text)
    name = m.group(1).lower() if m else "mars"
    if name not in ("r3", "r3ide", "mars") and not re.fullmatch(r"shc-v?\d\.\dr\d\d", name):
        fail(f"unknown @compiler {name} (r3, r3ide, mars or shc-VERSION, e.g. shc-5.1r13)")
    return name


SHC_FLAGS = ["-cpu=sh4", "-endian=little"]


def shc_dir(version):
    """Directory of SHC VERSION (tools/shc.sh: $SHC_ROOT/shc-vVERSION/bin)."""
    root = Path(os.environ.get("SHC_ROOT", ROOT / "tools" / "external" / "shc"))
    return root / f"shc-v{version.lstrip('v')}" / "bin"


def compile_shc(src, version, extra, tmp):
    """Phase 82: compile with Hitachi SHC VERSION (tools/shc.sh) and read the object listing
    (parse_shc_listing). The 5.0 versions reject "//" comments: full-line "//" comments (the
    annotations) become block comments in the copy that is compiled; a "//" after code is an
    error for them (write /* */). Default flags SHC_FLAGS, then "// @flags"."""
    text = src.read_text()
    flags = [f for m in re.finditer(r"//\s*@flags\s+(.+)", text) for f in m.group(1).split()]
    if not any((d / "shc.exe").is_file() or (d / "SHC.EXE").is_file() for d in [shc_dir(version)]):
        fail(f"@compiler shc-{version}: SHC not found in {shc_dir(version)} (set SHC_ROOT)")
    (Path(tmp) / "in.c").write_text(re.sub(r"^(\s*)//(.*)$", r"\1/*\2 */", text, flags=re.M))
    inc = include_dir(src)
    if inc.is_dir():
        shutil.copytree(inc, Path(tmp) / "include")
    cmd = [str(ROOT / "tools" / "shc.sh"), "-V", version, *SHC_FLAGS, *flags, *extra,
           "-listfile=out.lis", "-show=object", "-objectfile=out.obj", "in.c"]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, cwd=tmp)
    except OSError as e:
        fail(f"cannot run SHC: {e}")
    lis = Path(tmp) / "out.lis"
    if r.returncode or not (Path(tmp) / "out.obj").exists() or not lis.exists():
        fail(f"SHC failed:\n{r.stdout}{r.stderr}")
    return parse_shc_listing(lis)


def r3ide_plugin():
    d = os.environ.get("MWSHC_R3IDE_PLUGIN")
    return Path(d).resolve() if d else (
        ROOT / "tools" / "external" / "dc-gcc-cw" / "x" / "CodeWarrior" / "SDK2.00" / "bin" / "plugins"
        / "Compiler" / "MW C-C++ SH.dll")


def r3_dir():
    d = os.environ.get("MWSHC_R3_DIR")
    return Path(d).resolve() if d else (
        ROOT / "tools" / "external" / "dc-gcc-cw" / "x" / "CodeWarrior" / "SDK2.00" / "Tools" / "Command_Line_Tools")


def compile_source(src, extra, tmp):
    text = src.read_text()
    if compiler_of(text).startswith("shc-"):
        return compile_shc(src, compiler_of(text)[4:], extra, tmp)
    flags = [f for m in re.finditer(r"//\s*@flags\s+(.+)", text) for f in m.group(1).split()]
    lang = ["-lang", "c++"] if src.suffix in (".cpp", ".cc") else []
    # mwshc parses an argument starting with "/" as an option (Windows-style):
    # copy the source next to the object and pass relative names only.
    name = "in" + src.suffix
    (Path(tmp) / name).write_bytes(src.read_bytes())
    # Shared headers (tests/mwshc/include/*.h, `#include "include/x.h"`): copied next to
    # the source so that the relative include resolves inside the temporary directory.
    inc = include_dir(src)
    if inc.is_dir():
        shutil.copytree(inc, Path(tmp) / "include")
    cmd = [str(ROOT / "tools" / "mwshc.sh"), *FLAGS, *flags, *lang, *extra, "-o", "out.o", name]
    env = None
    if compiler_of(text) == "r3":  # phase 11 (docs/49): second build of mwshc 2.4
        r3 = r3_dir()
        if not (r3 / "mwshc.exe").is_file():
            fail(f"@compiler r3: mwshc R3 not found in {r3} (set MWSHC_R3_DIR)")
        env = dict(os.environ, MWSHC_DIR=str(r3))
    elif compiler_of(text) == "r3ide" and not os.environ.get("MWSHC_PLUGIN"):
        # phase 11 (docs/50): IDE plug-in of June 2 2000, through tools/cw_plugin_host/
        plug = r3ide_plugin()
        host = Path(os.environ.get("CW_HOST_DIR", ROOT / "build" / "cw_plugin_host")) / "cwhost.exe"
        if not plug.is_file():
            fail(f"@compiler r3ide: plug-in not found: {plug} (set MWSHC_R3IDE_PLUGIN)")
        if not host.is_file():
            fail(f"@compiler r3ide: plug-in host not built: {host} (make -C tools/cw_plugin_host)")
        env = dict(os.environ, MWSHC_PLUGIN=str(plug))
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, cwd=tmp, env=env)
    except OSError as e:
        fail(f"cannot run mwshc: {e}")
    obj = Path(tmp) / "out.o"
    if r.returncode or not obj.exists():
        fail(f"mwshc failed:\n{r.stdout}{r.stderr}")
    return parse_object(obj)


def ar_members(path):
    """Yield (name, data) for each member of a System V / GNU ar archive, in order.
    GNU long names ("/123": offset in the "//" table, phase 122) are resolved."""
    raw = path.read_bytes()
    if raw[:8] != b"!<arch>\n":
        fail(f"not an ar archive: {path}")
    pos, longnames = 8, b""
    while pos + 60 <= len(raw):
        name = raw[pos:pos + 16].decode("latin-1").rstrip()
        size = int(raw[pos + 48:pos + 58].decode().strip())
        data = raw[pos + 60:pos + 60 + size]
        pos += 60 + size + (size & 1)
        if name == "//":
            longnames = data
        if name in ("/", "//", "/SYM64/"):  # symbol and long-name tables
            continue
        if re.fullmatch(r"/\d+", name) and longnames:
            k = int(name[1:])
            name = longnames[k:longnames.index(b"\n", k)].decode("latin-1")
        yield name.rstrip("/"), data


KATANA_VERSION = re.compile(r"^(r[0-9][0-9a-z.]*):(.+)$")


def katana_split(lib):
    """("", PATH) for "katana:PATH" (R10.1), (VERSION, PATH) for "katana:VERSION:PATH" (phase 126,
    docs/230-near-7-lot5.md: another release of the Katana SDK, e.g. katana:r11b:Gnu/libninja.a)."""
    rest = lib[7:]
    m = KATANA_VERSION.match(rest)
    return (m.group(1), m.group(2)) if m else ("", rest)


def katana_dir_var(version):
    """Environment variable of the directory of a Katana SDK release: KATANA_SDK_DIR for R10.1,
    KATANA_SDK_DIR_<VERSION> (upper case, "." -> "_") for another one."""
    return "KATANA_SDK_DIR" + ("_" + version.upper().replace(".", "_") if version else "")


def katana_dir(version=""):
    """Directory of a Katana SDK release: $KATANA_SDK_DIR (default tools/external/katana-sdk-r10.1)
    or $KATANA_SDK_DIR_<VERSION> (default tools/external/katana-sdk-<version>)."""
    return Path(os.environ.get(katana_dir_var(version),
                               ROOT / "tools" / "external" / f"katana-sdk-{version or 'r10.1'}"))


NETSDK104_SUBDIR = Path("iso") / "NETWOR~1" / "SHINOBI" / "LIB"


def netsdk104_path(rel):
    """Path of a library of NETSDK104 (phase 129, docs/233-near-10-lot5.md): $NETSDK104_DIR/REL
    (default tools/external/netsdk104), else $NETSDK104_DIR/iso/NETWOR~1/SHINOBI/LIB/REL (the
    layout of the extracted disc)."""
    base = Path(os.environ.get("NETSDK104_DIR", ROOT / "tools" / "external" / "netsdk104"))
    return base / rel if (base / rel).exists() else base / NETSDK104_SUBDIR / rel


def library_path(lib):
    """Path of an @library: "katana:PATH" under $KATANA_SDK_DIR (phase 122), "katana:VERSION:PATH"
    under $KATANA_SDK_DIR_<VERSION> (phase 126), else a name of the Metrowerks runtime directory
    $MW_RUNTIME_DIR."""
    if lib.startswith("katana:"):
        version, rel = katana_split(lib)
        return katana_dir(version) / rel
    if lib.startswith("netsdk104:"):
        return netsdk104_path(lib[len("netsdk104:"):])
    return Path(os.environ.get("MW_RUNTIME_DIR",
                               ROOT / "tools" / "external" / "codewarrior-dc" / "Runtime_DC")) / lib


def library_members(libs, tmp):
    """Functions of the named members ('name', or 'name#N' for the N-th member of that
    name: MSLRuntimeDC.LIB truncates names to 16 characters and has duplicates).
    Keys: 'member:symbol', and 'symbol' for the first member that defines it."""
    funcs = {}
    for lib, member in libs:
        path = library_path(lib)
        if not path.exists():
            var = katana_dir_var(katana_split(lib)[0]) if lib.startswith("katana:") else "MW_RUNTIME_DIR"
            var = "NETSDK104_DIR" if lib.startswith("netsdk104:") else var  # phase 129
            fail(f"runtime library not found: {path} (set {var})")
        want, _, nth = member.partition("#")
        if lib.startswith("netsdk104:"):  # Hitachi SYSROF library (phase 129)
            sys.path.insert(0, str(ROOT / "tools"))
            import sysrof
            found = [d for n, d in sysrof.library_modules(path) if n == want]
            k = int(nth or 1)
            if len(found) < k:
                fail(f"module {member} not found in {path}")
            for name, value in sysrof.functions(sysrof.parse_module(found[k - 1])).items():
                funcs[f"{member}:{name}"] = value
                funcs.setdefault(name, value)
            continue
        if path.read_bytes()[:4] == b"\x7fELF":  # a plain object (Gnu/strt2.obj, phase 123): its own member
            found = [path.read_bytes()] if want == path.name else []
        else:
            found = [d for n, d in ar_members(path) if n == want]
        k = int(nth or 1)
        if len(found) < k:
            fail(f"member {member} not found in {path}")
        obj = Path(tmp) / f"member{len(funcs)}.o"
        obj.write_bytes(found[k - 1])
        for name, value in parse_object(obj, local_relocs=lib.startswith("katana:"),
                                        data_labels=lib.startswith("katana:")).items():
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
    # "@sym ADDR name" in the source or in its shared headers: address of an external
    # symbol (callee, global); relocations against it are checked instead of masked.
    sym_text, todo, seen = text, [text], set()
    while todo:  # shared headers, included directly or by another header
        for h in re.findall(r'#include\s+"(include/[^"]+)"', todo.pop()):
            hp = include_dir(src).parent / h
            if h not in seen and hp.is_file():
                seen.add(h)
                todo.append(hp.read_text())
                sym_text += todo[-1]
    known = [(int(m.group(1), 16), m.group(2))
             for m in re.finditer(r"//\s*@sym\s+([0-9A-Fa-f]{8})\s+(\S+)", sym_text)]
    rom = rom_path.read_bytes()
    with tempfile.TemporaryDirectory() as tmp:
        funcs = library_members(libs, tmp) if libs else compile_source(src, extra, tmp)
    is_shc = not libs and compiler_of(text).startswith("shc-")
    katana = any(lib.startswith("katana:") for lib, _m in libs)
    katana = katana or any(lib.startswith("netsdk104:") for lib, _m in libs)  # phase 129
    resolved = {}  # ELF symbol -> address, from the @addr tags
    for addr, token in tags:
        want, s, e = parse_slice(token)
        # exact symbol name first, else a unique substring of it
        found = [want] if want in funcs else [n for n in funcs if want in n and HEAD not in n and DATA not in n]
        if len(found) != 1:
            fail(f"tag {addr:08X} {want}: matching symbols {found} among {sorted(funcs)}")
        if s is not None:  # a slice (phase 124): the symbol is at addr - s
            if slice_func(funcs[found[0]], s, e) is None:
                fail(f"tag {addr:08X} {token}: slice outside {found[0]} ({len(funcs[found[0]][0])} bytes)")
            if resolved.get(found[0], addr - s) != addr - s:
                fail(f"tag {addr:08X} {token}: {found[0]} already at {resolved[found[0]]:08X}")
            addr -= s
        resolved[found[0]] = addr

    def sym_address(name):
        """Address of a relocation symbol: an @addr-tagged function of this file, or an
        @sym entry naming it: the exact ELF name, a C or global name ("obj_heap" matches
        _obj_heap and the mangled free function _obj_heap__F...), or "Class::method"
        (matches the Metrowerks mangling method__<len>Class...)."""
        if name in resolved:
            return resolved[name]
        bare = name[1:] if name.startswith("_") else name
        if is_shc and bare in resolved:  # SHC: C names ("f") against relocations ("_f")
            return resolved[bare]
        for addr, want in known:
            if "::" in want:
                cls, meth = want.rsplit("::", 1)
                if bare.startswith(f"{meth}__{len(cls)}{cls}"):
                    return addr
            elif want in (name, bare) or bare.startswith(want + "__F"):
                return addr
        return None

    ok = 0
    for addr, token in tags:
        want, s, e = parse_slice(token)
        found = [want] if want in funcs else [n for n in funcs if want in n and HEAD not in n and DATA not in n]
        data, mask, rels = funcs[found[0]] if s is None else slice_func(funcs[found[0]], s, e)
        if s is not None:
            found = [f"{found[0]}[0x{s:X}:0x{e:X}]"]
        ref = rom[addr - B: addr - B + len(data)]
        diff = [i for i in range(len(data)) if i not in mask and data[i] != ref[i]]
        checked = 0
        for off, name, typ, addend in rels:
            target = addr + int(name[5:]) if name.startswith("@rel:") else sym_address(name)
            if target is None and katana and name.startswith("_"):
                target = sym_address(name[1:])  # ELF "__errno" -> SHC relocation "_errno"
            if target is None or typ != 1:  # R_SH_DIR32 only
                continue
            checked += 1
            got, = struct.unpack_from("<I", ref, off)
            if got != (target + addend) & 0xFFFFFFFF:
                diff.extend(range(off, off + 4))
                print(f"  reloc +{off:#x} {name}: expected {target + addend:08X}, image has {got:08X}")
        diff.sort()
        status = "MATCH" if not diff else f"DIFF at +{diff[0]:#x} ({len(diff)} bytes)"
        ok += not diff
        print(f"{addr:08X} {found[0]:40} {len(data):4} bytes ({len(mask)} masked by relocs,"
              f" {checked}/{len(rels)} relocs checked)  {status}")
        if diff and show:
            # aligned by address (phase 126): a masked pool no longer shifts the image column
            for l in aligned_diff(data, ref, addr, mask, diff, disasm_map(data, addr), disasm_map(ref, addr)):
                print(l)
    print(f"{ok}/{len(tags)} functions match")
    sys.exit(0 if ok == len(tags) else 1)


if __name__ == "__main__":
    main()
