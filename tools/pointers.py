#!/usr/bin/env python3
"""Pointer table of the executable (phase 147, step L4 of ../pso-v2-ep2/docs/00-plan.md; docs/252-pointeurs-1.md).

Every aligned 32-bit word of the decoded DP_ADDRESS.JPN (build/disc/dp_address.dec, loaded at 8C010000) whose
value lies in 8C000000..8D000000 is classified as a pointer (P) or not (N), with the source of the decision:

  reloc     R_SH_DIR32 relocation of a proof object placed by the relink A (build/relink/s/*.s)      -> P
  objet     word inside a placed object piece, without relocation (instruction pair, constant)       -> N
  saut      entry of a word jump table (symbols/jump-tables.csv)                                      -> P
  vtable    method entry of a vtable (symbols/vtables.csv, entries at +8)                             -> P
  pool      literal of a mov.l @(disp,PC) of a function left in the image (near, asm, unproven)       -> P
  code      instruction pair of a function left in the image (not a literal)                          -> N
  charge    word of payload_mainana (SHC loader linked at 8CE08300, run there; never follows the game) -> P
  type      typed global or data table (symbols/globals.csv, data-tables.csv, symbols/types/*.h)      -> P/N
  cible     target heuristic: start of a function, vtable, string, global or table; bss variable    -> P
  texte     the word lies inside a NUL-terminated ASCII / Shift-JIS string                            -> N
  main      hand review (REVIEW below, one rule per family, docs/252 §1.4)                            -> P/N

Output: symbols/pointers.csv (address, words, class, source, value, target): one line per run of consecutive words
of the same class and source for reloc/vtable/objet/charge (the relocated words are 2/3 of the total: a line per
word would make 6.8 MB), one line per word with its value and target otherwise (1.6 MB in all). Subcommands:

  python3 tools/pointers.py build            classify, write symbols/pointers.csv, print the counts
  python3 tools/pointers.py check            classify and compare with symbols/pointers.csv (exit 1 if not equal)
  python3 tools/pointers.py refs ADDR[-END] [--dump D]  every word and instruction that designates ADDR..END
                                             (END excluded); with --dump, the run-time pointers of a dump too
  python3 tools/pointers.py dump [DUMP]      counter-check with a RAM dump (default dumps/pso-ram.bin)
  python3 tools/pointers.py explain ADDR     class and source of one word

Needs build/relink/ (tools/relink.sh, sha1 cf11fa9e...) and build/disc/dp_address.dec. Reads symbols/ only.
"""
import argparse
import bisect
import collections
import csv
import pathlib
import re
import struct
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
SYM = ROOT / "symbols"
IMG = ROOT / "build" / "disc" / "dp_address.dec"
RELINK = ROOT / "build" / "relink"
OUT = SYM / "pointers.csv"
LOAD, END, BSS_END = 0x8C010000, 0x8C419060, 0x8C5DDC20
LO, HI = 0x8C000000, 0x8D000000
RELINK_SHA1 = "cf11fa9ec31cd363cb47f11c0bb62f084fa4ce19"

# ---- hand review (docs/252 §1.4): rules for the families left by the automatic sources ----------------------
# Each rule: (name, class, test(word) -> bool). Applied in order to the words no other source classifies.
# The families were read on samples (address list in docs/252); a rule is kept only when every sample read
# agrees.


