#!/usr/bin/env python3
"""sdk_equiv: functions of sdk_text equal to a library member except for words checked by name
(phase 132, docs/236-near-13-lot3.md).

sdk_matched (tools/coverage.py) counts the functions byte-identical to a member of a library of
the kits (tests/mwshc/sdk/, tests/mwshc/netsdk/). Hitachi SHC does not relocate the PC-relative
words: a "bsr"/"bra" to another function of the module and a "mov.l @(disp,PC)" that reads a
literal of a pool shared with a neighbour change when the module is laid out differently. This
tool proves a SEPARATE indicator, sdk_equiv ("identical up to calls and literals checked by
name"); it is never added to sdk_matched.

Rule. A function of sdk_text (functions.csv, 8C34D000-8C418C84, MAINANA excluded) not proved by
tests/mwshc is compared word by word to every function of the same name (leading "_" ignored,
case kept) of a code section of a Hitachi SYSROF module (Katana SDK R10.1 Hitachi/*.lib and *.obj,
NETSDK104 SHINOBI/LIB/*.LIB). The member function runs from its symbol to the next one of its
section (pool and padding included). It is accepted when:
  - it has at least MIN_SIZE (8) bytes and at least the size of functions.csv, and does not run
    past the next start of functions.csv;
  - every word outside the member's relocations is equal to the image, except:
      (a) "bsr"/"bra" in both: the member's target is the start of a symbol S of the same section
          and the image's target is the start of the function named S in functions.csv;
      (b) "mov.l @(disp,PC),Rn" in both, same Rn: the literal read in the image is worth what the
          member's literal is worth: same constant (no relocation), or the address (plus addend)
          of the same name: an external (functions.csv, a single address; else globals.csv), a
          symbol of the same code section (function of that name) or a named symbol of a data
          section (globals.csv of that name, offset inside the symbol kept);
      (c) "mov.w @(disp,PC),Rn" in both, same Rn: same 16-bit constant;
  - every relocated word of the member is checked: an external known by name (functions.csv,
    a single address, else globals.csv) must hold its address plus addend ("@sym"); a pointer
    into the same code section must hold the address of the function of that name (or the
    same offset of this function); other relocations (unknown externals, data sections) are
    masked, as in sdk_matched.
Any other difference refuses the function. When several members are accepted, the one with
the fewest differing words is kept (then kit, library and module order).

Output: tests/mwshc/sdk/equiv_<kit>_<library>.equiv (not .c: never compiled, never counted by
tools/match_units.py as @addr). Tags: "// @library LIB MODULE", "// @sym ADDR name" (externals
checked), "// @equiv ADDR symbol MODULE" and one "//   +OFF kind name ADDR [prouvee]" per
differing word (offset in the function, kind bsr/bra/lit/litw/rel, member's symbol, image's
address). Nothing of the libraries nor of the image is written: names and addresses only.
tests/mwshc/sdk/equiv_contre.equiv lists the counter-proofs ("// @refuse ADDR name"): real code
differences that must be refused; --check also checks synthetic mutations of accepted functions
(a changed opcode, a call to another function, another literal) are refused.

Usage: python3 tools/sdk_equiv.py [--write] [--check] [--report FILE]
  (none)    counts only
  --write   (re)write tests/mwshc/sdk/equiv_*.equiv (equiv_contre.equiv is kept)
  --check   the files on disk are those the rule gives, the counter-proofs are refused
            (exit 1 otherwise); skipped (exit 0) without the libraries, like tools/run_proofs.sh
  --report  every candidate of sdk_text with its verdict (CSV)
"""

import csv
import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import mw_compare as MC  # noqa: E402
import sysrof  # noqa: E402

B = 0x8C000000
SDK_TEXT = (0x8C34D000, 0x8C418C84)
MAINANA = (0x8C407A58, 0x8C40B4FC)
OUT = ROOT / "tests" / "mwshc" / "sdk"
CONTRE = OUT / "equiv_contre.equiv"
MIN_SIZE = 8
PREFIX = re.compile(r"^r\d+[._]lib\w*?[._]a[._]")
KITS = ("katana", "netsdk104", "katana-elf", "katana_r11b-elf")


def norm(name):
    return PREFIX.sub("", name).lstrip("_")


def read_csv(name):
    with open(ROOT / "symbols" / name, newline="") as f:
        return list(csv.DictReader(f))


