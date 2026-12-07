#!/usr/bin/env python3
"""Proofs of sdk_text by the libraries of the Katana SDK (phase 123, docs/227-near-4-lot6.md).

Finds the functions of sdk_text (8C34D000-8C418C84, MAINANA payload 8C407A58-8C40B4FC excluded)
that are byte-identical, at their exact start, to a function of an ELF member of the Katana SDK
R10.1 (archives and objects of $KATANA_SDK_DIR/Gnu, default tools/external/katana-sdk-r10.1), and
writes proof files tests/mwshc/sdk/katana_<library>.c ("// @library katana:Gnu/LIB member",
"// @sym ADDR name", "// @addr ADDR symbol"), checked by tools/mw_compare.py like the other
"@library katana:" files (docs/226-near-3-lot5.md). Nothing of the SDK is written: member names,
symbol names and addresses only. Addresses come from symbols/functions.csv (@addr) and
symbols/functions.csv / symbols/globals.csv (@sym), never from the image.

Rules (same comparison as tools/mw_compare.py, which this tool imitates before writing):
  - the member function (code, literal pool and padding up to the next symbol of its section)
    equals the image at the start of a function of functions.csv, relocated words masked;
    relocations to the same section are checked against the function's address;
  - its length is at least 8 bytes (shorter: anchored only, phase 127 below) and at least the size of functions.csv (otherwise the bounds
    of functions.csv are to be reviewed: reported, not proved);
  - the symbol has the name of functions.csv (prefixes rNN.libX.a. and leading "_" ignored);
    a different name is reported, not proved (no renaming here);
  - a function shorter than 32 bytes needs a single occurrence in the image or the same name:
    the name rule above already requires the same name; the occurrence count is reported
    (--report, last column of proved.csv);
  - several members of the same name (versions, libX and libX_d): the one whose relocations agree
    with the image (same-section relocations, then named ones) is kept;
  - a relocation to a symbol known by name in functions.csv or globals.csv (one address) gets a
    "@sym": checked against the image; a name whose address disagrees with the image is reported
    (contradiction) and left masked; a function that still differs is not proved;
  - phase 124 (docs/228-near-5-lot6.md): a member function longer than its entry that covers other
    starts of functions.csv (static functions without a symbol in the member, formerly rejected
    "englobe") is proved by slices: one tag per start, "// @addr ADDR sym[0xS:0xE]" (bytes S to E of
    the member function, tools/mw_compare.py), from that start to the next one (the last slice ends
    with the member function). The whole member function must match at the entry (same name, the
    rules above); each slice must be at least as long as the size of its start in functions.csv
    (else "englobe-borne", nothing of the member is proved). The covered starts keep their names of
    functions.csv; a start proved by another file keeps its proof (no slice tag) and still bounds
    the slices. The slices of a member stand or fall together.

Phase 126 (docs/230-near-7-lot5.md): --sdk-version V proves by another release V of the SDK (e.g.
r11b), in $KATANA_SDK_DIR_<V> (default tools/external/katana-sdk-<v>, tools/mw_compare.py
katana_dir). Its files are tests/mwshc/sdk/katana_<v>_<library>.c, tagged
"// @library katana:<v>:Gnu/LIB member". A function already proved by any other file (R10.1 files of
sdk/ included) is not considered; R10.1 (no option) stays first and ignores the other releases.

Usage: python3 tools/sdk_library_proofs.py [--sdk-version V] [--write] [--report DIR] [--rows FILE]
  --write       (re)write tests/mwshc/sdk/katana_*.c (files of libraries no longer matching are
                removed); without it, only the counts are printed
  --report DIR  lists of the proved and rejected functions (CSV) in DIR
  --rows FILE   lines for symbols/proofs.csv (format of the @library rows of phase 122)
  --names FILE  (phase 127) names waiting for the passes (address,name,... like analysis-names.csv)
                laid over symbols/functions.csv for this run; after the passes the run without
                it gives the same files

Phase 127 (docs/231-near-8-lot5.md): a member function shorter than MIN_SIZE (8 bytes) is no
longer rejected outright: it is proved when it is anchored by a function proved by the same run
(the nearest proved start on one side or both, unproved starts skipped) of the same member and
section, at the offset given by the member's symbol table, and no side disagrees.

Phase 128 (docs/232-near-9-lot5.md): every same-name short candidate is tried by the anchoring;
"@head:sym[0xS:0xE]" slices prove the static code before sym, the first symbol of its section
(placed by sym's tag, whole head equal to the image); link order proves the members between two
placed archive neighbours that tile the gap exactly; prefix proves "sym[0x0:0xE]" when the body of
functions.csv and every PC-relative target it reaches are identical but the member differs after.
"""

import bisect
import csv
import os
import re
import struct
import sys
import tempfile
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import mw_compare as MC  # noqa: E402

B = 0x8C000000
SDK_TEXT = (0x8C34D000, 0x8C418C84)
MAINANA = (0x8C407A58, 0x8C40B4FC)
OUT = ROOT / "tests" / "mwshc" / "sdk"
MIN_SIZE = 8
SHORT = 32
PREFIX = re.compile(r"^r\d+[._]lib\w*?[._]a[._]")


