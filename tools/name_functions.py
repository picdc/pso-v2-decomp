#!/usr/bin/env python3
"""Semantic names for non-virtual functions (phase 3, chantier US1, tasks T002-T003).

Reads
  build/baserom.bin                         the DC image (every name is justified on it)
  symbols/functions.csv                     Ghidra functions (address,size,name,source)
  symbols/class-hierarchy.csv               constructors -> class names (phase 2, US1)
  symbols/method-names.csv                  names already proposed by phase 2 (never touched)
  symbols/analysis-names.csv                names established by reading the code (phase 6, docs/25)
  symbols/sdk-analysis-names.csv            SDK names established by analysis (phase 9, docs/39)
  symbols/sdk-matches.csv                   exact SDK names (never renamed)
  tools/external/pso-solo-enhancement/newserv/notes/dat-constructor-tables.txt
                                            newserv's object/enemy type ids and names (T003)
Writes
  symbols/function-names.csv                address,name,source,provenance,confidence,note

Sources (research R1), by decreasing confidence; only functions that are anonymous in
Ghidra (source DEFAULT, `FUN_...`) or absent from it (new functions) receive an entry:
 1. create-table  The map object and enemy creation tables of the game (`{type, create,
                  float, flags}` entries terminated by type 0xFFFF, in .data around
                  8C2F4530 and 8C2F9A18). The function of an entry is the factory of the
                  type: `<Class>_create`. The class name is newserv's name for the type id,
                  checked against the 2OEF column of newserv's table (same address) and
                  against the class the factory builds (constructor called, vtable installed
                  by an inlined constructor, or g_<Class>_name string stored in m_name).
                  certain when newserv and the code agree, probable otherwise.
 2. ctor-caller   A small function that allocates (THeap_heap_alloc / operator new /
                  malloc9) and calls the constructor(s) of one class X (or of subclasses
                  whose names all start with X): `X_create`. probable for a pure factory (no
                  other call, at most 120 bytes); speculative (comment only) when the
                  function does one more call or is up to 200 bytes long. When the factory
                  installs another vtable itself (inlined derived ctor), X is its class.
 3. string        Error and debug messages that name their own function: CRI middleware
                  ("E9040827:'adxf' is NULL.(ADXF_Tell)", "E2003 mwSfdStop:can't stop"),
                  file-system layers ("cvFsOpen #4:..."), game messages
                  ("LoadPvmFileTls:%s load error.", "Command_Save : CANNOT GET BUFFER").
                  probable when every naming message of the function gives the same
                  identifier and no other function claims it with as many messages;
                  speculative otherwise (comment only).
 4. callgraph     A trivial wrapper (one call or tail jump, only register moves, constants
                  and the save/restore of PR) takes the name of its target with `_wrap`.
                  Confidence capped at the target's (USER_DEFINED = certain, ANALYSIS and
                  this script's names = their own confidence). Iterated to a fixed point.

 5. propagation:<rule>  (phase 5, docs/23) An anonymous game function gets <owner>_<role>:
                  the owner is the class (or semantic function) of all its callers, inherited
                  through anonymous callers and merged to the closest common named base class;
                  the role comes from its body (Ninja drawing, SDK sound, particle/object
                  creation, TProtocol_send_*, frees, debug text) or from the phase of its callers
                  confirmed by the code (ctor/run_task + `this` passed at every call site +
                  stores into this). Propagated names are never evidence for another name.
                  Rules and sample scores in PROP_RULES; a rule under 18/20 is disabled.
                  Never applied to the libraries linked in the game text (source-layout ranges).

 6. analysis      (phase 6, US2, docs/25) Names established by reading the code (agents), from
                  symbols/analysis-names.csv (address,name,provenance,confidence,note). Merged
                  right after the data-table sources: an analysis name replaces a generated
                  name of lower or equal confidence (ctor-caller, string, callgraph wrapper,
                  propagation, X_update_<ADDR>, structural ANALYSIS names), never a `certain`
                  name of another source (creation table, wrapper of an SDK/USER_DEFINED
                  target), a method of method-names.csv, or a name Ghidra does not let this
                  script touch (USER_DEFINED, IMPORTED, SDK signatures, label files). Analysis
                  names are established names: wrappers and propagation start from them.

 7. sdk-analysis (phase 9, US4, docs/39) SDK functions of the SDK area named from the Katana
                  SDK R10.1 libraries (order of the objects, code similarity, relocation targets),
                  the CRC signatures of dc-re-ghidra tried at every start, debug strings and the
                  code, from symbols/sdk-analysis-names.csv (same format, provenance
                  sdk-analysis, probable). Merged right after the analysis names with the same
                  rules; never on an address of sdk-matches.csv nor one named by
                  analysis-names.csv; an SDK stub that only jumps to its SDK target is named (the
                  X_wrap rule does not apply). --no-sdk-analysis ignores the file.

Function starts. Ghidra misses many functions that are only reached through a data table
(most factories) or a literal: the script finds them by walking back from the literal load
of a constructor or of a naming string to the nearest prologue that follows the end of the
previous function, checks that the code reachable from there covers the load, and lists them
in the CSV; ApplyFunctionNames.java creates them. Candidates are the functions that are
absent from Ghidra, anonymous, or named by a previous run of this script (an ANALYSIS name
that no other symbol file explains), and their extent is computed by recursive descent, so
the output is a fixed point: re-running the script on the functions.csv exported after
ApplyFunctionNames.java gives the same file (checked, see docs/12).

Names are valid C identifiers, unique over the other functions, method-names.csv and this
file (a collision gets the suffix _<ADDR>). `speculative` entries are written for the record
but must never be applied as names (tools/ghidra/ApplyFunctionNames.java).

Usage:
  python3 tools/name_functions.py                     # write symbols/function-names.csv
  python3 tools/name_functions.py --stats             # + counts and estimated coverage
  python3 tools/name_functions.py --sample 20 --seed 2026 [--per-source | --rule R [--all-rules]]
  python3 tools/name_functions.py --no-propagation    # phase 3-4 sources only
  python3 tools/name_functions.py --no-analysis       # without symbols/analysis-names.csv (phase 6)
  python3 tools/name_functions.py --tables            # print the creation tables (doc)
  python3 tools/name_functions.py --functions F.csv --out G.csv   # other inputs/outputs
Deterministic: same inputs, same file.
"""

import argparse
import bisect
import csv
import random
import re
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sh4feat import Image  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SYM = ROOT / "symbols"
NEWSERV_TABLES = ROOT / "tools" / "external" / "pso-solo-enhancement" / "newserv" / "notes" / "dat-constructor-tables.txt"
STRUCTURAL = re.compile(r"(_v\d{2,3}(_[0-9a-fA-F]{8})?$)|(^vt[0-9A-F]{8}_)")  # = tools/coverage.py
CONF_RANK = {"speculative": 0, "probable": 1, "certain": 2}
RANK_CONF = {v: k for k, v in CONF_RANK.items()}
B = 0x8C000000
GAME_TEXT = (0x8C010000, 0x8C26C140)
SDK_TEXT = (0x8C34D000, 0x8C418C84)
TABLE_AREA = (0x8C28E000, 0x8C34D000)

# Allocators: THeap_heap_alloc, THeap_operator_new, malloc9 and its thunks (docs/06, docs/07).
PURE_SIZE = 120             # bytes, ctor-caller rule (docs/12)
ALLOC_NAMES = ("THeap_heap_alloc", "THeap_operator_new", "malloc9", "THeap_heap_zalloc")
IDENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
GHIDRA_AUTO = re.compile(r"^(FUN_|LAB_|caseD_|switchD_|thunk_|SUB_)")
LABEL_FILES = ("newserv-labels.txt", "solo-enhancement-labels.txt", "compiler-runtime-labels.txt")


# --------------------------------------------------------------------------------------
# Image helpers
# --------------------------------------------------------------------------------------