def libraries():
    """[(kit, tag of @library, path)] of the SYSROF libraries and objects, then of the ELF
    archives (Gnu/*.a of R10.1 and R11b), in a fixed order."""
    out = []
    hit = MC.katana_dir() / "Hitachi"
    if hit.is_dir():
        for p in sorted(hit.iterdir(), key=lambda p: p.name.lower()):
            if p.suffix.lower() in (".lib", ".obj"):
                out.append(("katana", f"katana:Hitachi/{p.name}", p))
    net = MC.netsdk104_path("TCP.LIB").parent
    if net.is_dir():
        for p in sorted(net.iterdir(), key=lambda p: p.name.lower()):
            if p.suffix.lower() == ".lib":
                out.append(("netsdk104", f"netsdk104:{p.name}", p))
    for ver, kit in (("", "katana-elf"), ("r11b", "katana_r11b-elf")):
        gnu = MC.katana_dir(ver) / "Gnu"
        if gnu.is_dir():
            for p in sorted(gnu.glob("*.a"), key=lambda p: p.name.lower()):
                out.append((kit, f"katana:{ver + ':' if ver else ''}Gnu/{p.name}", p))
    return out


def elf_modules(path):
    """[(member name, module)] of an ar archive of ELF32 SH objects, the module in the layout of
    sysrof.parse_module (sections with kind, defs, data) and relocations already resolved as
    (kind, target, constant): ("ext", name, addend) for an undefined symbol, ("sec", section,
    value + addend) for a defined one (GNU as for SH keeps the addend in place: added), ("other",
    ...) for anything but R_SH_DIR32 (refused by compare)."""
    out = []
    for mn, raw in MC.ar_members(path):
        if raw[:4] != b"\x7fELF" or raw[4] != 1 or raw[5] != 1:
            continue
        shoff, = struct.unpack_from("<I", raw, 0x20)
        shentsize, shnum = struct.unpack_from("<HH", raw, 0x2E)
        secs = [struct.unpack_from("<IIIIIIIIII", raw, shoff + i * shentsize) for i in range(shnum)]
        mod = {"sections": [], "defs": [], "data": {}, "relocs": {}, "elf": True}
        for i, (_n, typ, flags, _a, off, size, _l, _i, align, _e) in enumerate(secs):
            code = typ == 1 and flags & 4
            mod["sections"].append({"name": str(i), "size": size, "align": align,
                                    "kind": sysrof.CODE if code else 0x10})
            mod["data"][i] = raw[off:off + size] if typ == 1 else bytes(size)
            mod["relocs"][i] = []
        syms = []
        for s in secs:
            if s[1] != 2:   # SHT_SYMTAB
                continue
            strtab = secs[s[6]]
            for k in range(s[5] // 16):
                st_name, value, _sz, info, _o, shndx = struct.unpack_from("<IIIBBH", raw, s[4] + k * 16)
                n0 = strtab[4] + st_name
                name = raw[n0:raw.index(b"\0", n0)].decode("latin-1") if st_name else ""
                syms.append((name, value, info, shndx))
                typ, bind = info & 0xF, info >> 4
                if name and 0 < shndx < shnum and typ != 3:
                    code = mod["sections"][shndx]["kind"] == sysrof.CODE
                    # code: functions and global labels (as tools/mw_compare.py); data: any name
                    if not code or typ == 2 or (typ == 0 and bind == 1):
                        mod["defs"].append((name, shndx, value, 0 if code else 0x20))
        for s in secs:
            if s[1] != 4:   # SHT_RELA
                continue
            tgt = s[7]
            for k in range(s[5] // s[9]):
                o, r_info, addend = struct.unpack_from("<IIi", raw, s[4] + k * s[9])
                name, value, _info, shndx = syms[r_info >> 8]
                if r_info & 0xFF != 1 or o + 4 > len(mod["data"][tgt]):
                    mod["relocs"][tgt].append((o, ("other", r_info & 0xFF, 0)))
                    continue
                inplace, = struct.unpack_from("<i", mod["data"][tgt], o)
                if shndx == 0:
                    mod["relocs"][tgt].append((o, ("ext", name, addend + inplace)))
                elif 0 < shndx < shnum:
                    mod["relocs"][tgt].append((o, ("sec", shndx, value + addend + inplace)))
                else:
                    mod["relocs"][tgt].append((o, ("other", shndx, 0)))
        out.append((mn, mod))
    return out


def load_index(libs):
    """{name: [candidate]} of the functions of the code sections of every module."""
    idx = {}
    for kit, tag, path in libs:
        try:
            mods = elf_modules(path) if kit.endswith("-elf") else list(sysrof.library_modules(path))
        except Exception:  # noqa: BLE001 (not a SYSROF file / not an ar archive of ELF objects)
            continue
        for mn, data in mods:
            if isinstance(data, dict):
                mod = data
            else:
                try:
                    mod = sysrof.parse_module(data)
                except Exception:  # noqa: BLE001
                    continue
            for sec, info in enumerate(mod["sections"]):
                if info["kind"] != sysrof.CODE:
                    continue
                defs = sorted((v, n) for n, s, v, _k in mod["defs"] if s == sec)
                content = bytes(mod["data"][sec])
                rel = {}
                for off, expr in mod["relocs"][sec]:
                    if mod.get("elf"):
                        rel[off] = expr     # (kind, target, constant) already
                        continue
                    k, t, c = sysrof.reloc_target(mod, expr)
                    if off + 4 > len(content):
                        continue
                    w, = struct.unpack_from("<I", content, off)
                    rel[off] = (k, t, c + w)
                at = {}
                for v, n in defs:
                    at.setdefault(v, n)
                for i, (v, n) in enumerate(defs):
                    stop = min([x for x, _ in defs if x > v] + [info["size"]])
                    idx.setdefault(norm(n), []).append({
                        "kit": kit, "lib": tag, "module": mn, "sym": n, "start": v, "stop": stop,
                        "sec": sec, "content": content, "rel": rel, "at": at, "mod": mod})
    return idx


class Image:
    def __init__(self, rom=None):
        self.rom = rom if rom is not None else (ROOT / "build" / "baserom.bin").read_bytes()
        self.funcs = {}
        self.byname = {}
        for r in read_csv("functions.csv"):
            a = int(r["address"], 16)
            self.funcs[a] = (int(r["size"] or 0), r["name"])
            self.byname.setdefault(norm(r["name"]), set()).add(a)
        self.starts = sorted(self.funcs)
        self.glob = {}
        for r in read_csv("globals.csv"):
            self.glob.setdefault(norm(r["name"]), set()).add(int(r["address"], 16))
        import match_units
        self.proved = set(match_units.passing_tags())

    def w16(self, a):
        return struct.unpack_from("<H", self.rom, a - B)[0]

    def w32(self, a):
        return struct.unpack_from("<I", self.rom, a - B)[0]

    def func_addr(self, name):
        s = self.byname.get(norm(name), set())
        return next(iter(s)) if len(s) == 1 else None

    def named_addr(self, name):
        """Address of an external by name: functions.csv (one address), else globals.csv."""
        a = self.func_addr(name)
        if a is not None:
            return a
        s = self.glob.get(norm(name), set())
        return next(iter(s)) if len(s) == 1 else None

    def next_start(self, a):
        import bisect
        i = bisect.bisect_right(self.starts, a)
        return self.starts[i] if i < len(self.starts) else None


def branch_target(w, pc):
    d = w & 0xFFF
    return pc + 4 + 2 * (d - 0x1000 if d & 0x800 else d)


def data_symbol(cand, sec, off):
    """(name, offset in it) of the named symbol of a data section containing off, else None."""
    best = None
    for n, s, v, _k in cand["mod"]["defs"]:
        if s == sec and v <= off and (best is None or v > best[1]):
            best = (n, v)
    return (best[0], off - best[1]) if best else None


def literal_value(img, cand, pl):
    """What the member's literal at section offset pl is worth in the image, by name:
    ("const", v) | ("addr", address, name) | None (not checkable)."""
    content, rel = cand["content"], cand["rel"]
    r = rel.get(pl)
    if r is None:
        if pl + 4 > len(content) or any(o in rel for o in range(pl - 3, pl)):
            return None
        return ("const", struct.unpack_from("<I", content, pl)[0], "")
    kind, t, add = r
    if kind == "ext":
        a = img.named_addr(t)
        return ("addr", a + add, t) if a is not None else None
    if kind == "sec" and t == cand["sec"]:
        if add in cand["at"]:
            a = img.func_addr(cand["at"][add])
            return ("addr", a, cand["at"][add]) if a is not None else None
        return None
    if kind == "sec":
        ds = data_symbol(cand, t, add)
        if ds is None:
            return None
        s = img.glob.get(norm(ds[0]), set())
        if len(s) != 1:
            a = img.func_addr(ds[0])
            if a is None:
                return None
            return ("addr", a + ds[1], ds[0] + ("+0x%X" % ds[1] if ds[1] else ""))
        return ("addr", next(iter(s)) + ds[1], ds[0] + ("+0x%X" % ds[1] if ds[1] else ""))
    return None


def pc_target(w, pc):
    """(kind, target) of a PC-relative instruction at pc, else None."""
    t = w >> 12
    if t in (0xA, 0xB):
        return ("bsr" if t == 0xB else "bra", branch_target(w, pc))
    if w >> 8 in (0x89, 0x8B, 0x8D, 0x8F):
        d = w & 0xFF
        return ("bt/bf", pc + 4 + 2 * (d - 0x100 if d & 0x80 else d))
    if t == 0x9:
        return ("litw", pc + 4 + (w & 0xFF) * 2)
    if t == 0xD:
        return ("lit", ((pc + 4) & ~3) + (w & 0xFF) * 4)
    if w >> 8 == 0xC7:
        return ("mova", ((pc + 4) & ~3) + (w & 0xFF) * 4)
    return None


def compare(img, a, size, cand, diag=False):
    """(refusals, differing words, checked externals, cut) of the function at a against cand.
    The member function is compared from its symbol to its end, or to the next start of
    functions.csv when it runs past it ("tranche": every PC-relative target beyond the cut is
    then checked by name or value). diag: compare the common part even after a refusal of the
    bounds (report only)."""
    v, stop, content = cand["start"], cand["stop"], cand["content"]
    L = stop - v
    bad, words, syms = [], [], {}
    if L < MIN_SIZE or size < MIN_SIZE:
        bad.append("court")
    if L < size:
        bad.append("taille")
    nxt = img.next_start(a)
    if nxt is not None and a + L > nxt:
        if nxt - a >= size and nxt - a >= MIN_SIZE:
            stop = v + (nxt - a)      # tranche [0:nxt-a] of the member function
        else:
            bad.append("borne")
    if bad and not diag:
        return bad, words, syms, stop - v
    if diag and bad:
        stop = v + min(L, size, (nxt - a) if nxt is not None else L)
    relocated = set()
    for off in cand["rel"]:
        if v <= off < stop:
            relocated.update(range(off, off + 4))
    # literal pool words of the member function (data, not instructions)
    data = set()
    for i in range(v, stop, 2):
        if i in relocated or i + 1 in relocated:
            continue
        wl, = struct.unpack_from("<H", content, i)
        k = pc_target(wl, i)
        if k and k[0] in ("lit", "mova", "litw") and v <= k[1] < stop:
            data.update(range(k[1], k[1] + (2 if k[0] == "litw" else 4)))
    # relocated words of the member
    for off in sorted(o for o in cand["rel"] if v <= o < stop):
        kind, t, add = cand["rel"][off]
        if off + 4 > stop:
            bad.append("+%X(reloc-coupee)" % (off - v))
            continue
        w = img.w32(a + off - v)
        if kind == "ext":
            x = img.named_addr(t)
            if x is not None:
                if w != (x + add) & 0xFFFFFFFF:
                    bad.append("+%X(ext %s)" % (off - v, t))
                else:
                    syms[x] = t
        elif kind == "other":
            bad.append("+%X(reloc %s)" % (off - v, t))
        elif kind == "sec" and t == cand["sec"]:
            if v <= add < stop:
                if w != a + add - v:
                    bad.append("+%X(rel interne)" % (off - v))
            elif add in cand["at"] and img.func_addr(cand["at"][add]) == w:
                if w != a + add - v:
                    words.append((off - v, "rel", cand["at"][add], w))
            else:
                bad.append("+%X(rel)" % (off - v))
    # other words
    for i in range(v, stop, 2):
        if i in relocated or i + 1 in relocated:
            continue
        pi = a + i - v
        wl, = struct.unpack_from("<H", content, i)
        wi = img.w16(pi)
        o = i - v
        if i in data:
            if wl != wi:
                bad.append("+%X(pool)" % o)
            continue
        kl, ki = pc_target(wl, i), pc_target(wi, pi)
        if wl == wi and (kl is None or v <= kl[1] < stop):
            continue                    # equal word, no target outside the compared part
        if kl is None or ki is None or kl[0] != ki[0] or (wl >> 8 != wi >> 8 and kl[0] in ("lit", "litw")):
            bad.append("+%X" % o)
            continue
        kind, tl = kl
        ti = ki[1]
        if kind in ("bsr", "bra", "bt/bf"):
            name = cand["at"].get(tl)
            if v <= tl < stop and wl != wi:
                bad.append("+%X(branchement interne)" % o)
            elif name is None:
                bad.append("+%X(%s hors fonction)" % (o, kind))
            elif ti in img.byname.get(norm(name), ()):
                if wl != wi:
                    words.append((o, kind, name, ti))
            else:
                bad.append("+%X(%s %s)" % (o, kind, name))
            continue
        if kind == "lit":
            val = literal_value(img, cand, tl)
            got = img.w32(ti)
            if val is not None and (val[1] & 0xFFFFFFFF) == got:
                if wl != wi:
                    words.append((o, "lit", val[2] if val[0] == "addr" else "=const",
                                  got if val[0] == "addr" else ti))
                if val[0] == "addr" and img.named_addr(val[2]) == got:
                    syms.setdefault(got, val[2])
                continue
            bad.append("+%X(lit)" % o)
            continue
        if kind == "litw":
            if tl + 2 <= len(content) and not any(x in cand["rel"] for x in range(tl - 3, tl + 2)) \
                    and struct.unpack_from("<H", content, tl)[0] == img.w16(ti):
                if wl != wi:
                    words.append((o, "litw", "=const", ti))
                continue
            bad.append("+%X(litw)" % o)
            continue
        if kind == "mova" and i + 4 <= stop:
            # mova then "fmov.s @r0,FRn" (single precision, FPSCR.SZ = 0 in SHC code): the
            # 4 bytes read are a constant of the member (not relocated) equal to the image's
            # (at most two "mov.l @(disp,PC),Rn" / "mov #imm,Rn" with n != 0 in between)
            j = i + 2
            while j < min(stop, i + 6) and struct.unpack_from("<H", content, j)[0] >> 12 in (0xD, 0xE) \
                    and (struct.unpack_from("<H", content, j)[0] >> 8) & 0xF != 0:
                j += 2
            nl, = struct.unpack_from("<H", content, j) if j + 2 <= stop else (0,)
            if nl == img.w16(pi + j - i) and nl & 0xF0FF == 0xF008 and tl + 4 <= len(content) \
                    and not any(x in cand["rel"] for x in range(tl - 3, tl + 4)) \
                    and content[tl:tl + 4] == img.rom[ti - B:ti - B + 4]:
                if wl != wi:
                    words.append((o, "mova", "=const", ti))
                continue
        bad.append("+%X(%s)" % (o, kind))
    return bad, words, syms, stop - v


def candidates(img):
    """Unproved functions of sdk_text: [(address, size, name)]."""
    return [(a, s, n) for a, (s, n) in sorted(img.funcs.items())
            if SDK_TEXT[0] <= a < SDK_TEXT[1] and not MAINANA[0] <= a < MAINANA[1]
            and a not in img.proved]


def order(c):
    return (KITS.index(c["kit"]), c["lib"].lower(), c["module"], c["start"])


def judge(img, idx, a, size, name, diag=False):
    """("ok", cand, words, syms) | ("refus", cand or None, refusals, None)."""
    ok, best = [], None
    for c in sorted(idx.get(norm(name), []), key=order):
        bad, words, syms, cut = compare(img, a, size, c)
        if not bad:
            ok.append((len(words), order(c), dict(c, cut=cut), words, syms))
        else:
            bad = compare(img, a, size, c, diag=True)[0] if diag else bad
            if best is None or len(bad) < len(best[1]):
                best = (c, bad)
    if ok:
        ok.sort(key=lambda t: (t[0], t[1]))
        _n, _o, c, words, syms = ok[0]
        return "ok", c, words, syms
    return "refus", best[0] if best else None, best[1] if best else ["aucun-membre"], None


def run(img, idx, diag=False):
    res = []
    for a, size, name in candidates(img):
        res.append((a, size, name) + judge(img, idx, a, size, name, diag))
    return res


def file_name(c):
    lib = c["lib"].split(":", 1)[1].rsplit("/", 1)[-1]
    lib = re.sub(r"\.(lib|obj|a)$", "", lib, flags=re.I).replace(".", "_")
    return f"equiv_{c['kit'].replace('-elf', '')}_{lib}.equiv"


HEADER = """\
// @hypothesis sdk_equiv (phase 132, docs/236-near-13-lot3.md) : fonctions de sdk_text egales a
//   la fonction de meme nom de {lib} (bibliotheque Hitachi SYSROF du kit) sauf des mots
//   PC-relatifs que SHC ne reloge pas : bsr/bra vers une fonction de meme nom, litteraux de pool
//   partage de meme valeur ou vers le meme nom. Indicateur separe : jamais compte dans sdk_matched.
//   Fichier genere par tools/sdk_equiv.py ; ne pas editer a la main (--check le verifie).
//
// Pas de source : rien n'est compile (suffixe .equiv, ignore par tools/run_proofs.sh et
// tools/match_units.py). Ce fichier ne contient aucun octet de la bibliotheque ni de la baserom :
// noms de modules et de symboles, adresses de l'image, decalages dans la fonction.
// "//   +OFF genre nom ADRESSE [prouvee]" : mot qui differe ; genre bsr/bra (cible : debut de la
//   fonction de ce nom), lit (litteral de mov.l : adresse de ce nom, ou "=const" et l'adresse
//   du litteral de l'image, de meme valeur), litw (mov.w, meme valeur), rel (pointeur reloge) ;
//   "prouvee" : la cible est elle-meme prouvee par tests/mwshc ou par ce fichier.
"""


def render(img, res):
    files = {}
    ok_addrs = {a for a, _s, _n, v, *_ in res if v == "ok"}
    for a, size, name, verdict, c, words, syms in res:
        if verdict != "ok":
            continue
        files.setdefault(file_name(c), {"lib": c["lib"], "mods": set(), "syms": {}, "fns": []})
        f = files[file_name(c)]
        f["mods"].add(c["module"])
        f["syms"].update(syms)
        f["fns"].append((a, c, words))
    out = {}
    for fn, f in sorted(files.items()):
        lines = [HEADER.format(lib=f["lib"])]
        lines += [f"// @library {f['lib']} {m}\n" for m in sorted(f["mods"])]
        lines.append("//\n// Symboles externes verifies (symbols/functions.csv, symbols/globals.csv) :\n")
        lines += [f"// @sym {x:08X} {n}\n" for x, n in sorted(f["syms"].items())]
        lines.append("//\n")
        for a, c, words in sorted(f["fns"], key=lambda t: t[0]):
            sym = c["sym"] if c["cut"] == c["stop"] - c["start"] else f"{c['sym']}[0x0:0x{c['cut']:X}]"
            lines.append(f"// @equiv {a:08X} {sym} {c['module']}\n")
            for o, kind, n, x in words:
                pr = " prouvee" if kind != "litw" and n != "=const" and (x in img.proved or x in ok_addrs) else ""
                lines.append(f"//   +{o:04X} {kind} {n} {x:08X}{pr}\n")
        out[fn] = "".join(lines)
    return out


def contre_list():
    if not CONTRE.exists():
        return []
    return [(int(a, 16), n) for a, n in re.findall(r"//\s*@refuse\s+([0-9A-Fa-f]{8})\s+(\S+)", CONTRE.read_text())]


def mutations(img, idx, res):
    """Synthetic counter-proofs: three mutations of accepted functions, each must be refused.
    [(description, refused?)]."""
    out = []
    oks = [(a, s, n, c, w) for a, s, n, v, c, w, _y in res if v == "ok"]
    rom = bytearray(img.rom)

    def again(a, s, n):
        save = img.rom
        img.rom = bytes(rom)
        try:
            return judge(img, idx, a, s, n)[0] == "refus"
        finally:
            img.rom = save

    # 1. an ordinary word changed (first equal word that is not a branch or a literal load)
    for a, s, n, c, w in oks:
        diff = {o for o, *_ in w}
        o = next((o for o in range(0, s, 2) if o not in diff
                  and img.w16(a + o) >> 12 not in (0x9, 0xA, 0xB, 0xD)), None)
        if o is not None:
            old = rom[a - B + o]
            rom[a - B + o] ^= 0x10
            out.append((f"{n} +{o:X} opcode change", again(a, s, n)))
            rom[a - B + o] = old
            break
    # 2. a bsr retargeted to the next function start (another name)
    for a, s, n, c, w in oks:
        hit = next(((o, x) for o, k, _nm, x in w if k == "bsr"), None)
        if hit:
            o, x = hit
            nx = img.next_start(x)
            pc = a + o
            d = (nx - pc - 4) // 2
            if -0x800 <= d < 0x800:
                old = bytes(rom[a - B + o:a - B + o + 2])
                struct.pack_into("<H", rom, a - B + o, 0xB000 | (d & 0xFFF))
                out.append((f"{n} +{o:X} bsr vers {img.funcs[nx][1]}", again(a, s, n)))
                rom[a - B + o:a - B + o + 2] = old
                break
    # 3. a literal of the shared pool worth something else
    for a, s, n, c, w in oks:
        hit = next(((o, x) for o, k, nm, x in w if k == "lit" and nm != "=const"), None)
        if hit:
            o, _x = hit
            wi = img.w16(a + o)
            pimg = ((a + o + 4) & ~3) + (wi & 0xFF) * 4
            old = bytes(rom[pimg - B:pimg - B + 4])
            struct.pack_into("<I", rom, pimg - B, img.w32(pimg) + 4)
            out.append((f"{n} +{o:X} litteral +4", again(a, s, n)))
            rom[pimg - B:pimg - B + 4] = old
            break
    return out


def main():
    args = sys.argv[1:]
    libs = libraries()
    if not libs:
        print("sdk_equiv: libraries not found (tools/external): skipped")
        return 0
    img = Image()
    idx = load_index(libs)
    res = run(img, idx, diag="--report" in args)
    files = render(img, res)
    ok = [r for r in res if r[3] == "ok"]
    print(f"sdk_equiv: {len(ok)} functions, {sum(r[1] for r in ok)} bytes "
          f"({len(res)} unproved functions of sdk_text examined), {len(files)} files")
    if "--report" in args:
        path = Path(args[args.index("--report") + 1])
        with path.open("w", newline="") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(["address", "size", "name", "verdict", "library", "module", "symbol", "details"])
            for a, size, name, verdict, c, x, _y in res:
                det = " ".join(f"+{o:X}:{k}:{n}" for o, k, n, _ in x) if verdict == "ok" else " ".join(x[:6])
                w.writerow([f"{a:08X}", size, name, verdict, c["lib"] if c else "", c["module"] if c else "",
                            c["sym"] if c else "", det])
    if "--write" in args:
        for old in OUT.glob("equiv_*.equiv"):
            if old != CONTRE and old.name not in files:
                old.unlink()
        for fn, text in files.items():
            (OUT / fn).write_text(text)
    status = 0
    if "--check" in args:
        disk = {p.name: p.read_text() for p in OUT.glob("equiv_*.equiv") if p != CONTRE}
        for fn in sorted(set(disk) | set(files)):
            libs = re.findall(r"//\s*@library\s+(\S+)", disk.get(fn, ""))
            missing = [lib for lib in libs if not MC.library_path(lib).exists()]
            if missing:     # a library of this file is absent: skipped, as tools/run_proofs.sh does
                print(f"sdk_equiv: {fn} skipped (library not found: {missing[0]})")
                continue
            if disk.get(fn) != files.get(fn):
                print(f"sdk_equiv: {fn} differs from the rule (run tools/sdk_equiv.py --write)")
                status = 1
        verdicts = {a: (v, c) for a, _s, _n, v, c, *_ in res}
        contre = contre_list()
        for a, n in contre:
            v = verdicts.get(a, ("absente", None))[0]
            print(f"  contre-epreuve {a:08X} {n}: {'refusee' if v == 'refus' else v}")
            if v != "refus":
                status = 1
        for desc, refused in mutations(img, idx, res):
            print(f"  mutation {desc}: {'refusee' if refused else 'ACCEPTEE'}")
            if not refused:
                status = 1
        print("sdk_equiv --check:", "OK" if status == 0 else "FAILED")
    return status


if __name__ == "__main__":
    sys.exit(main())
