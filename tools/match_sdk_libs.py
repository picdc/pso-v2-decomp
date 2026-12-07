#!/usr/bin/env python3
"""Name SDK functions by exact matching with the Katana SDK R10.1 libraries (phase 4, US1).

Inputs (outside the repository, see tools/fetch_katana_libs.py and docs/16-sdk-libraries.md):
  tools/external/katana-sdk-r10.1/Mwerks/  CodeWarrior variant (ar archives of ELF objects, .elf objects)
  tools/external/katana-sdk-r10.1/Gnu/     GNU variant (same layout)
The Hitachi SYSROF variant (Hitachi/) is not read (see the doc: same code, other container).

Method:
  * every executable section of every ELF member is cut into functions: a function runs from
    its symbol (STT_FUNC, or global NOTYPE label of hand-written assembly) to the next symbol
    of the section, or to the section end (code + literal pool + padding). Bytes covered by a
    relocation (R_SH_DIR32: 4 bytes) are masked; every other byte must be equal;
  * search area: 8C000000-8C26C140 (system area + game text, with the SHC islands: Hitachi
    libc, PPP, Dricas...) and 8C34D000-8C420000 (SDK area); candidates at even addresses;
  * three ways to place a function, all exact:
      section   the whole section (all its functions, statics included) matches at a single
                address: every symbol of the section is placed at base + offset;
      function  the function alone matches at a single address and has at least
                MIN_UNMASKED unmasked bytes (short ones would match by chance);
      anchored  the function matches exactly at base + offset, where base is the single
                base given by the 'function' matches of the same section;
      adjacent  (phase 9, docs/39) the whole section matches at several addresses (code
                linked twice, or identical code under two names), and exactly one of them
                touches, on every side where an exact row of the same library lies within
                ALIGN_SLACK bytes, a row whose member follows (after the section) or precedes
                (before it) the section's member by at most ADJ_MEMBERS positions in the
                archive: the linker places the members of an archive in archive order, so
                the neighbours fix the copy. Computed from the rows of the first three
                methods only (no iteration), for the first variant only (the member order of
                the Gnu archives differs); all symbols of the section are placed there;
  * an address is kept only if every claim on it gives the same name and each function of
    a library member is placed at a single address. Ambiguities are counted, not written.

Output: symbols/sdk-matches.csv (contract specs/003-sdk-classes-sources/contracts/files.md),
deterministic (sorted by address). The CRC names of functions.csv (rNN.libXXX.a._sym) are
compared with the matches: confirmations and contradictions are printed with --stats.

Usage: python3 -I tools/match_sdk_libs.py [--libs DIR] [--stats] [--out FILE] [--extra DIR=LABEL ...] [--drop-extra]
       python3 -I tools/match_sdk_libs.py --islands [--check] [--out FILE] [--data FILE]
       python3 -I tools/match_sdk_libs.py --versions [--libs DIR]
  --stats     print per-variant / per-library statistics, CRC confrontation, ambiguities
  --debug F   also write a TSV of the retained rows (method, symbol kind, unmasked bytes)
  --extra     (phase 14, docs/63) newer SDK libraries (R11b, SEGA Library 2.00J; outside the
              repository): rows at addresses that R10.1 does not place (see EXTRA_EXCLUDE)
              Phase 128 (docs/232-near-9-lot5.md): the rows written by hand (HAND_EXACT_ROWS) are
              always kept as they are; without --extra, the rows of the newer libraries already in
              the output (sdk_version other than R10.1) are kept too (--drop-extra removes them).
              A plain run on an unchanged image leaves sdk-matches.csv unchanged.
  --islands   (phase 14, docs/63) instruction-level matching of the SHC islands of the game text
              (docs/45 P1.11): rewrites the rows of provenance sdk-island of
              symbols/sdk-analysis-names.csv (except the rows written by hand listed in
              HAND_ISLAND_ROWS, phase 124: kept as they are, never compared); --check compares
              instead of writing; --data FILE
              lists the variables named by relocation (for symbols/globals.csv). Since phase 18
              (docs/81) the same pass also runs on the SDK zone with every R10.1/R11b library
              (notes "zone SDK"; assembly labels never named; one row per address)
  --versions  compare the module build strings ("<module> Ver x Build:<date>") of the image
              with those of the R10.1 libraries (explains the non-matching modules)
"""

import bisect
import csv
import re
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from mw_compare import ar_members  # noqa: E402  (ar reader shared with mw_compare.py)

B = 0x8C000000
AREAS = [(0x8C000000, 0x8C26C140, "game"), (0x8C34D000, 0x8C420000, "sdk")]
SDK_ZONE = (0x8C34D000, 0x8C420000)
VARIANTS = [("mwerks", "Mwerks"), ("gnu", "Gnu")]
MIN_UNMASKED = 16
SDK_VERSION = "R10.1"
METHOD_RANK = {"section": 0, "function": 1, "anchored": 2, "adjacent": 3}
ADJ_MEMBERS = 16   # archive positions between a member and its link neighbour (adjacent)
ALIGN_SLACK = 3    # padding bytes allowed between two linked sections (adjacent)
CRC = re.compile(r"^r[\d.]+\.(lib[^.]+\.a)\.(.+)$")


def c_name(sym):
    """C name of an ELF symbol: SHC prefixes C identifiers with one '_'."""
    return sym[1:] if sym.startswith("_") else sym