class Code:
    """Function bounds over the image: Ghidra's functions plus the starts this script needs
    (functions that Ghidra never created, typically reached only through a data table)."""

    def __init__(self, im):
        self.im = im
        self.lits = self._literal_pool()
        self.ghidra = sorted(im.funcs)
        self.new = set()           # function starts found by this script (absent from Ghidra)
        self._ext = {}             # extent cache
        self.foreign = foreign_addresses()
        # names of the previous output of this script (phase 7): an ANALYSIS name equal to it was
        # given by this script, whatever its form (structural vtXXXXXXXX_create, a propagated name
        # whose address another file lists); without this, such names alternated with FUN_ from
        # one run to the next (period-2 cycle)
        self.previous = {}
        prev = SYM / "function-names.csv"
        if prev.exists():
            with open(prev) as f:
                self.previous = {int(r["address"], 16): r["name"] for r in csv.DictReader(f)}

    def _literal_pool(self):
        """Addresses read by PC-relative loads (never executed). Forward sweep: a PC-relative
        displacement is always positive, so skipping the known literals never decodes a pool
        as instructions (same method as tools/class_hierarchy.py)."""
        im, lits = self.im, set()
        for lo, hi in (GAME_TEXT, SDK_TEXT):
            for pc in range(lo, hi, 2):
                if pc in lits:
                    continue
                op = im.u16(pc)
                if op >> 12 == 0xD:
                    a = (pc & ~3) + 4 + (op & 0xFF) * 4
                    lits.update((a, a + 2))
                elif op >> 12 == 0x9:
                    lits.add(pc + 4 + (op & 0xFF) * 2)
                elif op >> 8 == 0xC7:
                    a = (pc & ~3) + 4 + (op & 0xFF) * 4
                    lits.update((a, a + 2))
        return lits

    def lit_refs(self, value):
        """PCs of mov.l @(disp,PC) loading `value`, game and SDK code (linear sweep)."""
        if not hasattr(self, "_litidx"):
            self._litidx = defaultdict(list)
            for lo, hi in (GAME_TEXT, SDK_TEXT):
                for pc in range(lo, hi, 2):
                    if pc in self.lits:
                        continue
                    op = self.im.u16(pc)
                    if op >> 12 == 0xD:
                        self._litidx[self.im.u32((pc & ~3) + 4 + (op & 0xFF) * 4)].append(pc)
        return self._litidx.get(value, [])

    def ghidra_body(self, a):
        """Ghidra function whose [start, start+size) contains a (None if none)."""
        i = bisect.bisect_right(self.ghidra, a) - 1
        if i < 0:
            return None
        s = self.ghidra[i]
        return s if a < s + max(self.im.size_of(s), 2) else None

    def is_prologue(self, a):
        op = self.im.u16(a)
        return op is not None and (op == 0x4F22 or op & 0xFF0F == 0x2F06 or op & 0xFF0F == 0xFF0B
                                   or (op & 0xFF80) == 0x7F80)

    def follows_end(self, a):
        b = a - 2
        while b in self.lits or self.im.u16(b) in (0x0009, 0x0000):
            b -= 2
        return any(op == 0x000B or op & 0xF0FF == 0x402B or op >> 12 == 0xA
                   for op in (self.im.u16(b), self.im.u16(b - 2)))

    def plausible_start(self, a):
        return (GAME_TEXT[0] <= a < GAME_TEXT[1] or SDK_TEXT[0] <= a < SDK_TEXT[1]) and a % 2 == 0 \
            and a not in self.lits and self.ghidra_body(a) is None \
            and (self.is_prologue(a) or self.follows_end(a))

    def linear_extent(self, a, cap=0x2000):
        """Bytes spanned by the code reachable from a (recursive descent): conditional
        branches followed both ways, bra followed unless it targets another function start
        (tail call), rts/jmp/braf end a path (switch tables are not followed), a literal or
        another function start stops a fall-through. Returns max reached address + 2 - a."""
        im, funcs = self.im, self.im.funcs
        seen, todo = set(), [a]
        while todo:
            pc = todo.pop()
            while a <= pc < a + cap and pc not in seen:
                if pc in self.lits or (pc != a and (pc in funcs or pc in self.new)):
                    break
                op = im.u16(pc)
                if op is None:
                    break
                seen.add(pc)
                hi = op >> 12
                if op in (0x000B, 0x002B) or op & 0xF0FF in (0x402B, 0x0023):   # rts rte jmp braf
                    seen.add(pc + 2)
                    break
                if hi == 0xA:                                                    # bra
                    d = op & 0xFFF
                    t = pc + 4 + (d - 0x1000 if d & 0x800 else d) * 2
                    seen.add(pc + 2)
                    if (t not in funcs and t not in self.new) or t == a:
                        todo.append(t)
                    break
                if hi == 0x8 and ((op >> 8) & 0xF) in (0x9, 0xB, 0xD, 0xF):     # bt bf bt/s bf/s
                    d = op & 0xFF
                    todo.append(pc + 4 + (d - 0x100 if d & 0x80 else d) * 2)
                pc += 2
        return max(seen) + 2 - a if seen else None

    def extent(self, a):
        """Candidates (anonymous or named by this script) use the linear extent, so a factory
        has the same features before and after ApplyFunctionNames created it in Ghidra;
        other functions use Ghidra's size."""
        if a not in self._ext:
            s = self.im.size_of(a)
            if self.candidate(a):
                s = max(self.linear_extent(a) or 0, s)
            self._ext[a] = s or None
        return self._ext[a]

    def candidate(self, a):
        """True for a function this script may name: absent from Ghidra, anonymous (DEFAULT),
        or carrying an ANALYSIS name that no other symbol file explains (i.e. a name given by
        a previous run of this script). This makes the output a fixed point: re-running the
        script on the functions.csv exported after ApplyFunctionNames gives the same file."""
        r = self.im.funcs.get(a)
        if r is None or r["source"] == "DEFAULT":
            return True
        if r["source"] == "ANALYSIS" and self.previous.get(a) == r["name"]:
            return True
        return r["source"] == "ANALYSIS" and a not in self.foreign \
            and not STRUCTURAL.search(r["name"]) and not GHIDRA_AUTO.match(r["name"])

    def add(self, a):
        """Register a function start found by this script; returns False if not plausible."""
        if a in self.im.funcs or a in self.new:
            return True
        if not self.plausible_start(a) or not self.linear_extent(a):
            return False
        self.new.add(a)
        self._ext.clear()          # extents of earlier functions may stop at this new start
        return True

    def features(self, a):
        e = self.extent(a)
        return self.im.features(a, e) if e else None

    def calls(self, ft):
        """Callees of a function, with the same answer whether or not the new starts already
        exist in Ghidra: sh4feat counts a literal as a call only when it is a known function
        start, so literals pointing to a start found here are added."""
        return set(ft.calls) | {v for v in ft.lits if v in self.new}


def load_mname_alias():
    """vtable -> the m_name its constructor writes when it is another class's name
    (class-hierarchy.csv note "m_name ecrit X", phase 7)."""
    out = {}
    with open(SYM / "class-hierarchy.csv") as f:
        for r in csv.DictReader(f):
            m = re.search(r"m_name ecrit (\S+)", r["note"])
            if m and r["confidence"] != "speculative":
                out[r["vtable"]] = m[1]
    return out


MNAME_ALIAS = load_mname_alias()


def load_ctors():
    """constructor address -> (class or '', vtable) from class-hierarchy.csv. A speculative
    class name (phase 7: TObjDFEndMove, docs/19 section 8) is not used to name functions."""
    out = {}
    with open(SYM / "class-hierarchy.csv") as f:
        for r in csv.DictReader(f):
            for c in r["ctor"].split(";"):
                if c:
                    out[int(c, 16)] = (r["class"] if r["confidence"] != "speculative" else "", r["vtable"])
    return out


def foreign_addresses():
    """Addresses whose name comes from another symbol file (phase 1-2): method-names.csv,
    constructors/destructors of class-hierarchy.csv, signatures.csv, label files."""
    out = set()
    for name, cols in (("method-names.csv", ("address",)), ("class-hierarchy.csv", ("ctor", "dtor")),
                       ("signatures.csv", ("address",))):
        p = SYM / name
        if p.exists():
            with open(p) as f:
                for r in csv.DictReader(f):
                    # phase 7: signatures of provenance `analysis` (tools/infer_signatures.py) take
                    # the name of the function; they do not explain it (otherwise the names of this
                    # script would become protected, then lost on a fresh import)
                    if name == "signatures.csv" and r.get("provenance") == "analysis":
                        continue
                    # phase 20 (docs/89): a speculative method name is a comment, not a name
                    if name == "method-names.csv" and r.get("confidence") == "speculative":
                        continue
                    for c in cols:
                        out |= {int(x, 16) for x in r[c].split(";") if x}
    for name in LABEL_FILES:
        p = SYM / name
        if p.exists():
            for line in p.read_text().splitlines():
                if line.strip() and not line.startswith("#"):
                    out.add(int(line.split()[0], 16))
    return out


def load_reserved_names(im, code):
    names = {r["name"] for a, r in im.funcs.items() if not code.candidate(a)}
    method = {}
    p = SYM / "method-names.csv"
    if p.exists():
        with open(p) as f:
            for r in csv.DictReader(f):
                names.add(r["name"])
                # phase 20 (docs/89): a `speculative` method name is never applied
                # (ApplyMethodNames.java writes it as a comment only): it neither protects the
                # address nor blocks a `probable`/`certain` name of another source
                if r["confidence"] != "speculative":
                    method[int(r["address"], 16)] = r
    return names, method


def c_ident(s):
    s = re.sub(r"[^A-Za-z0-9_]", "_", s)
    s = re.sub(r"__+", "_", s).strip("_") if not s.startswith("__") else s
    return s if s and not s[0].isdigit() else "_" + s


# --------------------------------------------------------------------------------------
# 1. Creation tables (create-table) + newserv ids (T003)
# --------------------------------------------------------------------------------------

def parse_newserv():
    """(section, type id) -> (2OEF address, name) from newserv's dat-constructor-tables."""
    out = {}
    if not NEWSERV_TABLES.exists():
        return out
    sec = None
    for line in NEWSERV_TABLES.read_text().splitlines():
        if line in ("OBJECTS", "ENEMIES"):
            sec = line
        m = re.match(r"^([0-9A-F]{4}) => ", line)
        if not m or sec is None:
            continue
        col = line[8 + 3 * 26:8 + 4 * 26].strip()       # 4th column = 2OEF (PSO DC v2 USA)
        name = line[8 + 8 * 26:].strip()
        if col:
            out[(sec, int(m.group(1), 16))] = (int(col.split(":")[0], 16), name)
    return out


def find_creation_tables(im):
    """Runs of 16-byte entries {u32 type < 0x400, u32 code pointer, f32, u32 < 0x10000}
    terminated by {0xFFFF, 0, ...}. Returns [(table address, [(entry addr, type, func)])]."""
    rom, tables = im.rom, []
    lo, hi = TABLE_AREA

    def entry(o):
        t, f, d, z = struct.unpack_from("<IIII", rom, o)
        exp = (d >> 23) & 0xFF
        return t, f, (d >> 31 == 0 and 0x70 <= exp <= 0xA0 and z < 0x10000)

    o = lo - B
    while o < hi - B:
        run, p = [], o
        while p < hi - B:
            t, f, ok = entry(p)
            if ok and t < 0x400 and GAME_TEXT[0] <= f < GAME_TEXT[1] and f % 2 == 0:
                run.append((B + p, t, f))
                p += 16
                continue
            break
        t, f, ok = entry(p) if p < hi - B else (0, 1, False)
        if len(run) >= 1 and ok and t == 0xFFFF and f == 0:
            tables.append((B + o, run))
            o = p + 16
        else:
            o += 4
    return tables


