#!/usr/bin/env python3
"""Relink A (phase 141, docs/246-relink-1.md): rebuild the decoded DP_ADDRESS.JPN (8C010000..8C419060,
sha1 cf11fa9e...) by a GNU link of the proof objects, with the rest of the image as blobs.

1. Every proof of the suite (tests/mwshc/*.c*, units/, shc/, sdk/, netsdk/, sdksrc/; not the
   counter-proofs) is compiled or read as tools/mw_compare.py does (same compiler per file:
   mwshc, r3, r3ide, Hitachi SHC by its listing, Katana/MSL library members, NETSDK104 SYSROF
   modules). Results are cached in build/relink/cache/ (key: source, shared headers, tools).
2. Each "@addr" function becomes a piece: its bytes at its address. A piece whose bytes differ
   from the image (outside relocated words) is dropped. Bytes of a non-R_SH_DIR32 relocation
   (bsr/bra of GNU libraries) that differ would be taken from the image and counted ("fixup").
   For an ELF object (mwshc output, Katana/MSL member) the base of each tagged section is known;
   the base of another section of the same object (strings, .data, .rodata, DSG/CSG of the
   libraries, static code) is deduced from the relocations of the placed sections (word of the
   image - addend), iterated. The bytes of these sections that no function piece gives become
   pieces too, if the whole section is identical to the image.
3. Each R_SH_DIR32 relocation becomes ".reloc ., R_SH_DIR32, SYMBOL" with the addend written in
   the word (GNU ld treats R_SH_DIR32 as partial_inplace and ignores the RELA addend of mwshc).
   A local symbol of a section of the same object points to the label of the piece that holds
   it ("@abs:", "@rel:"). A global symbol is linked to the piece that defines it when that piece is
   placed; otherwise its address is read from the image word (word - addend) and defined in the
   link script. A name that designates several addresses (static homonyms, "_malloc9" of two
   proofs...) keeps the majority address; the other references get a name of their own piece
   (NAME__pADDR). SHC listings and SYSROF modules give functions only (no section data).
4. Gaps (data, near functions, hand-written assembly, FUN_, padding) are blobs: ".incbin" of the
   decoded file at build time. No binary is versioned.
5. sh-elf-as, sh-elf-ld -T, sh-elf-objcopy -O binary, sha1; inventory in build/relink/.

Usage: tools/relink.sh  (sets the compiler environment as tools/run_proofs.sh, then runs this)
       python3 tools/relink.py [--jobs N] [--image build/disc/dp_address.dec] [--no-link]
"""
import argparse
import collections
import concurrent.futures as cf
import hashlib
import os
import pickle
import re
import shutil
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import mw_compare as mw  # noqa: E402

LOAD, END = 0x8C010000, 0x8C419060
SHA1 = "cf11fa9ec31cd363cb47f11c0bb62f084fa4ce19"
OUT = ROOT / "build" / "relink"
CACHE_VERSION = "relink-2"  # change it when extract() changes (the cache key holds the tools it calls)
LOCAL_NAME = re.compile(r"^($|@|_@|\.|_?L[0-9]+$|.*\$)")  # section symbols, literals, labels: names local to an object
PROOF_GLOBS = ["tests/mwshc/*.c", "tests/mwshc/*.cpp", "tests/mwshc/units/*.c", "tests/mwshc/units/*.cpp",
               "tests/mwshc/shc/*.c", "tests/mwshc/sdk/*.c", "tests/mwshc/netsdk/*.c", "tests/mwshc/sdksrc/*.c"]
# placement priority when two proofs tag the same bytes (any valid piece gives the same bytes)
PRIORITY = {"mwshc": 0, "shc": 1, "sdksrc": 2, "katana": 3, "netsdk": 4, "msl": 5}
TAG = re.compile(r"//\s*@addr\s+([0-9A-Fa-f]{8})\s+(\S+)")
LIB = re.compile(r"//\s*@library\s+(\S+)\s+(\S+)")


def proof_files():
    files = sorted({p for g in PROOF_GLOBS for p in ROOT.glob(g)}, key=lambda p: str(p.relative_to(ROOT)))
    out = []
    for p in files:
        t = p.read_text()
        if re.search(r"//\s*@expect-fail", t) or not TAG.search(t):
            continue
        out.append(str(p.relative_to(ROOT)))
    return out


def category(rel, text):
    libs = LIB.findall(text)
    if libs:
        if libs[0][0].startswith("netsdk104:"):
            return "netsdk"
        return "katana" if libs[0][0].startswith("katana:") else "msl"
    if mw.compiler_of(text).startswith("shc-"):
        return "sdksrc" if "/sdksrc/" in rel else "shc"
    return "mwshc"


def tree_hash(paths):
    h = hashlib.sha1()
    for p in paths:
        h.update(str(p).encode())
        h.update(p.read_bytes() if p.is_file() else b"")
    return h.hexdigest()