def _review_rules():
    return [
        # a value inside the .bss of the game or of the SDK, 4-aligned: a non-pointer 32-bit datum that is
        # exactly a 4-aligned bss address does not occur in the samples (tables of buffers, list heads)
        ("bss aligné", "P", lambda w: END <= w.v < BSS_END and w.v % 4 == 0),
        # inside a function (not its start): SDK tables of code labels, section bounds, return addresses
        # of hand-made frames; all samples are addresses used by code (bounds _START_/_END_, mwPly tables)
        ("milieu de fonction", "P", lambda w: w.tk == "milieu de fonction"),
        # unnamed data, 4-aligned target: tables of records, sub-tables of a table (samples: offsets of
        # string tables, motion tables, sub-arrays of data tables)
        ("données alignées", "P", lambda w: w.tk == "données" and w.v % 4 == 0),
        # unnamed data, unaligned target: middle of a string or of a byte table (ask_romaji_table -> rmtype,
        # window definitions -> labels, extab index -> extab bytes); every sample is a table of such words
        ("données non alignées", "P", lambda w: w.tk == "données" and w.v % 4 != 0),
        # the system zone 8C000000..8C010000: fixed addresses of the BIOS/IP.BIN area (syscalls, vectors)
        ("zone système", "P", lambda w: LO <= w.v < LOAD),
        # beyond the bss: heap limit 8D000000-ε, MAINANA load area 8CE08300.., extension area 8CF80000..
        ("au-delà du bss", "P", lambda w: BSS_END <= w.v < HI),
        ("bss non aligné", "P", lambda w: END <= w.v < BSS_END),
    ]


# Binary blobs of game_data read by hand: their words are bytes of a file image, not addresses (class N).
# (start, end, name). Each blob is referenced by its start only (relocation of a proof object).
BLOBS = [
    (0x8C26C15C, 0x8C26C240, "extab (tables d'exceptions mwcc en octets, visées par l'index 8C26C288..)"),
    (0x8C2959F8, 0x8C2960E8, "ask_affix_class_table (octets ; type u8[1] trop court)"),
    (0x8C296274, 0x8C2EC278, "ask_rom_data (dictionnaire ROM de l'IME ASK, « ASK Copyright (C) ACCESS »)"),
    (0x8C338010, 0x8C33EFBC, "DspImage (micrologiciel du DSP du modem)"),
    (0x8C33EFBC, 0x8C33F0D0, "CountryImage (paramètres du modem par pays, fin « USA »)"),
    (0x8C291570, 0x8C291700, "pow5_table/_power_mant/_power_exp (entiers multiprécision de MSL)"),
    (0x8C309138, 0x8C309148, "weapon_kind_texture_table (octets 0x89..0x97)"),
    (0x8C345380, 0x8C345700, "certificat X.509 de la bibliothèque SSL (DER, OID 2A864886F70D)"),
]


# -------------------------------------------------------------------------------------------------------------
def rd(name):
    with open(SYM / name, newline="") as f:
        return list(csv.DictReader(f))


class Image:
    def __init__(self):
        self.b = IMG.read_bytes()
        self.end = LOAD + len(self.b)

    def w32(self, a):
        return struct.unpack_from("<I", self.b, a - LOAD)[0]

    def u16(self, a):
        return struct.unpack_from("<H", self.b, a - LOAD)[0]

    def byte(self, a):
        return self.b[a - LOAD]


def load_relink():
    sha = RELINK / "dp_address.relink.sha1"
    if not sha.exists() or not sha.read_text().startswith(RELINK_SHA1):
        sys.exit("pointers: build/relink/ absent ou différent du relink A (lancer tools/relink.sh)")
    pieces = []
    with open(RELINK / "pieces.csv", newline="") as f:
        for r in csv.DictReader(f):
            pieces.append((int(r["address"], 16), int(r["size"]), r["category"], r["kind"]))
    pieces.sort()
    relocs = {}
    sec = re.compile(r"\t\.section \.p([0-9A-F]{8}),")
    for p in sorted((RELINK / "s").glob("f*.s")):
        pos = None
        for line in p.read_text().splitlines():
            if line.startswith("\t.byte "):
                pos += line.count(",") + 1
            elif line.startswith("\t.reloc "):
                relocs[pos] = line.rsplit(",", 1)[1].strip()
            else:
                m = sec.match(line)
                if m:
                    pos = int(m.group(1), 16)
    return pieces, relocs