def source_tables(im, code, ctors, vt_class, newserv, entries, log):
    tables = find_creation_tables(im)
    # Section: a table referenced from a pointer array; enemy and object pointer arrays are
    # told apart by newserv (an entry address equal to newserv's enemy address -> ENEMIES).
    by_func = defaultdict(list)
    ns_by_addr = defaultdict(set)
    for (sec, t), (a, n) in newserv.items():
        ns_by_addr[a].add((sec, t, n))
    table_sec = {}
    for ta, run in tables:
        votes = Counter()
        for ea, t, f in run:
            for sec, nt, n in ns_by_addr.get(f, ()):
                if nt == t:
                    votes[sec] += 1
        table_sec[ta] = votes.most_common(1)[0][0] if votes else "?"
        for ea, t, f in run:
            by_func[f].append((ta, ea, t))
    report = []
    for f in sorted(by_func):
        uses = by_func[f]
        ta, ea, t = uses[0]
        sec = table_sec[ta]
        types = sorted({u[2] for u in uses})
        ns = [n for (s2, t2, n) in sorted(ns_by_addr.get(f, ())) if t2 in types]
        ns_name = ns[0] if ns else None
        ns_addr_ok = bool(ns)
        if f not in im.funcs and f not in code.new and not code.plausible_start(f):
            report.append((f, sec, types, ns_name, None, "debut de fonction non plausible"))
            continue
        ft = code.features(f)
        fcalls = code.calls(ft)
        classes = sorted({ctors[c][0] or "vt" + ctors[c][1] for c in fcalls if c in ctors})
        named_classes = [c for c in classes if not c.startswith("vt")]
        # inlined constructor: vtable installed by the factory itself, and the class-name
        # pointer g_<Class>_name it stores in m_name (docs/05 section 1)
        own = {ctors[c][1] for c in fcalls if c in ctors}
        # phase 11 (docs/46): a factory that calls a base constructor and then installs the
        # vtable of an anonymous class (inlined derived ctor) builds that anonymous class, not
        # the base (TObjBase, TObjColli are named by analysis): the base name is not used
        if any(f"{v:08X}" in vt_class and not vt_class[f"{v:08X}"] and f"{v:08X}" not in own
               for v in ft.lits):
            named_classes = []
        named_classes += [vt_class[f"{v:08X}"] for v in sorted(ft.lits)
                          if vt_class.get(f"{v:08X}") and f"{v:08X}" not in own]
        named_classes += [im.cstring(im.u32(v)) for v in sorted(ft.lits)
                          if TABLE_AREA[0] <= v < 0x8C5DDC20 and im.u32(v) and im.cstring(im.u32(v))]
        # newserv placeholder names (__LENS_FLARE__, X(off)/Y(on), TOHangceilingCave01*)
        clean_ns = ns_name if ns_name and re.fullmatch(r"T[A-Za-z0-9_]+", ns_name) else None
        # phase 7: the factory installs a vtable whose constructor writes the m_name of
        # another class (shared name variable, class-hierarchy.csv "m_name ecrit X"): newserv
        # and the m_name string give X, the class is the one of class-hierarchy.csv
        renamed = sorted({vt_class[f"{v:08X}"] for v in ft.lits
                          if MNAME_ALIAS.get(f"{v:08X}") == clean_ns and vt_class.get(f"{v:08X}")})
        if clean_ns and len(renamed) == 1:
            name, conf = renamed[0], "probable"
            why = (f"newserv '{clean_ns}' = m_name partage; classe {renamed[0]} de class-hierarchy.csv "
                   f"(variable de nom orpheline)")
        elif clean_ns and clean_ns in named_classes:
            name, conf, why = clean_ns, "certain", "newserv = classe construite (ctor, vtable ou nom)"
        elif clean_ns:
            name, conf = clean_ns, "probable"
            why = "newserv seul" + (f" (ctor appele: {'/'.join(classes)})" if classes else " (ctor inline)")
        elif ns_name and re.fullmatch(r"T[A-Za-z0-9_]+\*", ns_name) and named_classes and \
                all(c.startswith(ns_name[:-1]) for c in named_classes):
            name, conf = ns_name[:-1], "probable"
            why = f"newserv '{ns_name}' = prefixe commun des classes construites {'/'.join(sorted(set(named_classes)))}"
        elif len(named_classes) == 1:
            name, conf = named_classes[0], "probable"
            why = f"ctor appele (newserv: {ns_name or 'absent'})"
        else:
            report.append((f, sec, types, ns_name, None, f"pas de classe (ctors {classes})"))
            continue
        name = c_ident(name) + "_create"
        tid = "/".join(f"0x{x:04X}" for x in types)
        src = f"table:{ta:08X}[{tid}]"
        note = (f"fabrique de la table de creation {sec.lower()} {ta:08X} type {tid}; {why}"
                + ("" if ns_addr_ok else "; adresse absente de newserv 2OEF")
                + f"; utilisee par {len(uses)} entree(s)")
        entries.append(dict(addr=f, name=name, source=src, prov="create-table", conf=conf,
                            note=note, layer="create-table"))
        report.append((f, sec, types, ns_name, name, why))
    log(f"Tables de creation: {len(tables)} tables, {sum(len(r) for _, r in tables)} entrees, "
        f"{len(by_func)} fabriques distinctes")
    return tables, table_sec, report


# --------------------------------------------------------------------------------------
# 1b. Area table (data-ref)
# --------------------------------------------------------------------------------------

def find_area_tables(im):
    """Runs of >= 8 entries {char *NAME, code init, code release} (stride 12) whose names are
    upper-case area names: the table indexed by the area (floor) number, 8C313A80 (CITY,
    FOREST01, ..., VERSUS2; 18 entries = the bound `area < 0x12` tested by the game)."""
    def iscode(v):
        return v is not None and GAME_TEXT[0] <= v < GAME_TEXT[1] and v % 2 == 0
    runs, a = [], TABLE_AREA[0]
    while a < TABLE_AREA[1]:
        n, b = 0, a
        while True:
            p = im.u32(b)
            name = im.cstring(p) if p else None
            if name and re.fullmatch(r"[A-Z0-9 ]{3,20}", name) and iscode(im.u32(b + 4)) \
                    and iscode(im.u32(b + 8)):
                n, b = n + 1, b + 12
            else:
                break
        if n >= 8:
            runs.append((a, [(a + 12 * i, im.cstring(im.u32(a + 12 * i)), im.u32(a + 12 * i + 4),
                              im.u32(a + 12 * i + 8)) for i in range(n)]))
            a = b
        else:
            a += 4
    return runs


def source_area_tables(im, code, taken, entries, log):
    """Column 1 = area initialisation (loads the area sound bank se_*.mlt, sets up the
    systems), column 2 = release; checked per entry: the init function calls a function that
    every init calls and no release calls, and conversely. The dispatchers that index a
    column (load of the column base 8C313A84 / 8C313A88) are named too."""
    n = Counter()
    for ta, rows in find_area_tables(im):
        for _, _, f1, f2 in rows:
            code.add(f1)
            code.add(f2)
        c1 = [code.calls(code.features(f1)) for _, _, f1, _ in rows]
        c2 = [code.calls(code.features(f2)) for _, _, _, f2 in rows]
        all1 = set.intersection(*c1) - set.union(*c2)
        all2 = set.intersection(*c2) - set.union(*c1)
        for i, (ea, name, f1, f2) in enumerate(rows):
            ok = bool(c1[i] & all1) and bool(c2[i] & all2)
            conf = "probable" if ok else "speculative"
            area = c_ident(name.lower())
            for f, role, col, common in ((f1, "init", 1, all1), (f2, "release", 2, all2)):
                if f in taken or not code.candidate(f):
                    continue
                note = (f"table des zones {ta:08X} entree {i} ('{name}') colonne {col}; appelle "
                        + "/".join(f"{c:08X}" for c in sorted(common)) + f" comme toutes les {role}")
                entries.append(dict(addr=f, name=f"area_{area}_{role}", source=f"global:{ea:08X}",
                                    prov="data-ref", conf=conf, note=note, layer="data-ref"))
                taken.add(f)
                n[conf] += 1
        # dispatchers: `mov.l #table,Rn` then `add #4|#8,Rn` (column) before the indexed call
        for pc in code.lit_refs(ta):
            f = code.ghidra_body(pc)
            if f is None or f in taken or not code.candidate(f):
                continue
            rn = (im.u16(pc) >> 8) & 0xF
            col = next((im.u16(q) & 0xFF for q in range(pc + 2, pc + 14, 2)
                        if im.u16(q) >> 8 == 0x70 | rn), None)
            role = {4: "init", 8: "release"}.get(col)
            if role is None:
                continue
            entries.append(dict(addr=f, name=f"area_dispatch_{role}", source=f"global:{ta + col:08X}",
                                prov="data-ref", conf="probable", layer="data-ref",
                                note=f"appel indexe par le numero de zone de la colonne {role} "
                                     f"(+{col}) de la table des zones {ta:08X} (en {pc:08X})"))
            taken.add(f)
            n["probable"] += 1
    log(f"Table des zones (data-ref): {dict(n)}")


def find_tag_tables(im):
    """Runs of >= 3 entries {char *tag, code expand} (stride 8) whose tags are lower-case
    words ("hero name", "pl_job", "quest title"): the text-tag expanders of the challenge
    result and quest texts (8C3245C8, 8C3429C0)."""
    runs, a = [], TABLE_AREA[0]
    while a < TABLE_AREA[1]:
        n, b = 0, a
        while True:
            p, f = im.u32(b), im.u32(b + 4)
            tag = im.cstring(p) if p else None
            if tag and re.fullmatch(r"[a-z][a-z_ ]{2,20}", tag) and f is not None \
                    and GAME_TEXT[0] <= f < GAME_TEXT[1] and f % 2 == 0:
                n, b = n + 1, b + 8
            else:
                break
        if n >= 3:
            runs.append((a, [(a + 8 * i, im.cstring(im.u32(a + 8 * i)), im.u32(a + 8 * i + 4))
                             for i in range(n)]))
            a = b
        else:
            a += 4
    return runs


def source_tag_tables(im, code, taken, entries, log):
    """Each expander appends its text to the output through a cursor global shared by every
    function of the table (strlen + strcpy, then cursor += length): probable when the function
    loads that common global."""
    n = Counter()
    for ta, rows in find_tag_tables(im):
        lits = [code.features(f).lits if code.features(f) else set() for _, _, f in rows]
        common = {v for v in set.intersection(*map(set, lits)) if 0x8C428000 <= v < 0x8C5DDC20}
        for ea, tag, f in rows:
            if f in taken or not code.candidate(f):
                continue
            ft = code.features(f)
            conf = "probable" if common and ft and common & ft.lits else "speculative"
            note = (f"table des balises de texte {ta:08X}: '{tag}'; ajoute le texte au curseur "
                    + "/".join(f"{v:08X}" for v in sorted(common)) + " commun a la table")
            entries.append(dict(addr=f, name=f"text_tag_{c_ident(tag.lower())}", source=f"global:{ea:08X}",
                                prov="data-ref", conf=conf, note=note, layer="data-ref"))
            taken.add(f)
            n[conf] += 1
    log(f"Tables de balises de texte (data-ref): {dict(n)}")


# --------------------------------------------------------------------------------------
# 2. Constructor callers (ctor-caller)
# --------------------------------------------------------------------------------------

def discover_ctor_sites(im, code, ctors):
    """Functions that Ghidra never created but that load a constructor address: walk back
    from the literal load to the nearest plausible function start (prologue after the end
    of the previous function) whose linear extent covers the load."""
    found = set()
    for c in sorted(ctors):
        for pc in im.literal_refs(c):
            if code.ghidra_body(pc) is not None:
                continue
            p = pc - 2
            while p > pc - 0x400:
                if p not in code.lits and code.is_prologue(p) and code.follows_end(p):
                    break
                p -= 2
            else:
                continue
            if code.add(p) and p + code.linear_extent(p) > pc:
                found.add(p)
    return found


def factory_class(ctors, cc):
    """Class created by a factory calling the constructors cc: a single class, or a base
    class whose name prefixes every other one (subclass chosen by a switch)."""
    classes = sorted({ctors[c][0] for c in cc})
    if any(not c for c in classes):
        return None
    if len(classes) == 1:
        return classes[0]
    base = classes[0]   # shortest name first in sorted order when it is a prefix of others
    if all(c.startswith(base) for c in classes):
        return base
    return None


