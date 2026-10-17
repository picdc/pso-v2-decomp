#!/usr/bin/env python3
"""Name SDK functions by exact matching with the Katana SDK R10.1 libraries (phase 4, US1).

Inputs (outside the repository, see tools/fetch_katana_libs.py and docs/16-sdk-libraries.md):
  ../misc/katana-sdk-r10.1/Mwerks/  CodeWarrior variant (ar archives of ELF objects, .elf objects)
  ../misc/katana-sdk-r10.1/Gnu/     GNU variant (same layout)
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

Usage: python3 -I tools/match_sdk_libs.py [--libs DIR] [--stats] [--out FILE]
       python3 -I tools/match_sdk_libs.py --versions [--libs DIR]
  --stats     print per-variant / per-library statistics, CRC confrontation, ambiguities
  --debug F   also write a TSV of the retained rows (method, symbol kind, unmasked bytes)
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


def main():
    args = sys.argv[1:]
    stats = "--stats" in args
    libdir = Path(args[args.index("--libs") + 1]) if "--libs" in args else \
        ROOT.parent / "misc" / "katana-sdk-r10.1"
    out = Path(args[args.index("--out") + 1]) if "--out" in args else ROOT / "symbols" / "sdk-matches.csv"
    rom = (ROOT / "build" / "baserom.bin").read_bytes()
    if "--versions" in args:
        versions(rom, libdir)
        return
    srch = Searcher(rom)

    claims = defaultdict(list)  # rom offset -> [claim]
    lib_stats = defaultdict(Counter)  # (variant, lib) -> counters
    func_places = defaultdict(set)  # (variant, lib, member, sym) -> set of offsets
    ambiguous = []
    index = defaultdict(list)  # C name -> [(lib, member, bytes, masked offsets)] (first variant)
    member_rank = {}  # (variant, lib, member) -> position in the archive
    multi = []  # sections placed at several addresses (method adjacent)
    for variant, lib, member, raw in load_objects(libdir):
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