def cache_key(rel, text, tools_hash):
    h = hashlib.sha1((CACHE_VERSION + tools_hash + rel).encode())
    h.update(text.encode())
    libs = LIB.findall(text)
    if libs:
        for lib, _m in libs:
            p = mw.library_path(lib)
            st = p.stat() if p.exists() else None
            h.update(f"{p}:{st.st_size if st else -1}:{int(st.st_mtime) if st else -1}".encode())
    else:
        inc = mw.include_dir(ROOT / rel)
        h.update(tree_hash(sorted(inc.rglob("*"))).encode() if inc.is_dir() else b"")
        h.update(mw.compiler_of(text).encode())
    return h.hexdigest()


def elf_read(raw):
    """Sections, symbols and relocations of an ELF32 SH relocatable object (struct, as mw_compare)."""
    assert raw[:4] == b"\x7fELF", "ELF expected"
    shoff, = struct.unpack_from("<I", raw, 0x20)
    shentsize, shnum, shstrndx = struct.unpack_from("<HHH", raw, 0x2E)
    secs = []
    for i in range(shnum):
        nm, typ, flags, _a, off, size, link, info, _al, ent = struct.unpack_from("<IIIIIIIIII", raw, shoff + i * shentsize)
        secs.append(dict(nm=nm, type=typ, flags=flags, size=size, link=link, info=info, ent=ent,
                         data=raw[off:off + size] if typ != 8 else bytes(size)))
    so = shoff + shstrndx * shentsize
    stro, = struct.unpack_from("<I", raw, so + 16)
    for x in secs:
        x["name"] = raw[stro + x["nm"]:raw.index(b"\0", stro + x["nm"])].decode("latin-1")
    syms = []
    for x in secs:
        if x["type"] != 2:
            continue
        sto, = struct.unpack_from("<I", raw, shoff + x["link"] * shentsize + 16)
        for k in range(x["size"] // 16):
            n, val, _sz, info, _o, shndx = struct.unpack_from("<IIIBBH", x["data"], k * 16)
            syms.append(dict(name=raw[sto + n:raw.index(b"\0", sto + n)].decode("latin-1"), value=val,
                             shndx=shndx, bind=info >> 4, type=info & 0xF))
    rels = collections.defaultdict(list)  # section -> [(offset, symbol index, type, addend)]
    for x in secs:
        if x["type"] in (4, 9):
            step = 12 if x["type"] == 4 else 8
            for k in range(x["size"] // step):
                o, inf = struct.unpack_from("<II", x["data"], k * step)
                add = struct.unpack_from("<i", x["data"], k * step + 8)[0] if x["type"] == 4 else 0
                rels[x["info"]].append((o, inf >> 8, inf & 0xFF, add))
    for x in secs:
        del x["nm"]
        if x["type"] in (2, 3, 4, 9):
            x["data"] = b""  # not needed any more
    return dict(secs=secs, syms=syms, rels=dict(rels))


def member_bytes(lib, member):
    """Bytes of an ELF library member, as mw_compare.library_members selects it (None: not ELF)."""
    path = mw.library_path(lib)
    raw = path.read_bytes()
    want, _, nth = member.partition("#")
    if raw[:4] == b"\x7fELF":
        found = [raw] if want == path.name else []
    elif raw[:8] == b"!<arch>\n":
        found = [d for n, d in mw.ar_members(path) if n == want]
    else:
        return None
    k = int(nth or 1)
    return found[k - 1] if len(found) >= k and found[k - 1][:4] == b"\x7fELF" else None


def extract(args):
    """Worker: (rel, status, pieces, objects). A piece: dict(addr, data, rels, defname, tag, sec);
    sec = (object index, section index, offset of the piece in the section) for an ELF object
    (mwshc output, Katana/MSL member), else None (SHC listing, SYSROF module)."""
    rel, key, tmproot = args
    cfile = OUT / "cache" / f"{key}.pkl"
    if cfile.exists():
        return pickle.loads(cfile.read_bytes())
    src = ROOT / rel
    text = src.read_text()
    libs = LIB.findall(text)
    is_shc = not libs and mw.compiler_of(text).startswith("shc-")
    objects, objnames = [], []
    try:
        with tempfile.TemporaryDirectory(dir=tmproot) as tmp:
            funcs = mw.library_members(libs, tmp) if libs else mw.compile_source(src, [], tmp)
            if not libs and not is_shc:
                objects.append(dict(elf_read((Path(tmp) / "out.o").read_bytes()), gnu=False))
                objnames.append(None)
    except SystemExit as e:
        return rel, f"error: {str(e)[:300]}", [], []
    for lib, member in libs:
        raw = None if lib.startswith("netsdk104:") else member_bytes(lib, member)
        if raw is not None:
            objects.append(dict(elf_read(raw), gnu=lib.startswith("katana:")))
            objnames.append(member)

    def locate(key, extra):
        """(object, section, offset) of the function key of funcs."""
        member, name = None, key
        if libs and ":" in key and key.split(":", 1)[0] in objnames:
            member, name = key.split(":", 1)
        head = name.startswith(mw.HEAD)
        name = name[len(mw.HEAD):] if head else name[len(mw.DATA):] if name.startswith(mw.DATA) else name
        for oi, o in enumerate(objects):
            if member is not None and objnames[oi] != member:
                continue
            for y in o["syms"]:
                if y["name"] == name and 0 < y["shndx"] < len(o["secs"]):
                    return oi, y["shndx"], (0 if head else y["value"]) + extra
        return None
    pieces = []
    for m in TAG.finditer(text):
        addr, token = int(m.group(1), 16), m.group(2)
        want, s, e = mw.parse_slice(token)
        found = [want] if want in funcs else [n for n in funcs if want in n and mw.HEAD not in n and mw.DATA not in n]
        if len(found) != 1:
            continue
        f = funcs[found[0]] if s is None else mw.slice_func(funcs[found[0]], s, e)
        if f is None:
            continue
        data, _mask, rels = f
        name = found[0]
        if libs and ":" in name and name.split(":", 1)[0] in objnames:
            name = name.split(":", 1)[1]
        if name.startswith("@") or s is not None:
            defname = None  # pseudo-functions and slices define no symbol
        else:
            defname = "_" + name if is_shc else name
        pieces.append(dict(addr=addr, data=bytes(data), rels=list(rels), defname=defname, tag=token,
                           sec=locate(found[0], s or 0) if objects else None))
    res = (rel, "ok", pieces, objects)
    cfile.write_bytes(pickle.dumps(res))
    return res


def ident(n):
    return "G_" + re.sub(r"[^A-Za-z0-9_]", lambda m: f"_x{ord(m.group()):02x}", n)


def load_csv(path):
    import csv
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--jobs", type=int, default=os.cpu_count() or 8)
    ap.add_argument("--image", default=str(ROOT / "build" / "disc" / "dp_address.dec"),
                    help="decoded DP_ADDRESS.JPN (tools/decode_disc_image.py)")
    ap.add_argument("--no-link", action="store_true", help="stop after the assembly and the link script")
    ap.add_argument("--keep-differ", action="store_true",
                    help="keep a compiled piece that differs from the image (patch test, same addresses);"
                         " fails if such a piece overlaps the next one; the sha1 then differs")
    a = ap.parse_args()
    img_path = Path(a.image).resolve()
    if not img_path.is_file():
        mw.fail(f"missing {img_path} (run tools/decode_disc_image.py)")
    EXE = img_path.read_bytes()
    if len(EXE) != END - LOAD:
        mw.fail(f"{img_path}: {len(EXE)} bytes, {END - LOAD} expected")

    def w32(addr):
        return struct.unpack_from("<I", EXE, addr - LOAD)[0]

    (OUT / "cache").mkdir(parents=True, exist_ok=True)
    tmproot = OUT / "tmp"
    tmproot.mkdir(exist_ok=True)
    tools_hash = tree_hash([ROOT / "tools" / n for n in ("mw_compare.py", "sysrof.py")])

    # 1. objects
    files = proof_files()
    texts = {rel: (ROOT / rel).read_text() for rel in files}
    cats = {rel: category(rel, texts[rel]) for rel in files}
    jobs = [(rel, cache_key(rel, texts[rel], tools_hash), str(tmproot)) for rel in files]
    results, errors = [], []
    with cf.ProcessPoolExecutor(a.jobs) as ex:
        for rel, st, pieces, objs in ex.map(extract, jobs, chunksize=4):
            if st != "ok":
                errors.append((rel, st))
            results.append((rel, pieces, objs))
    for rel, st in errors:
        print(f"relink: {rel}: {st}", file=sys.stderr)
    if errors:
        mw.fail(f"relink: {len(errors)} proof(s) could not be compiled or read")

    stats = collections.Counter()

    def i32(data, off):
        return struct.unpack_from("<i", data, off)[0] if off + 4 <= len(data) else 0

    # 2. section bases of the ELF objects: from the tags, then from the relocations of the placed
    #    sections to the other sections of the same object (word of the image - addend), iterated;
    #    a deduced section is kept only if all its bytes are those of the image
    obase = collections.defaultdict(dict)   # (rel, object) -> {section: base}
    badsec = set()
    for rel, pieces, objs in results:
        for p in pieces:
            if p["sec"]:
                oi, si, off = p["sec"]
                b = p["addr"] - off
                if obase[(rel, oi)].setdefault(si, b) != b:
                    badsec.add((rel, oi, si))
    for rel, oi, si in badsec:
        obase[(rel, oi)].pop(si, None)
    objects = {(rel, oi): o for rel, _p, objs in results for oi, o in enumerate(objs)}

    def elf_range(rel, oi, si, base, lo, hi):
        """Relocations of section si of an object placed at base, for its bytes lo..hi:
        (dir32 {offset - lo: (name, addend)}, other offsets - lo, bad offsets - lo). A local symbol
        of a section with a known base becomes "@abs:TARGET"; another local "@loc:NAME"."""
        o = objects[(rel, oi)]
        sec, data = o["secs"][si], o["secs"][si]["data"]
        bases = obase[(rel, oi)]
        dir32, other, bad = {}, set(), set()
        for off, symi, typ, add in o["rels"].get(si, []):
            if not lo <= off < hi:
                continue
            y = o["syms"][symi]
            if typ != 1:
                other.update(range(off - lo, min(off + 4, hi) - lo))
                continue
            if off + 4 > hi:
                bad.update(range(off - lo, hi - lo))
                continue
            total = add + i32(data, off)
            local = 0 < y["shndx"] < len(o["secs"]) and y["bind"] == 0
            if local and y["shndx"] in bases:
                tgt = (bases[y["shndx"]] + y["value"] + total) & 0xFFFFFFFF
                dir32[off - lo] = (f"@abs:{tgt:08X}", 0)
                if not LOAD <= base + off < END or w32(base + off) != tgt:
                    bad.update(range(off - lo, off + 4 - lo))
            else:
                dir32[off - lo] = ((f"@loc:{y['name'] or o['secs'][y['shndx']]['name']}" if local else y["name"]), total)
        words = {k + j for k in dir32 for j in range(4)}
        ref = EXE[base + lo - LOAD:base + hi - LOAD]
        for i in range(hi - lo):
            if i not in words and i not in other and data[lo + i] != ref[i]:
                bad.add(i)
        return dir32, other, bad

    def section_ok(o, si, base):
        x = o["secs"][si]
        return (x["type"] == 1 and x["flags"] & 2 and x["size"] > 0 and LOAD <= base and base + x["size"] <= END)

    changed = True
    while changed:
        changed = False
        for (rel, oi), o in objects.items():
            bases = obase[(rel, oi)]
            ded = collections.defaultdict(collections.Counter)
            for si, b in list(bases.items()):
                for off, symi, typ, add in o["rels"].get(si, []):
                    y = o["syms"][symi]
                    if (typ != 1 or y["bind"] != 0 or not 0 < y["shndx"] < len(o["secs"]) or y["shndx"] in bases
                            or (rel, oi, y["shndx"]) in badsec or not LOAD <= b + off < END):
                        continue
                    total = add + i32(o["secs"][si]["data"], off)
                    ded[y["shndx"]][(w32(b + off) - total - y["value"]) & 0xFFFFFFFF] += 1
            for si, c in ded.items():
                if len(c) != 1 or not section_ok(o, si, next(iter(c))):
                    badsec.add((rel, oi, si))
                    continue
                b = next(iter(c))
                bases[si] = b
                if elf_range(rel, oi, si, b, 0, o["secs"][si]["size"])[2]:
                    del bases[si]
                    badsec.add((rel, oi, si))
                    stats["sections_deduced_differ"] += 1
                    continue
                stats["sections_deduced"] += 1
                changed = True

    # 3. function pieces checked against the image (ELF relocations when the object is known)
    cand = []  # (addr, end, prio, rel, piece)
    for rel, pieces, _objs in results:
        for p in pieces:
            addr, data = p["addr"], bytearray(p["data"])
            end = addr + len(data)
            stats["tags"] += 1
            if not (LOAD <= addr < end <= END):
                stats["tags_outside_file"] += 1
                continue
            ref = EXE[addr - LOAD:end - LOAD]
            defs = [(p["defname"], 0)] if p["defname"] else []
            if p["sec"] and p["sec"][1] in obase[(rel, p["sec"][0])]:
                oi, si, off = p["sec"]
                o = objects[(rel, oi)]
                dir32, other, bad = elf_range(rel, oi, si, addr - off, off, off + len(data))
                if o["secs"][si]["data"][off:off + len(data)] != p["data"]:
                    bad = {0}
                defs = [(y["name"], y["value"] - off) for y in o["syms"]
                        if y["shndx"] == si and y["bind"] == 1 and off <= y["value"] < off + len(data)] or defs
                stats["pieces_elf"] += 1
            else:
                dir32, other = {}, set()
                for off, name, typ, add in p["rels"]:
                    if typ == 1 or (typ == 0 and name.startswith("@sec:")):
                        dir32[off] = (name, add)
                    else:
                        other.update(range(off, off + 4))
                words = {o + k for o in dir32 for k in range(4)}
                bad = {i for i in range(len(data)) if i not in words and i not in other and data[i] != ref[i]}
                bad |= {o for o in dir32 if o + 4 > len(data)}
            if bad and not a.keep_differ:
                stats["pieces_differ"] += 1
                stats["pieces_differ_bytes"] += len(data)
                continue
            if bad:
                stats["pieces_kept_differ"] += 1
            fixups = 0
            for i in other:
                if i < len(data) and data[i] != ref[i]:
                    data[i] = ref[i]
                    fixups += 1
            q = dict(p, data=bytes(data), dir32=dir32, fixups=fixups, rel=rel, cat=cats[rel], kind="func", defs=defs,
                     differ=bool(bad))
            cand.append((addr, end, PRIORITY[cats[rel]], "/units/" not in rel, rel, q))
    cand.sort(key=lambda c: (c[0], c[2], c[3], -c[1], c[4]))
    placed, last, dropped = [], LOAD, []
    for addr, end, _p, _u, rel, q in cand:
        if addr < last and placed and placed[-1].get("differ") and addr != placed[-1]["addr"]:
            mw.fail(f"--keep-differ: {placed[-1]['rel']} ({placed[-1]['addr']:08X}) differs from the image and"
                    f" overlaps {rel} ({addr:08X}); it no longer fits in place (use pso-v2-ep2 tools/dc/make_patch.py --at)")
        if addr < last:
            stats["pieces_overlap"] += 1
            dropped.append((addr, end, rel, q["tag"]))
            continue
        placed.append(q)
        last = end
    cover = bytearray(END - LOAD)
    for q in placed:
        cover[q["addr"] - LOAD:q["addr"] - LOAD + len(q["data"])] = b"\1" * len(q["data"])
    for addr, end, rel, tag in dropped:
        lost = end - addr - cover[addr - LOAD:end - LOAD].count(1)
        if lost:  # bytes of a dropped piece that no placed piece gives
            stats["pieces_overlap_lost_bytes"] += lost
            print(f"relink: {rel} {addr:08X} {tag}: {lost} octets perdus (chevauchement)", file=sys.stderr)

    # 4. the rest of the sections with a known base (data of the objects, static code, pools,
    #    padding): the bytes no function piece gives, if the whole section is identical
    for (rel, oi), bases in sorted(obase.items()):
        o = objects[(rel, oi)]
        for si, b in sorted(bases.items()):
            x = o["secs"][si]
            if not section_ok(o, si, b):
                continue
            free = bytearray(cover[b - LOAD:b - LOAD + x["size"]])
            if free.count(0) == 0:
                continue
            dir32, other, bad = elf_range(rel, oi, si, b, 0, x["size"])
            if any(free[i] == 0 for i in bad):
                stats["sections_rest_differ"] += 1
                stats["sections_rest_differ_bytes"] += free.count(0)
                continue
            for k in dir32:   # a relocated word split by a function piece stays in the image
                if any(free[k + j] for j in range(4)) and not all(free[k + j] for j in range(4)):
                    for j in range(4):
                        free[k + j] = 1
            i = 0
            while i < x["size"]:
                if free[i]:
                    i += 1
                    continue
                j = i
                while j < x["size"] and not free[j]:
                    j += 1
                data = bytearray(x["data"][i:j])
                ref = EXE[b + i - LOAD:b + j - LOAD]
                fixups = 0
                for k in other:
                    if i <= k < j and data[k - i] != ref[k - i]:
                        data[k - i] = ref[k - i]
                        fixups += 1
                q = dict(addr=b + i, data=bytes(data), dir32={k - i: v for k, v in dir32.items() if i <= k < j},
                         fixups=fixups, rel=rel, cat=cats[rel], kind="sec", tag=f"{x['name']}+{i:#x}",
                         defs=[(y["name"], y["value"] - i) for y in o["syms"]
                               if y["shndx"] == si and y["bind"] == 1 and i <= y["value"] < j])
                placed.append(q)
                cover[b + i - LOAD:b + j - LOAD] = b"\1" * (j - i)
                stats["pieces_sec"] += 1
                i = j
    placed.sort(key=lambda q: q["addr"])
    for q in placed:
        q["label"] = f"P_{q['addr']:08X}"
    starts = [q["addr"] for q in placed]

    def piece_at(addr):
        import bisect
        k = bisect.bisect_right(starts, addr) - 1
        return placed[k] if k >= 0 and addr < placed[k]["addr"] + len(placed[k]["data"]) else None

    # 3. symbols: definitions by placed pieces, references read from the image words
    refs = collections.defaultdict(collections.Counter)
    defs = collections.defaultdict(list)
    for q in placed:
        for name, off in q["defs"]:
            defs[name].append((q, off, q["addr"] + off))
        for off, (name, add) in q["dir32"].items():
            if name.startswith(("@rel:", "@abs:")):
                continue
            refs[name][(w32(q["addr"] + off) - add) & 0xFFFFFFFF] += 1
    G, exported = {}, {}
    conflicts = {}
    for name in set(refs) | set(defs):
        c = collections.Counter(refs.get(name, {}))
        for _q, _o, ad in defs.get(name, []):
            c[ad] += 0  # a definition alone counts as an address
        best = max(c.items(), key=lambda kv: (kv[1], any(ad == kv[0] for _q, _o, ad in defs.get(name, []))))[0]
        G[name] = best
        if len(c) > 1 and refs.get(name):
            conflicts[name] = sorted(c)
        d = [(q, o) for q, o, ad in defs.get(name, []) if ad == best]
        if d:
            exported[name] = d[0]
    script_syms, aliases = {}, {}
    for name, addr in G.items():
        if name not in exported and refs.get(name):
            script_syms[ident(name)] = addr

    # 4. assembly, one file per proof
    sdir = OUT / "s"
    odir = OUT / "o"
    for d in (sdir, odir):
        shutil.rmtree(d, ignore_errors=True)
        d.mkdir(parents=True)
    byfile = collections.defaultdict(list)
    for q in placed:
        byfile[q["rel"]].append(q)
    nrel = collections.Counter()
    asm = []
    for fi, (rel, qs) in enumerate(sorted(byfile.items())):
        lines = [f"! {rel} ({cats[rel]})"]
        for q in qs:
            lab = q["label"]
            lines.append(f'\t.section .p{q["addr"]:08X},"ax",@progbits')
            labels = collections.defaultdict(list)
            for name, off in q["defs"]:
                if name in exported and exported[name][0] is q and exported[name][1] == off:
                    lines.append(f"\t.global {ident(name)}")
                    labels[off].append(ident(name))
            lines.append(f"\t.global {lab}")
            lines.append(f"{lab}:")
            data, buf, o = q["data"], [], 0

            def flush():
                if buf:
                    lines.append("\t.byte " + ",".join(buf))
                    buf.clear()
            while o < len(data):
                if o in labels:
                    flush()
                    lines += [f"{n}:" for n in labels.pop(o)]
                if o in q["dir32"]:
                    flush()
                    name, add = q["dir32"][o]
                    want = w32(q["addr"] + o)
                    if name.startswith("@rel:"):
                        sym, base = lab, q["addr"]
                        add += int(name[5:])
                        nrel["local"] += 1
                    elif name.startswith("@abs:"):
                        tgt = int(name[5:], 16)
                        t = piece_at(tgt)
                        if t is not None:  # a section of the same object, placed
                            sym, base, add = t["label"], t["addr"], tgt - t["addr"]
                            nrel["local"] += 1
                        else:              # a section of the object left in a blob
                            sym, base, add = f"A_{tgt:08X}", tgt, 0
                            aliases[sym] = tgt
                            nrel["local_blob"] += 1
                    else:
                        derived = (want - add) & 0xFFFFFFFF
                        if derived == G[name]:
                            sym, base = ident(name), G[name]
                            nrel["linked" if name in exported else "script"] += 1
                        else:
                            # one name per piece and per address (a piece of a GNU library can name two
                            # sections by the same empty section symbol)
                            k = q.setdefault("aliases", {}).setdefault((name, derived), len(q.get("aliases", {})))
                            sym = ident(name) + f"__p{q['addr']:08X}" + (f"_{k}" if k else "")
                            base = derived
                            aliases[sym] = derived
                            nrel["alias"] += 1
                    word = (want - base) & 0xFFFFFFFF
                    if word != add & 0xFFFFFFFF:
                        mw.fail(f"relink: {rel} {q['tag']} +{o:#x} {name}: word {want:08X} != {base:08X}{add:+d}")
                    lines.append(f"\t.reloc ., R_SH_DIR32, {sym}")
                    lines.append("\t.byte " + ",".join(str(x) for x in struct.pack("<I", word)))
                    o += 4
                else:
                    buf.append(str(data[o]))
                    o += 1
                    if len(buf) == 32:
                        flush()
            flush()
            if labels:
                mw.fail(f"relink: {rel} {q['tag']}: label inside a relocated word {dict(labels)}")
        p = sdir / f"f{fi:04d}.s"
        p.write_text("\n".join(lines) + "\n")
        asm.append(p)

    # 5. blobs
    blobs, cur = [], LOAD
    for q in placed:
        if q["addr"] > cur:
            blobs.append((cur, q["addr"]))
        cur = q["addr"] + len(q["data"])
    if cur < END:
        blobs.append((cur, END))
    bl = [f'\t.section .b{b:08X},"a",@progbits\n\t.incbin "{img_path}", {b - LOAD}, {e - b}' for b, e in blobs]
    (sdir / "blobs.s").write_text("\n".join(bl) + "\n")
    asm.append(sdir / "blobs.s")

    # 6. link script
    outsecs = sorted([(q["addr"], f".p{q['addr']:08X}") for q in placed] + [(b, f".b{b:08X}") for b, _e in blobs])
    ld = ["OUTPUT_FORMAT(elf32-shl)", "OUTPUT_ARCH(sh)"]
    ld += [f"{k} = 0x{v:08X};" for k, v in sorted({**script_syms, **aliases}.items())]
    ld.append("SECTIONS {")
    ld += [f"  {n} 0x{b:08X} : {{ KEEP(*({n})) }}" for b, n in outsecs]
    ld += ["  /DISCARD/ : { *(*) }", "}"]
    (OUT / "link.ld").write_text("\n".join(ld) + "\n")

    write_inventory(placed, blobs, EXE, stats, nrel, conflicts, exported, script_syms, aliases, cats, files)
    if a.no_link:
        return
    with cf.ThreadPoolExecutor(a.jobs) as ex:
        procs = list(ex.map(lambda s: subprocess.run(
            ["sh-elf-as", "--isa=sh4", "-little", "-o", str(odir / (s.stem + ".o")), str(s)],
            capture_output=True, text=True), asm))
    for s, r in zip(asm, procs):
        if r.returncode:
            mw.fail(f"sh-elf-as {s}: {r.stderr[:2000]}")
    elf = OUT / "dp_address.relink.elf"
    binf = OUT / "dp_address.relink.bin"
    r = subprocess.run(["sh-elf-ld", "-T", str(OUT / "link.ld"), "-o", str(elf), *sorted(map(str, odir.glob("*.o")))],
                       capture_output=True, text=True)
    if r.returncode:
        mw.fail(f"sh-elf-ld: {r.stderr[:3000]}")
    subprocess.run(["sh-elf-objcopy", "-O", "binary", str(elf), str(binf)], check=True)
    got = hashlib.sha1(binf.read_bytes()).hexdigest()
    (OUT / "dp_address.relink.sha1").write_text(f"{got}  dp_address.relink.bin\n")
    ok = got == SHA1 and binf.read_bytes() == EXE
    print(f"{got}  {binf.relative_to(ROOT)}  {'IDENTIQUE' if ok else 'DIFFÉRENT'} (attendu {SHA1})")
    if not ok:
        b = binf.read_bytes()
        if a.keep_differ:
            diff = [i for i in range(min(len(b), len(EXE))) if b[i] != EXE[i]]
            print(f"relink --keep-differ : {stats['pieces_kept_differ']} pièce(s) différente(s) gardée(s),"
                  f" {len(diff)} octets différents, premiers : " + " ".join(f"{LOAD + i:08X}" for i in diff[:10]))
            return
        diff = [i for i in range(min(len(b), len(EXE))) if b[i] != EXE[i]]
        print(f"relink: {len(b)} octets, {len(diff)} différents, premiers : "
              + " ".join(f"{LOAD + i:08X}" for i in diff[:10]), file=sys.stderr)
        sys.exit(1)


def write_inventory(placed, blobs, EXE, stats, nrel, conflicts, exported, script_syms, aliases, cats, files):
    n = END - LOAD
    origin = bytearray(n)   # 0 blob, else index of category + 1
    catnames = list(PRIORITY)
    objbytes = collections.Counter()
    fix = collections.Counter()
    for q in placed:
        a0 = q["addr"] - LOAD
        origin[a0:a0 + len(q["data"])] = bytes([catnames.index(q["cat"]) + 1]) * len(q["data"])
        objbytes[q["cat"]] += len(q["data"])
        objbytes[(q["cat"], q["kind"])] += len(q["data"])
        fix[q["cat"]] += q["fixups"]
    # classification of the blob bytes: memory-map region, then function extents
    regions = [(int(r["start"], 16), int(r["end"], 16), r["name"]) for r in load_csv(ROOT / "symbols/memory-map.csv")]
    funcs = sorted((int(r["address"], 16), int(r["size"] or 0), r["name"])
                   for r in load_csv(ROOT / "symbols/functions.csv"))
    asm = {int(r["address"], 16) for r in load_csv(ROOT / "symbols/handwritten-asm.csv")}
    placed_starts = {q["addr"] for q in placed}
    code_regions = {"game_text", "sinit_text", "sdk_text"}
    import bisect
    fstarts = [f[0] for f in funcs]

    def region(addr):
        for s, e, nm in regions:
            if s <= addr < e:
                return s, e, nm
        return addr, addr + 1, "?"
    blob_cls = collections.Counter()
    blob_funcs = collections.defaultdict(set)
    for b, e in blobs:
        a = b
        while a < e:
            rs, re_, rn = region(a)
            stop = min(e, re_)
            if rn not in code_regions:
                key = "données " + ("sdk_text_var" if rn.startswith("sdk_text_var") else rn)
                blob_cls[key] += stop - a
                a = stop
                continue
            k = bisect.bisect_right(fstarts, a) - 1
            nxt = fstarts[k + 1] if k + 1 < len(fstarts) else stop
            if k >= 0 and a < funcs[k][0] + funcs[k][1]:   # inside a function (functions.csv size)
                fstart, size, fname = funcs[k]
                stop = min(stop, fstart + size)
                if fstart in asm:
                    key = "code : assembleur à la main"
                elif fname.startswith("FUN_"):
                    key = "code : FUN_ (sans nom ni source)"
                elif fstart in placed_starts:
                    key = f"{rn} : reste d'une fonction placée"
                else:
                    key = f"{rn} : fonction sans objet (near, non prouvée)"
                blob_funcs[key].add(fstart)
            else:   # between functions: padding, pools, embedded data
                stop = min(stop, nxt) if nxt > a else stop
                key = f"{rn} : hors fonction (bourrage, données)"
            blob_cls[key] += stop - a
            a = stop
    total_obj = sum(v for k, v in objbytes.items() if isinstance(k, str))
    total_blob = sum(e - b for b, e in blobs)
    L = ["# Inventaire du relink A (tools/relink.py, phase 141, docs/246-relink-1.md)",
         f"fichier : 8C010000..8C419060, {n} octets",
         f"preuves lues : {len(files)} ; étiquettes @addr : {stats['tags']} ; pièces placées : {len(placed)}",
         f"pièces écartées : différentes de l'image {stats['pieces_differ']} ({stats['pieces_differ_bytes']} octets),"
         f" chevauchantes (doublons) {stats['pieces_overlap']}"
         f" (octets qu'aucune pièce placée ne donne : {stats['pieces_overlap_lost_bytes']}), hors fichier {stats['tags_outside_file']}",
         f"sections ELF : déduites des relocations {stats['sections_deduced']} (écartées car différentes :"
         f" {stats['sections_deduced_differ']}) ; restes de section écartés car différents : {stats['sections_rest_differ']}"
         f" ({stats['sections_rest_differ_bytes']} octets)",
         "",
         f"octets venant d'objets : {total_obj} ({100 * total_obj / n:.2f} %)"]
    for c in catnames:
        L.append(f"  {c:8} {objbytes[c]:9}  = fonctions {objbytes[(c, 'func')]} ({sum(1 for q in placed if q['cat'] == c and q['kind'] == 'func')} pièces)"
                 f" + reste des sections {objbytes[(c, 'sec')]} ({sum(1 for q in placed if q['cat'] == c and q['kind'] == 'sec')} pièces) ;"
                 f" octets de relocation non DIR32 repris de l'image : {fix[c]}")
    L.append(f"octets venant de l'image (blobs) : {total_blob} ({100 * total_blob / n:.2f} %), {len(blobs)} blobs")
    for k, v in sorted(blob_cls.items(), key=lambda kv: -kv[1]):
        nf = len(blob_funcs.get(k, ()))
        L.append(f"  {k:62} {v:9}" + (f"  ({nf} fonctions)" if nf else ""))
    L += ["",
          "relocations R_SH_DIR32 écrites : " + ", ".join(f"{k} {v}" for k, v in sorted(nrel.items())),
          "  linked = symbole défini par une pièce placée (vrai lien) ; script = adresse lue dans l'image ;",
          "  local = section du même objet (@rel, @abs) ; local_blob = section du même objet restée en blob ;",
          "  alias = nom en conflit ou symbole local sans section placée : nom propre à la pièce",
          f"symboles : {len(exported)} définis par une pièce, {len(script_syms)} par le script, {len(aliases)} alias",
          f"noms en conflit (plusieurs adresses) : {len(conflicts)}, dont "
          f"{sum(1 for k in conflicts if not LOCAL_NAME.match(k))} noms globaux (les autres : symboles de section,"
          " littéraux, étiquettes locales, homonymes par nature)"]
    for k in sorted(conflicts):
        if not LOCAL_NAME.match(k):
            L.append(f"  {k}: " + " ".join(f"{v:08X}" for v in conflicts[k]))
    (OUT / "inventory.txt").write_text("\n".join(L) + "\n")
    with open(OUT / "pieces.csv", "w") as f:
        f.write("address,size,category,kind,proof,tag,fixup_bytes\n")
        for q in placed:
            f.write(f"{q['addr']:08X},{len(q['data'])},{q['cat']},{q['kind']},{q['rel']},{q['tag']},{q['fixups']}\n")
    print("\n".join(L[:16 + len(blob_cls)]))


if __name__ == "__main__":
    main()