def source_ctor_callers(im, code, ctors, vt_class, allocs, discovered, taken, entries, log, max_size=200):
    cands = [a for a in sorted(im.funcs) if code.candidate(a)] + sorted(discovered)
    n = Counter()
    data_refs = {}
    for a in sorted(set(cands)):
        if a in taken or not (GAME_TEXT[0] <= a < GAME_TEXT[1]):
            continue
        ft = code.features(a)
        if ft is None:
            continue
        fcalls = code.calls(ft)
        if not (fcalls & allocs):
            continue
        cc = [c for c in fcalls if c in ctors]
        if not cc:
            continue
        cls = factory_class(ctors, cc)
        if cls is None:
            continue
        called = cls
        own_vts = {ctors[c][1] for c in cc}
        inst = sorted(f"{v:08X}" for v in ft.lits if f"{v:08X}" in vt_class)
        inst = [v for v in inst if v not in own_vts]
        if inst:
            # the factory inlines a derived constructor (installs another vtable): the
            # object is of that class, not of the class whose constructor is called
            if len(inst) == 1 and vt_class[inst[0]]:
                cls = vt_class[inst[0]]
                inlined = f"; ctor derive inline (vtable {inst[0]})"
            else:
                continue
        else:
            inlined = ""
        others = fcalls - allocs - set(cc) - {a}
        if len(others) > 1 or code.extent(a) > max_size:
            continue
        # pure factory: nothing but the allocation and the constructor, at most PURE_SIZE bytes
        # (literal pool included). Otherwise the function may do something else around the
        # creation (state machine step, open/close toggle): comment only.
        pure = not others and code.extent(a) <= PURE_SIZE
        conf = "probable" if pure else "speculative"
        refs = im.data_pointers_to(a, TABLE_AREA[0])
        # where it is used from (stable whether or not the function exists in Ghidra yet)
        where = f"; pointeur en {refs[0]:08X}" if refs else ""
        nclass = len({ctors[c][0] for c in cc})
        note = (f"alloue puis appelle {'/'.join(f'{c:08X}' for c in sorted(cc))} "
                + (f"(ctor de {called})" if nclass == 1 else f"({nclass} classes {called}*: sous-classe choisie)")
                + (f"; autre appel {min(others):08X}" if others else "") + inlined + where)
        entries.append(dict(addr=a, name=f"{cls}_create", source=f"ctor:{min(cc):08X}",
                            prov="ctor-caller", conf=conf, note=note + ("" if pure else
                                "; fonction composite (autre appel ou plus de 120 octets)"),
                            layer="ctor-caller"))
        taken.add(a)
        n[(conf, "nouvelle" if a not in im.funcs else "FUN_")] += 1
    log(f"Appelants de constructeurs (fabriques): {dict(sorted(n.items()))}")


# --------------------------------------------------------------------------------------
# 3. Strings (string)
# --------------------------------------------------------------------------------------

_PATTERNS = [
    re.compile(r"\bin ([A-Za-z_][A-Za-z0-9_]*)\s*$"),                            # ... error in mwSndOpenPort
    re.compile(r"\(([A-Za-z_][A-Za-z0-9_]*)\)\s*\.?\s*$"),                       # ...(ADXF_Open)
    re.compile(r"^(?:[EW]\d+\s*:?\s*)?([A-Za-z_][A-Za-z0-9_]*)\s*(?:[:;]|#\d)\s*\S"),  # E2003 mwSfdStop:x
    re.compile(r"^[EW]\d+\s*:?\s*([a-z]+[A-Z][A-Za-z0-9_]*)\s"),                 # E1212:mwlRnaStartTrans rna
]


def looks_like_function(s, class_names):
    if len(s) < 5 or s in class_names or "T" + s in class_names or not IDENT.match(s):
        return False
    if re.match(r"^T[A-Z][a-z]", s) and "_" not in s:          # a class name (TScene : ...)
        return False
    if not re.search(r"[a-z]", s):                             # CR_RT, PSO______SYS
        return False
    return bool(re.search(r"[a-z][A-Z]|[A-Za-z]_[A-Za-z]", s))


def message_idents(s, class_names):
    if "return error" in s and not re.search(r"\bin [A-Za-z_]", s):
        return []           # "E1227:sdX return error": names the failing callee, not the caller
    for p in _PATTERNS:
        m = p.search(s)
        if m and looks_like_function(m.group(1), class_names):
            return [m.group(1)]
    return []


def naming_strings(im, class_names):
    """Strings of the whole image (NUL-preceded, printable, >= 6 chars) that name a function."""
    out = {}
    for m in re.finditer(rb"(?<=\x00)[\x20-\x7e]{6,200}(?=\x00)", im.rom):
        s = m.group().decode("ascii")
        if message_idents(s, class_names):
            out[B + m.start()] = s
    return out


def discover_string_sites(im, code, strings):
    """Functions absent from Ghidra that load a naming string (same walk-back as for
    constructors)."""
    found = set()
    for v in sorted(strings):
        for pc in code.lit_refs(v):
            if code.ghidra_body(pc) is not None:
                continue
            p = pc - 2
            while p > pc - 0x800:
                if p not in code.lits and code.is_prologue(p) and code.follows_end(p):
                    break
                p -= 2
            else:
                continue
            if code.add(p) and p + code.linear_extent(p) > pc:
                found.add(p)
    return found


def source_strings(im, code, class_names, strings, discovered, taken, entries, log):
    cands = sorted({a for a in im.funcs if code.candidate(a)} | discovered)
    per_func = {}
    for a in cands:
        if a in taken:
            continue
        ft = code.features(a)
        if ft is None or not ft.strings:
            continue
        idents = Counter()
        msgs = {}
        tu_class = None
        for v, s in sorted(ft.strings.items()):
            if s in class_names and v in ft.lits:
                tu_class = s
            for i in message_idents(s, class_names):
                idents[i] += 1
                msgs.setdefault(i, (v, s))
        if not idents:
            continue
        best, k = sorted(idents.items(), key=lambda kv: (-kv[1], kv[0]))[0]
        name = best
        # a member function of a game class: prefix with the class whose name string the
        # function also loads (same translation unit; cf. docs/12)
        if tu_class and GAME_TEXT[0] <= a < GAME_TEXT[1] and not name.startswith(tu_class):
            name = f"{tu_class}_{name}"
        per_func[a] = (idents, msgs, best, k, name)
    claims = defaultdict(list)
    for a, (_, _, _, k, name) in per_func.items():
        claims[name].append((a, k))
    n = Counter()
    for a, (idents, msgs, best, k, name) in sorted(per_func.items()):
        total = sum(idents.values())
        rivals = [(b, kb) for b, kb in claims[name] if b != a]
        conf = "probable"
        why = []
        if total != k:
            conf = "speculative"
            why.append("messages divergents " + "/".join(sorted(idents)))
        if any(kb >= k for _, kb in rivals):
            conf = "speculative"
            why.append("meme nom revendique par " + "/".join(f"{b:08X}" for b, _ in rivals))
        elif rivals:
            why.append("aussi cite par " + "/".join(f"{b:08X}" for b, _ in rivals) + " (moins de messages)")
        v, s = msgs[best]
        s_clean = re.sub(r"[,\n\r\"]", " ", s)[:70]
        note = f"chaine {v:08X} '{s_clean}' ({k}/{total} message(s))" + ("; " + "; ".join(why) if why else "")
        entries.append(dict(addr=a, name=name, source=f"string:{v:08X}", prov="string", conf=conf,
                            note=note, layer="string"))
        taken.add(a)
        n[(conf, "nouvelle" if a not in im.funcs else "FUN_")] += 1
    log(f"Chaines nommantes ({len(strings)} chaines candidates): {dict(sorted(n.items()))}")


# --------------------------------------------------------------------------------------
# 4. Wrappers (callgraph)
# --------------------------------------------------------------------------------------

def short_name(n):
    """Symbol part of an SDK-signature name: r11.libsofdec.a._ADXSTM_Close -> ADXSTM_Close,
    r11.libmodem.a.__dp_set_volume__FUc -> dp_set_volume (GCC 2 mangling dropped)."""
    m = re.match(r"^r\d+\.[A-Za-z0-9_]+\.a\.(.*)$", n)
    if not m:
        return n
    s = m.group(1).lstrip("_")
    s = re.split(r"__(?=[0-9FC])", s)[0]
    return c_ident(s)


def wrapper_target(im, code, a):
    """Target of a trivial wrapper at a, or None. Allowed: mov Rm,Rn, mov #imm, PC-relative
    literal loads, push/pop of PR and r8-r14, add #imm,r15, one jsr/jmp/bsr/bra, rts, nop."""
    e = code.extent(a)
    if not e or e > 48:
        return None
    target, calls = None, 0
    regs = {}
    pc = a
    while pc < a + e:
        if pc in code.lits:
            pc += 2
            continue
        op = im.u16(pc)
        hi, n, m = op >> 12, (op >> 8) & 0xF, (op >> 4) & 0xF
        if op in (0x0009, 0x000B, 0x4F22, 0x4F26):                     # nop rts sts.l/lds.l pr
            pass
        elif hi == 0x6 and (op & 0xF) == 3:                            # mov Rm,Rn
            regs[n] = regs.get(m)
        elif hi == 0xE:                                                # mov #imm,Rn
            regs[n] = None
        elif hi == 0x9:                                                # mov.w @(disp,PC)
            regs[n] = None
        elif hi == 0xD:                                                # mov.l @(disp,PC)
            regs[n] = im.u32((pc & ~3) + 4 + (op & 0xFF) * 4)
        elif hi == 0x2 and n == 15 and (op & 0xF) == 6 and m >= 8:     # mov.l Rm,@-r15 (r8-r14)
            pass
        elif hi == 0x6 and m == 15 and (op & 0xF) == 6 and n >= 8:     # mov.l @r15+,Rn
            pass
        elif hi == 0x7 and n == 15:                                    # add #imm,r15
            pass
        elif hi == 0x4 and (op & 0xFF) in (0x0B, 0x2B):                # jsr/jmp @Rn
            t = regs.get(n)
            if t is None:
                return None
            calls += 1
            target = t
        elif hi in (0xA, 0xB):                                         # bra/bsr
            d = op & 0xFFF
            t = pc + 4 + (d - 0x1000 if d & 0x800 else d) * 2
            if a <= t < a + e:
                return None
            calls += 1
            target = t
        else:
            return None
        pc += 2
    if calls != 1 or target == a:
        return None
    return target


def source_wrappers(im, code, taken, entries, log, rounds=4):
    by_addr = {e["addr"]: e for e in entries}
    n = 0
    for _ in range(rounds):
        new = 0
        for a in sorted(im.funcs):
            r = im.funcs[a]
            if not code.candidate(a) or a in taken:
                continue
            t = wrapper_target(im, code, a)
            if t is None:
                continue
            if t in by_addr and by_addr[t]["conf"] != "speculative":
                tname, tconf = by_addr[t]["name"], by_addr[t]["conf"]
            elif t in im.funcs and not code.candidate(t):
                tname = im.funcs[t]["name"]
                tconf = "certain" if im.funcs[t]["source"] in ("USER_DEFINED", "IMPORTED") else "probable"
            else:
                continue
            if STRUCTURAL.search(tname) or tname.startswith(("FUN_", "LAB_", "thunk_")):
                continue
            e = dict(addr=a, name=f"{short_name(tname)}_wrap", source=f"callee:{t:08X}", prov="callgraph",
                     conf=tconf, note=f"enveloppe triviale de {t:08X} {tname}", layer="callgraph")
            entries.append(e)
            by_addr[a] = e
            taken.add(a)
            new += 1
        n += new
        if not new:
            break
    log(f"Enveloppes (graphe d'appels): {n}")


