#!/usr/bin/env python3
"""Reader of Hitachi SH SYSROF objects and libraries (phase 129, docs/233-near-10-lot5.md).

SYSROF is the object format of Hitachi SHC 5 (not ELF). A library (librarian LBR2) holds
modules on 256-byte blocks. This reader only reads: it never runs anything from the file.
It extracts, for each module, its sections, symbols, data and relocations, and cuts the code
of each defined symbol of a code section (up to the next symbol or the end of the section),
with the words patched by relocations masked, as tools/mw_compare.py expects
({symbol: (bytes, masked offsets, relocations)}).

Records (byte 0: type, byte 1: total length, last byte: checksum, so that the sum of all the
bytes of the record is 0xFF). A record of type T & 0x7F with bit 7 clear is continued by the
next one (same layout; for 0C, 14 and 20 an entry may straddle two records); bit 7 set ends
the group.

  Library (block 0 onwards):
    E0  library header: two dates (12 digits), librarian name "P032LBR2-MW#"
    62/E2  module directory: per module date (12), first block (2), block count (2),
           name length (1), name
    64/E4  symbol directory: per symbol module number (2), name length (1), name
    EF  end of the directories
    a module starts on the block given by the module directory, a byte 0 pads to the next block
  Module:
    80  module start (fixed fields)
    84  unit header: flags, date (12), version "0200", name of the unit, "SH"
    86  tool: "C_SH" and its date
    88  section: attributes (1), address (4), size (4), alignment (4), kind (1: 0 code,
        0x10 data), 2 bytes, name length (1), name; numbered from 0 in their order
    8C/0C  external references: per symbol 0xC0, name length, name; numbered from 0
    94/14  external definitions: per symbol section (2), kind (1: 0 code, 0x20 data),
           value (4, offset in the section), name length (1), name
    9A  select section: section number (4); following data and relocations apply to it
    9C/1C  data: 0x80, offset (4), count (1), count bytes (little-endian SH code)
    A0/20  relocations: per entry 0x34 or 0x35, offset (4), 8 bytes "18 08 10 08 08 08 00 08",
           expression length L (1), expression (L - 1 bytes, reverse Polish), 0xFF.
           Tokens: 00 nn nn section nn (its address), 02 nn nn external nn,
           03 04 vvvvvvvv constant, 20 addition, 21 subtraction (SHC C library only). The patched word (4 bytes) keeps the addend
           in place (offset in the target section)
    FF  module end

Usage: python3 -I tools/sysrof.py LIB [MODULE]
  without MODULE: one line per module (sections, definitions);
  with MODULE: its sections, symbols, relocations and functions (sizes, no byte).
"""

import struct
import sys
from pathlib import Path

CODE = 0x00  # kind of a code section (record 88)
HEAD = "@head:"  # pseudo-function of the static code before the first symbol