# ---- types: layout of the words of a typed global --------------------------------------------------------------
SCALAR = {"u8": 1, "s8": 1, "char": 1, "u16": 2, "s16": 2, "u32": 4, "s32": 4, "f32": 4, "u64": 8, "s64": 8,
          "f64": 8, "int": 4, "long": 4, "short": 2, "float": 4, "double": 8, "bool": 1}


class Types:
    def __init__(self):
        self.structs = {}      # name -> (size, [(offset, type, dims)])
        self.fnptr = set()     # typedef'd function pointers
        self.alias = {}
        fld = re.compile(r"^\s*/\*\s*0x([0-9A-Fa-f]+)\s*\*/\s*(.+?)\s*(\w+)((?:\[\w+\])*)\s*;")
        head = re.compile(r"^(?:typedef\s+)?(?:struct|union)\s+(\w+)\s*\{\s*//\s*size\s+0x([0-9A-Fa-f]+)")
        for h in sorted((SYM / "types").glob("*.h")):
            cur = None
            for line in h.read_text(errors="replace").splitlines():
                m = re.match(r"^typedef\s+[\w\s\*]+\(\s*\*\s*(\w+)\s*\)", line)
                if m:
                    self.fnptr.add(m.group(1))
                    continue
                m = re.match(r"^typedef\s+(\w+)\s+(\w+)\s*;", line)
                if m and m.group(1) not in ("struct", "union"):
                    self.alias[m.group(2)] = m.group(1)
                m = head.match(line)
                if m:
                    cur = m.group(1)
                    self.structs[cur] = (int(m.group(2), 16), [])
                    continue
                if cur:
                    if line.startswith("}"):
                        cur = None
                        continue
                    m = fld.match(line)
                    if m:
                        dims = [int(x, 0) for x in re.findall(r"\[(\w+)\]", m.group(4)) if re.match(r"^(0x)?[0-9A-Fa-f]+$", x)]
                        self.structs[cur][1].append((int(m.group(1), 16), m.group(2).strip(), dims))

    def base(self, t):
        t = t.replace("const ", "").replace("volatile ", "").strip()
        while t in self.alias:
            t = self.alias[t]
        return t

    def size(self, t, dims=()):
        n = 1
        for d in dims:
            n *= d
        t = self.base(t)
        if "*" in t or t in self.fnptr:
            return 4 * n
        if t in SCALAR:
            return SCALAR[t] * n
        if t in self.structs:
            return self.structs[t][0] * n
        return None

    def words(self, t, dims=(), off=0, out=None, depth=0):
        """{offset of an aligned word: 'P' or 'N'} for type t (unknown parts are left out)."""
        out = {} if out is None else out
        t = self.base(t)
        if depth > 8:
            return out
        n = 1
        for d in dims:
            n *= d
        if "*" in t or t in self.fnptr:
            for i in range(n):
                out[off + 4 * i] = "P"
            return out
        if t in SCALAR:
            # u32/s32 (and their aliases) say nothing: the type of a "block" global is u32[n] by default
            # (docs/252 §1.2); floats, 8- and 16-bit fields and chars cannot hold a 32-bit address
            if t in ("u32", "s32", "int", "long", "u64", "s64"):
                return out
            s = SCALAR[t]
            for i in range(0, n * s, 4 if s >= 4 else 1):
                o = (off + i) & ~3
                if (off + i) % 4 == 0 or s < 4:
                    out.setdefault(o, "N")
            return out
        if t in self.structs:
            size, fields = self.structs[t]
            for i in range(n):
                for fo, ft, fd in fields:
                    self.words(ft, fd, off + i * size + fo, out, depth + 1)
        return out


def parse_type(s):
    """'u32[3][2]' -> ('u32', [3, 2]); 'char *' -> ('char *', [])."""
    dims = [int(x, 0) for x in re.findall(r"\[(\w+)\]", s)]
    return re.sub(r"\[\w*\]", "", s).strip(), dims