def load_analysis(name="analysis-names.csv"):
    """symbols/analysis-names.csv (phase 6, US2, docs/25) or symbols/sdk-analysis-names.csv
    (phase 9, US4, docs/39) -> list of rows; [] if absent."""
    p = SYM / name
    if not p.exists():
        return []
    with open(p) as f:
        return [r for r in csv.DictReader(f)]


def load_sdk_exact():
    """Addresses of symbols/sdk-matches.csv (exact SDK names, phase 4 and 9): never renamed."""
    p = SYM / "sdk-matches.csv"
    if not p.exists():
        return set()
    with open(p) as f:
        return {int(r["address"], 16) for r in csv.DictReader(f)}


def class_idents():
    """{vtable: class identifier} as ApplyHierarchy.java builds it (class of class-hierarchy.csv,
    suffixed with the vtable when shared; absent when the class is unknown)."""
    with open(SYM / "class-hierarchy.csv") as f:
        rows = [r for r in csv.DictReader(f)]
    use = Counter(r["class"] for r in rows if r["class"])
    return {int(r["vtable"], 16): (f"{r['class']}_{r['vtable']}" if use[r["class"]] > 1 else r["class"])
            for r in rows if r["class"]}


VT_PREFIX = re.compile(r"^vt([0-9A-F]{8})_")


def follow_class_prefix(name, idents):
    """Phase 11 (docs/46): a name read in the code with the prefix of an anonymous class
    (vt8C270D30_create) takes the class name once class-hierarchy.csv gives one
    (TObjCMClassSelect_create); the source file is left unchanged (fixed point)."""
    m = VT_PREFIX.match(name)
    if m and int(m[1], 16) in idents:
        return idents[int(m[1], 16)] + "_" + name[m.end():]
    return name


def _proved_functions():
    """Addresses of symbols/functions.csv confirmed by a mwshc proof (symbols/proofs.csv)."""
    p = SYM / "proofs.csv"
    if not p.exists():
        return frozenset()
    with open(p) as f:
        return frozenset(int(r["address"], 16) for r in csv.DictReader(f)
                         if r["symbol_file"] == "symbols/functions.csv")


PROVED = _proved_functions()


def source_analysis(im, code, method, rows, taken, entries, log, source="analysis-names.csv",
                    sdk_exact=frozenset(), keep=frozenset()):
    """6. Names established by reading the code (docs/25). Applied after the data-table
    sources and before the heuristic ones, so that wrappers and propagation start from them.
    Replaces a generated entry of lower or equal confidence; never a `certain` entry of
    another source, a method of method-names.csv, a non-candidate Ghidra name, nor a function
    that is a trivial wrapper of a USER_DEFINED/IMPORTED target (certain callgraph name).
    With source="sdk-analysis-names.csv" (phase 9, US4, docs/39): SDK functions named from the
    Katana SDK libraries and the image (provenance sdk-analysis), merged right after
    analysis-names.csv with the same rules, except that an address of sdk-matches.csv
    (`sdk_exact`) or already named by analysis-names.csv (`keep`) is never touched, and that a
    trivial wrapper of an SDK target may be named (an SDK stub such as sdPstmSetPanMw is a
    wrapper of sdPstmSetPan: its API name replaces the structural name X_wrap), as may a
    structural vtable-slot name (vt<ADDR>_vNN, e.g. the gdCi interface table 8C40BFA4)."""
    sdk = source == "sdk-analysis-names.csv"
    by_addr = {e["addr"]: e for e in entries}
    n, skipped = 0, Counter()
    idents, n_prefix = class_idents(), 0
    for r in sorted(rows, key=lambda r: r["address"]):
        a, conf = int(r["address"], 16), r["confidence"]
        if a in sdk_exact:
            skipped["nom exact de sdk-matches.csv"] += 1
            continue
        if a in keep:
            skipped["deja nomme par analysis-names.csv"] += 1
            continue
        if conf not in CONF_RANK or conf == "speculative" or not IDENT.match(r["name"]):
            skipped["confiance ou nom invalide"] += 1
            continue
        if a in method:
            skipped["methode de method-names.csv"] += 1
            continue
        # phase 20 (docs/89): a Ghidra label name (caseD_0, switchD_...) taken as a function name
        # by the analysis is not a name: an established analysis name replaces it
        auto = im.funcs.get(a, {}).get("source") == "ANALYSIS" and GHIDRA_AUTO.match(im.funcs[a]["name"])
        if a in im.funcs and not code.candidate(a) and not auto and not (
                sdk and im.funcs[a]["source"] == "ANALYSIS" and STRUCTURAL.search(im.funcs[a]["name"])):
            skipped["nom Ghidra protege"] += 1
            continue
        if a not in im.funcs and not code.add(a):
            skipped["debut de fonction implausible"] += 1
            continue
        old = by_addr.get(a)
        if old is not None and old["conf"] == "certain" and conf != "certain":
            skipped["nom certain d'une autre source"] += 1
            continue
        t = wrapper_target(im, code, a) if a in im.funcs and not sdk else None
        # phase 20 (docs/89): a wrapper recompiled byte-identically (symbols/proofs.csv) is fully
        # known; the analysis name (its role, read from its callers) replaces the X_wrap name
        if t is not None and t in im.funcs and not code.candidate(t) and a not in PROVED \
                and im.funcs[t]["source"] in ("USER_DEFINED", "IMPORTED") and conf != "certain":
            skipped["enveloppe certaine d'une cible SDK"] += 1
            continue
        if old is not None:
            entries.remove(old)
        name, note = follow_class_prefix(r["name"], idents), r["note"]
        if name != r["name"]:
            note += f" (nom lu {r['name']}; prefixe de classe de class-hierarchy.csv)"
            n_prefix += 1
        e = dict(addr=a, name=name, source=source,
                 prov=r["provenance"] or ("sdk-analysis" if sdk else "analysis"),
                 conf=conf, note=note, layer="analysis")
        entries.append(e)
        by_addr[a] = e
        taken.add(a)
        n += 1
    log(f"Noms par analysis (symbols/{source}): {n} retenus ({n_prefix} avec le prefixe de classe "
        f"de class-hierarchy.csv); ignores {dict(sorted(skipped.items()))}")
    return {int(r["address"], 16) for r in rows}


# --------------------------------------------------------------------------------------
# 5. Controlled semantic propagation (phase 5, US4, tasks T011-T013; docs/23)
# --------------------------------------------------------------------------------------
#
# A name is propagated to an anonymous function F of the game code only when
#  (a) F has an OWNER: every caller of F is either a function with an established name
#      (a Ghidra name that does not come from this script, or a non-propagated entry of this
#      run) that belongs to one class X (method-names.csv, or the class prefix of its name;
#      structural names X_vNN give X too), or a single non-class function with a semantic
#      name (sub6x70_handler, qop_..., area_city_init); or an anonymous function whose own
#      owner is that same X (fixed point over the call graph). All callers agree.
#  (b) F has a ROLE established by its own body (the named functions it calls), or by the
#      phase of its callers (constructor / destructor / render) confirmed by the body.
# The name is <owner>_<role>. Propagated names never serve as evidence for another name
# (no chaining of guesses), so the result is a fixed point. Confidence: probable at most.

CTOR_INIT_STRICT = True   # phase 7 (docs/19 section 8): r4 must be `this`, not a member

PROP_RULES = {
    # rule: (enabled, description) -- a rule scoring < 18/20 on its sample is disabled (docs/23)
    "sdk-draw":      (True, "appelle des primitives de dessin Ninja et rien d'autre de non graphique"),  # 20/20
    "render-draw":   (False, "appelee seulement sous render de X, appelle au moins une fonction Ninja"),  # 13/20, desactivee
    "debug-print":   (True, "appelle njPrint*/dbPrint (texte de debug a l'ecran) et seulement du graphique"),  # 6/6
    "release":       (True, "ne fait que liberer (free, delete[], njReleaseTexture, dtor), ou sous dtor"),  # 3/3
    "spawn":         (True, "alloue et construit une seule classe Y, ou n'appelle que des fabriques de Y"),  # 20/20
    "send":          (True, "n'appelle qu'une fonction TProtocol_send_*"),  # 4/4
    "ctor-init":     (True, "appelee seulement sous les ctor de X avec this, ecrit des champs de this"),  # 20/20
    # phase 7: ctor-init with a member of this (this + constant) as r4 at a call site; disabled
    "ctor-init-member": (False, "comme ctor-init mais r4 est un membre de this a un site d'appel"),
    "update-state":  (True, "appelee seulement sous run_task de X avec this, ecrit des champs de this"),  # 20/20
    "sdk-sound":     (True, "n'appelle que la bibliotheque son du SDK (sdShot*, sdMidi*, sdPstm*...)"),  # 10/10
    "play-se":       (False, "petite fonction de X qui ne fait que jouer un effet sonore (snd_play_se*)"),  # 5/20, desactivee
    "callee-wrap":   (False, "<= 128 octets, un seul appel nomme non neutre, aucun appel anonyme"),  # 7/20, desactivee
}

_DRAW = re.compile(r"^(nj(Cnk)?(Easy|Simple|Mod|Direct)?(Multi)?Draw|njDraw|njSetTexture|njQuadTexture"
                   r"|njSetQuadTexture|njSetConstant(Material|Attr)|njColorBlendingMode|njDirectDraw"
                   r"|njCnkSetMaterial|njTextureShadingMode|njSetZCompare|njSetZUpdateMode)")
_GFX = re.compile(r"^(nj|_nj|kmi?[A-Z])")
_PRINT = re.compile(r"^(njPrint|dbPrint)")
_FREE = re.compile(r"^(THeap_heap_free|free9$|__dla__FPv|__dl__FPv|njReleaseTexture|njGarbageTexture"
                   r"|.*_dtor\d*$|TObject_delete_children|TMainTask_tl_delete_children|ADXF_Close|gdFsClose)")
# calls that say nothing about the role (math, libc, runtime, lookups): ignored by the rules
_NEUTRAL = re.compile(r"^(_?[lqd]_|_l_|_mod|_div|__ptmf|memset|memcpy|memmove|strn?cpy|strlen|strn?cmp"
                      r"|strcat|__strcpy|fabsf|rand|sqrtf|debug_printf|get_player_by_id|_quick|__slow|slow_mvn"
                      r"|njCos|njSin|njSqrt|njInvertSqrt|njScalor|njInnerProduct|njOuterProduct|njAddVector"
                      r"|njSubVector|njUnitVector|njCalcVector|njDistanceP2P|njCalcPoint|njCalcPoints"
                      r"|njUnitMatrix|njPushMatrix|njPopMatrix|njTranslate|njRotate|njScale|njMultiMatrix"
                      r"|njInvertMatrix|njArc|njAtan|TObject_all_parents)")