VERSION = ""    # release of the SDK (--sdk-version, phase 126); "" is R10.1
OFFS = {}       # (lib, member) -> {symbol: (section index, offset)} (phase 127, anchored short functions)
SECS = {}       # (lib, member) -> {section index: (size, alignment)} of the executable sections (phase 128)


def exec_sections(raw):
    """{section index: (size, alignment)} of the executable PROGBITS sections of an ELF32 object."""
    shoff, = struct.unpack_from("<I", raw, 0x20)
    shentsize, shnum = struct.unpack_from("<HH", raw, 0x2E)
    out = {}
    for i in range(shnum):
        _n, typ, flags, _a, _o, size, _l, _i, align, _e = struct.unpack_from("<IIIIIIIIII", raw, shoff + i * shentsize)
        if typ == 1 and flags & 4:
            out[i] = (size, max(align, 1))
    return out


def sym_offsets(raw):
    """{symbol: (section index, value)} of the defined symbols of an ELF32 object (phase 127)."""
    shoff, = struct.unpack_from("<I", raw, 0x20)
    shentsize, shnum = struct.unpack_from("<HH", raw, 0x2E)
    secs = [struct.unpack_from("<IIIIIIIIII", raw, shoff + i * shentsize) for i in range(shnum)]
    out = {}
    for s in secs:
        if s[1] != 2:   # SHT_SYMTAB
            continue
        strtab = secs[s[6]]
        for k in range(s[5] // 16):
            st_name, value, _sz, _info, _other, shndx = struct.unpack_from("<IIIBBH", raw, s[4] + k * 16)
            if not 0 < shndx < shnum or not st_name:
                continue
            n0 = strtab[4] + st_name
            out.setdefault(raw[n0:raw.index(b"\0", n0)].decode(), (shndx, value))
    return out


def sdk_dir():
    return MC.katana_dir(VERSION)


def label():
    """Name of the release in the comments: R10.1, R11b..."""
    return VERSION[0].upper() + VERSION[1:] if VERSION else "R10.1"


def lib_tag(lib):
    """@library argument of a library "Gnu/x.a" of the release."""
    return f"katana:{VERSION}:{lib}" if VERSION else f"katana:{lib}"


def file_version(text):
    """Release of a generated file of tests/mwshc/sdk/ ("" for R10.1), from its @library line."""
    m = re.search(r"//\s*@library\s+(katana:\S+)", text)
    return MC.katana_split(m.group(1))[0] if m else None


def norm(name):
    """Name without the rNN.libX.a. prefix of functions.csv and without leading underscores."""
    return PREFIX.sub("", name).lstrip("_")


def members():
    """[(lib, member, {symbol: (data, mask, relocs)})] of every ELF member of Gnu/, in order;
    lib "Gnu/x.a" or "Gnu/x.obj" (a plain object is its own member); duplicate member names of
    an archive get "#N" (tools/mw_compare.py library_members)."""
    gnu = sdk_dir() / "Gnu"
    out = []
    with tempfile.TemporaryDirectory() as tmp:
        obj = Path(tmp) / "m.o"
        for path in sorted(gnu.iterdir()):
            if path.suffix not in (".a", ".obj"):
                continue
            lib = f"Gnu/{path.name}"
            if path.suffix == ".obj":
                items = [(path.name, path.read_bytes())]
            else:
                items = list(MC.ar_members(path))
            seen = defaultdict(int)
            for name, data in items:
                seen[name] += 1
                if data[:4] != b"\x7fELF":
                    continue
                mname = name if seen[name] == 1 else f"{name}#{seen[name]}"
                obj.write_bytes(data)
                try:
                    funcs = MC.parse_object(obj, local_relocs=True)
                except (AssertionError, struct.error, ValueError, IndexError):
                    continue
                out.append((lib, mname, funcs))
                OFFS[(lib, mname)] = sym_offsets(data)
                SECS[(lib, mname)] = exec_sections(data)
    return out


def read_csv(name):
    with (ROOT / "symbols" / name).open() as f:
        return list(csv.DictReader(f))


def known_names():
    """{normalised name: set of addresses} of functions.csv and globals.csv."""
    out = defaultdict(set)
    for r in read_csv("functions.csv"):
        out[norm(r["name"])].add(int(r["address"], 16))
    for r in read_csv("globals.csv"):
        out[norm(r["name"])].add(int(r["address"], 16))
    return out


def compare(funcs, tags, known, rom):
    """tools/mw_compare.py main(), in memory: {addr: (ok, [(reloc name, via)])} where the list
    names the checked relocations that disagree with the image (via 'tag' or 'sym')."""
    resolved = {}
    for addr, token in tags:
        want, s, _e = MC.parse_slice(token)
        resolved[want] = addr - (s or 0)

    def sym_address(name):
        if name in resolved:
            return resolved[name], "tag"
        bare = name[1:] if name.startswith("_") else name
        for addr, want in known:
            if "::" in want:
                cls, meth = want.rsplit("::", 1)
                if bare.startswith(f"{meth}__{len(cls)}{cls}"):
                    return addr, "sym"
            elif want in (name, bare) or bare.startswith(want + "__F"):
                return addr, "sym"
        return None, None

    res = {}
    for addr, token in tags:
        want, s, e = MC.parse_slice(token)
        data, mask, rels = funcs[want] if s is None else MC.slice_func(funcs[want], s, e)
        ref = rom[addr - B: addr - B + len(data)]
        ok = len(ref) == len(data) and all(data[i] == ref[i] for i in range(len(data)) if i not in mask)
        bad = []
        for off, name, typ, addend in rels:
            if name.startswith("@rel:"):
                target, via = addr + int(name[5:]), "rel"
            else:
                target, via = sym_address(name)
                if target is None and name.startswith("_"):
                    target, via = sym_address(name[1:])
            if target is None or typ != 1:
                continue
            got, = struct.unpack_from("<I", ref, off)
            if got != (target + addend) & 0xFFFFFFFF:
                ok = False
                bad.append((name, via))
        res[addr] = (ok, bad)
    return res


def sym_candidates(rels, known, exclude, syms):
    """Add to syms {relocation name: (address, @sym name)} the named R_SH_DIR32 relocations whose
    symbol has one address in functions.csv or globals.csv."""
    for _o, n, typ, _ad in rels:
        if typ != 1 or n.startswith("@rel:") or n in exclude:
            continue
        for v in (n, n[1:] if n.startswith("_") else None, n[2:] if n.startswith("__") else None):
            if not v:
                continue
            addrs = known.get(norm(v))
            if addrs and v.lstrip("_") == norm(v):
                if len(addrs) == 1:
                    syms.setdefault(n, (next(iter(addrs)), v))
                break
    return syms


def pc_refs(rom, addr, size):
    """[(offset from addr, width)] of the PC-relative targets of the code in [addr, addr+size):
    mov.l/mov.w/mova literals and bra/bt/bf targets (bsr calls left out) (phase 128, prefix)."""
    out = []
    for o in range(0, size, 2):
        w, = struct.unpack_from("<H", rom, addr - B + o)
        pc = o + 4
        if w >> 12 == 0xD or w >> 8 == 0xC7:            # mov.l @(disp,PC),Rn ; mova
            out.append(((pc & ~3) + (w & 0xFF) * 4, 4))
        elif w >> 12 == 0x9:                             # mov.w @(disp,PC),Rn
            out.append((pc + (w & 0xFF) * 2, 2))
        elif w >> 12 == 0xA:                             # bra
            d = w & 0xFFF
            out.append((pc + 2 * (d - 0x1000 if d & 0x800 else d), 0))
        elif w >> 8 in (0x89, 0x8B, 0x8D, 0x8F):         # bt bf bt/s bf/s
            d = w & 0xFF
            out.append((pc + 2 * (d - 0x100 if d & 0x80 else d), 0))
    return out


def matches_at(rom, addr, data, mask):
    ref = rom[addr - B: addr - B + len(data)]
    return len(ref) == len(data) and all(data[i] == ref[i] for i in range(len(data)) if i not in mask)


def occurrences(rom, data, mask, cap=2):
    """Number of even offsets of the image where data matches (masked bytes free), at most cap."""
    best, run, start = (0, 0), 0, 0
    for i in range(len(data) + 1):
        if i < len(data) and i not in mask:
            if run == 0:
                start = i
            run += 1
        else:
            if run > best[1] - best[0]:
                best = (start, start + run)
            run = 0
    s, e = best
    seg = data[s:e]
    n, pos = 0, rom.find(seg)
    while pos >= 0 and n < cap:
        p = pos - s
        if p >= 0 and p % 2 == 0 and matches_at(rom, B + p, data, mask):
            n += 1
        pos = rom.find(seg, pos + 1)
    return n


def base(token):
    """Symbol of an @addr token (a slice "sym[0xS:0xE]" names sym, phase 124)."""
    return MC.parse_slice(token)[0]


def proved_elsewhere():
    """Addresses proved by a passing file other than the generated files of this release
    (phase 126: the files of the other releases of sdk/ count as elsewhere)."""
    import match_units as MU
    return {a for a, f in MU.passing_tags().items()
            if not f.startswith("tests/mwshc/sdk/") or file_version((ROOT / f).read_text()) != VERSION}


def main():
    global VERSION
    args = sys.argv[1:]
    if "--sdk-version" in args:
        VERSION = args[args.index("--sdk-version") + 1].lower()
        if VERSION in ("r10.1", "") or not MC.KATANA_VERSION.match(VERSION + ":x"):
            VERSION = "" if VERSION == "r10.1" else sys.exit(f"sdk_library_proofs: bad --sdk-version {VERSION}")
    write = "--write" in args
    report = Path(args[args.index("--report") + 1]) if "--report" in args else None
    rows_out = Path(args[args.index("--rows") + 1]) if "--rows" in args else None
    names_file = Path(args[args.index("--names") + 1]) if "--names" in args else None
    if not (sdk_dir() / "Gnu").is_dir():
        print(f"sdk_library_proofs: Katana SDK not found: {sdk_dir()} (set {MC.katana_dir_var(VERSION)})",
              file=sys.stderr)
        return 2
    rom = (ROOT / "build" / "baserom.bin").read_bytes()
    fn = read_csv("functions.csv")
    if names_file:
        # phase 127 (docs/231-near-8-lot5.md): names waiting for the passes (format of
        # analysis-names.csv: address,name,...) laid over functions.csv for this run only
        with names_file.open() as f:
            pending = {int(r["address"], 16): r["name"] for r in csv.DictReader(f)}
        for r in fn:
            r["name"] = pending.get(int(r["address"], 16), r["name"])
    starts = sorted(int(r["address"], 16) for r in fn)
    targets = [(int(r["address"], 16), int(r["size"] or 0), r["name"]) for r in fn
               if SDK_TEXT[0] <= int(r["address"], 16) < SDK_TEXT[1]
               and not MAINANA[0] <= int(r["address"], 16) < MAINANA[1]]
    other = proved_elsewhere()
    known = known_names()
    mem = members()
    # index: first 4 bytes (unmasked) -> [(lib, member, sym)]
    index, slow = defaultdict(list), []
    for lib, mname, funcs in mem:
        for sym, (data, mask, _r) in funcs.items():
            if len(data) < 2 or sym.startswith(MC.HEAD):   # heads: phase 128, below
                continue
            if len(data) >= 4 and not mask & {0, 1, 2, 3}:
                index[data[:4]].append((lib, mname, sym))
            else:
                slow.append((lib, mname, sym))
    byid = {(lib, m): f for lib, m, f in mem}

    chosen = {}     # addr -> (lib, member, sym, size)
    slices = {}     # addr -> [(start, offset S, offset E)] of a member covering other starts (phase 124)
    fsize = {int(r["address"], 16): int(r["size"] or 0) for r in fn}
    fname_of = {int(r["address"], 16): r["name"] for r in fn}
    rejected = []   # (addr, name, category, detail)
    short_cands = {}  # addr -> candidate shorter than MIN_SIZE (phase 127: proved if anchored)
    anchored = {}   # addr -> anchoring starts (phase 127)
    for addr, size, name in targets:
        if addr in other:
            continue
        cands = []
        for lib, mname, sym in index.get(rom[addr - B: addr - B + 4], []) + slow:
            data, mask, _r = byid[(lib, mname)][sym]
            if matches_at(rom, addr, data, mask):
                cands.append((lib, mname, sym, len(data)))
        if not cands:
            continue
        same = [c for c in cands if norm(c[2]) == norm(name)]
        if not same:
            c = max(cands, key=lambda c: c[3])
            if c[3] >= MIN_SIZE:
                rejected.append((addr, name, "nom-different", f"{c[0]} {c[1]} {c[2]} ({c[3]} o.)"))
            continue
        # the candidate whose relocations agree best with the image: same-section relocations
        # must hold; a named symbol at another address is a name contradiction (counted)
        scored = []
        for c in same:
            f = byid[(c[0], c[1])]
            syms = sym_candidates(f[c[2]][2], known, (), {})
            ok, bad = compare({c[2]: f[c[2]]}, [(addr, c[2])],
                              sorted({(a, v) for a, v in syms.values()}), rom)[addr]
            hard = sum(1 for _n, via in bad if via != "sym")
            scored.append((hard, len(bad), -c[3], c[0], c[1], c))
        scored.sort(key=lambda x: x[:5])
        if scored[0][0]:
            c = scored[0][5]
            rejected.append((addr, name, "relocation", f"{c[0]} {c[1]} relocation interne differente"))
            continue
        c = scored[0][5]
        if c[3] < size:
            rejected.append((addr, name, "borne", f"{c[0]} {c[1]} membre {c[3]} o. contre {size} dans functions.csv"))
            continue
        # a member longer than the entry that covers other starts of functions.csv (static
        # functions without a symbol in the member): the proved extent would cut them (check_bodies)
        # phase 124: proved by slices, one per start (docs/228-near-5-lot6.md)
        i = bisect.bisect_right(starts, addr)
        inner = []
        while i < len(starts) and starts[i] < addr + c[3]:
            inner.append(starts[i])
            i += 1
        if inner:
            cuts = [addr] + inner + [addr + c[3]]
            short = [(x, y) for x, y in zip(cuts, cuts[1:]) if fsize.get(x, 0) > y - x]
            if short:
                x, y = short[0]
                rejected.append((addr, name, "englobe-borne", f"{c[0]} {c[1]} membre {c[3]} o. ; le debut "
                                 f"{x:08X} a {fsize[x]} o. dans functions.csv contre {y - x} avant {y:08X}"))
                continue
            slices[addr] = [(x, x - addr, y - addr) for x, y in zip(cuts, cuts[1:])]
        if c[3] < MIN_SIZE:
            if inner:
                rejected.append((addr, name, "trop-court", f"{c[0]} {c[1]} ({c[3]} o.) couvre un autre debut"))
            else:
                # phase 128: every same-name candidate without a hard relocation disagreement is
                # tried by the anchoring below (kmSetForwardClipping: libkamui2 kmDeletedFunc sorts
                # before libninja kmglobal, whose section anchors it)
                short_cands[addr] = [x[5] for x in scored if not x[0] and x[5][3] < MIN_SIZE]
            continue
        chosen[addr] = c
    # phase 127 (docs/231-near-8-lot5.md): a member function shorter than MIN_SIZE (same name,
    # identical bytes) is proved when it is anchored: the nearest start proved by this run on a
    # side (unproved starts skipped, a start proved by another file or by another member stops
    # the walk) is a function of the same member and section, and the member section placed by
    # that proof puts the short symbol exactly at its address; no side may disagree.
    anchor = {}     # proved start -> (lib, member, symbol, offset of the start in the symbol)
    for a, (lib, mname, sym, _ln) in chosen.items():
        for x, ss, _ee in slices.get(a, [(a, 0, 0)]):
            anchor.setdefault(x, (lib, mname, sym, ss))
    for addr, cl in sorted(short_cands.items()):
        contrary = False
        for k, c in enumerate(cl):
            offs = OFFS.get((c[0], c[1]), {})
            sec, val = offs.get(c[2], (None, None))
            votes = []
            i = bisect.bisect_left(starts, addr)
            for step in (-1, 1):
                j = i + step
                while 0 <= j < len(starts) and abs(starts[j] - addr) < 0x4000:
                    x = starts[j]
                    if x in anchor:
                        lib, mname, sym, ss = anchor[x]
                        if (lib, mname) == (c[0], c[1]) and sec is not None and offs.get(sym, (None,))[0] == sec:
                            votes.append((x - ss - offs[sym][1] == addr - val, x))
                        break
                    if x in other:
                        break
                    j += step
            if any(ok for ok, _x in votes) and all(ok for ok, _x in votes):
                chosen[addr] = c
                anchored[addr] = [x for _ok, x in votes]
                break
            contrary |= bool(votes)
            if k == len(cl) - 1:
                why = "ancrage contraire" if contrary else "sans ancrage"
                rejected.append((addr, fname_of[addr], "trop-court", f"{cl[0][0]} {cl[0][1]} ({cl[0][3]} o.) {why}"))
    # phase 128 (docs/232-near-9-lot5.md): prefix. A member function of the same name whose code
    # equals the image over the whole body of functions.csv, together with every literal and branch
    # target the body reaches (PC-relative), but that differs afterwards (pool or code of another
    # version of the member, e.g. libtcp os.obj): proved by the slice "sym[0x0:0xE]", E the first
    # differing byte (or the next start if it comes first), E >= the size of functions.csv.
    prefix = {}     # addr -> E
    seen = set(chosen) | {r[0] for r in rejected}
    by_norm = defaultdict(list)
    for lib, mname, funcs in mem:
        for sym in funcs:
            if not sym.startswith(MC.HEAD):
                by_norm[norm(sym)].append((lib, mname, sym))
    for addr, size, name in targets:
        if addr in other or addr in seen or size < MIN_SIZE:
            continue
        nxt = starts[bisect.bisect_right(starts, addr)] - addr if addr < starts[-1] else 0
        best = None
        for lib, mname, sym in by_norm.get(norm(name), []):
            data, mask, _r = byid[(lib, mname)][sym]
            ref = rom[addr - B: addr - B + len(data)]
            e = next((i for i in range(min(len(data), len(ref))) if i not in mask and data[i] != ref[i]),
                     min(len(data), len(ref)))
            e = min(e, nxt)
            if e < size or e == len(data) or e % 2:
                continue
            if all(0 <= t and t + w <= e for t, w in pc_refs(rom, addr, size)) and (best is None or e > best[0]):
                best = (e, lib, mname, sym)
        if best:
            e, lib, mname, sym = best
            chosen[addr] = (lib, mname, sym, e)
            slices[addr] = [(addr, 0, e)]
            prefix[addr] = e
    # phase 128 (docs/232-near-9-lot5.md): link order. Members whose functions are all shorter
    # than MIN_SIZE get no anchor of their own (mpv_mdec, mpv_mmc: "rts" stubs). The linker lays
    # the sections of an archive's members in archive order: when the nearest previous and next
    # members of the archive have their section placed by this run, and the members strictly
    # between them (all of them, empty ones included) tile the gap exactly (alignment of each
    # section), every function of those members equal to the image at its place and at a start
    # of functions.csv of the same name, the functions are proved ("ordre du lien").
    linkorder = {}  # addr -> (previous member, next member)
    placed = {}     # (lib, member) -> (section index, base address)
    for a, (lib, mname, sym, _ln) in chosen.items():
        o = OFFS.get((lib, mname), {}).get(sym)
        if o:
            placed.setdefault((lib, mname), (o[0], a - o[1]))
    order = defaultdict(list)
    for lib, mname, _f in mem:
        order[lib].append(mname)
    for lib, ms in order.items():
        k = 0
        while k < len(ms):
            if (lib, ms[k]) not in placed:
                k += 1
                continue
            j = k + 1
            while j < len(ms) and (lib, ms[j]) not in placed:
                j += 1
            if j == len(ms) or j == k + 1 or j - k > 5:
                k = j
                continue
            p_sec, p_base = placed[(lib, ms[k])]
            q_sec, q_base = placed[(lib, ms[j])]
            pos = p_base + SECS[(lib, ms[k])][p_sec][0]
            props, ok = [], True
            for mname in ms[k + 1:j]:
                secs = {sh: v for sh, v in SECS[(lib, mname)].items() if v[0]}
                if len(secs) > 1:
                    ok = False
                    break
                if not secs:
                    continue
                (sh, (size, align)), = secs.items()
                pos = (pos + align - 1) // align * align
                for sym, (data, mask, _r) in byid[(lib, mname)].items():
                    if sym.startswith(MC.HEAD):
                        ok = False      # static code without a start: not handled
                        break
                    sh2, val = OFFS[(lib, mname)][sym]
                    at = pos + val
                    if sh2 != sh or not matches_at(rom, at, data, mask) or norm(fname_of.get(at, "")) != norm(sym) \
                            or at in other or at in chosen:
                        ok = False
                        break
                    props.append((at, (lib, mname, sym, len(data))))
                if not ok:
                    break
                pos += size
            q_align = SECS[(lib, ms[j])][q_sec][1]
            if ok and props and (pos + q_align - 1) // q_align * q_align == q_base:
                for at, c in props:
                    chosen[at] = c
                    linkorder[at] = (ms[k], ms[j])
            k = j
    # phase 128 (docs/232-near-9-lot5.md): static code before the first symbol of a section
    # (pseudo-function "@head:sym" of tools/mw_compare.py). When sym is proved by this run at A,
    # the head runs from A - len(head) to A; if all of it equals the image (masked like a member
    # function), each start of functions.csv inside it gets a slice "@head:sym[0xS:0xE]" up to the
    # next start (the last one ends at A). Same rules as the slices of phase 124; they stand or
    # fall with sym's own tag.
    heads = {}      # first start -> (lib, member, "@head:sym", base)
    head_gap = []   # (head base, first start): head code before its first start (no start there)
    entry_at = {(c[0], c[1], c[2]): a for a, c in chosen.items()}
    for lib, mname, funcs in mem:
        for hs, (data, mask, _r) in funcs.items():
            if not hs.startswith(MC.HEAD):
                continue
            a0 = entry_at.get((lib, mname, hs[len(MC.HEAD):]))
            if a0 is None:
                continue
            hb = a0 - len(data)
            i = bisect.bisect_left(starts, hb)
            inner = []
            while i < len(starts) and starts[i] < a0:
                inner.append(starts[i])
                i += 1
            todo = [x for x in inner if x not in other and x not in chosen]
            if not todo:
                continue
            if not matches_at(rom, hb, data, mask):
                rejected.append((todo[0], fname_of.get(todo[0], ""), "tete", f"{lib} {mname} {hs} ({len(data)} o.) differe"))
                continue
            cuts = inner + [a0]
            short = [(x, y) for x, y in zip(cuts, cuts[1:]) if fsize.get(x, 0) > y - x]
            if short:
                x, y = short[0]
                rejected.append((todo[0], fname_of.get(todo[0], ""), "tete-borne",
                                 f"{lib} {mname} {hs} ; le debut {x:08X} a {fsize[x]} o. contre {y - x}"))
                continue
            first = todo[0]
            chosen[first] = (lib, mname, hs, len(data))
            slices[first] = [(x, x - hb, y - hb) for x, y in zip(cuts, cuts[1:])
                             if x == first or (x not in other and x not in chosen)]
            heads[first] = (lib, mname, hs, hb)
            if inner[0] != hb:
                head_gap.append((hb, inner[0]))
    # a covered start proved by its own member (a symbol of another member, e.g. a second static
    # copy) keeps that proof: no slice tag for it, it still bounds the slices
    own = set(chosen) - set(heads)
    rejected = [r for r in rejected if r[0] not in chosen]   # proved by a later rule (phase 128)

    # files: one per library, split when a tagged symbol is also defined by another member
    by_lib = defaultdict(list)
    for addr, (lib, mname, sym, ln) in sorted(chosen.items()):
        by_lib[lib].append((addr, mname, sym))
    files = {}      # file name -> (lib, [members], [(addr, sym)])
    for lib, items in sorted(by_lib.items()):
        stem = "katana_" + (re.sub(r"\W", "_", VERSION) + "_" if VERSION else "") + re.sub(r"\W", "_", Path(lib).stem if lib.endswith(".a") else Path(lib).name)
        chunks = []  # [members set, tags, symbol names of the members]
        for addr, mname, sym in items:
            names = set(byid[(lib, mname)])
            for ch in chunks:
                if mname in ch[0]:
                    if sym not in [s for _a, s in ch[1]]:
                        ch[1].append((addr, sym))
                        break
                    continue
                tagged = {s for _a, s in ch[1]}
                if not (names & tagged) and sym not in ch[2]:
                    ch[0].append(mname)
                    ch[1].append((addr, sym))
                    ch[2] |= names
                    break
            else:
                chunks.append([[mname], [(addr, sym)], set(names)])
        for k, (ms, tags, _n) in enumerate(chunks):
            out_tags = []
            for a, s in tags:
                if a in heads:
                    out_tags += [(x, f"{s}[0x{ss:X}:0x{ee:X}]") for x, ss, ee in slices[a]]
                elif a in slices:
                    out_tags += [(x, f"{s}[0x{ss:X}:0x{ee:X}]") for x, ss, ee in slices[a]
                                 if x == a or (x not in other and x not in own)]
                else:
                    out_tags.append((a, s))
            files[f"{stem}.c" if k == 0 else f"{stem}_{k + 1}.c"] = (lib, ms, out_tags)

    contradictions = []
    final = {}
    for fname, (lib, ms, tags) in sorted(files.items()):
        funcs = {}
        for m in ms:
            for s, v in byid[(lib, m)].items():
                funcs[f"{m}:{s}"] = v
                funcs.setdefault(s, v)
        tagged_names = {MC.parse_slice(s)[0] for _a, s in tags}
        # @sym candidates: named relocations of the tagged functions known by name (one address)
        syms = {}
        for _a, s in tags:
            sym_candidates(funcs[MC.parse_slice(s)[0]][2], known, tagged_names, syms)
        while True:
            known_list = sorted({(a, v) for a, v in syms.values()})
            res = compare(funcs, tags, known_list, rom)
            bad_syms = {n for _a, (ok, bad) in res.items() for n, via in bad if via == "sym"}
            if not bad_syms:
                break
            for n in sorted(bad_syms):
                contradictions.append((fname, n, syms[n][1], syms[n][0]))
                del syms[n]
        # the slices of a member stand or fall together (the whole member function is the proof)
        failed = {MC.parse_slice(s)[0] for a, s in tags if not res[a][0] and MC.parse_slice(s)[1] is not None}
        # phase 128: a head stands only with the tag of its symbol (the anchor)
        failed |= {MC.parse_slice(s)[0] for a, s in tags if MC.parse_slice(s)[0].startswith(MC.HEAD)
                   and not any(res[b][0] and base(t) == MC.parse_slice(s)[0][len(MC.HEAD):] for b, t in tags)}
        keep = [(a, s) for a, s in tags if res[a][0] and MC.parse_slice(s)[0] not in failed]
        for a, s in tags:
            if (a, s) not in keep:
                rejected.append((a, fname_of[a], "relocation", f"{lib} {s} {res[a][1]}"))
        if keep:
            # members actually needed
            need = sorted({m for m in ms if any(base(s) in byid[(lib, m)] and funcs[base(s)] is byid[(lib, m)][base(s)]
                                                 for _a, s in keep)})
            final[fname] = (lib, need, keep, sorted({(a, v) for a, v in syms.values()}))

    names = {int(r["address"], 16): r["name"] for r in fn}
    sizes = {int(r["address"], 16): int(r["size"] or 0) for r in fn}
    n_proved = sum(len(v[2]) for v in final.values())
    b_proved = sum(sizes[a] for v in final.values() for a, _s in v[2])
    tot = [a for a, _s, _n in targets]
    print(f"sdk_text functions: {len(tot)} ({sum(sizes[a] for a in tot)} bytes); proved elsewhere: "
          f"{len(other & set(tot))}")
    print(f"proved by the library: {n_proved} ({b_proved} bytes) in {len(final)} files")
    cat = defaultdict(int)
    for r in rejected:
        cat[r[2]] += 1
    print("rejected: " + ", ".join(f"{k} {v}" for k, v in sorted(cat.items())))
    print(f"name contradictions (@sym left masked): {len(contradictions)}")
    for c in contradictions:
        print(f"  {c[0]} {c[1]} -> {c[2]} {c[3]:08X} (functions.csv/globals.csv)")
    # short functions: occurrence counts (reported)
    short_multi = [a for v in final.values() for a, s in v[2] if MC.parse_slice(s)[1] is None
                   and len(byid[(v[0], next(m for m in v[1] if s in byid[(v[0], m)]))][s][0]) < SHORT]
    n_slices = sum(1 for v in final.values() for _a, s in v[2] if MC.parse_slice(s)[1] is not None)
    n_heads = len({(v[0], MC.parse_slice(s)[0]) for v in final.values() for _a, s in v[2]
                   if MC.parse_slice(s)[1] is not None})
    print(f"proved by slices (phase 124): {n_slices} starts of {n_heads} member functions")
    kept = {a for v in final.values() for a, _s in v[2]}
    lost = sorted(a for a, xs in anchored.items() if a in kept and not all(x in kept for x in xs))
    print(f"anchored short functions (< {MIN_SIZE} bytes, phase 127): {sum(1 for a in anchored if a in kept)}"
          + (f"; anchor not kept: {' '.join(f'{a:08X}' for a in lost)}" if lost else ""))
    print(f"short proved functions (< {SHORT} bytes, same name): {len(short_multi)}")
    print(f"prefix (phase 128): {sum(1 for a in prefix if a in kept)} functions "
          + " ".join(f"{a:08X}" for a in sorted(prefix) if a in kept))
    print(f"link order (phase 128): {sum(1 for a in linkorder if a in kept)} functions")
    n_head = sum(1 for v in final.values() for _a, t in v[2] if base(t).startswith(MC.HEAD))
    print(f"static code before the first symbol (@head, phase 128): {n_head} starts of "
          f"{len({(v[0], base(t)) for v in final.values() for _a, t in v[2] if base(t).startswith(MC.HEAD)})} heads"
          + (f"; head code before its first start (start missing in functions.csv?): "
             + " ".join(f"{hb:08X}-{x:08X}" for hb, x in head_gap
                        if any(base(t) == heads[f][2] for v in final.values() for _a, t in v[2]
                               for f in heads if heads[f][3] == hb)) if head_gap else ""))
    lib_count = defaultdict(int)
    for fname, v in final.items():
        lib_count[v[0]] += len(v[2])
    print("by library: " + ", ".join(f"{Path(k).name} {n}" for k, n in sorted(lib_count.items(), key=lambda x: -x[1])))

    if report:
        report.mkdir(parents=True, exist_ok=True)
        with (report / "rejected.csv").open("w") as f:
            for a, n, c, d in sorted(rejected):
                f.write(f"{a:08X},{n},{c},{d.replace(',', ';')}\n")
        with (report / "proved.csv").open("w") as f:
            for fname, (lib, ms, keep, _s) in sorted(final.items()):
                for a, tok in keep:
                    s, ss, ee = MC.parse_slice(tok)
                    data = None
                    for m in ms:
                        if s in byid[(lib, m)]:
                            data = byid[(lib, m)][s][0]
                            mm = m
                            break
                    if ss is not None:
                        data = data[ss:ee]
                    f.write(f"{a:08X},{names[a]},{sizes[a]},{len(data)},{lib},{mm},{tok},{fname},"
                            f"{occurrences(rom, data, byid[(lib, mm)][s][1]) if len(data) < SHORT and ss is None else ''}\n")
    if rows_out:
        with rows_out.open("w") as f:
            for fname, (lib, ms, keep, _s) in sorted(final.items()):
                for a, tok in sorted(keep):
                    s, ss, ee = MC.parse_slice(tok)
                    m = next(m for m in ms if s in byid[(lib, m)])
                    libname = Path(lib).stem
                    if s.startswith(MC.HEAD):   # phase 128
                        part = (f" tranche 0x{ss:X}-0x{ee:X} du code statique avant {s[len(MC.HEAD):]}"
                                " (premier symbole de sa section ; fonction statique sans symbole)")
                    else:
                        part = "" if ss is None else (f" tranche 0x{ss:X}-0x{ee:X} de la fonction {s}"
                                                      " (fonction statique sans symbole)" * (ss > 0)
                                                      or f" tranche 0x{ss:X}-0x{ee:X} de la fonction {s}")
                    if a in prefix:   # phase 128
                        part += (" ; prefixe : corps de functions.csv et litteraux qu'il lit identiques ;"
                                 " la suite du membre differe (autre version)")
                    if a in linkorder:   # phase 128
                        part += (f" ; ordre du lien : section du membre entre {linkorder[a][0]} et "
                                 f"{linkorder[a][1]} (voisins de l'archive places par leurs preuves)")
                    if a in anchored:   # phase 127
                        part += (f" ; moins de {MIN_SIZE} octets : ancree par "
                                 + " ".join(f"{x:08X}" for x in anchored[a]) + " (meme section du membre)")
                    f.write(f"{a:08X},symbols/functions.csv,{names[a]},fonction de {libname} (Katana SDK "
                            f"{label()} {lib} membre {m}){part} identique a l'octet,tests/mwshc/sdk/{fname}\n")
    if write:
        OUT.mkdir(parents=True, exist_ok=True)
        for old in OUT.glob("katana_*.c"):
            if old.name not in final and file_version(old.read_text()) == VERSION:
                old.unlink()
        for fname, (lib, ms, keep, syms) in sorted(final.items()):
            lines = [
                f"// @hypothesis sdk_text : fonctions de {lib} (Katana SDK {label()}, membres ELF) liees sans",
                "//   changement dans l'image : identiques a l'octet au debut exact d'une fonction de",
                "//   symbols/functions.csv, du meme nom, pool compris. Fichier genere par",
                "//   tools/sdk_library_proofs.py (phase 123, docs/227-near-4-lot6.md) ; ne pas editer a la main.",
            ]
            if VERSION:
                lines += [
                    f"//   Version {label()} du kit (phase 126, docs/230-near-7-lot5.md) : python3",
                    f"//   tools/sdk_library_proofs.py --sdk-version {VERSION} --write ; R10.1 ne la prouve pas.",
                ]
            lines += [
                "//",
                "// Pas de source a compiler : tools/mw_compare.py extrait les membres nommes par @library",
                f"// (bibliotheque hors depot, {MC.katana_dir_var(VERSION)}, defaut "
                f"tools/external/katana-sdk-{VERSION or 'r10.1'}) et compare",
                "// chaque fonction etiquetee @addr. Sans la bibliotheque, tools/run_proofs.sh saute ce fichier.",
                "// Ce fichier ne contient aucun octet de la bibliotheque ni de la baserom. Ces fonctions ne",
                "// comptent ni dans matched ni dans shc_matched (tools/coverage.py : sdk_matched).",
                "//",
            ]
            if any(MC.parse_slice(s)[1] is not None for _a, s in keep):
                lines += [
                    "// Etiquettes \"sym[0xS:0xE]\" (phase 124, docs/228-near-5-lot6.md) : tranche S a E de la",
                    "//   fonction sym du membre, d'un debut de symbols/functions.csv au suivant ; le symbole du",
                    "//   membre couvre aussi des fonctions statiques sans symbole, qui gardent leur nom.",
                    "//",
                ]
            if any(base(s).startswith(MC.HEAD) for _a, s in keep):
                lines += [
                    "// Etiquettes \"@head:sym[0xS:0xE]\" (phase 128, docs/232-near-9-lot5.md) : tranche du",
                    "//   code statique qui precede sym, premier symbole de sa section dans le membre (fonctions",
                    "//   statiques sans symbole) ; placee par l'etiquette de sym, elles tombent avec elle.",
                    "//",
                ]
            lines += [f"// @library {lib_tag(lib)} {m}" for m in ms]
            if syms:
                lines += ["//", "// Symboles appeles ou lus (adresses de symbols/functions.csv et symbols/globals.csv) :"]
                lines += [f"// @sym {a:08X} {v}" for a, v in syms]
            lines += [""]
            lines += [f"// @addr {a:08X} {s}" for a, s in sorted(keep)]
            (OUT / fname).write_text("\n".join(lines) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