STRONG = ("fonction", "vtable", "globale", "chaîne")
MAINANA = (0x8CE00000, 0x8CE10000)   # link area of payload_mainana (8CE08300, docs/240)


# ---- classification -----------------------------------------------------------------------------------------
class Word:
    __slots__ = ("a", "v", "cls", "src", "tgt", "tk", "zone")


def sjis_text(img, a, lo, hi):
    """True if the 4 bytes at a belong to a NUL-delimited run that decodes as ASCII/Shift-JIS text."""
    s = a
    while s > lo and img.byte(s - 1) != 0 and a - s < 512:
        s -= 1
    e = a + 4
    while e < hi and img.byte(e) != 0 and e - a < 512:
        e += 1
    if s == a:
        return False         # a word right after a NUL that runs into a string: a pointer before its string
    if img.byte(a - 1) == 0x8C or img.byte(a + 7) == 0x8C:
        return False         # a neighbour word is 8Cxxxxxx too: a table of pointers, not text
    if (s > lo and img.byte(s - 1) != 0) or e >= hi or e - s < 6:
        return False
    run = img.b[s - LOAD:e - LOAD]
    try:
        txt = run.decode("shift_jis")
    except UnicodeDecodeError:
        return False
    if any(ord(c) < 0x20 and c not in "\t\n\r" or 0xFF61 <= ord(c) <= 0xFF9F for c in txt):
        return False         # control characters, half-width katana (bytes A1..DF of addresses)
    # a table of pointers 8Cxxxxxx decodes sometimes: reject runs whose aligned 4th bytes are mostly 0x8C
    k = [img.byte(x + 3) for x in range((s + 3) & ~3, e - 3, 4)]
    return not (k and sum(1 for x in k if x == 0x8C) * 2 > len(k))