# sound library of the SDK (sdShot = one-shot sound effects, sdPstm = streams, sdMidi)
_SOUND = re.compile(r"^sd[A-Z]")
_SOUND_ROLES = ((r"^sdShotPlay", "play_se"), (r"^sdShotStopAll", "stop_all_se"), (r"^sdShotStop", "stop_se"),
                (r"^sdMidiPlay", "play_midi"), (r"^sdMidiStop", "stop_midi"), (r"^sdPstmPlay", "play_stream"),
                (r"^sdPstmStop", "stop_stream"), (r"^sd(BankDownload|MultiUnitDownload)", "load_sound_bank"),
                (r"ClosePort", "close_sound_ports"), (r"^sdSndSetFx", "set_sound_fx"))
_ALLOC = re.compile(r"^(THeap_heap_alloc|THeap_operator_new|malloc9|THeap_heap_zalloc|__nwa__FUl|__nw__FUl)$")
_PHASE = {"dtor": "release", "render": "draw", "render_shadows": "draw_shadow", "run_task": "update",
          "update": "update"}


def _gpr_written(op):
    """General register written by an SH-4 instruction (approximation, for the `this`
    tracking of the ctor-init rule); returns a set."""
    hi, n, m, lo = op >> 12, (op >> 8) & 0xF, (op >> 4) & 0xF, op & 0xF
    if hi in (0x5, 0x6, 0x7, 0x9, 0xD, 0xE):
        return {n, m} if hi == 0x6 and lo in (4, 5, 6) else {n}
    if hi == 0x3:
        return set() if lo in (0, 2, 3, 6, 7) else {n}
    if hi == 0x2:
        return {n} if lo in (4, 5, 6, 9, 0xA, 0xB, 0xD) else set()
    if hi == 0x4:
        lb = op & 0xFF                     # jsr jmp tas cmp/pz cmp/pl, lds/ldc Rm: no GPR write
        return set() if lb in (0x0B, 0x2B, 0x1B, 0x11, 0x15) or lb & 0x0F in (0x0A, 0x0E) else {n}
    if hi == 0x0:
        return {n} if lo in (0x2, 0x9, 0xA, 0xC, 0xD, 0xE) else set()
    if hi == 0xC:
        return {0} if (op >> 8) & 0xF in (4, 5, 6, 7, 9, 0xA, 0xB) else set()
    if hi == 0x8:
        return {0} if n in (4, 5) else set()
    if hi == 0xF:
        return {m} if lo in (9,) else ({n} if lo == 0xB else set())
    return set()


def this_flow(im, code, a):
    """Linear scan of function a with its incoming r4 (`this`) tracked through register
    copies and stack spills; a register holding this + constant (add #imm / add Rm with a
    constant) is a MEMBER of this. Returns (calls, writes):
      calls  = {target: ['this' | 'member' | 'other' per call site]} for jsr/jmp through a
               literal, bsr, and bra to a function start (the delay slot is run first);
      writes = True when a store goes through this or a member (mov.x Rm,@(d,Rn) / @Rn /
               @(R0,Rn), mov.b/w R0,@(d,Rn), fmov.s FRm,@Rn / @(R0,Rn))."""
    e = code.extent(a) or 0
    T, M, lit, calls, writes = {4}, set(), {}, defaultdict(list), False
    sp, stack = [0], {}
    pc, end = a, a + e
    starts = im.funcs.keys() | code.new

    def kind(r):
        return "this" if r in T else "member" if r in M else None

    def setk(r, k):
        T.discard(r)
        M.discard(r)
        if k == "this":
            T.add(r)
        elif k == "member":
            M.add(r)

    def step(op):
        nonlocal writes
        hi, n, m, lo = op >> 12, (op >> 8) & 0xF, (op >> 4) & 0xF, op & 0xF
        TM = T | M
        if (hi == 0x1 and n in TM) or (hi == 0x2 and lo in (0, 1, 2) and n in TM) \
                or (hi == 0x0 and lo in (4, 5, 6) and n in TM) or (hi == 0x8 and n in (0, 1) and m in TM) \
                or (hi == 0xF and lo in (0xA, 0x7) and n in TM):
            writes = True
        if hi == 0x6 and lo == 3:                                  # mov Rm,Rn
            setk(n, kind(m))
            lit[n] = lit.get(m)
            return
        if hi == 0x7 and n != 15:                                  # add #imm,Rn
            k = kind(n)
            setk(n, "member" if k else None)
            lit[n] = None
            return
        if hi == 0x3 and lo == 0xC:                                # add Rm,Rn
            c = lambda r: lit.get(r) is not None and lit[r] < 0x10000
            k = "member" if (kind(n) and c(m)) or (kind(m) and c(n)) else None
            setk(n, k)
            lit[n] = None
            return
        # spills of `this` to the stack frame: slots addressed from the entry r15
        if hi == 0x2 and n == 15 and lo == 6:                      # mov.l Rm,@-r15
            sp[0] -= 4
            stack[sp[0]] = kind(m)
        elif hi == 0x2 and n == 15 and lo == 2:                    # mov.l Rm,@r15
            stack[sp[0]] = kind(m)
        elif hi == 0x1 and n == 15:                                # mov.l Rm,@(d,r15)
            stack[sp[0] + lo * 4] = kind(m)
        elif hi == 0x7 and n == 15:                                # add #imm,r15
            v = op & 0xFF
            sp[0] += v - 0x100 if v & 0x80 else v
        loaded = False
        if hi == 0x6 and m == 15 and lo in (2, 6):                 # mov.l @r15(+),Rn
            loaded = stack.get(sp[0])
        elif hi == 0x5 and m == 15:                                # mov.l @(d,r15),Rn
            loaded = stack.get(sp[0] + lo * 4)
        if hi == 0x6 and m == 15 and lo == 6:
            sp[0] += 4
        if loaded is not False:
            setk(n, loaded)
            lit.pop(n, None)
            return
        for r in _gpr_written(op):
            setk(r, None)
            lit.pop(r, None)
        if hi == 0xD:
            lit[n] = im.u32((pc & ~3) + 4 + (op & 0xFF) * 4)
        elif hi == 0xE:
            lit[n] = op & 0x7F if not op & 0x80 else None
        elif hi == 0x9:
            v = im.u16(pc + 4 + (op & 0xFF) * 2)
            lit[n] = v if v is not None and v < 0x8000 else None

    while pc < end:
        if pc in code.lits:
            pc += 2
            continue
        op = im.u16(pc)
        if op is None:
            break
        hi, n = op >> 12, (op >> 8) & 0xF
        tgt = None
        if hi == 0x4 and (op & 0xFF) in (0x0B, 0x2B):
            tgt = lit.get(n)
        elif hi in (0xA, 0xB):
            d = op & 0xFFF
            t = pc + 4 + (d - 0x1000 if d & 0x800 else d) * 2
            if hi == 0xB or (t in starts and t != a):
                tgt = t
        if tgt is not None or (hi == 0x4 and (op & 0xFF) in (0x0B, 0x2B)) or hi in (0xA, 0xB):
            nxt = im.u16(pc + 2)                    # delay slot runs before the call
            if nxt is not None and pc + 2 not in code.lits:
                step(nxt)
            if tgt is not None:
                calls[tgt].append(kind(4) or "other")
            if hi == 0xB or (hi == 0x4 and (op & 0xFF) == 0x0B):
                for r in range(8):                   # caller-saved registers clobbered
                    setk(r, None)
                    lit.pop(r, None)
            pc += 4
            continue
        step(op)
        pc += 2
    return calls, writes