def parse_elf(raw):
    """Return [(section index, section bytes, masked offsets, [(offset, symbol)])] for each
    non-empty executable PROGBITS section of an ELF32 SH little-endian relocatable object."""
    if raw[:4] != b"\x7fELF" or raw[4] != 1 or raw[5] != 1:
        return []
    shoff, = struct.unpack_from("<I", raw, 0x20)
    shentsize, shnum = struct.unpack_from("<HH", raw, 0x2E)
    secs = []
    for i in range(shnum):
        (_n, typ, flags, _a, off, size, link, info, _al, entsize
         ) = struct.unpack_from("<IIIIIIIIII", raw, shoff + i * shentsize)
        secs.append(dict(type=typ, flags=flags, off=off, size=size, link=link, info=info,
                         entsize=entsize))
    masked = defaultdict(set)
    for s in secs:
        if s["type"] in (4, 9) and s["entsize"]:  # RELA / REL: 4 bytes per R_SH_DIR32
            for k in range(s["size"] // s["entsize"]):
                o, = struct.unpack_from("<I", raw, s["off"] + k * s["entsize"])
                masked[s["info"]].update(range(o, o + 4))
    syms = defaultdict(dict)  # section -> {offset: name}
    for s in secs:
        if s["type"] != 2:
            continue
        strtab = secs[s["link"]]
        for k in range(s["size"] // 16):
            st_name, value, _size, st_info, _o, shndx = struct.unpack_from(
                "<IIIBBH", raw, s["off"] + k * 16)
            typ, bind = st_info & 0xF, st_info >> 4
            if not 0 < shndx < shnum or not secs[shndx]["flags"] & 4:
                continue
            if not (typ == 2 or (typ == 0 and bind == 1)):
                continue
            n0 = strtab["off"] + st_name
            name = raw[n0:raw.index(b"\0", n0)].decode("latin-1")
            # first name wins on aliases (deterministic: symbol table order); the others are
            # kept as aliases (e.g. syExIntDeleteHandler = syExtIntDeleteHandler in Shinobi)
            if value in syms[shndx]:
                syms[shndx][value][2].append(name)
            else:
                syms[shndx][value] = (name, "func" if typ == 2 else "label", [])
    out = []
    for i, s in enumerate(secs):
        if s["type"] == 1 and s["flags"] & 4 and s["size"]:
            data = raw[s["off"]:s["off"] + s["size"]]
            out.append((i, data, masked[i], sorted(syms[i].items())))
    return out


def runs(mask, start, end):
    """Unmasked runs [(a, b)] of [start, end), relative to start."""
    res, a = [], None
    for o in range(start, end):
        if o in mask:
            if a is not None:
                res.append((a - start, o - start))
                a = None
        elif a is None:
            a = o
    if a is not None:
        res.append((a - start, end - start))
    return res


class Searcher:
    def __init__(self, rom):
        self.rom = rom
        self.areas = [(a - B, e - B) for a, e, _ in AREAS]

    def find(self, data, rr):
        """Even ROM offsets where data matches on its unmasked runs rr."""
        if not rr:
            return []
        ka, kb = max(rr, key=lambda r: r[1] - r[0])
        kb = min(kb, ka + 64)
        needle = data[ka:kb]
        rom, hits = self.rom, []
        for lo, hi in self.areas:
            p = rom.find(needle, lo + ka, hi)
            while p != -1:
                s = p - ka
                if s % 2 == 0 and s >= lo and s + len(data) <= hi and all(
                        rom[s + a:s + b] == data[a:b] for a, b in rr):
                    hits.append(s)
                p = rom.find(needle, p + 1, hi)
        return hits

    def check(self, s, data, rr):
        return 0 <= s and s + len(data) <= len(self.rom) and all(
            self.rom[s + a:s + b] == data[a:b] for a, b in rr)


def load_objects(libdir):
    """Yield (variant, library file, member, raw bytes), sorted."""
    for variant, sub in VARIANTS:
        d = libdir / sub
        for f in sorted(d.iterdir()):
            raw = f.read_bytes()
            if raw[:8] == b"!<arch>\n":
                seen = Counter()
                for name, data in ar_members(f):
                    seen[name] += 1
                    member = name if seen[name] == 1 else f"{name}#{seen[name]}"
                    yield variant, f.name, member, data
            elif raw[:4] == b"\x7fELF":
                yield variant, f.name, f.name, raw


VERSION = re.compile(rb"([A-Za-z][A-Za-z0-9]*(?: [A-Z]{3})?) +Ver[ .]?([^ \0]+) +Build:([A-Z][a-z]{2} [ 0-9]\d \d{4} [\d:]{8})")


def versions(rom, libdir):
    """Module build strings of the image vs the R10.1 libraries (first variant)."""
    def scan(data):
        return {m.group(1).decode(): (m.group(2).decode(), m.group(3).decode())
                for m in VERSION.finditer(data)}
    game = scan(rom)
    libs = {}
    for f in sorted((libdir / VARIANTS[0][1]).iterdir()):
        for mod, v in scan(f.read_bytes()).items():
            libs.setdefault(mod, (v, f.name))
    print(f"{'module':12} {'image version / build':42} {'R10.1 version / build':42} library")
    same = 0
    for mod in sorted(game):
        gv = f"{game[mod][0]} {game[mod][1]}"
        if mod in libs:
            (lv, lb), lf = libs[mod]
            same += (lv, lb) == game[mod]
            print(f"{mod:12} {gv:42} {lv + ' ' + lb:42} {lf}{'  (same)' if (lv, lb) == game[mod] else ''}")
        else:
            print(f"{mod:12} {gv:42} {'-':42} -")
    print(f"{len(game)} modules in the image, {sum(m in libs for m in game)} in R10.1, {same} identical builds")


def add_claims(claims, func_places, st, variant, lib, member, funcs, placed, kinds, aliases,
               mask, sec_unmasked):
    """Record the placements of one section (placed: sym -> (rom offset, method))."""
    for off, end, sym in funcs:
        if sym not in placed:
            continue
        addr, method = placed[sym]
        st[method] += 1
        key = (variant, lib, member, sym)
        func_places[key].add(addr)
        claims[addr].append(dict(
            name=c_name(sym), sym=sym, variant=variant, lib=lib, member=member,
            size=end - off, masked=len([o for o in mask if off <= o < end]),
            method=method, key=key, kind=kinds[sym], aliases=aliases[sym],
            unmasked=sum(b - a for a, b in runs(mask, off, end)), sec_unmasked=sec_unmasked))


def merge(claims, func_places):
    """One place per (member, symbol); one name per address. Returns (rows, conflicts)."""
    rows, conflicts = [], []
    for addr in sorted(claims):
        cl = [c for c in claims[addr] if len(func_places[c["key"]]) == 1]
        if not cl:
            continue
        names = sorted({c["name"] for c in cl})
        if len(names) > 1:
            conflicts.append((addr, names))
            continue
        cl.sort(key=lambda c: (METHOD_RANK[c["method"]], [v for v, _ in VARIANTS].index(c["variant"]),
                               c["lib"], c["member"]))
        best = cl[0]
        variants = sorted({c["variant"] for c in cl})
        libs = sorted({c["lib"] for c in cl if c["variant"] == best["variant"]})
        note = f"{best['method']} match" + ("; asm label (NOTYPE)" if best["kind"] == "label" else "")
        if best["aliases"]:
            note += f"; aliases {' '.join(best['aliases'])}"
        if len(variants) > 1:
            note += f"; also {'+'.join(v for v in variants if v != best['variant'])}"
        if len(libs) > 1:
            note += f"; identical in {' '.join(l for l in libs if l != best['lib'])}"
        rows.append(dict(address=f"{addr + B:08X}", name=best["name"], library=best["lib"],
                         member=best["member"], sdk_version=SDK_VERSION, variant=best["variant"],
                         size=best["size"], masked=best["masked"], provenance="sdk-exact",
                         confidence="certain", note=note, _claims=cl))

    return rows, conflicts


# ---------------------------------------------------------------------------------------------
# Phase 14 (US2, docs/63-islands-integration.md): SHC islands, instruction-level matching
# ---------------------------------------------------------------------------------------------
# The islands of the game text (ACCESS PPP/TCP, Dricas, shc_misc) are newer builds of the network
# libraries: unchanged functions differ from R10.1/R11b only by PC-relative displacements
# (docs/45 P1.11), so the exact search above finds nothing there. --islands compares instruction
# by instruction and writes the result into the versioned symbols/sdk-analysis-names.csv (rows of
# provenance ISLAND_PROV, replaced as a block; every other row is kept). The libraries are outside
# the repository: the pipeline (tools/rebuild.sh) only reads the CSV, never this mode.
ISLAND_LIBDIRS = [("R10.1", ROOT / "tools" / "external" / "katana-sdk-r10.1" / "Mwerks"),
                  ("R11b", ROOT / "tools" / "external" / "katana-sdk-r11b" / "x" / "Libraries" / "Mwerks")]
ISLAND_LIBS = {"ppp.elf.lib", "tcp.elf.lib", "dns.elf.lib", "socket.elf.lib", "mdmapi.elf.lib",
               "dmcast.elf.lib", "nt_utl.elf.lib", "isp_info.elf.lib", "wave.elf.lib",
               "wavemail.elf.lib", "netuu.elf.lib", "pwnet.elf.lib", "nt_utlset.elf.lib",
               "transport.elf.lib"}
# ntInf 5.00 of R11b (nt_inf2): too far from the 4.03 of the image ([61] 3.3), and other names
# (_ntInfWaitDone...) for the code of R10.1 nt_inf.obj.
ISLAND_SKIP_STEMS = {"nt_inf2"}
ISLAND_PROV = "sdk-island"
ISLAND_TAG = "; tools/match_sdk_libs.py --islands"   # end of the note of every generated row
# Phase 124 (docs/228-near-5-lot6.md): rows of provenance ISLAND_PROV written by hand in sdk_text
# (starts proved by an R10.1 Gnu member identical to the byte, phases 122 and 123: docs/226-near-3,
# docs/227-near-4-lot7.md). --islands does not find them (its zone pass reads Mwerks, by
# instruction); replacing the ISLAND_PROV block would erase them. write_islands() keeps them as they
# are, --check ignores them, and a row of provenance ISLAND_PROV whose note does not end with
# ISLAND_TAG and that is not listed here stops --islands (no silent erasure).
HAND_ISLAND_ROWS = {
    "8C37EADC": "pdVmsLcdBltAsmFlipV (phase 123 lot 7)",
    "8C37EB0E": "pdVmsLcdBltAsmFlipH (phase 123 lot 7)",
    "8C37EB3A": "pdVmsLcdBltAsmFlipHV (phase 123 lot 7)",
    "8C37EB66": "pdVmsLcdBltAsm (phase 123 lot 7)",
    "8C38F3AA": "njTexMemCopy32 (phase 123 lot 7)",
    "8C38F3D8": "njTexMemCopy16 (phase 123 lot 7)",
    "8C38F3F6": "njTexMemCopy8 (phase 123 lot 7)",
    "8C38F40E": "njTexMemCopy4 (phase 123 lot 7)",
    "8C38F422": "njTexMemCopy2 (phase 123 lot 7)",
    "8C38F432": "njTexMemCopy1 (phase 123 lot 7)",
    "8C391DF4": "njLoadFileTexture (phase 123 lot 7)",
    "8C39EBD4": "njFadeDisable (phase 122 lot 7)",
    "8C39EC04": "njFadeEnable (phase 122 lot 7)",
    "8C3A67D0": "njCnkSetSimpleMultiLightVectorEx (phase 123 lot 7)",
    "8C3D0F7C": "njCnkSetEasyMultiLightVectorEx (phase 123 lot 7)",
}


def hand_island(r):
    """True for a row ISLAND_PROV written by hand (HAND_ISLAND_ROWS); exit on an unlisted row
    ISLAND_PROV that the tool did not write (its note lacks ISLAND_TAG)."""
    if r["provenance"] != ISLAND_PROV:
        return False
    if r["address"] in HAND_ISLAND_ROWS:
        return True
    if not r["note"].endswith(ISLAND_TAG):
        sys.exit(f"match_sdk_libs --islands: ligne {ISLAND_PROV} {r['address']} {r['name']} sans "
                 f"{ISLAND_TAG.strip('; ')!r} en fin de note et absente de HAND_ISLAND_ROWS : "
                 "ligne a la main, a lister (sinon elle serait effacee)")
    return False
ISLAND_MIN_CODE = 6        # bytes of code (literal pool excluded) of a semantic match
ISLAND_ALONE_CODE = 24     # without a placed neighbour of its member, a match needs this much code
ISLAND_TIGHT = 0x40        # identical code under several names: placed neighbours within this
GAP_SKEL, GAP_SKEL_SURE, GAP_SIZE = 0.80, 0.85, (0.7, 1.4)   # order of the member in a gap


def island_ranges():
    """range: rules of symbols/source-layout.csv for the SHC islands of the game text
    (third_party/, Hitachi libc excluded: exact matches only there)."""
    out = []
    with (ROOT / "symbols" / "source-layout.csv").open() as f:
        for r in csv.DictReader(f):
            p, t = r["pattern"], r["target"]
            if p.startswith("range:") and t.startswith("third_party/") and "hitachi_libc" not in t:
                lo, hi = p[6:].split("-")
                out.append((int(lo, 16), int(hi, 16), t[12:-2]))
    return sorted(out)


def member_stem(m):
    return re.sub(r"\.(obj\.elf|obj\.o|o|elf)$", "", m.lower()).replace(".obj", "")


def elf_relocs(raw):
    """{section index: {offset: (symbol name, or '.sec' for a section symbol, addend)}}."""
    shoff, = struct.unpack_from("<I", raw, 0x20)
    shentsize, shnum = struct.unpack_from("<HH", raw, 0x2E)
    secs = [struct.unpack_from("<IIIIIIIIII", raw, shoff + i * shentsize) for i in range(shnum)]
    symtab = []
    for s in secs:
        if s[1] == 2:
            strt = secs[s[6]]
            for k in range(s[5] // 16):
                st_name, _v, _s, _i, _o, _shn = struct.unpack_from("<IIIBBH", raw, s[4] + k * 16)
                n0 = strt[4] + st_name
                symtab.append(raw[n0:raw.index(b"\0", n0)].decode("latin-1"))
    out = defaultdict(dict)
    for s in secs:
        if s[1] in (4, 9) and s[9]:
            for k in range(s[5] // s[9]):
                if s[1] == 4:
                    o, inf, add = struct.unpack_from("<IIi", raw, s[4] + k * 12)
                else:
                    (o, inf), add = struct.unpack_from("<II", raw, s[4] + k * 8), 0
                si = inf >> 8
                out[s[7]][o] = ((symtab[si] if si < len(symtab) else "") or ".sec", add)
    return out


def code_end(data, off, end):
    """End of the code of a function: first literal its PC-relative loads read (or end)."""
    lit, i = end, off
    while i < min(end, lit):
        w = data[i] | data[i + 1] << 8
        if w >> 12 == 0xD:
            t = (i & ~3) + 4 + (w & 0xFF) * 4
            lit = min(lit, t) if off < t < end else lit
        elif w >> 12 == 0x9:
            t = i + 4 + (w & 0xFF) * 2
            lit = min(lit, t) if off < t < end else lit
        i += 2
    return lit


def _sdisp(w, bits):
    m = (1 << bits) - 1
    d = w & m
    return d - (1 << bits) if d & (1 << (bits - 1)) else d


def semantic_compare(rom, f, a):
    """Compare library function f (dict) with the image at a, instruction by instruction
    (docs/45 P1.11): PC-relative loads must read the same literal value (a relocated literal is
    recorded instead), branches and mova must point to the same offset inside the function (an
    outside target is recorded), every other word is equal (words under a relocation excepted).
    Returns None, or (byte-identical, [(target, image value)]) with target = (symbol, addend) or
    ('', library section offset)."""
    data, rel, off, cend, end = f["data"], f["rel"], f["off"], f["cend"], f["end"]
    base = a - B
    if base < 0 or base + (cend - off) > len(rom):
        return None
    exact, ext = True, []
    for i in range(off, cend, 2):
        j = i - off
        w = data[i] | data[i + 1] << 8
        v = rom[base + j] | rom[base + j + 1] << 8
        h = w >> 12
        pcrel = h in (0xD, 0x9) or w >> 8 == 0xC7
        branch = h in (0xA, 0xB) or w >> 8 in (0x89, 0x8B, 0x8D, 0x8F)
        if w == v and not pcrel and not branch:
            continue
        if pcrel:
            if w & 0xFF00 != v & 0xFF00:
                return None
            if w >> 8 == 0xC7:
                lt, it = (i & ~3) + 4 + (w & 0xFF) * 4, ((a + j) & ~3) + 4 + (v & 0xFF) * 4
                if off <= lt < end:
                    if it - a != lt - off:
                        return None
                else:
                    ext.append((("", lt), it))
                exact &= w == v
                continue
            if h == 0xD:
                lt, it, n = (i & ~3) + 4 + (w & 0xFF) * 4, ((a + j) & ~3) + 4 + (v & 0xFF) * 4, 4
            else:
                lt, it, n = i + 4 + (w & 0xFF) * 2, a + j + 4 + (v & 0xFF) * 2, 2
            if lt + n > len(data) or it - B + n > len(rom):
                return None
            iv = rom[it - B:it - B + n]
            if lt in rel:
                ext.append((rel[lt], struct.unpack_from("<I", iv.ljust(4, b"\0"))[0]))
            elif data[lt:lt + n] != iv:
                return None
            exact &= w == v
            continue
        if branch:
            if h in (0xA, 0xB):
                if w & 0xF000 != v & 0xF000:
                    return None
                d, e = _sdisp(w, 12), _sdisp(v, 12)
            else:
                if w & 0xFF00 != v & 0xFF00:
                    return None
                d, e = _sdisp(w, 8), _sdisp(v, 8)
            lt, it = i + 4 + 2 * d, a + j + 4 + 2 * e
            if off <= lt < end:
                if it - a != lt - off:
                    return None
            else:
                ext.append((("", lt), it))
            exact &= w == v
            continue
        if i in rel or i + 1 in rel or i - 2 in rel:
            continue
        return None
    return exact, ext


def skeleton(b):
    """Opcode skeleton: displacements of branches and PC-relative loads cleared."""
    o = []
    for i in range(0, len(b) - 1, 2):
        w = b[i] | b[i + 1] << 8
        h = w >> 12
        if h in (0xA, 0xB):
            w &= 0xF000
        elif h in (0xD, 0x9) or w >> 8 in (0x89, 0x8B, 0x8D, 0x8F, 0xC7):
            w &= 0xFF00
        o.append(w)
    return o


def islands(args, zone=False):
    """--islands: name the functions (and list the variables) of the SHC islands. With zone=True
    (phase 18, docs/81) the same methods run on the SDK zone with every library of R10.1 and R11b."""
    import difflib
    rom = (ROOT / "build" / "baserom.bin").read_bytes()
    ranges = [(SDK_ZONE[0], SDK_ZONE[1], "sdk_zone")] if zone else island_ranges()

    def isl(a):
        for lo, hi, n in ranges:
            if lo <= a < hi:
                return n
        return None

    # library functions (Mwerks variant of R10.1 then R11b)
    funcs, by_name = [], defaultdict(list)
    orders = defaultdict(dict)        # (ver, lib, stem) -> {name: offset}
    for ver, d in ISLAND_LIBDIRS:
        if not d.is_dir():
            sys.exit(f"match_sdk_libs --islands: {d} absent (bibliotheques hors depot, docs/16)")
        for p in sorted(d.iterdir()):
            if (not p.name.lower().endswith(".lib")) if zone else p.name.lower() not in ISLAND_LIBS:
                continue
            for member, raw in ar_members(p):
                stem = member_stem(member)
                if stem in ISLAND_SKIP_STEMS and not zone:
                    continue
                rels = elf_relocs(raw)
                for shndx, data, _mask, syms in parse_elf(raw):
                    for k, (off, (sym, kind, _al)) in enumerate(syms):
                        end = syms[k + 1][0] if k + 1 < len(syms) else len(data)
                        if end - off < 4:
                            continue
                        # a stub that opens with `bra` is the branch and its delay slot (what
                        # follows can be the member's literal pool, placed elsewhere in the image)
                        ce = off + 4 if data[off + 1] >> 4 == 0xA else code_end(data, off, end)
                        f = dict(ver=ver, lib=p.name.lower(), member=member, stem=stem, name=c_name(sym),
                                 off=off, end=end, cend=ce, data=data, kind=kind,
                                 rel=rels.get(shndx, {}), sec=(ver, p.name, member, shndx))
                        orders[(ver, f["lib"], stem)][f["name"]] = off
                        if zone and kind != "func":
                            continue          # SDK zone: hand-written assembly labels are left to the exact methods
                        funcs.append(f)
                        by_name[f["name"]].append(f)
    orders_by = defaultdict(list)     # (lib, stem) -> [(ver, {name: offset})] (index of orders)
    for (ver, lib, stem), offs in orders.items():
        orders_by[(lib, stem)].append((ver, offs))
    # every even address of the islands, indexed by the skeleton of the first two words, and of
    # the first four words (phase 18: a necessary condition of semantic_compare, which compares the
    # same opcode fields, when no relocation touches these words; it only prunes candidates)
    idx, idx4 = defaultdict(list), defaultdict(list)
    for lo, hi, _ in ranges:
        for a in range(lo, hi, 2):
            idx[tuple(skeleton(rom[a - B:a - B + 4]))].append(a)
            idx4[tuple(skeleton(rom[a - B:a - B + 8]))].append(a)
    hits = defaultdict(list)          # function index -> [(addr, exact, ext)]
    at = defaultdict(set)             # addr -> {names of library functions matching there}
    for n, f in enumerate(funcs):
        if f["cend"] - f["off"] < 4:
            continue
        o = f["off"]
        if f["cend"] - o >= 8 and not any(o - 2 <= r < o + 8 for r in f["rel"]):
            cands = idx4.get(tuple(skeleton(f["data"][o:o + 8])), ())
        else:
            cands = idx.get(tuple(skeleton(f["data"][o:o + 4])), ())
        for a in cands:
            r = semantic_compare(rom, f, a)
            if r:
                hits[n].append((a, r[0], r[1]))
                at[a].add(f["name"])

    def key(f):
        return (f["lib"], f["stem"], f["name"])

    # exact rows of sdk-matches.csv in the islands: anchors, and the validation of the method
    placed, origin = {}, {}           # key -> addr ; key -> (method, function index, detail)
    with (ROOT / "symbols" / "sdk-matches.csv").open() as fh:
        exact_rows = [r for r in csv.DictReader(fh) if isl(int(r["address"], 16))]
    exact_addr = {int(r["address"], 16): r["name"] for r in exact_rows}
    for r in exact_rows:
        placed[(r["library"].lower(), member_stem(r["member"]), r["name"])] = int(r["address"], 16)
    valid = Counter()
    for n, f in enumerate(funcs):
        k = key(f)
        if k in placed:
            hs = [h for h in hits[n] if h[0] == placed[k]]
            valid["retrouvees" if hs else "non retrouvees"] += 1
            if hs:
                origin.setdefault(k, ("exact", n, hs[0]))
    taken = dict(exact_addr)          # addr -> name

    def neighbours(k, a):
        """(ok, near, has): a lies between the placed neighbours of k in every member order."""
        ok, near, has = True, False, False
        lib, stem = k[:2]
        for ver, offs in orders_by[k[:2]]:
            if k[2] not in offs:
                continue
            o = offs[k[2]]
            lo = [placed[(lib, stem, x)] for x, y in offs.items() if y < o and (lib, stem, x) in placed]
            hi = [placed[(lib, stem, x)] for x, y in offs.items() if y > o and (lib, stem, x) in placed]
            lo, hi = max(lo, default=None), min(hi, default=None)
            ok &= (lo is None or lo < a) and (hi is None or a < hi)
            near |= any(v is not None and abs(v - a) < 0x1000 for v in (lo, hi))
            has |= lo is not None or hi is not None
        return ok, near, has

    def tight(k, a):
        lib, stem = k[:2]
        for ver, offs in orders_by[k[:2]]:
            if k[2] not in offs:
                continue
            o = offs[k[2]]
            lo = [placed[(lib, stem, x)] for x, y in offs.items() if y < o and (lib, stem, x) in placed]
            hi = [placed[(lib, stem, x)] for x, y in offs.items() if y > o and (lib, stem, x) in placed]
            if lo and hi and 0 < a - max(lo) <= ISLAND_TIGHT and 0 < min(hi) - a <= ISLAND_TIGHT:
                return True
        return False

    def place(k, a, method, n, detail):
        placed[k] = a
        taken[a] = k[2]
        origin[k] = (method, n, detail)

    secfun = {(f["sec"], f["off"]): key(f) for f in funcs}

    def coherence(n, ext):
        """(mismatches, confirmations): outside branch targets of funcs[n] that are functions of
        its section already placed, at the image target or elsewhere."""
        bad = good = 0
        for (sym, lt), v in ext:
            kt = None if sym else secfun.get((funcs[n]["sec"], lt))
            if kt in placed:
                good += placed[kt] == v
                bad += placed[kt] != v
        return bad, good

    # 1. semantic: a single bracketed place, one name per address (or tight order)
    stats = Counter()
    for _ in range(4):
        cand = defaultdict(list)
        for n, f in enumerate(funcs):
            k = key(f)
            if k in placed or f["cend"] - f["off"] < ISLAND_MIN_CODE:
                continue
            for a, ex, ext in hits[n]:
                if a in taken or coherence(n, ext)[0]:
                    continue
                ok, near, has = neighbours(k, a)
                if ok and (near or (not has and f["cend"] - f["off"] >= ISLAND_ALONE_CODE)):
                    cand[k].append((a, n, ex, ext, near, len(hits[n])))
        new = 0
        for k, cs in sorted(cand.items()):
            addrs = sorted({c[0] for c in cs})
            if len(addrs) != 1:
                continue
            a = addrs[0]
            others = at[a] - {k[2]}
            if others and not tight(k, a):
                stats["semantique: meme code sous un autre nom"] += 1
                continue
            c = cs[0]
            place(k, a, "semantic", c[1], dict(exact=c[2], near=c[4], places=c[5],
                                               tight=bool(others)))
            new += 1
        if not new:
            break

    # 2. identical code under two names of one member, in member order (waveMail_euc_*)
    groups = defaultdict(list)
    for n, f in enumerate(funcs):
        k = key(f)
        if k in placed or f["cend"] - f["off"] < ISLAND_MIN_CODE:
            continue
        free = sorted(a for a, _e, x in hits[n] if a not in taken and neighbours(k, a)[0]
                      and neighbours(k, a)[1] and not coherence(n, x)[0])
        if len(free) > 1:
            groups[(f["ver"], f["lib"], f["stem"], tuple(free))].append((f["off"], n, k))
    for (ver, lib, stem, addrs), fs in sorted(groups.items()):
        fs = sorted({x[2]: x for x in fs}.values())
        if len(fs) != len(addrs) or any(at[a] != {x[2][2] for x in fs} for a in addrs):
            continue
        for (o, n, k), a in zip(fs, addrs):
            place(k, a, "order-identical", n, dict(pair=[x[2][2] for x in fs]))

    # 3. relocations of the placed functions: names of their targets, iterated with
    # 4. anchoring: an unplaced function of the member at the same offset from a placed one
    fidx = {}
    for n, f in enumerate(funcs):
        fidx.setdefault((f["ver"], key(f)), n)
    sym_func = defaultdict(set)
    code_syms = set()
    for f in funcs:
        sym_func[f["name"]].add(key(f))
        if f["kind"] == "func":
            code_syms.add(f["name"])
    data_refs = defaultdict(lambda: defaultdict(set))   # symbol -> value -> referencing names
    reloc_names = {}                                     # addr -> (name, [referencing])
    for _ in range(4):
        new = 0
        refs = defaultdict(lambda: defaultdict(set))
        for k, (method, n, d) in sorted(origin.items()):
            a = placed[k]
            r = semantic_compare(rom, funcs[n], a) if n >= 0 else None
            if not r:
                continue
            for (sym, add), v in r[1]:
                if sym and sym != ".sec" and add == 0:
                    refs[c_name(sym)][v].add(f"{k[2]}@{a:08X}")
        # branch targets (bsr/bra/bt/bf) of the placed functions: functions of their section
        for k, (method, n, d) in sorted(origin.items()):
            if n < 0:
                continue
            r = semantic_compare(rom, funcs[n], placed[k])
            for (sym, lt), v in (r[1] if r else ()):
                kt = None if sym else secfun.get((funcs[n]["sec"], lt))
                if kt is None or kt in placed or v in taken or not isl(v) or not neighbours(kt, v)[0]:
                    continue
                place(kt, v, "branch", fidx.get((funcs[n]["ver"], kt), -1), dict(src=f"{k[2]}@{placed[k]:08X}", lib=funcs[n]["lib"],
                                                member=funcs[n]["member"], ver=funcs[n]["ver"]))
                new += 1
        for t, vals in sorted(refs.items()):
            if len(vals) != 1:
                stats[f"relocation: plusieurs valeurs ({t})"] += 1
                continue
            v, src = next(iter(vals.items()))
            if t not in sym_func:
                data_refs[t][v] |= src
                continue
            if zone and t not in code_syms:
                # SDK zone: a label of hand-written assembly is often a word of data in the text
                # (syIntLastStack, _mp_SemaphoreAddress...): never named as a function here
                stats["relocation: etiquette d'assembleur (zone SDK)"] += 1
                continue
            if not isl(v):
                stats["relocation: cible hors des ilots"] += 1
                continue
            if v in taken:
                stats["relocation: confirme" if taken[v] in (t,) or taken[v].startswith(t + "_")
                      else "relocation: autre nom a l'adresse"] += 1
                continue
            ks = sorted(sym_func[t])
            k = ks[0] if len(ks) == 1 else (ks[0][0], "?", t)
            if k in placed or not neighbours(k, v)[0]:
                k = (k[0], k[1] + "#" + f"{v:08X}", t)       # other copy (switch of mdm*)
            place(k, v, "reloc", -1, dict(refs=sorted(src)))
            reloc_names[v] = (t, sorted(src))
            new += 1
        # anchoring on every placed function (exact, semantic, reloc) of a known member
        for k, a in sorted(placed.items(), key=lambda x: x[1]):
            lib, stem = k[:2]
            for ver, offs in orders_by[k[:2]]:
                if k[2] not in offs:
                    continue
                o = offs[k[2]]
                for x, y in sorted(offs.items(), key=lambda z: z[1]):
                    kx = (lib, stem, x)
                    t = a + (y - o)
                    if kx in placed or t in taken or not isl(t) or abs(y - o) > 0x100:
                        continue
                    fx = [fidx[(ver, kx)]] if (ver, kx) in fidx else []
                    r = semantic_compare(rom, funcs[fx[0]], t) if fx else None
                    if not r:
                        continue
                    bad, good = coherence(fx[0], r[1])
                    short = funcs[fx[0]]["cend"] - funcs[fx[0]]["off"] < ISLAND_MIN_CODE
                    if bad or (short and not good and not tight(kx, t)):
                        continue
                    if at[t] - {x} and not tight(kx, t) and not good:
                        continue
                    if not neighbours(kx, t)[0]:
                        continue
                    place(kx, t, "anchored", fx[0], dict(anchor=k[2], delta=y - o, ver=ver))
                    new += 1
        # stubs (code under ISLAND_MIN_CODE: `bra f ; nop`...): a single bracketed place whose
        # outside branch reaches the placed function of the library
        for n, f in enumerate(funcs):
            k = key(f)
            if k in placed or not 4 <= f["cend"] - f["off"] < ISLAND_MIN_CODE:
                continue
            good = sorted({a for a, _e, x in hits[n] if a not in taken and all(neighbours(k, a)[:2])
                           and coherence(n, x) [0] == 0 and coherence(n, x)[1] > 0})
            if len(good) == 1:
                a = good[0]
                target = [v for (sym, lt), v in next(h[2] for h in hits[n] if h[0] == a) if not sym]
                place(k, a, "stub", n, dict(target=target[0] if target else 0))
                new += 1
        if not new:
            break

    # 5. order of the member in a gap: as many image functions as library functions between two
    # placed functions of the member; kept when the skeletons are similar and the sizes close
    with (ROOT / "symbols" / "functions.csv").open() as fh:
        fsize = {int(r["address"], 16): int(r["size"]) for r in csv.DictReader(fh)}
    starts = sorted(set(fsize) | set(taken))
    for (ver, lib, stem), offs in sorted(orders.items()):
        seq = sorted(offs.items(), key=lambda z: z[1])
        pl = [i for i, (x, _) in enumerate(seq) if (lib, stem, x) in placed]
        for i, j in zip(pl, pl[1:]):
            a0, a1 = placed[(lib, stem, seq[i][0])], placed[(lib, stem, seq[j][0])]
            gap = [x for x, _ in seq[i + 1:j]]
            if not gap or a1 <= a0:
                continue
            img = [s for s in starts if a0 < s < a1]
            if len(img) != len(gap) or any(s in taken for s in img):
                continue
            for x, s in zip(gap, img):
                f = next((f for f in funcs if f["ver"] == ver and key(f) == (lib, stem, x)), None)
                if f is None:
                    continue          # SDK zone: assembly label (not a candidate)
                lb = f["data"][f["off"]:f["cend"]]
                isz = min(fsize.get(s, 1 << 20), min([t for t in starts if t > s], default=s + 4) - s)
                sk = difflib.SequenceMatcher(None, skeleton(lb), skeleton(rom[s - B:s - B + isz]),
                                             autojunk=False).ratio()
                ratio = isz / (f["end"] - f["off"])
                if (lib, stem, x) in placed or sk < GAP_SKEL or not GAP_SIZE[0] <= ratio <= GAP_SIZE[1]:
                    stats["trou: couple rejete"] += 1
                    continue
                place((lib, stem, x), s, "gap", funcs.index(f),
                      dict(prev=seq[i][0], next=seq[j][0], skel=sk, isz=isz, lsz=f["end"] - f["off"]))

    # rows: one name per address; a name also placed by a non-relocation method keeps the bare
    # name there, the relocation target is suffixed with its address (docs/63: switch of mdm*)
    rows = []
    bare = Counter(k[2] for k, (m, _n, _d) in origin.items() if m != "exact")
    bare.update(exact_addr.values())
    for k, (method, n, d) in sorted(origin.items(), key=lambda x: placed[x[0]]):
        if method == "exact":
            continue
        a = placed[k]
        f = funcs[n] if n >= 0 else None
        name, conf = k[2], "probable"
        src = f"{f['lib']} {f['member']} ({f['ver']} mwerks)" if f else ""
        code = f["cend"] - f["off"] if f else 0
        if method == "semantic":
            how = "octet pres (relocations masquees)" if d["exact"] else \
                "instruction pres (deplacements PC-relatifs et branches recalcules; litteraux egaux)"
            note = (f"{src}; {how}; code {code} o.; "
                    + (f"place unique parmi {d['places']} correspondances" if d["places"] > 1 else "place unique")
                    + ("; entoure par ses voisins du membre deja places" if d["near"] else "")
                    + ("; ordre serre entre voisins places (meme code sous d'autres noms)" if d["tight"] else ""))
            if d["exact"] and code >= MIN_UNMASKED and d["places"] == 1 and not d["tight"]:
                conf = "certain"
        elif method == "order-identical":
            note = f"{src}; code identique a {'/'.join(d['pair'])}: ordre du membre; code {code} o."
        elif method == "branch":
            note = (f"{d['lib']} {d['member']} ({d['ver']} mwerks); cible d'un branchement interne au "
                    f"membre (bsr/bra) de {d['src']} (fonction placee)")
        elif method == "stub":
            note = (f"{src}; talon de {code} o. dont le branchement atteint {taken.get(d['target'], '?')} "
                    f"({d['target']:08X}, place); entre ses voisins du membre")
        elif method == "anchored":
            note = (f"{src}; ancre sur {d['anchor']} ({d['delta']:+d} o. dans le membre); "
                    f"instruction pres; code {code} o.")
        elif method == "gap":
            note = (f"{src}; ordre du membre entre {d['prev']} et {d['next']} (autant de fonctions dans "
                    f"le trou de l'image); squelette d'opcodes {d['skel']:.2f}; taille {d['isz']} o. "
                    f"contre {d['lsz']}")
            if d["skel"] < GAP_SKEL_SURE:
                conf = "speculative"
        else:
            note = ("cible d'une relocation R_SH_DIR32 vers " + name + " dans "
                    + " ".join(d["refs"][:6]) + " (fonctions placees)")
            if bare[name] > 1 or name in exact_addr.values():
                note += f"; le nom nu {name} est porte par une autre copie: suffixe d'adresse"
                name = f"{name}_{a:08X}"
        rows.append(dict(address=f"{a:08X}", name=name, provenance=ISLAND_PROV, confidence=conf,
                         note=f"[{method}] " + ("zone SDK; " if zone else "") + note
                         + ISLAND_TAG))
    data = []
    for t, vals in sorted(data_refs.items()):
        if len(vals) != 1:
            continue
        v, src = next(iter(vals.items()))
        if not 0x8C000000 <= v < 0x8D000000 or any(lo - B <= v - B < hi - B for lo, hi, _ in AREAS):
            stats["relocation: symbole hors bibliotheques reseau (texte du jeu ou zone SDK)"] += 1
            continue
        data.append((v, t, sorted(src)))
    for r in rows:
        stats["lignes " + r["note"].split("]")[0][1:] + " " + r["confidence"]] += 1
    return rows, data, valid, stats


def zone_filter(rows, island_rows, stats):
    """Rows of the SDK zone pass (phase 18, docs/81) that may be written: one name per address
    (the same function found in two identical libraries, sofdec/sofdecfx or nexgen/nexgend, gives
    two rows), not at an address of EXTRA_EXCLUDE (decisions), not under a name placed elsewhere
    by sdk-matches.csv, by the islands or by a row written by hand in sdk-analysis-names.csv."""
    with (ROOT / "symbols" / "sdk-matches.csv").open() as f:
        exact = {r["name"] for r in csv.DictReader(f)}
    hand = defaultdict(set)
    path = ROOT / "symbols" / "sdk-analysis-names.csv"
    if path.exists():
        with path.open() as f:
            for r in csv.DictReader(f):
                if r["provenance"] != ISLAND_PROV:
                    hand[r["name"]].add(r["address"])
    taken = {r["name"] for r in island_rows}
    by_addr = defaultdict(list)
    for r in sorted(rows, key=lambda r: (r["address"], r["note"])):
        by_addr[r["address"]].append(r)
    out = []
    for a, rs in sorted(by_addr.items()):
        names = {r["name"] for r in rs}
        if len(names) > 1:
            stats["zone: noms differents a une adresse"] += 1
            continue
        r = rs[0]
        if a in EXTRA_EXCLUDE:
            stats["zone: decision (EXTRA_EXCLUDE)"] += 1
        elif r["name"] in exact:
            stats["zone: nom deja place par sdk-matches.csv"] += 1
        elif r["name"] in taken or hand.get(r["name"], {a}) != {a}:
            stats["zone: nom deja place ailleurs (ilots ou ligne a la main)"] += 1
        else:
            out.append(r)
    dup = Counter(r["name"] for r in out)
    stats["zone: nom place a plusieurs adresses"] += sum(1 for r in out if dup[r["name"]] > 1)
    return [r for r in out if dup[r["name"]] == 1]


def write_islands(rows, path):
    """Replace the ISLAND_PROV block of sdk-analysis-names.csv (other rows untouched)."""
    cols = ["address", "name", "provenance", "confidence", "note"]
    keep = []
    if path.exists():
        with path.open() as f:
            keep = [r for r in csv.DictReader(f) if r["provenance"] != ISLAND_PROV or hand_island(r)]
    hand = {r["address"] for r in keep}
    out = keep + [r for r in rows if r["address"] not in hand]
    out.sort(key=lambda r: (r["address"], r["provenance"]))
    with path.open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(cols)
        for r in out:
            w.writerow([r[c].replace(",", ";") if c == "note" else r[c] for c in cols])
    return len(out), len([r for r in rows if r["address"] in hand])


# Phase 14 (US2, docs/63): newer libraries (Katana R11b, SEGA Library 2.00J; outside the
# repository, docs/61) name SDK functions that R10.1 does not match. They are matched together with
# R10.1 (identical code under two names in two versions = conflict, not written); a row is kept only
# at an address that R10.1 does not place, under a name that R10.1 does not place elsewhere, and
# outside EXTRA_EXCLUDE (decisions, docs/63 section 4).
# Phase 127 (docs/231-near-8-lot5.md) reversed the phase 14 decision for these six addresses: they
# are named by HAND_EXACT_ROWS (Gnu R11b member syMalloc_.obj.elf). The exclusion stays, so that
# --extra does not write a second row (Mwerks member names) next to the hand row.
EXTRA_EXCLUDE = {
    "8C379C56": "syMalloc (R11b symalloc_): les noms malloc9/free9 sont gardes (decision de l'utilisateur, phase 14)",
    "8C379C60": "malloc (R11b symalloc_): idem",
    "8C379C6A": "syMalloc_default_malloc (R11b symalloc_): idem; malloc9 est le nom voulu du projet",
    "8C379D24": "syFree (R11b symalloc_): idem",
    "8C379D2E": "free (R11b symalloc_): idem",
    "8C379D38": "syMalloc_default_free (R11b symalloc_): idem; free9 est le nom voulu du projet",
}
# kmiMemCopy8/4/2/1 (SL2.00J kamui2, 8C38F3F6..8C38F432) need no entry: R11b ninja names the same code
# njTexMemCopy8/4/2/1, a conflict, so nothing is written (docs/63 section 4).

# Phase 128 (docs/232-near-9-lot5.md): rows of sdk-matches.csv written by hand (phase 127,
# docs/231-near-8-lot5.md: Gnu members identical to the byte, proved in tests/mwshc/sdk/). The
# matcher does not produce them (Gnu R11b is not an --extra source of the phase 14 run; malloc and
# njFraction are R10.1 functions that the section/function methods leave out). The default run
# keeps them as they are (their generated rival at the same address is dropped); a row whose note
# carries HAND_EXACT_TAG and that is not listed here stops the run (no silent erasure).
HAND_EXACT_TAG = "ajoute a la main"
HAND_EXACT_ROWS = {
    "8C379C56": "syMalloc (R11b syMalloc_, phase 127 lot 5)",
    "8C379C60": "malloc (R10.1/R11b syMalloc_, phase 127 lot 5)",
    "8C379C6A": "syMalloc_default_malloc (R11b syMalloc_, phase 127 lot 5)",
    "8C379D24": "syFree (R11b syMalloc_, phase 127 lot 5)",
    "8C379D2E": "free (R11b syMalloc_, phase 127 lot 5)",
    "8C379D38": "syMalloc_default_free (R11b syMalloc_, phase 127 lot 5)",
    "8C391198": "njFraction (R10.1 njFraction_, phase 127 lot 5)",
}


def kept_rows(out, extra_given, drop_extra):
    """Rows of the current sdk-matches.csv that the default run keeps as they are: the rows of
    HAND_EXACT_ROWS, and (phase 128) the rows of the newer libraries (sdk_version other than
    SDK_VERSION) when no --extra is given (their libraries, Mwerks R11b and SEGA Library 2.00J, may
    be absent; --drop-extra removes them). Exit on a hand row that is not listed."""
    if not out.exists():
        return [], []
    with out.open() as f:
        cur = list(csv.DictReader(f))
    hand, extra = [], []
    for r in cur:
        if r["address"] in HAND_EXACT_ROWS:
            hand.append(r)
        elif HAND_EXACT_TAG in r["note"]:
            sys.exit(f"match_sdk_libs: ligne {r['address']} {r['name']} ecrite a la main "
                     f"({HAND_EXACT_TAG!r} dans la note) et absente de HAND_EXACT_ROWS : a lister "
                     "(sinon elle serait effacee)")
        elif r["sdk_version"] != SDK_VERSION and not extra_given and not drop_extra:
            extra.append(r)
    return hand, extra


def load_extra(spec):
    """Objects of a newer SDK given as DIR=LABEL: DIR/Mwerks and DIR/Gnu, or a flat DIR (Mwerks
    variant, e.g. SEGA Library 2.00J Group6). The library name is prefixed with 'LABEL|'."""
    d, label = spec.split("=", 1) if "=" in spec else (spec, Path(spec).name)
    d = Path(d)
    subs = [(v, d / sub) for v, sub in VARIANTS if (d / sub).is_dir()] or [(VARIANTS[0][0], d)]
    for variant, dd in subs:
        for f in sorted(dd.iterdir()):
            raw = f.read_bytes()
            if raw[:8] == b"!<arch>\n":
                seen = Counter()
                for name, data in ar_members(f):
                    seen[name] += 1
                    yield variant, f"{label}|{f.name}", name if seen[name] == 1 else f"{name}#{seen[name]}", data
            elif raw[:4] == b"\x7fELF":
                yield variant, f"{label}|{f.name}", f.name, raw


def match_extra(rom, libdir, extras, base_rows):
    """Rows named by the newer libraries only (see EXTRA_EXCLUDE)."""
    import itertools
    objs = itertools.chain(load_objects(libdir), *(load_extra(e) for e in extras))
    rows = match(rom, objs)[0]
    base_addr = {r["address"] for r in base_rows}
    base_names = {r["name"] for r in base_rows}
    out, dropped = [], Counter()
    for r in rows:
        if "|" not in r["library"]:
            continue
        if r["address"] in base_addr:
            dropped["adresse deja placee par R10.1"] += 1
            continue
        if r["name"] in base_names:
            dropped["nom deja place ailleurs par R10.1"] += 1
            continue
        if r["address"] in EXTRA_EXCLUDE:
            dropped["decision (EXTRA_EXCLUDE)"] += 1
            continue
        label, lib = r["library"].split("|", 1)
        note = re.sub(r"[A-Za-z0-9.]+\|", "", r["note"]) + f"; bibliotheque plus recente {label} (--extra)"
        out.append(dict(r, library=lib, sdk_version=label, note=note))
    dup = Counter(r["name"] for r in out)
    dropped["nom place a plusieurs adresses par les bibliotheques recentes"] += sum(
        1 for r in out if dup[r["name"]] > 1)
    return [r for r in out if dup[r["name"]] == 1], dropped


def match(rom, objects):
    """The exact matching (methods section, function, anchored, adjacent) of the objects
    (variant, lib, member, raw). Returns (rows, conflicts, lib_stats, ambiguous, index)."""
    srch = Searcher(rom)

    claims = defaultdict(list)  # rom offset -> [claim]
    lib_stats = defaultdict(Counter)  # (variant, lib) -> counters
    func_places = defaultdict(set)  # (variant, lib, member, sym) -> set of offsets
    ambiguous = []
    index = defaultdict(list)  # C name -> [(lib, member, bytes, masked offsets)] (first variant)
    member_rank = {}  # (variant, lib, member) -> position in the archive
    multi = []  # sections placed at several addresses (method adjacent)
    for variant, lib, member, raw in objects:
        st = lib_stats[(variant, lib)]
        st["members"] += 1
        member_rank[(variant, lib, member)] = st["members"]
        for shndx, data, mask, syms in parse_elf(raw):
            if not syms:
                st["sections_nosym"] += 1
                continue
            funcs, kinds, aliases = [], {}, {}
            for k, (off, (sym, kind, al)) in enumerate(syms):
                end = syms[k + 1][0] if k + 1 < len(syms) else len(data)
                if end <= off:
                    continue
                funcs.append((off, end, sym))
                kinds[sym] = kind
                aliases[sym] = [c_name(x) for x in al]
            st["functions"] += len(funcs)
            if variant == VARIANTS[0][0]:
                for off, end, sym in funcs:
                    index[c_name(sym)].append((lib, member, data[off:end],
                                               {o - off for o in mask if off <= o < end}))
            st["static_bytes"] += syms[0][0]
            sec_unmasked = len(data) - len(mask)
            placed = {}  # sym -> (offset, method)
            sec_rr = runs(mask, 0, len(data))
            sec_hits = srch.find(data, sec_rr)
            if len(sec_hits) == 1 and sec_unmasked >= MIN_UNMASKED:
                st["sections_exact"] += 1
                for off, end, sym in funcs:
                    placed[sym] = (sec_hits[0] + off, "section")
            else:
                st["sections_multi" if sec_hits else "sections_nomatch"] += 1
                if len(sec_hits) > 1 and sec_unmasked >= MIN_UNMASKED and variant == VARIANTS[0][0]:
                    multi.append(dict(variant=variant, lib=lib, member=member, size=len(data),
                                      hits=sec_hits, funcs=funcs, kinds=kinds, aliases=aliases,
                                      mask=mask, sec_unmasked=sec_unmasked))
                bases = Counter()
                fhits = {}
                for off, end, sym in funcs:
                    rr = runs(mask, off, end)
                    if sum(b - a for a, b in rr) < MIN_UNMASKED:
                        continue
                    h = srch.find(data[off:end], rr)
                    fhits[sym] = h
                    if len(h) == 1:
                        placed[sym] = (h[0], "function")
                        bases[h[0] - off] += 1
                    elif len(h) > 1:
                        st["func_multi"] += 1
                        ambiguous.append((variant, lib, member, sym, len(h)))
                if len(bases) == 1:
                    base = next(iter(bases))
                    for off, end, sym in funcs:
                        if sym in placed:
                            continue
                        rr = runs(mask, off, end)
                        if rr and srch.check(base + off, data[off:end], rr):
                            placed[sym] = (base + off, "anchored")
                elif len(bases) > 1:
                    st["sections_split"] += 1
            add_claims(claims, func_places, st, variant, lib, member, funcs, placed, kinds, aliases,
                       mask, sec_unmasked)

    rows, conflicts = merge(claims, func_places)
    # method adjacent: a section found at several addresses is placed at the single copy whose
    # exact neighbours (rows of the same library) are members close to it in archive order
    row_at = {int(r["address"], 16) - B: r for r in rows}
    row_addrs = sorted(row_at)
    for m in multi:
        rank = member_rank[(m["variant"], m["lib"], m["member"])]
        good = []
        for h in m["hits"]:
            sides = []
            i = bisect.bisect_left(row_addrs, h)
            if i > 0:
                p = row_addrs[i - 1]
                r = row_at[p]
                if r["library"] == m["lib"] and h - ALIGN_SLACK <= p + int(r["size"]) <= h:
                    sides.append(rank - member_rank[(m["variant"], m["lib"], r["member"])])
            j = bisect.bisect_left(row_addrs, h + m["size"])
            if j < len(row_addrs) and row_addrs[j] <= h + m["size"] + ALIGN_SLACK:
                r = row_at[row_addrs[j]]
                if r["library"] == m["lib"]:
                    sides.append(member_rank[(m["variant"], m["lib"], r["member"])] - rank)
            if sides and all(0 < d <= ADJ_MEMBERS for d in sides):
                good.append(h)
        if len(good) != 1:
            continue
        st = lib_stats[(m["variant"], m["lib"])]
        st["sections_adjacent"] += 1
        placed = {sym: (good[0] + off, "adjacent") for off, end, sym in m["funcs"]}
        add_claims(claims, func_places, st, m["variant"], m["lib"], m["member"], m["funcs"], placed,
                   m["kinds"], m["aliases"], m["mask"], m["sec_unmasked"])
    rows, conflicts = merge(claims, func_places)
    return rows, conflicts, lib_stats, ambiguous, index


def main():
    # phase 36 (docs/133): --help used to be taken as a step name and wrote into symbols/
    if any(a in ("-h", "--help") for a in sys.argv[1:]):
        print(__doc__)
        return
    args = sys.argv[1:]
    if "--islands" in args:
        rows, data, valid, st = islands(args)
        zrows, _zdata, zvalid, zst = islands(args, zone=True)
        zrows = zone_filter(zrows, rows, zst)
        st.update({"zone SDK: " + k: v for k, v in zst.items()})
        st["zone SDK: correspondances exactes retrouvees"] = dict(zvalid)
        rows = rows + zrows
        out = Path(args[args.index("--out") + 1]) if "--out" in args else \
            ROOT / "symbols" / "sdk-analysis-names.csv"
        print(f"match_sdk_libs --islands: correspondances exactes des ilots retrouvees par la methode "
              f"semantique: {dict(valid)}")
        for k, v in sorted(st.items()):
            print(f"  {k}: {v}")
        if "--data" in args:
            with Path(args[args.index("--data") + 1]).open("w", newline="") as f:
                w = csv.writer(f, lineterminator="\n")
                w.writerow(["address", "symbol", "referenced_by"])
                for v, t, src in data:
                    w.writerow([f"{v:08X}", t, " ".join(src)])
        print(f"  variables (cibles de relocation hors du texte, une seule valeur): {len(data)}")
        if "--check" in args:
            with out.open() as f:
                allr = list(csv.DictReader(f))
            cur = sorted((r["address"], r["name"], r["confidence"]) for r in allr
                         if r["provenance"] == ISLAND_PROV and not hand_island(r))
            # same masking as write_islands: a row written by hand hides the generated row
            hand = {r["address"] for r in allr if r["provenance"] != ISLAND_PROV or hand_island(r)}
            new = sorted((r["address"], r["name"], r["confidence"]) for r in rows
                         if r["address"] not in hand)
            diff = sorted(set(cur) ^ set(new))
            for d in diff:
                print("  ecart", *d, "(CSV)" if d in set(cur) else "(outil)")
            print(f"match_sdk_libs --islands --check: {'OK' if not diff else 'ECARTS'} ({len(new)} lignes)")
            sys.exit(1 if diff else 0)
        n, shadowed = write_islands(rows, out)
        print(f"  {len(rows)} lignes {ISLAND_PROV} ({shadowed} masquees par une ligne a la main) -> {out}")
        return
    stats = "--stats" in args
    libdir = Path(args[args.index("--libs") + 1]) if "--libs" in args else \
        ROOT / "tools" / "external" / "katana-sdk-r10.1"
    out = Path(args[args.index("--out") + 1]) if "--out" in args else ROOT / "symbols" / "sdk-matches.csv"
    rom = (ROOT / "build" / "baserom.bin").read_bytes()
    if "--versions" in args:
        versions(rom, libdir)
        return
    rows, conflicts, lib_stats, ambiguous, index = match(rom, load_objects(libdir))
    extra_rows, extra_dropped = [], Counter()
    extras = [args[i + 1] for i, x in enumerate(args) if x == "--extra"]
    if extras:
        extra_rows, extra_dropped = match_extra(rom, libdir, extras, rows)
        rows = sorted(rows + extra_rows, key=lambda r: r["address"])
        print(f"match_sdk_libs --extra: {len(extra_rows)} lignes des bibliotheques recentes; ecartees: "
              + ", ".join(f"{k} {v}" for k, v in sorted(extra_dropped.items())))

    # phase 128: hand rows (HAND_EXACT_ROWS) and, without --extra, the rows of the newer libraries
    # are kept from the current file; a generated row at one of their addresses is dropped
    hand_rows, extra_kept = kept_rows(out, bool(extras), "--drop-extra" in args)
    fixed = {r["address"] for r in hand_rows + extra_kept}
    gen_names = Counter(r["name"] for r in rows if r["address"] not in fixed)
    for r in hand_rows + extra_kept:
        if gen_names[r["name"]]:
            print(f"match_sdk_libs: attention, {r['name']} ({r['address']}, ligne gardee) aussi place "
                  "ailleurs par la recherche")
    missing = sorted(set(HAND_EXACT_ROWS) - {r["address"] for r in hand_rows})
    if missing and out.exists():
        print(f"match_sdk_libs: lignes a la main absentes du fichier: {' '.join(missing)}")
    rows = sorted([r for r in rows if r["address"] not in fixed]
                  + [dict(r, _claims=[dict(method="kept", kind="kept", size=r["size"], unmasked=0, lib=r["library"],
                                           sec_unmasked=0, aliases=[])])
                     for r in hand_rows + extra_kept], key=lambda r: r["address"])
    if hand_rows or extra_kept:
        print(f"match_sdk_libs: {len(hand_rows)} lignes a la main gardees (HAND_EXACT_ROWS), "
              f"{len(extra_kept)} lignes des bibliotheques recentes gardees (sans --extra; "
              "--drop-extra pour les retirer)")

    if "--debug" in args:
        with Path(args[args.index("--debug") + 1]).open("w") as f:
            for r in rows:
                c = r["_claims"][0]
                f.write(f"{r['address']}\t{r['name']}\t{c['method']}\t{c['kind']}\t{c['size']}\t"
                        f"{c['unmasked']}\t{c['sec_unmasked']}\t{r['library']}\t{r['member']}\n")
    out.parent.mkdir(parents=True, exist_ok=True)
    cols = ["address", "name", "library", "member", "sdk_version", "variant", "size", "masked",
            "provenance", "confidence", "note"]
    with out.open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(cols)
        for r in rows:
            w.writerow([r[c] for c in cols])

    # CRC confrontation
    funcs = {int(r["address"], 16): r for r in csv.DictReader((ROOT / "symbols" / "functions.csv").open())}
    conf = Counter()
    contra, other = [], []
    for r in rows:
        a = int(r["address"], 16)
        zone = "sdk" if SDK_ZONE[0] <= a < SDK_ZONE[1] else "game"
        cur = funcs.get(a)
        if cur is None:
            conf[f"{zone}:absent"] += 1
            continue
        m = CRC.match(cur["name"])
        if cur["source"] == "DEFAULT":
            # FUN_xxx, or a thunk whose DEFAULT name is inherited from the thunked function
            conf[f"{zone}:default" if cur["name"].startswith("FUN_") else f"{zone}:thunk"] += 1
        elif m:
            if c_name(m.group(2)) in [r["name"]] + r["_claims"][0]["aliases"]:
                conf[f"{zone}:crc_confirmed"] += 1
            else:
                conf[f"{zone}:crc_contradiction"] += 1
                contra.append((r["address"], cur["name"], r["name"], r["library"], r["member"]))
        else:
            conf[f"{zone}:other_named"] += 1
            if cur["name"] != r["name"]:
                other.append((r["address"], cur["name"], cur["source"], r["name"]))
    matched = {int(r["address"], 16) for r in rows}
    crc_unconfirmed = Counter()
    for a, cur in funcs.items():
        m = CRC.match(cur["name"])
        if m and cur["source"] != "DEFAULT" and a not in matched:
            crc_unconfirmed[m.group(1)] += 1

    sdk_rows = [r for r in rows if SDK_ZONE[0] <= int(r["address"], 16) < SDK_ZONE[1]]
    print(f"match_sdk_libs: {len(rows)} unique exact matches ({len(sdk_rows)} in SDK area, "
          f"{len(rows) - len(sdk_rows)} in game text/system area), {len(conflicts)} name conflicts "
          f"-> {out.relative_to(ROOT) if out.is_relative_to(ROOT) else out}")
    if not stats:
        return
    print("\n== methods (rows)")
    for k, v in sorted(Counter(r["note"].split(" match")[0] for r in rows).items()):
        print(f"  {k:10} {v}")
    print("\n== per variant (claims before merging; a function may be counted in several libraries)")
    tot = defaultdict(Counter)
    for (v, lib), st in lib_stats.items():
        tot[v].update(st)
    keys = ["members", "functions", "section", "function", "anchored", "adjacent", "sections_exact",
            "sections_nomatch", "sections_multi", "sections_adjacent", "sections_split", "func_multi"]
    print("  " + "variant".ljust(8) + "".join(k[:10].rjust(11) for k in keys))
    for v, _ in VARIANTS:
        print("  " + v.ljust(8) + "".join(str(tot[v][k]).rjust(11) for k in keys))
    print("\n== per library (placed: functions placed by this variant/library; rows: retained "
          "addresses whose chosen claim is this library, SDK area / game+system area; "
          "claimed: retained addresses also claimed by this library)")
    per_lib = defaultdict(Counter)
    for r in rows:
        zone = "sdk" if SDK_ZONE[0] <= int(r["address"], 16) < SDK_ZONE[1] else "game"
        per_lib[(r["variant"], r["library"])][zone] += 1
    any_lib = Counter()
    for r in rows:
        for lib in {c["lib"] for c in r["_claims"]}:
            any_lib[lib] += 1
    print(f"  {'variant':8} {'library':20} {'funcs':>6} {'placed':>7} {'sdk':>5} {'game':>5} {'claimed':>8}")
    for (v, lib), st in sorted(lib_stats.items()):
        placed = st["section"] + st["function"] + st["anchored"] + st["adjacent"]
        pl = per_lib[(v, lib)]
        print(f"  {v:8} {lib:20} {st['functions']:6} {placed:7} {pl['sdk']:5} {pl['game']:5} {any_lib[lib]:8}")
    print("\n== symbol kinds (rows): " + ", ".join(
        f"{k} {v}" for k, v in sorted(Counter(r["_claims"][0]["kind"] for r in rows).items())))
    print("\n== CRC confrontation (functions.csv)")
    for k, v in sorted(conf.items()):
        print(f"  {k:24} {v}")
    print("  CRC names without exact match, per library:",
          ", ".join(f"{k} {v}" for k, v in sorted(crc_unconfirmed.items())))
    print("\n== CRC-named functions without exact match: comparison with the R10.1 symbol of the same "
          "name at the same address (address, name, R10.1 size / Ghidra size, differing unmasked "
          "bytes in the common length, library)")
    near = Counter()
    for a, cur in sorted(funcs.items()):
        m = CRC.match(cur["name"])
        if not m or cur["source"] == "DEFAULT" or a in matched:
            continue
        name = c_name(m.group(2))
        if name not in index:
            near["absent from R10.1"] += 1
            print(f"  {a:08X} {name} absent from R10.1")
            continue
        best = None
        for lib, member, data, mask in index[name]:
            ref = rom[a - B:a - B + len(data)]
            diff = sum(1 for i in range(len(data)) if i not in mask and data[i] != ref[i])
            if best is None or diff < best[0]:
                best = (diff, len(data), lib)
        near["differs"] += 1
        print(f"  {a:08X} {name} {best[1]}/{cur['size']} {best[0]} {best[2]}")
    print("  summary: " + ", ".join(f"{k} {v}" for k, v in sorted(near.items())))
    print("\n== contradictions with CRC names (address, CRC name, exact name, library, member)")
    for c in contra:
        print("  " + " ".join(c))
    print("\n== other non-default names differing from the exact name (address, current, source, exact)")
    for c in other:
        print("  " + " ".join(c))
    print("\n== name conflicts on one address (not written)")
    for a, names in conflicts:
        print(f"  {a + B:08X} {' / '.join(names)}")
    print(f"\n== ambiguous functions (several exact places, not written): {len(ambiguous)}")
    for v, lib, member, sym, n in ambiguous[:40]:
        print(f"  {v} {lib} {member} {sym} x{n}")


if __name__ == "__main__":
    main()