class Model:
    def __init__(self):
        self.img = Image()
        self.pieces, self.relocs = load_relink()
        self.pstart = [p[0] for p in self.pieces]
        self.funcs = sorted((int(r["address"], 16), int(r["size"] or 0), r["name"]) for r in rd("functions.csv"))
        self.fstart = {a for a, _, _ in self.funcs}
        self.fstarts = [a for a, _, _ in self.funcs]
        self.fname = {a: n for a, _, n in self.funcs}
        self.vtables = {}
        for r in rd("vtables.csv"):
            self.vtables[int(r["vtable"], 16)] = int(r["n_methods"])
        self.jt_words = {}
        self.jt_half = []
        for r in rd("jump-tables.csv"):
            t, n = int(r["table"], 16), int(r["entries"])
            if r["format"] == "word":
                for i in range(n):
                    self.jt_words[t + 4 * i] = int(r["jump"], 16)
            else:
                self.jt_half.append((int(r["jump"], 16), t, n, [int(x, 16) for x in r["targets"].split()]))
        self.globals = {}
        for r in rd("globals.csv"):
            self.globals[int(r["address"], 16)] = (r["name"], r["type"])
        self.tables = {}
        for r in rd("data-tables.csv"):
            self.tables[int(r["address"], 16)] = (r["name"], r["entry_type"], int(r["count"]))
        self.mm = [(int(r["start"], 16), int(r["end"], 16), r["name"]) for r in rd("memory-map.csv")]
        self.types = Types()
        self.named = sorted(set(self.globals) | set(self.tables))
        self._typed()
        self._code()

    def region(self, a):
        for s, e, n in self.mm:
            if s <= a < e:
                return "sdk_text" if n.startswith("sdk_text") and "var" not in n else n
        return "?"

    def piece(self, a):
        k = bisect.bisect_right(self.pstart, a) - 1
        if k >= 0 and a < self.pieces[k][0] + self.pieces[k][1]:
            return self.pieces[k]
        return None

    def func_at(self, a):
        k = bisect.bisect_right(self.fstarts, a) - 1
        if k >= 0 and a < self.funcs[k][0] + max(self.funcs[k][1], 2):
            return self.funcs[k]
        return None

    def _typed(self):
        """word address -> ('P'/'N', 'name+off')."""
        self.typed = {}
        self.typed_conflict = 0
        items = []
        for a, (name, t) in self.globals.items():
            bt, dims = parse_type(t)
            items.append((a, name, bt, dims))
        for a, (name, t, n) in self.tables.items():
            bt, dims = parse_type(t)
            items.append((a, name, bt, [n] + dims))
        for a, name, bt, dims in items:
            if not (LOAD <= a < END):
                continue
            ws = self.types.words(bt, dims)
            for o, c in ws.items():
                x = a + o
                if x % 4 or not (LOAD <= x < END):
                    continue
                if x in self.typed and self.typed[x][0] != c:
                    self.typed_conflict += 1
                    continue
                self.typed[x] = (c, f"{name}+{o:X}" if o else name)

    def _code(self):
        """mov.l literals and mova targets of every function; instruction words of functions not placed."""
        img = self.img
        self.pool = collections.defaultdict(list)     # literal word -> [instruction]
        self.mova = collections.defaultdict(list)     # target -> [instruction]
        self.branch = collections.defaultdict(list)   # bsr/bra target -> [instruction]
        self.instr = set()                            # aligned words of instructions of functions in blobs
        for a, s, _n in self.funcs:
            if not (LOAD <= a < img.end):
                continue
            end = min(a + max(s, 2), img.end)
            lits = set()
            for pc in range(a, end - 1, 2):
                h = img.u16(pc)
                if h >> 12 == 0xD:
                    t = ((pc + 4) & ~3) + (h & 0xFF) * 4
                    if LOAD <= t < img.end:
                        self.pool[t].append(pc)
                        lits.add(t)
                elif h >> 8 == 0xC7:
                    self.mova[((pc + 4) & ~3) + (h & 0xFF) * 4].append(pc)
                elif h >> 12 in (0xA, 0xB):
                    d = h & 0xFFF
                    d -= 0x1000 if d & 0x800 else 0
                    self.branch[pc + 4 + 2 * d].append(pc)
            if self.piece(a) is None:
                for x in range((a + 3) & ~3, end - 3, 4):
                    if x not in lits:
                        self.instr.add(x)

    def likely_ptr(self, v):
        """Target that a typed scalar field cannot overrule (docs/252 §1.2): start of a function, vtable,
        global or string, or a 4-aligned address of data or bss."""
        tk = self.target_kind(v)
        return tk in STRONG or (tk in ("données", "bss") and v % 4 == 0)

    def target_kind(self, v):
        if v in self.fstart:
            return "fonction"
        if v in self.vtables:
            return "vtable"
        if v in self.globals or v in self.tables:
            return "globale"
        if END <= v < BSS_END:
            return "bss"
        if v >= BSS_END:
            return "au-delà"
        if v < LOAD:
            return "système"
        f = self.func_at(v)
        if f is not None and self.region(v) not in ("game_data", "game_vtables", "payload_mainana"):
            return "milieu de fonction"
        if LOAD < v < self.img.end and self.img.byte(v - 1) == 0 and (0x20 <= self.img.byte(v) < 0x7F or 0x81 <= self.img.byte(v) <= 0x9F or 0xE0 <= self.img.byte(v) <= 0xEF):
            return "chaîne"
        return "données"

    def target_name(self, v):
        if v in self.fname:
            return self.fname[v]
        if v in self.globals:
            return self.globals[v][0]
        if v in self.tables:
            return self.tables[v][0]
        if v in self.vtables:
            return f"vtable_{v:08X}"
        k = bisect.bisect_right(self.named, v) - 1
        if k >= 0 and v - self.named[k] < 0x10000:
            n = self.named[k]
            nm = self.globals.get(n, self.tables.get(n, ("?",)))[0]
            return f"{nm}+{v - n:X}"
        f = self.func_at(v)
        if f:
            return f"{f[2]}+{v - f[0]:X}"
        return ""

    def classify(self):
        img = self.img
        rules = _review_rules()
        self.type_overridden = 0
        words = []
        vt_entries = {}
        for v, n in self.vtables.items():
            for i in range(n):
                vt_entries[v + 8 + 4 * i] = v
        for a in range(LOAD, img.end - 3, 4):
            v = img.w32(a)
            if not (LO <= v < HI):
                continue
            w = Word()
            w.a, w.v, w.tgt, w.tk = a, v, "", ""
            w.zone = self.region(a)
            pc = self.piece(a)
            if a in self.relocs:
                w.cls, w.src, w.tgt = "P", "reloc", self.relocs[a]
            elif pc is not None and pc[0] <= a and a + 4 <= pc[0] + pc[1]:
                # no relocation: an integer constant of the object. It is still an address when it
                # designates the fixed system zone or the MAINANA link area (never moves)
                fixed = v < LOAD or MAINANA[0] <= v < MAINANA[1]
                w.cls, w.src = ("P" if fixed else "N"), "objet"
                w.tgt = "adresse fixe" if fixed else ""
            elif a in self.jt_words:
                w.cls, w.src = "P", "saut"
            elif a in vt_entries:
                w.cls, w.src = "P", "vtable"
            elif a in self.pool and self.piece(self.pool[a][0]) is None:
                w.cls, w.src = "P", "pool"
            elif a in self.instr and self.target_kind(v) not in STRONG:
                w.cls, w.src = "N", "code"
            elif a in self.instr:
                # a literal of a function left in the image that no mov.l of its own extent reads (shared
                # pool, mova + @(r0,..)): its target is a function, a global or a string
                w.cls, w.src = "P", "pool"
            elif w.zone == "payload_mainana":
                # SHC loader copied to 8CE08300 and run there (docs/240): its words are addresses of its
                # own link (8CE0....) or fixed ones (8C000000.., 8C010000); they never follow the game
                w.cls, w.src = "P", "charge"
            elif any(b0 <= a < b1 for b0, b1, _n in BLOBS):
                w.cls, w.src = "N", "main"
                w.tgt = next(n for b0, b1, n in BLOBS if b0 <= a < b1).split(" (")[0]
            elif a in self.typed and self.typed[a][0] == "P":
                w.cls, w.src = "P", "type"
                w.tgt = self.typed[a][1]
            elif a in self.typed and not self.likely_ptr(v):
                w.cls, w.src = "N", "type"
                w.tgt = self.typed[a][1]
            elif sjis_text(img, a, LOAD, img.end):
                w.cls, w.src = "N", "texte"
            else:
                w.tk = self.target_kind(v)
                if w.tk in STRONG:
                    w.cls, w.src = "P", "cible"
                    if a in self.typed:
                        self.type_overridden += 1
                else:
                    w.cls, w.src = None, None
                    for name, c, test in rules:
                        if test(w):
                            w.cls, w.src, w.tgt = c, "main", name
                            break
            if w.cls == "P" and not w.tgt:
                w.tgt = self.target_name(v)
            words.append(w)
        return words