def source_propagation(im, code, method, ctors, class_names, taken, entries, log):
    """Rules of PROP_RULES (docs/23). Only Ghidra functions of the game code that are
    candidates (anonymous or named by a previous run of this script) and not named by the
    other sources receive a name."""
    by_addr = {e["addr"]: e for e in entries}
    universe = sorted(set(im.funcs) | code.new)
    callees, callers = {}, defaultdict(set)
    for a in universe:
        if not (GAME_TEXT[0] <= a < GAME_TEXT[1]):
            continue
        ft = code.features(a)
        cs = (code.calls(ft) - {a}) if ft else set()
        callees[a] = cs
        for c in cs:
            callers[c].add(a)

    def established(c):
        """Name of c usable as evidence (never a propagated name), or None."""
        e = by_addr.get(c)
        if e is not None:
            return e["name"] if e["conf"] != "speculative" and not e["prov"].startswith("propagation") else None
        r = im.funcs.get(c)
        if r is None or code.candidate(c) or GHIDRA_AUTO.match(r["name"]):
            return None
        return r["name"]

    def role_name(c):
        """Name of a callee usable for the ROLE of a function: established, but the names
        read in the code (analysis-names.csv, phase 6) count as anonymous here, so that the
        roles keep the meaning sampled in docs/23 (a named helper does not break the
        "only graphics / only sound / one named call" tests); analysis names do serve as
        callers (owners) and as wrapper targets (docs/25)."""
        e, seen = by_addr.get(c), set()
        while e is not None and e.get("layer") == "callgraph" and e["addr"] not in seen:
            seen.add(e["addr"])         # a wrapper named after an analysis name counts as one
            e = by_addr.get(int(e["source"].split(":")[1], 16))
        if e is not None and e.get("layer") == "analysis":
            return None
        return established(c)

    def owner_role(c, name):
        """(owner, method role) of an established caller; owner None if no class/semantic owner."""
        if c in method:
            cls = method[c]["class"]
            if re.match(r"^vt[0-9A-F]{8}", cls) or not cls:
                return None, None
            return cls, re.sub(r"_[0-9A-F]{8}$", "", method[c]["name"][len(cls) + 1:])
        for k in range(len(name) - 1, 0, -1):
            if name[k] == "_" and name[:k] in class_names:
                return name[:k], re.sub(r"_[0-9A-F]{8}$", "", name[k + 1:])
        if STRUCTURAL.search(name) or name.startswith(("r1", "_")) or not IDENT.match(name):
            return None, None
        if re.match(r"^vt[0-9A-F]{8}", name):         # anonymous class: no semantic owner
            return None, None
        return name, ""

    # libraries linked inside the game text (Hitachi libc, MSL runtime, SHC islands:
    # symbols/source-layout.csv `range:` rows) keep their exact names for later: not targets
    foreign = []
    p = SYM / "source-layout.csv"
    if p.exists():
        with open(p) as f:
            for r in csv.DictReader(f):
                m = re.fullmatch(r"range:([0-9A-F]{8})-([0-9A-F]{8})", r["pattern"])
                if m:
                    foreign.append((int(m.group(1), 16), int(m.group(2), 16)))
    targets = [a for a in universe if a in im.funcs and GAME_TEXT[0] <= a < GAME_TEXT[1]
               and not any(lo <= a < hi for lo, hi in foreign)
               and code.candidate(a) and a not in taken and a not in method]
    # owner and phase: fixed point over the call graph (anonymous callers inherit)
    owner, phase = {}, {}

    def caller_info(c):
        n = established(c)
        if n is not None:
            o, r = owner_role(c, n)
            if o is None:
                return None, None
            if re.fullmatch(r"ctor\d*", r or ""):
                return o, "init"
            return o, _PHASE.get(r, "other")
        if c in owner:
            return owner[c], phase[c]
        return None, None

    parent = {}
    with open(SYM / "class-hierarchy.csv") as f:
        rows = list(csv.DictReader(f))
    vt_cls = {r["vtable"]: r["class"] for r in rows}
    for r in rows:
        if r["class"] and r["class"] not in parent:
            parent[r["class"]] = vt_cls.get(r["parent_vtable"]) or None

    def ancestors(c):
        out, seen = [], set()
        while c and c not in seen:
            seen.add(c)
            out.append(c)
            c = parent.get(c)
        return out

    def common_base(classes):
        chains = [ancestors(c) for c in sorted(classes)]
        if any(len(ch) == 0 or ch[0] not in parent for ch in chains):
            return None
        common = [c for c in chains[0] if all(c in ch for ch in chains[1:])]
        return common[0] if common and common[0] != "TObject" else None

    changed = True
    while changed:
        changed = False
        for a in targets:
            if a in owner:
                continue
            cs = callers.get(a, set()) - {a}
            if not cs:
                continue
            info = [caller_info(c) for c in cs]
            if any(o is None for o, _ in info):
                continue
            os_ = {o for o, _ in info}
            if len(os_) > 1:
                # callers in several classes of one hierarchy: a member of their closest
                # common named base class (TObject, the root of everything, is too vague)
                base = common_base(os_)
                if base is None:
                    continue
                os_ = {base}
            ps = {p for _, p in info}
            owner[a] = os_.pop()
            # called both at construction and during the update (directly or through such a
            # function): sets the state of the object
            phase[a] = ps.pop() if len(ps) == 1 else "init+update" if ps <= {"init", "update", "init+update"} \
                else "mixed"
            changed = True

    # `this` for the ctor-init rule: every call site passes the caller's this, and the
    # caller is a constructor of the owner (or such a function itself)
    flows = {}

    def flow(a):
        if a not in flows:
            flows[a] = this_flow(im, code, a)
        return flows[a]

    def this_fixed_point(bad):
        out = {}
        grew = True
        while grew:
            grew = False
            for a in targets:
                if phase.get(a) not in ("init", "update", "init+update") or a in out:
                    continue
                ok = True
                for c in callers[a] - {a}:
                    sites = flow(c)[0].get(a)
                    if not sites or bad & set(sites):
                        ok = False
                        break
                    if established(c) is None and not out.get(c):
                        ok = False
                        break
                if ok:
                    out[a] = True
                    grew = True
        return out

    has_this = this_fixed_point({"other"})
    # phase 7: ctor-init demands r4 == this itself at every call site; a member of this
    # (this + constant) is a small embedded object, initialised by its own constructor
    # (vec3_clear, byte4_clear... docs/25 section 3): not a method of the owner
    has_this_strict = this_fixed_point({"other", "member"}) if CTOR_INIT_STRICT else has_this

    # modifies `this`: stores through this or a member, or passes this (or a member) to a
    # function of the same owner that modifies it (fixed point)
    mod = {a for a in targets if a in owner and flow(a)[1]}
    grew = True
    while grew:
        grew = False
        for a in targets:
            if a in mod or a not in owner:
                continue
            if any(c in mod and owner.get(c) == owner[a] and "other" not in ks
                   for c, ks in flow(a)[0].items()):
                mod.add(a)
                grew = True

    def draw_kind(names):
        """Most specific drawing primitive called: model, sprite, polygon, line, texture
        (quad textures, texture lists), else plain `draw` (texture/material/blending state
        and drawing through anonymous helpers)."""
        for pat, k in ((r"Draw(Object|Model|Motion|ShapeMotion)|DirectDraw", "draw_model"),
                       (r"DrawSprite", "draw_sprite"), (r"Draw(Polygon|Triangle)", "draw_polygon"),
                       (r"DrawLine", "draw_line"),
                       (r"DrawQuadTexture|DrawTexture|QuadTextureEnd", "draw_texture")):
            if any(re.search(pat, n) and _DRAW.match(n) for n in names):
                return k
        return "draw"

    sound_hub = {}

    def roles(a):
        """Candidate (rule, role, evidence, needs_owner) from the body of a, in order of
        precedence; the first one whose rule is enabled is used (a disabled rule must not hide
        the next ones)."""
        sem = sorted({(c, short_name(n)) for c in callees.get(a, ()) for n in [role_name(c)] if n})
        names = [n for _, n in sem]
        nonneut = [n for n in names if not _NEUTRAL.match(n)]
        anon = [c for c in callees.get(a, ()) if role_name(c) is None]
        ph = phase.get(a)
        ev = lambda xs: "/".join(sorted(set(xs))[:4])
        sites = flow(a)[0]
        n_anon = sum(len(v) for c, v in sites.items() if role_name(c) is None)
        # printing only, no anonymous call: an editor page that reads the pad (directly or via
        # an edit widget) and prints its values is an input handler (sample of docs/23)
        if any(_PRINT.match(n) for n in names) and all(_PRINT.match(n) or _GFX.match(n) for n in nonneut) \
                and n_anon == 0:
            yield "debug-print", "debug_print", ev(n for n in names if _PRINT.match(n)), False
        if any(_DRAW.match(n) for n in names) and all(_GFX.match(n) for n in nonneut):
            k = draw_kind(names)
            yield "sdk-draw", (k.replace("draw", "draw_shadow", 1) if ph == "draw_shadow" else k), ev(
                n for n in names if _DRAW.match(n)), False
        # the named call must be what the function is about: small body, at most two calls
        # to anonymous functions (sample of docs/23: a 1.7 KB AI step that also spawns a
        # particle is not "spawn_particles")
        focused = (code.extent(a) or 0) <= 320 and n_anon <= 3
        # sound: no focus test (the play functions call anonymous SDK helpers), but a size
        # bound: the 426-byte per-frame sound update 8C05FD40 calls sdShotStop too (docs/23)
        if nonneut and all(_SOUND.match(n) for n in nonneut) and (code.extent(a) or 0) <= 400:
            for pat, k in _SOUND_ROLES:
                if any(re.search(pat, n) for n in nonneut):
                    yield "sdk-sound", k, ev(nonneut), False
        if ph in ("draw", "draw_shadow") and any(_GFX.match(n) for n in names) \
                and not any(_ALLOC.match(n) or n.startswith("TProtocol_") for n in names):
            yield "render-draw", ph, ev(n for n in names if _GFX.match(n)), True
        # second level of the sound rule: the hubs named by sdk-sound (from their SDK callees,
        # never from their callers) play the effect; a small function of X that does nothing
        # else but call them plays a sound effect for X
        hubs = [c for c in sites if c in sound_hub]
        if hubs and not nonneut and all(sound_hub[c].startswith("snd_play_se") for c in hubs) \
                and (code.extent(a) or 0) <= 320 \
                and n_anon - sum(len(sites[c]) for c in hubs) <= 2:
            yield "play-se", "play_se", "/".join(sorted({sound_hub[c] for c in hubs})), True
        if focused:
            if n_anon == 0 and (nonneut and all(_FREE.match(n) for n in nonneut) or
                                (ph == "release" and any(_FREE.match(n) for n in nonneut)
                                 and not any(_ALLOC.match(n) for n in names))):
                yield "release", "release", ev(n for n in nonneut if _FREE.match(n)), True
            if nonneut and all(n.startswith("TParticleCtrl_create") for n in nonneut):
                yield "spawn", "spawn_particles", ev(nonneut), True
            snd = {n for n in nonneut if n.startswith("TProtocol_send_")}
            if len(snd) == 1 and len(nonneut) == sum(1 for n in nonneut if n in snd):
                yield "send", next(iter(snd))[len("TProtocol_"):], ev(snd), True
            cc = {ctors[c][0] for c, _ in sem if c in ctors}
            if any(_ALLOC.match(n) for n in names) and len(cc) == 1 and "" not in cc and \
                    all(_ALLOC.match(n) or c in ctors for c, n in sem if not _NEUTRAL.match(n)):
                yield "spawn", f"create_{next(iter(cc))}", "alloc+" + ev(n for c, n in sem if c in ctors), True
            fac = {n[:-len("_create")] for n in nonneut if re.fullmatch(r"T[A-Za-z0-9]+_create", n)}
            if len(fac) == 1 and all(re.fullmatch(r"T[A-Za-z0-9]+_create(_[0-9A-F]{8})?", n) for n in nonneut):
                yield "spawn", f"create_{next(iter(fac))}", ev(nonneut), True
        if not anon and len(set(nonneut)) == 1 and (code.extent(a) or 0) <= 128 \
                and not STRUCTURAL.search(nonneut[0]) and not nonneut[0].startswith(("FUN_", "vt")):
            yield "callee-wrap", f"{nonneut[0]}_wrap", f"{code.extent(a)} octets, seul appel nomme", False
        if ph == "init" and has_this.get(a) and a in mod and not has_this_strict.get(a):
            yield "ctor-init-member", "init", "r4 = membre de this a un site d'appel", False
        elif ph in ("init", "update", "init+update") and has_this.get(a) and a in mod:
            how = "ecrit des champs de this" if flow(a)[1] else "passe this a une fonction de " + owner[a] + " qui le modifie"
            yield {"init": ("ctor-init", "init", how, True), "update": ("update-state", "update", how, True),
                   "init+update": ("update-state", "set_state", how, True)}[ph]

    def role(a):
        enabled = lambda r: PROP_RULES[r[0]][0] or getattr(source_propagation, "all_rules", False)
        return next((r for r in roles(a) if enabled(r)), None)

    # sound hubs first: their names come from their SDK callees only, so they may serve as
    # evidence for the play-se rule (and only for it)
    for a in targets:
        r = role(a)
        if r and r[0] == "sdk-sound" and PROP_RULES["sdk-sound"][0] and owner.get(a) is None:
            sound_hub[a] = f"snd_{r[1]}"

    n = Counter()
    for a in targets:
        r = role(a)
        if r is None:
            continue
        rule, rl, evidence, needs_owner = r
        o = owner.get(a)
        if o is None and needs_owner:
            continue
        cs = sorted(callers[a] - {a})
        via = "/".join(f"{c:08X}" for c in cs[:3]) + ("..." if len(cs) > 3 else "")
        if rule == "callee-wrap":
            name = rl                                   # names the callee, not the owner
            note = f"enveloppe non triviale de {rl[:-5]} ({evidence})"
        elif o is not None:
            name = f"{o}_{rl}"
            note = f"proprietaire {o} (appelants {via}; phase {phase[a]}); role {rl}: {evidence}"
        else:
            name = f"snd_{rl}" if rule == "sdk-sound" else f"{rl}_{a:08X}"
            note = f"sans proprietaire unique ({len(cs)} appelant(s)); role {rl}: {evidence}"
        entries.append(dict(addr=a, name=name, source=f"callers:{cs[0]:08X}" if cs else f"callees:{a:08X}",
                            prov=f"propagation:{rule}", conf="probable", note=note, layer="propagation"))
        taken.add(a)
        n[rule] += 1
    log(f"Propagation: {len(owner)} fonctions avec proprietaire; noms par regle {dict(sorted(n.items()))}")