def records(raw, pos=0, end=None, strict=False):
    """Yield (offset, type, body) for the records from pos; a byte 0 pads to the next block.
    strict: also check the checksum (pwnet.lib of the Katana SDK R10.1 has one wrong)."""
    end = len(raw) if end is None else end
    while pos < end:
        t = raw[pos]
        if t == 0:
            pos = (pos // 256 + 1) * 256
            continue
        n = raw[pos + 1]
        rec = raw[pos:pos + n]
        if n < 3 or pos + n > end:
            raise ValueError(f"bad SYSROF record at {pos:#x}")
        if sum(rec) & 0xFF != 0xFF and strict:  # a few records of the Katana SDK fail it
            raise ValueError(f"bad SYSROF checksum at {pos:#x}")
        yield pos, t, rec[2:-1]
        if t == 0xFF:  # module end
            return
        pos += n


def is_library(raw):
    return raw[:1] == b"\xE0"


def library_modules(path):
    """Yield (name, bytes) for each module of a SYSROF library (or the object itself)."""
    raw = Path(path).read_bytes()
    if not is_library(raw):
        yield Path(path).stem, raw
        return
    entries = []
    for _pos, t, body in records(raw):
        if t & 0x7F == 0x62:
            i = 0
            while i < len(body):
                block, = struct.unpack_from(">H", body, i + 12)
                n = body[i + 16]
                entries.append((body[i + 17:i + 17 + n].decode("latin-1"), block))
                i += 17 + n
        if t == 0xEF:
            break
    for name, block in entries:
        start = block * 256
        stop = start
        for pos, t, _b in records(raw, start):
            stop = pos + raw[pos + 1]
        yield name, raw[start:stop]


def parse_expr(expr):
    """Tokens of a relocation expression: [("sec", n) | ("ext", n) | ("const", v) | ("add",)]."""
    out, i = [], 0
    while i < len(expr):
        t = expr[i]
        if t in (0x00, 0x02):
            out.append(("sec" if t == 0 else "ext", struct.unpack_from(">H", expr, i + 1)[0]))
            i += 3
        elif t == 0x03:
            size = expr[i + 1]
            out.append(("const", int.from_bytes(expr[i + 2:i + 2 + size], "big")))
            i += 2 + size
        elif t in (0x20, 0x21):
            out.append(("add",) if t == 0x20 else ("sub",))
            i += 1
        else:
            raise ValueError(f"unknown relocation token {t:#x}")
    return out


def parse_module(data):
    """Sections, externals, definitions, contents and relocations of a SYSROF module."""
    mod = {"name": "", "sections": [], "externals": [], "defs": [], "data": {}, "relocs": {}}
    cur, pending = 0, {}
    for _pos, t, body in records(data):
        k = t & 0x7F
        if k in (0x0C, 0x14, 0x20):  # an entry may straddle two records of a group
            body = pending.pop(k, b"") + body
            if not t & 0x80:
                pending[k] = body
                continue
        if t == 0x84:
            n = body[29]
            mod["name"] = body[30:30 + n].decode("latin-1")
        elif t == 0x88:
            _attr, _addr, size, align, kind = struct.unpack_from(">BIIIB", body, 0)
            n = body[16]
            name = body[17:17 + n].decode("latin-1")
            mod["sections"].append({"name": name, "size": size, "align": align, "kind": kind})
            mod["data"][len(mod["sections"]) - 1] = bytearray(size)
            mod["relocs"][len(mod["sections"]) - 1] = []
        elif k == 0x0C:
            i = 0
            while i < len(body):
                n = body[i + 1]
                mod["externals"].append(body[i + 2:i + 2 + n].decode("latin-1"))
                i += 2 + n
        elif k == 0x14:
            i = 0
            while i < len(body):
                sec, kind, value = struct.unpack_from(">HBI", body, i)
                n = body[i + 7]
                mod["defs"].append((body[i + 8:i + 8 + n].decode("latin-1"), sec, value, kind))
                i += 8 + n
        elif t == 0x9A:
            cur, = struct.unpack_from(">I", body, 0)
        elif k == 0x1C:
            off, = struct.unpack_from(">I", body, 1)
            n = body[5]
            mod["data"][cur][off:off + n] = body[6:6 + n]
        elif k == 0x20:
            i = 0
            while i < len(body):
                off, = struct.unpack_from(">I", body, i + 1)
                n = body[i + 13]
                expr = parse_expr(body[i + 14:i + 13 + n])
                mod["relocs"][cur].append((off, expr))
                i += 14 + n
    return mod


def reloc_target(mod, expr):
    """(kind, name, constant) of an expression: ("ext", symbol) or ("sec", section number)."""
    base, const = None, 0
    if ("sub",) in expr:
        return ("expr", None, 0)  # a difference: masked only
    for tok in expr:
        if tok[0] == "const":
            const += tok[1]
        elif tok[0] in ("sec", "ext"):
            base = tok
    if base is None:
        return ("abs", None, const)
    if base[0] == "ext":
        return ("ext", mod["externals"][base[1]], const)
    return ("sec", base[1], const)


def functions(mod):
    """{symbol: (bytes, masked offsets, relocations)} for the definitions of the code sections.
    A function runs from its symbol to the next definition of its section (static functions
    and the literal pool included) or to the end of the section. A relocation is
    (offset in the function, name, 1 = R_SH_DIR32, addend): an external is named by its
    symbol (addend: constant plus word in place), a reference to the same section becomes
    "@rel:<target - function>" (checked against the function's address, as the libraries of
    the Katana SDK in tools/mw_compare.py), another section "@sec:NAME" (masked).
    The static code before the first symbol is the pseudo-function "@head:<first symbol>"."""
    out = {}
    for sec, info in enumerate(mod["sections"]):
        if info["kind"] != CODE:
            continue
        defs = sorted((v, name) for name, s, v, _k in mod["defs"] if s == sec)
        if defs and defs[0][0] > 0:  # static code before the first symbol (as tools/mw_compare.py)
            defs.insert(0, (0, HEAD + defs[0][1]))
        content = bytes(mod["data"][sec])
        for start, name in defs:
            # aliases (two symbols at one address) share the extent up to the next address
            stop = min([v for v, _n in defs if v > start] + [info["size"]])
            mask, rels = set(), []
            for off, expr in mod["relocs"][sec]:
                if not start <= off < stop:
                    continue
                kind, target, const = reloc_target(mod, expr)
                word, = struct.unpack_from("<I", content, off)
                mask.update(range(off - start, off - start + 4))
                if kind == "ext":
                    rels.append((off - start, target, 1, const + word))
                elif kind == "sec" and target == sec:
                    rels.append((off - start, f"@rel:{-start}", 1, const + word))
                elif kind == "sec":
                    rels.append((off - start, "@sec:" + mod["sections"][target]["name"], 0, const + word))
            out[name] = (content[start:stop], mask, rels)
    return out


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    path = Path(sys.argv[1])
    want = sys.argv[2] if len(sys.argv) > 2 else None
    for name, data in library_modules(path):
        if want is not None and name != want:
            continue
        mod = parse_module(data)
        secs = " ".join(f"{s['name']}:{s['size']:#x}" for s in mod["sections"])
        print(f"{name:12} {secs}  defs {len(mod['defs'])}  externals {len(mod['externals'])}")
        if want is None:
            continue
        for d in sorted(mod["defs"], key=lambda d: (d[1], d[2])):
            print(f"  def  {mod['sections'][d[1]]['name']}+{d[2]:#06x} {d[0]}")
        for name_f, (code, mask, rels) in functions(mod).items():
            print(f"  func {name_f:32} {len(code):5} bytes  {len(rels)} relocations")


if __name__ == "__main__":
    main()