# ---- output -------------------------------------------------------------------------------------------------
HEADER = ("# symbols/pointers.csv -- tools/pointers.py (phase 147, docs/252-pointeurs-1.md). Every aligned word of\n"
          "# build/disc/dp_address.dec whose value is in 8C000000..8D000000. One line per run of consecutive words\n"
          "# (stride 4) of the same class and source for reloc/vtable/objet/charge; one line per word otherwise.\n"
          "# class: P pointer, N not a pointer. value: the word (single-word lines). target: symbol or rule.\n"
          "address,words,class,source,value,target\n")
RUNS = ("reloc", "vtable", "objet", "charge")


def lines(words):
    out = [HEADER]
    runs = []
    for w in words:
        r = runs[-1] if runs else None
        if r and w.src in RUNS and r[0].src == w.src and r[0].cls == w.cls and r[0].a + 4 * r[1] == w.a:
            r[1] += 1
        else:
            runs.append([w, 1])
    for w, n in runs:
        if n == 1:
            t = w.tgt.replace(",", ";") if w.src not in ("reloc",) else ""
            out.append(f"{w.a:08X},1,{w.cls or '?'},{w.src or '?'},{w.v:08X},{t}\n")
        else:
            out.append(f"{w.a:08X},{n},{w.cls},{w.src},,\n")
    return "".join(out)