# --------------------------------------------------------------------------------------
# Uniqueness, output, stats, sample
# --------------------------------------------------------------------------------------

def uniquify(entries, reserved):
    used = set(reserved)
    # names that occur more than once in this file get the address suffix on every
    # occurrence but the first one (by address), so the result does not depend on order
    for e in sorted(entries, key=lambda e: e["addr"]):
        if not IDENT.match(e["name"]):
            e["name"] = c_ident(e["name"])
        if e["name"] in used:
            e["name"] = f"{e['name']}_{e['addr']:08X}"
        used.add(e["name"])


def write(entries, path):
    with open(path, "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["address", "name", "source", "provenance", "confidence", "note"])
        for e in sorted(entries, key=lambda e: e["addr"]):
            note = e["note"].replace(",", ";")
            w.writerow([f"{e['addr']:08X}", e["name"], e["source"], e["prov"], e["conf"], note])


def stats(im, code, entries, log):
    log("\nPar provenance et confiance:")
    c = Counter((e["prov"], e["conf"]) for e in entries)
    for prov in ("create-table", "data-ref", "ctor-caller", "string", "callgraph", "analysis", "sdk-analysis") + tuple(
            f"propagation:{r}" for r in PROP_RULES):
        row = {k: c[(prov, k)] for k in ("certain", "probable", "speculative")}
        log(f"  {prov:26} certain {row['certain']:4}  probable {row['probable']:4}  "
            f"speculative {row['speculative']:4}  total {sum(row.values()):4}")
    log(f"  {'total':26} " + "  ".join(f"{k} {sum(v for (p, kk), v in c.items() if kk == k):4}"
                                       for k in ("certain", "probable", "speculative"))
        + f"  total {len(entries):4}")
    applied = [e for e in entries if e["conf"] != "speculative"]
    new_funcs = [e for e in applied if e["addr"] not in im.funcs]
    done = [e for e in applied if e["addr"] in im.funcs and im.funcs[e["addr"]]["name"] == e["name"]]
    renamed = [e for e in applied if e["addr"] in im.funcs and e not in done]
    sem = [e for e in applied if not STRUCTURAL.search(e["name"])]
    total = len(im.funcs)
    named = sum(1 for r in im.funcs.values() if r["source"] != "DEFAULT")
    structural = sum(1 for r in im.funcs.values() if r["source"] != "DEFAULT" and STRUCTURAL.search(r["name"]))
    after_total = total + len(new_funcs)
    after_named = named + len(applied) - len(done)
    log("\nEffet estime (critere de tools/coverage.py, a partir de symbols/functions.csv):")
    log(f"  noms applicables (>= probable)   {len(applied)}  dont {len(renamed)} FUN_ renommees, "
        f"{len(new_funcs)} fonctions a creer, {len(done)} deja appliques")
    log(f"  noms semantiques nouveaux        {len(sem) - len(done)}")
    log(f"  functions  {total} -> {after_total}")
    log(f"  named      {named} -> {after_named}")
    log(f"  named_pct  {100 * named / total:.1f} -> {100 * after_named / after_total:.1f}")
    log(f"  semantic   {named - structural} -> {named - structural + len(sem) - len(done)}")


def sample(entries, n, seed, log, prov=None):
    pool = sorted((e for e in entries if e["conf"] != "speculative" and (prov is None or e["prov"] == prov)),
                  key=lambda e: e["addr"])
    pick = sorted(random.Random(seed).sample(pool, min(n, len(pool))), key=lambda e: e["addr"])
    log(f"\nEchantillon --sample {n} --seed {seed}" + (f" ({prov})" if prov else "")
        + f" (parmi {len(pool)} noms applicables):")
    for e in pick:
        log(f"  {e['addr']:08X}  {e['name']:40} {e['prov']:12} {e['conf']:9} {e['note']}")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", default=str(SYM / "function-names.csv"))
    ap.add_argument("--functions", default=str(SYM / "functions.csv"),
                    help="function list exported by Ghidra (default symbols/functions.csv)")
    ap.add_argument("--stats", action="store_true")
    ap.add_argument("--tables", action="store_true", help="print the creation tables (docs/12)")
    ap.add_argument("--sample", type=int, default=0)
    ap.add_argument("--seed", type=int, default=2026)
    ap.add_argument("--per-source", action="store_true",
                    help="with --sample N: N names per provenance (error rate per source, FR-005)")
    ap.add_argument("--quiet", action="store_true")
    ap.add_argument("--rule", help="with --sample N: sample the names of one propagation rule "
                    "(provenance propagation:<rule>, docs/23)")
    ap.add_argument("--all-rules", action="store_true",
                    help="also run the propagation rules disabled in PROP_RULES (to sample them)")
    ap.add_argument("--no-propagation", action="store_true", help="phase 3-4 sources only")
    ap.add_argument("--no-analysis", action="store_true",
                    help="ignore symbols/analysis-names.csv (phase 6 names read in the code, docs/25)")
    ap.add_argument("--no-sdk-analysis", action="store_true",
                    help="ignore symbols/sdk-analysis-names.csv (phase 9 SDK names, docs/39)")
    args = ap.parse_args()
    log = (lambda *a: None) if args.quiet else print
    source_propagation.all_rules = args.all_rules

    im = Image(funcs_path=args.functions)
    code = Code(im)
    ctors = load_ctors()
    class_names = {c for c, _ in ctors.values() if c}
    with open(SYM / "class-hierarchy.csv") as f:
        vt_class = {r["vtable"]: r["class"] if r["confidence"] != "speculative" else ""
                    for r in csv.DictReader(f)}
    class_names |= {c for c in vt_class.values() if c}
    reserved, method = load_reserved_names(im, code)
    allocs = {a for a, r in im.funcs.items() if r["name"] in ALLOC_NAMES}
    newserv = parse_newserv()
    analysis = load_analysis()
    sdk_analysis = [] if args.no_sdk_analysis else load_analysis("sdk-analysis-names.csv")
    sdk_exact = load_sdk_exact()
    log(f"newserv dat-constructor-tables: {len(newserv)} types avec adresse 2OEF")

    # 1. every function start first (Ghidra's + the ones found here), so that extents do not
    #    depend on the order of discovery; 2. the four sources.
    for _, run in find_creation_tables(im):
        for _, _, f in run:
            code.add(f)
    for _, rows in find_area_tables(im):
        for _, _, f1, f2 in rows:
            code.add(f1)
            code.add(f2)
    for _, rows in find_tag_tables(im):
        for _, _, f in rows:
            code.add(f)
    disc_ctor = discover_ctor_sites(im, code, ctors)
    strings = naming_strings(im, class_names)
    disc_str = discover_string_sites(im, code, strings)
    code._ext.clear()
    log(f"Debuts de fonctions trouves hors Ghidra: {len(code.new)}")

    # The new starts that end up unnamed are dropped and the sources re-run, until the set of
    # new starts is stable: the result then only depends on the starts that
    # ApplyFunctionNames.java creates, and a re-run on the next functions.csv is identical.
    disc_ctor_all, disc_str_all = set(disc_ctor), set(disc_str)
    for it in range(4):
        entries = []
        tables, table_sec, report = source_tables(im, code, ctors, vt_class, newserv, entries, log)
        # only anonymous or missing functions, never an address already handled by phase 2
        entries[:] = [e for e in entries if e["addr"] not in method and code.candidate(e["addr"])]
        taken = {e["addr"] for e in entries} | set(method)
        source_area_tables(im, code, taken, entries, log)
        source_tag_tables(im, code, taken, entries, log)
        kept = set()
        if not args.no_analysis:
            kept = source_analysis(im, code, method, analysis, taken, entries, log)
        if sdk_analysis:
            source_analysis(im, code, method, sdk_analysis, taken, entries, log,
                            source="sdk-analysis-names.csv", sdk_exact=sdk_exact,
                            keep={e["addr"] for e in entries if e["source"] == "analysis-names.csv"} & kept)
        source_ctor_callers(im, code, ctors, vt_class, allocs, disc_ctor_all & code.new, taken, entries, log)
        source_strings(im, code, class_names, strings, disc_str_all & code.new, taken, entries, log)
        source_wrappers(im, code, taken, entries, log)
        if not args.no_propagation:
            source_propagation(im, code, method, ctors, class_names, taken, entries, log)
        keep = {e["addr"] for e in entries if e["conf"] != "speculative" and e["addr"] in code.new}
        if keep == code.new:
            break
        log(f"Iteration {it + 1}: {len(code.new) - len(keep)} debuts trouves non nommes retires")
        code.new = keep
        code._ext.clear()
    uniquify(entries, reserved)
    write(entries, args.out)
    log(f"{len(entries)} entrees ecrites dans {args.out}")
    if args.tables:
        log("\nTables de creation (adresse, section, entrees):")
        for ta, run in tables:
            log(f"  {ta:08X}  {table_sec[ta]:8} {len(run):3} entrees  types "
                + " ".join(f"{t:02X}" for _, t, _ in run))
        log("\nFabriques (adresse, section, types, nom newserv, nom retenu, justification):")
        for f, sec, types, ns, name, why in report:
            log(f"  {f:08X}  {sec:8} {'/'.join(f'{t:04X}' for t in types):10} {str(ns):32} "
                f"{str(name):36} {why}")
    if args.stats:
        stats(im, code, entries, log)
    if args.sample and args.rule:
        sample(entries, args.sample, args.seed, log, f"propagation:{args.rule}")
    elif args.sample and args.per_source:
        for prov in ("create-table", "data-ref", "ctor-caller", "string", "callgraph", "analysis", "sdk-analysis"):
            sample(entries, args.sample, args.seed, log, prov)
    elif args.sample:
        sample(entries, args.sample, args.seed, log)


if __name__ == "__main__":
    main()