def counts(words, m):
    c = collections.Counter((w.src, w.cls) for w in words)
    print(f"mots alignés de valeur 8C000000..8D000000 : {len(words)}")
    for r, n in (("8C000000..8C010000", lambda v: v < LOAD), ("8C010000..8C5DDC20", lambda v: LOAD <= v < BSS_END),
                 ("8C5DDC20..8D000000", lambda v: v >= BSS_END)):
        print(f"  valeur {r} : {sum(1 for w in words if n(w.v))}")
    for (s, cl), k in sorted(c.items(), key=lambda kv: -kv[1]):
        print(f"  {cl or '?'} {s or 'NON CLASSÉ':8} {k:7}")
    print(f"  pointeurs {sum(1 for w in words if w.cls == 'P')}, non-pointeurs {sum(1 for w in words if w.cls == 'N')}, "
          f"non classés {sum(1 for w in words if not w.cls)}")
    mr = collections.Counter(w.tgt for w in words if w.src == "main")
    for k, n in mr.most_common():
        print(f"    main : {k:24} {n:6}")
    if m.typed_conflict:
        print(f"  conflits de type (mots ignorés) : {m.typed_conflict}")


def parse_range(s):
    if "-" in s:
        a, b = s.split("-", 1)
        return int(a, 16), int(b, 16)
    a = int(s, 16)
    return a, a + 1


def refs(m, words, lo, hi, dump=None):
    """All words and instructions that designate lo..hi (hi excluded): pointer words (relocations, pools
    of mov.l, tables), mova, bsr/bra from other functions, relative jump tables; words pointing just
    before or at the end of the range (shifted base, bound); with a dump, the words of the dump (bss, heap)
    that point into the range at run time."""
    out = []

    def owner(a):
        f = m.func_at(a)
        if f:
            return f[2]
        k = bisect.bisect_right(m.fstarts, a) - 1
        if m.region(a) in ("game_text", "sdk_text", "sinit_text") and k >= 0:
            return f"pool après {m.funcs[k][2]}"
        return m.target_name(a) or m.region(a)
    inside = 0
    for w in words:
        if lo <= w.a < hi:
            inside += w.cls == "P"
            if not (lo <= w.v < hi):
                continue
        if lo <= w.v < hi:
            users = sorted({m.func_at(x)[2] if m.func_at(x) else f"{x:08X}" for x in m.pool.get(w.a, [])})
            note = owner(w.a) + (f" ; lu par mov.l dans {', '.join(users)}" if users else "")
            out.append((w.a, "mot" if w.cls == "P" else "mot N", f"{w.v:08X}+{w.v - lo:X}", w.src, note))
        elif hi <= w.v < hi + 4 and w.cls == "P":
            out.append((w.a, "fin", f"{w.v:08X}", w.src, owner(w.a) + " ; pointe sur la fin de la plage (borne ?)"))
        elif lo - 0x10 <= w.v < lo and w.cls == "P":
            out.append((w.a, "avant", f"{w.v:08X}", w.src, owner(w.a) + " ; base décalée ? (relire)"))
    for t, pcs in m.mova.items():
        if lo <= t < hi:
            for pc in pcs:
                out.append((pc, "mova", f"{t:08X}", "code", owner(pc)))
    for t, pcs in m.branch.items():
        if lo <= t < hi:
            for pc in pcs:
                f = m.func_at(pc)
                if f and f[0] <= t < f[0] + f[1]:
                    continue                       # branch inside its own function
                out.append((pc, "bsr/bra", f"{t:08X}", "code", owner(pc)))
    for j, t, n, tg in m.jt_half:
        for x in tg:
            if lo <= x < hi:
                out.append((t, "saut rel.", f"{x:08X}", "jump-tables.csv", f"table {t:08X} du saut {j:08X}"))
    if dump:
        d = pathlib.Path(dump).read_bytes()
        for i in range(0, len(d) - 3, 4):
            a = LO + i
            if LOAD <= a < m.img.end:
                continue
            v = struct.unpack_from("<I", d, i)[0]
            if lo <= v < hi:
                out.append((a, "vidage", f"{v:08X}", "exécution", m.target_name(a) or ("tas" if a >= BSS_END else "bss")))
    return sorted(out), inside


def dump_check(m, words, path):
    d = pathlib.Path(path).read_bytes()

    def dw(a):
        return struct.unpack_from("<I", d, a - LO)[0]
    data_zone = ("game_data", "data_bss", "sdk_text_var")
    c = collections.Counter()
    bad = []
    for w in words:
        z = w.zone
        if not (z in data_zone or z.startswith("sdk_text_var")):
            continue
        x = dw(w.a)
        if w.cls == "P":
            if x == w.v:
                c["P identique"] += 1
            elif x >> 29 in (5, 6) and (x & 0x1FFFFFFF) | 0x80000000 == w.v:
                c["P changé en alias P2/P3 de la même adresse"] += 1
            elif LO <= x < HI:
                tk = m.target_kind(x) if LOAD <= x < BSS_END else "hors image"
                c[f"P changé, pointeur plausible ({tk})"] += 1
            elif x == 0:
                c["P changé en 0"] += 1
            else:
                c["P changé, non-pointeur"] += 1
                bad.append(w)
        else:
            c["N identique" if x == w.v else "N changé"] += 1
    return c, bad


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["build", "check", "refs", "dump", "explain"])
    ap.add_argument("arg", nargs="?")
    ap.add_argument("--dump", help="refs: also list the words of this RAM dump (bss, heap) that point into the range")
    a = ap.parse_args()
    m = Model()
    words = m.classify()
    if a.cmd == "build":
        OUT.write_text(lines(words))
        counts(words, m)
        print(f"écrit : {OUT.relative_to(ROOT)}")
    elif a.cmd == "check":
        same = OUT.exists() and OUT.read_text() == lines(words)
        counts(words, m)
        print(f"{OUT.relative_to(ROOT)} : {'identique' if same else 'DIFFÉRENT'}")
        return 0 if same else 1
    elif a.cmd == "refs":
        lo, hi = parse_range(a.arg)
        r, inside = refs(m, words, lo, hi, a.dump)
        print(f"références de {lo:08X}..{hi:08X} ({m.target_name(lo) or m.region(lo)}) : {len(r)} ; "
              f"pointeurs contenus dans la plage : {inside}")
        for x in r:
            print(f"  {x[0]:08X}  {x[1]:9} {x[2]:12} {x[3]:7} {x[4]}")
    elif a.cmd == "dump":
        c, bad = dump_check(m, words, a.arg or ROOT / "dumps" / "pso-ram.bin")
        for k, n in sorted(c.items()):
            print(f"  {k:50} {n:7}")
        for w in bad[:60]:
            print(f"    {w.a:08X} {w.v:08X} {w.src} {w.tgt}")
    elif a.cmd == "explain":
        x = int(a.arg, 16) & ~3
        for w in words:
            if w.a == x:
                print(f"{w.a:08X} {w.v:08X} {w.cls} {w.src} {w.tgt} (zone {w.zone}, cible {m.target_kind(w.v)})")
                break
        else:
            print(f"{x:08X} : valeur hors de 8C000000..8D000000 ou hors image")
    return 0


if __name__ == "__main__":
    sys.exit(main())
