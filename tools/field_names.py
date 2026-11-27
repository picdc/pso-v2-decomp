#!/usr/bin/env python3
"""Names for the fields of the game classes (phase 5, US1; docs/20-field-names.md).

The class layouts of tools/class_layouts.py give every field an offset, a width and a type, but
only a structural name f_XXXX. This script collects names from independent evidence and writes
symbols/field-names.csv (class,offset,name,type,provenance,confidence,note), which
class_layouts.py merges into class-fields.csv and classes.h (the name replaces f_XXXX).

Sources (provenance column):
  handler-flow    a typed 6x/cmd handler copies cmd->x into obj->field (obj typed: player_array,
                  get_player_by_id, entity tables...), Ghidra export build/decomp/*.c
  send-flow       the game builds a 6x subcommand on the stack from obj->field and sends it
                  (send_6x 8C036B84 / 8C036BEC / 8C036C30); the subcommand byte gives the newserv
                  struct (commands.h, through the typed handler of the same subcommand)
  newserv-struct  a block of the character file (char_file_part1: PlayerDispData) found at a
                  fixed offset of the local TObjPlayer in the 23 RAM dumps
  accessor        a named method (pso-gc, SEGA debug journal) that only reads/writes one field
  pso-gc-layout   pso-gc (GameCube decompilation) member at the same offset, checked by the
                  width seen in the DC code and by a matched method
  debug-label     njPrint/debug_printf "LABEL : %d" whose argument is this->field
  pointee-type    the field always holds an object of one named class (new X / X_create, or the
                  live objects of the dumps): named after the class
  legacy          hand-written names of objects.h before the phase 4 migration (revive, noweapon,
                  research docs, mwshc proofs), restored with their original sources
  analysis        role names read in the code by an agent (phase 6, US3): symbols/analysis-fields.csv
                  (docs/26-field-roles.md); preferred to pointee-type and to numbered names, never
                  over a `certain` name of another source nor over a `legacy` name

Inputs: symbols/class-fields.csv, symbols/types/classes.h (chains and class levels),
symbols/types/commands.h, symbols/signatures.csv, symbols/method-names.csv,
build/decomp/*.c (Ghidra export), build/baserom.bin (strings), tools/external/pso-solo-enhancement/dumps.

Usage:
  python3 tools/field_names.py                 # writes symbols/field-names.csv
  python3 tools/field_names.py --stats         # idem + counts and conflicts
  python3 tools/field_names.py --sample 20 --seed 2026   # random sample to review (no write)
"""
import collections
import csv
import glob
import io
import random
import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = 0x8C000000
TYPES = ROOT / "symbols" / "types"
OUT = ROOT / "symbols" / "field-names.csv"
DECOMP = ROOT / "build" / "decomp"
DUMPS = ROOT / "tools" / "external" / "pso-solo-enhancement" / "dumps"
HEADER = ["class", "offset", "name", "type", "provenance", "confidence", "note"]
CONF_RANK = {"speculative": 0, "probable": 1, "certain": 2}
# order of trust when two sources disagree on the same field (R1: handler flow first)
PROV_RANK = {"handler-flow": 10, "newserv-struct": 9, "send-flow": 8, "legacy": 7, "accessor": 6,
             "pso-gc-layout": 5, "debug-label": 4, "analysis": 3, "pointee-type": 2}
ANALYSIS = ROOT / "symbols" / "analysis-fields.csv"   # phase 6, US3 (docs/26-field-roles.md)
PRIM = {"u8": 1, "s8": 1, "char": 1, "u16": 2, "s16": 2, "u32": 4, "s32": 4, "f32": 4, "u64": 8,
        "s64": 8, "f64": 8}
C_KEYWORDS = {"obj", "vtable", "int", "char", "short", "long", "float", "double", "void", "union", "struct", "const",
              "signed", "unsigned", "register", "default", "switch", "case", "if", "else", "while",
              "for", "do", "return", "break", "continue", "goto", "sizeof", "static", "extern",
              "volatile", "auto", "enum", "typedef", "this", "obj", "vtable"}


def read_csv(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def snake(s):
    s = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", s)
    s = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1_\2", s)
    s = re.sub(r"[^A-Za-z0-9]+", "_", s).strip("_").lower()
    return s


def type_width(t):
    t = t.strip()
    m = re.match(r"^(.*?)\s*\[(0x[0-9A-Fa-f]+|\d+)\]$", t)
    if m:
        w = type_width(m.group(1))
        return None if w is None else w * int(m.group(2), 0)
    if t.endswith("*"):
        return 4
    return PRIM.get(t)


# ------------------------------------------------------------------------------------------
# layouts (class-fields.csv + classes.h)

class Layouts:
    """Class levels, chains, flattened members of every generated struct."""

    def __init__(self):
        self.rows = {}                      # (level, off) -> row of class-fields.csv
        self.by_level = collections.defaultdict(dict)
        self.alias = {}                     # (level, merged name) -> offset
        for r in read_csv(ROOT / "symbols" / "class-fields.csv"):
            k = (r["class"], int(r["offset"], 16))
            # undo the merge of a previous run (class_layouts.py): the analysis must see the
            # layout of the code, not its own output (fixed point)
            prov, note, typ, name = r["provenance"], r["note"], r["type"], r["name"]
            parts = prov.split("+")
            if parts[-1] in PROV_RANK:
                self.alias[(r["class"], name)] = k[1]
                if len(parts) == 1:
                    continue                # field created by a name: not part of the layout
                prov, name = "+".join(parts[:-1]), "f_%04X" % k[1]
                while note.startswith("{"):
                    depth, i = 0, 0
                    for i, ch in enumerate(note):
                        depth += ch == "{"
                        depth -= ch == "}"
                        if depth == 0:
                            break
                    tm = re.match(r"^\{type (.+?) -> .+\}$", note[:i + 1])
                    if tm:
                        typ = tm.group(1)
                    note = note[i + 1:].lstrip()
            row = dict(cls=r["class"], off=k[1], size=int(r["size"], 16), type=typ, name=name,
                       prov=prov, conf=r["confidence"], note=note)
            self.rows[k] = row
            self.by_level[r["class"]][k[1]] = row
        self.range = {"TObject": (0, 0x20)}  # level -> [lo, hi) (hi None = open leaf)
        self.chain = {}                      # class -> [TObject, ..., class] root first
        self.size = {}
        text = (TYPES / "classes.h").read_text()
        for m in re.finditer(r"^/\* (\w+) \[0x([0-9A-F]+), 0x([0-9A-F]+)\)", text, re.M):
            self.range[m.group(1)] = (int(m.group(2), 16), int(m.group(3), 16))
        for m in re.finditer(r"^/\* (\w+) \(vtable [0-9A-F]+\) : ([^*]*)\*/\nstruct (\w+) \{ (//[^\n]*)?$",
                             text, re.M):
            cls = m.group(1)
            # "-": root outside TObject (phase 19, docs/86: TMaterialFade, TWindowPart...)
            ch = [c.strip() for c in m.group(2).split("<") if c.strip() not in ("", "-")]
            self.chain[cls] = list(reversed(ch)) + [cls]
            sm = re.search(r"// size 0x([0-9A-F]+)", m.group(4) or "")
            if sm:
                self.size[cls] = int(sm.group(1), 16)
        self.chain["TObject"] = ["TObject"]
        self.classes = set(self.chain)

    def owner(self, cls, off):
        """Level of the chain of cls that holds offset off."""
        ch = self.chain.get(cls)
        if not ch:
            return None
        for lvl in ch:
            r = self.range.get(lvl)
            if r and r[0] <= off < r[1]:
                return lvl
        leaf_lo = max([self.range[l][1] for l in ch[:-1] if l in self.range] or [0x20 if ch[0] == "TObject" else 0])
        if off >= leaf_lo and (cls not in self.size or off < self.size[cls]):
            return cls
        return None

    def member(self, cls, name):
        """(level, off) of member `name` of the flat struct cls (f_XXXX or a real name)."""
        ch = self.chain.get(cls)
        if not ch:
            return None
        m = re.match(r"^f_([0-9A-F]{4})$", name)
        if m:
            off = int(m.group(1), 16)
            lvl = self.owner(cls, off)
            if lvl and (lvl, off) in self.rows:
                return lvl, off
            return None
        for lvl in ch:
            if lvl == "TObject":        # its members are reached through `obj.`, never directly
                continue
            for off, r in self.by_level.get(lvl, {}).items():
                if r["name"] == name:
                    return lvl, off
            if (lvl, name) in self.alias:
                return lvl, self.alias[(lvl, name)]
        return None

    def descendants(self, lvl):
        return sorted(c for c, ch in self.chain.items() if lvl in ch)


# ------------------------------------------------------------------------------------------
# Ghidra export

FUNC_RE = re.compile(r"^// ([0-9A-F]{8})  size (\d+)  name-source (\w+)\s*$")
DECL_RE = re.compile(r"^\s+([A-Za-z_][\w ]*?\w)(\s+\**|\s*\*+\s*)(\w+)(\[[^\]]*\])?;\s*$")


class Func:
    __slots__ = ("addr", "sig", "name", "params", "body", "vars")


def statements(lines):
    """Join the lines of a function body into statements ('x = f(a,\n b);' -> one string), without
    the control-flow prefixes ('} else {', 'if (c) {')."""
    text = " ".join(l.strip() for l in lines if not l.lstrip().startswith(("//", "/*")))
    out = []
    for st in text.split(";"):
        st = re.split(r"[{}]", st)[-1].strip()
        if st:
            out.append(re.sub(r"\s+", " ", st) + ";")
    return out


def parse_export():
    funcs = []
    for path in sorted(glob.glob(str(Path(DECOMP) / "*.c"))):
        lines = Path(path).read_text(errors="replace").split("\n")
        i = 0
        n = len(lines)
        while i < n:
            m = FUNC_RE.match(lines[i])
            if not m:
                i += 1
                continue
            f = Func()
            f.addr = int(m.group(1), 16)
            j = i + 1
            # skip comment block and blank lines up to the signature
            while j < n:
                if not lines[j].strip():
                    j += 1
                elif lines[j].lstrip().startswith("/*"):
                    while j < n and "*/" not in lines[j]:
                        j += 1
                    j += 1
                else:
                    break
            sig = lines[j] if j < n else ""
            while j + 1 < n and lines[j + 1].strip() and not lines[j + 1].startswith("{"):
                j += 1
                sig += " " + lines[j].strip()
            sig = re.sub(r"\s+", " ", sig).replace(" (", "(")
            f.sig = sig
            sm = re.match(r"^(.*?)(\w+)\((.*)\)\s*$", sig)
            f.name = sm.group(2) if sm else ""
            f.params = []
            if sm and sm.group(3).strip() not in ("", "void"):
                for p in sm.group(3).split(","):
                    pm = re.match(r"^\s*(.*?)\s*(\**)\s*(\w+)\s*$", p)
                    if pm:
                        f.params.append((pm.group(1).strip() + (" " + pm.group(2) if pm.group(2) else ""), pm.group(3)))
            k = j + 1
            body = []
            while k < n and not FUNC_RE.match(lines[k]):
                body.append(lines[k])
                k += 1
            f.body = body
            f.vars = {}
            for t, v in f.params:
                f.vars[v] = t
            for ln in body[:200]:
                dm = DECL_RE.match(ln)
                if dm and dm.group(1).split()[0] not in ("return", "goto"):
                    stars = dm.group(2).strip()
                    t = dm.group(1).strip() + (" " + stars if stars else "")
                    f.vars.setdefault(dm.group(3), t + (dm.group(4) or ""))
            f.body = statements(body)
            funcs.append(f)
            i = k
    return funcs


def ptr_class(t):
    """'TObjPlayer *' -> 'TObjPlayer'."""
    m = re.match(r"^(\w+)\s*\*$", (t or "").strip())
    return m.group(1) if m else None


def strip_casts(e):
    e = e.strip()
    while True:
        m = re.match(r"^\((?:[A-Za-z_][\w ]*\**\s*)\)\s*(.*)$", e)
        if m and not re.match(r"^\(\w+\)$", e):
            # (type)expr ; keep (a).b forms
            inner = m.group(1)
            if inner.startswith(".") or inner.startswith("->"):
                break
            e = inner.strip()
            continue
        break
    return e


FIELD_ACC_RE = re.compile(r"^(?:\(\((\w+) \*\)(\w+)\)|(\w+))->(\w+)$")


RAW_ACC_RE = re.compile(r"^\*\((\w+(?: \w+)?) \*\)\((?:\((?:int|uint)\))?(\w+) \+ (0x[0-9a-f]+|\d+)\)$")
GHIDRA_W = {"undefined1": 1, "byte": 1, "char": 1, "uchar": 1, "bool": 1, "u8": 1, "s8": 1,
            "undefined2": 2, "ushort": 2, "short": 2, "u16": 2, "s16": 2,
            "undefined4": 4, "uint": 4, "int": 4, "float": 4, "u32": 4, "s32": 4, "f32": 4,
            "dword": 4, "code": None}
METHOD_CLASS = {}         # function address -> class of r4 (this), filled by load_method_classes()


def load_method_classes(CL, h):
    """Function -> class of `this` as tools/class_layouts.py sees it (vtable slots, <Class>_x
    names, constructors; a function claimed by two classes goes to their common ancestor)."""
    claims = collections.defaultdict(set)
    for f, cls in CL.method_owners(h).items():
        claims[f].add(cls)
    for f, cls in CL.named_methods(h).items():
        claims[f].add(cls)
    for cls, cs in h.ctors.items():
        for c in cs:
            claims[c].add(cls)
    for f, cs in claims.items():
        c = h.lca(sorted(cs)) if len(cs) > 1 else next(iter(cs))
        if c and h.is_laid_out(c):      # phase 19 (docs/86): also the families outside TObject
            METHOD_CLASS[f] = c


CALL1_RE = re.compile(r"\b(\w+)\(([^(),]*(?:\([^()]*\))?[^(),]*)[,)]")


def infer_param1_classes(funcs, lay, h, rounds=3):
    """Class of param_1 for the functions that are not methods: every call site passes as first
    argument a value of known class (typed variable, this, param_1 of a known function); the class
    is the common ancestor of the call sites. Repeated a few rounds (new knowledge propagates)."""
    byname = {f.name: f for f in funcs if f.name}
    added = 0
    for _ in range(rounds):
        sites = collections.defaultdict(list)
        for f in funcs:
            for ln in f.body:
                for m in CALL1_RE.finditer(ln):
                    g = byname.get(m.group(1))
                    if not g or g.addr in METHOD_CLASS or not g.params or g.params[0][1] != "param_1":
                        continue
                    a = m.group(2).strip()
                    if re.match(r"^\(?&(local|[a-z]*Stack)_\w+\)?$|^0$|^0x0$", a):
                        sites[g.addr].append("?")       # stack buffer / NULL: argument miscount
                        continue
                    sites[g.addr].append(expr_class(f, a, lay))
        new = {}
        for addr, cs in sorted(sites.items()):
            cs = [c for c in cs if c != "?"]
            known = [c for c in cs if c is not None]
            # every typed call site must agree; untyped sites are tolerated when at least two
            # typed sites exist (their argument is itself an object of unknown class)
            if not known or any(c not in lay.classes for c in known):
                continue
            if len(known) < len(cs) and len(known) < 2:
                continue
            cs = known
            x = h.lca(sorted(set(cs)))
            if x and x != "TObject" and h.is_tobject(x):
                new[addr] = x
        if not new:
            break
        METHOD_CLASS.update(new)
        INFERRED.update(new)
        added += len(new)
    return added


INFERRED = {}
STRUCTS = {}              # commands.h structs (filled by collect)
RET_CLASS = {}            # function name -> class of its returned pointer (export signatures)


def expr_class(f, e, lay):
    """Class of the object an expression points to: typed variable, this/param_1 of a known
    function, (T *)cast, typed field, player_array[i], call returning a class pointer."""
    e = e.strip()
    m = re.match(r"^\((\w+) \*\)(.+)$", e)
    if m and m.group(1) in lay.classes:
        return m.group(1)
    e = strip_casts(e)
    if re.match(r"^\w+$", e):
        return var_class(f, e)
    if re.match(r"^\(?&?player_array\)?\[", e):
        return "TObjPlayer"
    m = re.match(r"^(\w+)\(", e)
    if m and m.group(1) in RET_CLASS:
        return RET_CLASS[m.group(1)]
    fld = field_of(f, lay, e)
    if fld:
        # A field named in the export can be absent from the layout index (e.g. a `legacy`
        # field merged after the previous export): no class, rather than a crash.
        row = lay.rows.get((fld[0], fld[1]))
        return ptr_class(row["type"]) if row else None
    return None


CANON_RE = re.compile(r"(\(\((\w+) \*\)(\w+)\)|\b(\w+))->(\w+)\b")


def canonicalize(funcs, lay):
    """Rewrite every `var->name` whose name was given by this script (previous run, merged into
    classes.h and the export) back to `var->f_XXXX`: the analysis, its decisions and its notes
    then do not depend on whether the export already shows the names (fixed point)."""
    # names of the previous output too: an export one run behind still shows them
    if OUT.exists():
        prev_rows = read_csv(OUT)
        # a competing name that is also the retained name of another field must not become an alias:
        # it would shadow that field in the derived classes (phase 7: `angle`, competing name of
        # vt8C26C7FC+0x64, rewrote TObjPlayer.angle (+0x578) to f_0064: period-2 cycle)
        # (phase 12) only along the class chains of the field: a name retained by an unrelated
        # class cannot be shadowed, and a global test lost the alias of a type name replaced by a
        # role name (window_menu -> yes_no_menu) while the export still showed it
        retained_at = collections.defaultdict(set)
        for r in prev_rows:
            retained_at[r["class"]].add(r["name"])
        for (c, n) in lay.alias:
            retained_at[c].add(n)

        def retained_near(cls, n):
            near = set(lay.chain.get(cls, [cls])) | set(lay.descendants(cls))
            for d in list(near):
                near.update(lay.chain.get(d, []))
            return any(n in retained_at.get(c, ()) for c in near)
        for r in prev_rows:
            k = (r["class"], r["name"])
            if k not in lay.alias and not r["name"].startswith("f_"):
                lay.alias[k] = int(r["offset"], 16)
            # competing names of the field ("autres noms: x (source)"): one of them may be the name an
            # export one run behind shows (phase 6: evt_no shown, event_id retained, both then lost)
            for alt in re.findall(r"autres noms: (.*)$", r["note"]):
                for n in re.findall(r"(\w+) \([\w:-]+\)", alt):
                    if retained_near(r["class"], n):
                        continue
                    lay.alias.setdefault((r["class"], n), int(r["offset"], 16))
    names = {n for (_l, n) in lay.alias}
    if not names:
        return

    def sub(f):
        def rep(m):
            mem = m.group(5)
            if mem not in names:
                return m.group(0)
            cls = m.group(2) if m.group(2) else ptr_class(f.vars.get(m.group(4)))
            r = lay.member(cls, mem) if cls in lay.classes else None
            if not r or (r[0], mem) not in lay.alias:
                return m.group(0)
            return m.group(0)[:-len(mem)] + "f_%04X" % r[1]
        return rep
    for f in funcs:
        rep = sub(f)
        f.body = [CANON_RE.sub(rep, st) if "->" in st else st for st in f.body]


def load_ret_classes(funcs, lay):
    for f in funcs:
        m = re.match(r"^(\w+) \*(\w+)\(", f.sig)
        if m and m.group(1) in lay.classes:
            RET_CLASS[f.name] = m.group(1)



def param_reg(f, v):
    """SH-4 register of parameter v of f ('r4'..'r7'; floats use fr4.., not counted), or None.
    Seeds are keyed by register, not by the parameter name of the export (param_2 then arg3 once
    the signatures are applied: phase 16, the 6x70 seed was lost that way; docs/100)."""
    i = 4
    for t, p in f.params:
        if t.strip() in ("float", "f32", "double", "f64"):
            continue
        if p == v:
            return "r%d" % i if i <= 7 else None
        i += 1
    return None


def param_by_reg(f, reg):
    for t, p in f.params:
        if param_reg(f, p) == reg:
            return p
    return None


# Object parameters of known class that the export does not type (void *), by address and register,
# with the SH-4 evidence. player_data_6x70_fill 8C026B18 is called once, by send_player_data_6x70
# 8C01B1AC, with r4 = get_player_by_id(local_slot) (TObjPlayer) and r5 = 6x70 buffer + 8.
PARAM_CLASS_SEEDS = {
    (0x8C026B18, "r4"): ("TObjPlayer", "8C01B1AC: r4 = get_player_by_id(local_slot)"),
}


def var_class(f, v):
    seed = PARAM_CLASS_SEEDS.get((f.addr, param_reg(f, v)))
    if seed:
        return seed[0]
    c = ptr_class(f.vars.get(v))
    if c:
        return c
    # METHOD_CLASS is the class of r4, whatever the export calls it (param_1, this, arg1)
    if (v in ("param_1", "this") or param_reg(f, v) == "r4") and f.addr in METHOD_CLASS:
        return METHOD_CLASS[f.addr]
    return None


def field_of(f, lay, expr, casted=False, width=None):
    """'var->member' (var typed as a class pointer) or '*(T *)(param_1 + 0xNN)' in a method of a
    known class -> (level, off, cls)."""
    m = FIELD_ACC_RE.match(expr)
    if m:
        if m.group(1):
            cls, mem = m.group(1), m.group(4)
        else:
            cls, mem = ptr_class(f.vars.get(m.group(3))), m.group(4)
        if not cls or cls not in lay.classes:
            return None
        r = lay.member(cls, mem)
        if not r:
            return None
        return r[0], r[1], cls
    # (f_XXXX: the same union once a previous run typed it as an array, canonicalized)
    m = re.match(r"^\*\((\w+(?: \w+)?) \*\)(\w+)->(?:_union_|f_)([0-9A-F]{4})$", expr)
    if m:                                # access to a de-facto union of the layout
        cls = ptr_class(f.vars.get(m.group(2)))
        if not cls or cls not in lay.classes:
            return None
        off = int(m.group(3), 16)
        lvl = lay.owner(cls, off)
        row = lay.rows.get((lvl, off)) if lvl else None
        w = GHIDRA_W.get(m.group(1)) or PRIM.get(m.group(1))
        if not row or w != row["size"] or row["type"] != "union":
            return None
        return lvl, off, cls
    m = re.match(r"^\(?(\w+)\[(\d+)\]\.(\w+)\)?$", expr)
    if m:
        bcls = ptr_class(f.vars.get(m.group(1)))
        real = var_class(f, m.group(1)) if m.group(1) in ("this", "param_1") else bcls
        if m.group(1) in ("this", "param_1") and f.addr in METHOD_CLASS:
            real = METHOD_CLASS[f.addr]
        if not bcls or bcls not in lay.classes or not real or real not in lay.classes:
            return None
        if bcls not in lay.chain.get(real, []):
            return None
        bsize = lay.size.get(bcls) or lay.range.get(bcls, (0, None))[1]
        r = lay.member(bcls, m.group(3))
        if not bsize or not r:
            return None
        off = int(m.group(2)) * bsize + r[1]
        lvl = lay.owner(real, off)
        if not lvl or (lvl, off) not in lay.rows:
            return None
        return lvl, off, real
    m = RAW_ACC_RE.match(expr)
    if m:
        cls = var_class(f, m.group(2))
        if not cls or cls not in lay.classes:
            return None
        off = int(m.group(3), 0)
        lvl = lay.owner(cls, off)
        row = lay.rows.get((lvl, off)) if lvl else None
        w = GHIDRA_W.get(m.group(1).replace("unsigned ", "u"))
        if not row or w is None or row["size"] != w:
            return None
        return lvl, off, cls
    return None


# ------------------------------------------------------------------------------------------
# candidates

class Cand:
    def __init__(self, cls, off, name, typ, prov, conf, note, ctx="", size=None):
        self.cls, self.off, self.name, self.type = cls, off, name, typ
        self.prov, self.conf, self.note = prov, conf, note
        self.ctx = ctx              # context word used to disambiguate a duplicate name
        self.size = size            # width of a new field (not in class-fields.csv)


BAD_NAMES = re.compile(r"^(unknown|unused\d*|unk|param\d*|padding|pad|field|f_[0-9a-f]{4}|local|arg\d*|"
                       r"a\d+|flags?|command|size|subcommand|header|data|value|v_.*)$|^(unknown|unused)_")


def clean_name(n):
    n = snake(n)
    if not n or len(n) < 2:
        return None
    if n[0].isdigit():
        n = "n" + n
    if n in C_KEYWORDS:
        n = n + "_"
    return n


def path_name(path):
    p = [x for x in path if x not in ("header", "")]
    if not p:
        return None
    if len(p) >= 2 and p[-1] in ("x", "y", "z", "w"):
        return clean_name("_".join(p[-2:]))
    # newserv spells a member's width in its name (language32): the field gets the role only
    return clean_name(re.sub(r"(?<=[a-z]{3})(?:8|16|32)$", "", p[-1]))


def struct_ctx(sname):
    """'G_IntraMapWarp_6x55' -> 'intra_map_warp' (context of a command struct)."""
    s = re.sub(r"^(G|Pkt|C|S|SC)_", "", sname)
    s = re.sub(r"(_(DC|PC|V3|XB|BB|GC|V2|V1|NTE))+", "", s)
    s = re.sub(r"(_[0-9A-F]{2}|_6x[0-9A-F]{2})+$", "", s)
    s = re.sub(r"_6x[0-9A-F]{2}", "", s)
    return snake(s)


def var_path(e, var):
    """'cmd->a', '(cmd->a).b', 'cmd->a.b' -> ['a', 'b'] (None otherwise)."""
    e = e.strip()
    if "[" in e or "(" in e.replace("(%s->" % var, "", 1):
        if not re.match(r"^\(%s->[\w.]+\)(\.\w+)*$" % var, e):
            return None
    m = re.match(r"^\(%s->([\w.]+)\)((?:\.\w+)*)$" % var, e) or re.match(r"^%s->([\w.]+)()$" % var, e)
    if not m:
        return None
    return m.group(1).split(".") + [p for p in m.group(2).split(".") if p]


ASSIGN_RE = re.compile(r"^\s*([^=]+?)\s*(?<![=!<>+\-*/|&^%])=(?!=)\s*(.+?);\s*$")


def src_handler_flow(funcs, lay, cmdtypes):
    """obj->field = cmd->x in a function with a parameter typed by a newserv command struct."""
    out = []
    for f in funcs:
        cvars = [(v, ptr_class(t)) for t, v in f.params if ptr_class(t) in cmdtypes]
        if not cvars:
            continue
        for ln in f.body:
            m = ASSIGN_RE.match(ln)
            if not m:
                continue
            lhs, rhs = m.group(1).strip(), m.group(2).strip()
            fld = field_of(f, lay, lhs, False)
            if not fld:
                continue
            rs = strip_casts(rhs)
            for var, cmdt in cvars:
                path = var_path(rs, var)
                if not path:
                    continue
                nm = path_name(path)
                if not nm or BAD_NAMES.match(nm):
                    continue
                # confidence from the widths (cmd member vs layout field), not from the casts of
                # the export, which change once the field type is applied (fixed point)
                mo = struct_member_off(STRUCTS, cmdt, [p for p in path]) if STRUCTS else None
                mw = PRIM.get(mo[1]) if mo else None
                row = lay.rows.get((fld[0], fld[1]))
                direct = mw is not None and row is not None and mw == row["size"]
                # a de-facto union gets the type of the command member (same width)
                utyp = mo[1] if direct and row["type"] == "union" and mo[1] in PRIM else ""
                out.append(Cand(fld[0], fld[1], nm, utyp, "handler-flow", "certain" if direct else "probable",
                                "%08X %s.%s%s" % (f.addr, cmdt, ".".join(path), "" if direct else " (largeur differente)"),
                                ctx=struct_ctx(cmdt)))
    return out


# ---- newserv command structs (commands.h), flattened ---------------------------------------

def parse_commands_h():
    text = (TYPES / "commands.h").read_text()
    structs = {}
    for m in re.finditer(r"^typedef (?:struct|union) (\w+) \{ // size 0x([0-9A-F]+)\n(.*?)^\} \1;", text, re.M | re.S):
        mem = []
        for fm in re.finditer(r"/\* 0x([0-9A-F]+) \*/ (.+?)\s*(\w+)((?:\[\d+\])*);", m.group(3)):
            mem.append((int(fm.group(1), 16), fm.group(2).strip(), fm.group(3), fm.group(4)))
        structs[m.group(1)] = (int(m.group(2), 16), mem)
    return structs


def flat_members(structs, name, base=0, path=()):
    """[(offset, width, path)] of the scalar members of struct `name`."""
    out = []
    for off, typ, mname, dims in structs.get(name, (0, []))[1]:
        if dims:
            continue
        if typ in structs:
            out += flat_members(structs, typ, base + off, path + (mname,))
        elif typ in PRIM:
            out.append((base + off, PRIM[typ], path + (mname,)))
    return out


def subcommand_structs(structs):
    """6x subcommand number -> command struct (from the typed sub6xNN handlers)."""
    out = {}
    for r in read_csv(ROOT / "symbols" / "signatures.csv"):
        m = re.match(r"^sub6x([0-9A-F]{2})_handler$", r["name"])
        tm = re.search(r"\((\w+) \* cmd\)", r["signature"])
        if m and tm and tm.group(1) in structs:
            out[int(m.group(1), 16)] = tm.group(1)
    return out


SEND_ADDRS = ("8C036B84", "8C036BEC", "8C036C30")


def _send_funcs():
    """Names under which the 6x send functions appear in the export: the default FUN_ name and the
    current name of symbols/functions.csv (phase 6: they are named by analysis, e.g. send_subcommand;
    matching the FUN_ name alone lost the send-flow field names)."""
    out = {"FUN_" + a.lower(): "send_6x " + a for a in SEND_ADDRS}
    for r in read_csv(ROOT / "symbols" / "functions.csv"):
        if r["address"] in SEND_ADDRS:
            out[r["name"]] = "send_6x " + r["address"]
    return out


SEND_FUNCS = _send_funcs()
LOCAL_RE = re.compile(r"^(?:local|[a-z]*Stack)_([0-9a-f]+)$")
LOCAL_W = {"undefined1": 1, "byte": 1, "char": 1, "uchar": 1, "bool": 1, "u8": 1, "s8": 1,
           "undefined2": 2, "ushort": 2, "short": 2, "u16": 2, "s16": 2,
           "undefined4": 4, "uint": 4, "int": 4, "float": 4, "u32": 4, "s32": 4, "f32": 4}


def src_send_flow(funcs, lay, structs):
    """local_N = obj->field, then send_6x(&local_B): field = member at B-N of the subcommand."""
    sub = subcommand_structs(structs)
    out = []
    send_re = re.compile(r"\b(%s)\(&(\w+)\)" % "|".join(SEND_FUNCS))
    for f in funcs:
        body = "\n".join(f.body)
        bases = sorted({(m.group(1), m.group(2)) for m in send_re.finditer(body)})
        if not bases:
            continue
        assigns = []
        for ln in f.body:
            m = ASSIGN_RE.match(ln)
            if m:
                assigns.append((m.group(1).strip(), m.group(2).strip()))
        for sf, base in bases:
            bm = LOCAL_RE.match(base)
            if not bm:
                continue
            bo = int(bm.group(1), 16)
            # subcommand: constant stored in the first byte of the buffer
            consts = {int(r, 0) & 0xFF for l, r in assigns if l == base and re.match(r"^(0x[0-9a-f]+|\d+)$", r)}
            if len(consts) != 1:
                continue
            sc = consts.pop()
            sname = sub.get(sc)
            if not sname:
                continue
            ssize = structs[sname][0]
            mem = {o: (w, p) for o, w, p in flat_members(structs, sname)}
            for l, r in assigns:
                lm = LOCAL_RE.match(l)
                if not lm:
                    continue
                off = bo - int(lm.group(1), 16)
                if not 0 < off < ssize or off not in mem:
                    continue
                w, path = mem[off]
                lw = LOCAL_W.get((f.vars.get(l) or "").strip())
                if lw != w:
                    continue
                rs = strip_casts(r)
                fld = field_of(f, lay, rs, False)
                if not fld:
                    continue
                frow = lay.rows.get((fld[0], fld[1]))
                if not frow or frow["size"] != w:
                    continue
                nm = path_name(path)
                if not nm or BAD_NAMES.match(nm):
                    continue
                out.append(Cand(fld[0], fld[1], nm, "", "send-flow", "certain",
                                "%08X %s 6x%02X %s+0x%X %s" % (
                                    f.addr, SEND_FUNCS[sf], sc, sname, off, ".".join(path)),
                                ctx=struct_ctx(sname)))
    return out


# ---- struct-typed parameters (6x70 player creation...) ----------------------------------------

# Parameters known to hold a command struct although the export does not type them, with the
# SH-4 evidence: TObjPlayer_ctor2 8C01EF50 saves r6 in r14 (`mov r6,r14` at 8C01EF54) and its
# only caller FUN_8c01e814 (called by sub6x70_handler with &cmd->base) passes its own r4 in r6
# (`mov r4,r14` 8C01E818, `mov r14,r6` 8C01E856). Keyed by (address, register): the export
# names that register param_2, then arg3 (phase 16 lost the seed on such a rename; docs/100).
STRUCT_SEEDS = {
    (0x8C01EF50, "r6"): ("G_SyncPlayerDispAndInventory_DC_PC_6x70", 0x8,
                              "TObjPlayer_ctor2: r6 = &cmd->base (mov r6,r14 en 8C01EF54; appelant 8C01E814)"),
    # FUN_8c01b1ac allocates 0x490 bytes, writes 0x70 at +0, the client id at +2, 0x490 at +4 and
    # calls FUN_8c026b18(get_player_by_id(local_slot), buf + 8): the 6x70 body of the local player
    (0x8C026B18, "r5"): ("G_SyncPlayerDispAndInventory_DC_PC_6x70", 0x8,
                              "FUN_8c026b18(player, buf + 8), buf[0] = 0x70, *(u32 *)(buf + 4) = 0x490 (8C01B1AC)"),
}
SREAD_RE = re.compile(r"^\*\((\w+(?: \w+)?) \*\)\(\(?(?:\(int\))?(\w+)\)? \+ (0x[0-9a-f]+|\d+)\)$")
SREAD0_RE = re.compile(r"^\*\((\w+(?: \w+)?) \*\)(\w+)$")


def struct_member_off(structs, sname, path):
    """offset of member path (['base', 'client_id']) in struct sname, and its type."""
    off, cur, typ = 0, sname, None
    for p in path:
        mem = {n: (o, t) for o, t, n, d in structs.get(cur, (0, []))[1] if not d}
        if p not in mem:
            return None
        o, typ = mem[p]
        off += o
        cur = typ
    return off, typ


def struct_expr(f, e, structs, sp):
    """(struct, delta) of the struct an expression points into, or None."""
    e = e.strip()
    m = re.match(r"^\((?:int|uint)\)(.+)$", e)
    if m:
        e = m.group(1).strip()
    # (u16 *)arg1: a pointer cast does not move the pointer (sub6x70_handler passes
    # (u16 *)&cmd->base to TObjPlayer_create_from_6x70)
    m = re.match(r"^\((?:\w+ )*\w+ \*+\)\s*(\w+)$", e)
    if m:
        e = m.group(1)
    m = re.match(r"^\(?(\w+)\)? \+ (0x[0-9a-f]+|\d+)$", e)
    if m:
        b = struct_expr(f, m.group(1), structs, sp)
        return (b[0], b[1] + int(m.group(2), 0) * elem_size(f, m.group(1))) if b else None
    m = re.match(r"^&\(?(\w+)->([\w.]+)\)?((?:\.\w+)*)$", e)
    if m:
        b = struct_expr(f, m.group(1), structs, sp)
        if not b:
            return None
        path = m.group(2).split(".") + [x for x in m.group(3).split(".") if x]
        # path is relative to the struct type of the variable (b[0] at delta b[1])
        base_t = ptr_class(f.vars.get(m.group(1)))
        if base_t in structs:
            r = struct_member_off(structs, base_t, path)
            return (base_t, r[0]) if r else None
        return None
    if re.match(r"^\w+$", e):
        t = ptr_class(f.vars.get(e))
        if t in structs:
            return (t, 0)
        return sp.get((f.addr, e))
    return None


def elem_size(f, v):
    """Ghidra scales `p + n` by the pointed type: undefined2 *p -> 2 bytes per unit."""
    t = (f.vars.get(v) or "").strip()
    if not t.endswith("*"):
        return 1
    base = t[:-1].strip()
    if base.endswith("*"):
        return 4
    return GHIDRA_W.get(base) or LOCAL_W.get(base) or 1


def struct_member_at(structs, sname, off, width):
    for o, w, path in flat_members(structs, sname):
        if o == off and w == width:
            return path
    return None


def src_struct_params(funcs, lay, structs):
    """Parameters typed by a command struct (export, seeds, call sites), then obj field <- struct
    member copies (and struct member <- obj field) in their functions."""
    sp = {}
    byname = {f.name: f for f in funcs if f.name}
    byaddr0 = {f.addr: f for f in funcs}
    seeded_keys = set()
    for (addr, reg), (sname, d, why) in STRUCT_SEEDS.items():
        g = byaddr0.get(addr)
        pname = param_by_reg(g, reg) if g else None
        if pname:
            sp[(addr, pname)] = (sname, d)
            seeded_keys.add((addr, pname))
    for _ in range(4):
        sites = collections.defaultdict(list)
        for f in funcs:
            for st in f.body:
                for cm in re.finditer(r"\b(\w+)\(([^;]*)\)", st):
                    g = byname.get(cm.group(1))
                    if not g:
                        continue
                    for i, a in enumerate(split_args(cm.group(2))):
                        if i < len(g.params):
                            sites[(g.addr, g.params[i][1])].append(struct_expr(f, a, structs, sp))
        new = 0
        for k, vals in sorted(sites.items()):
            if k in sp:
                continue
            typed = [v for v in vals if v]
            if not typed or len(set(typed)) != 1 or len(typed) < len(vals) - len(typed):
                continue
            sp[k] = typed[0]
            new += 1
        if not new:
            break
    out = []
    byaddr = {f.addr: f for f in funcs}
    for f in funcs:
        if not any((f.addr, p) in sp for t, p in f.params) and not any(ptr_class(t) in structs for t in f.vars.values()):
            continue
        defs = collections.defaultdict(list)
        for st in f.body:
            m = ASSIGN_RE.match(st)
            if m and re.match(r"^[a-z]\w*Var\d+$|^[a-z]+Stack_\w+$", m.group(1).strip()):
                defs[m.group(1).strip()].append(m.group(2).strip())
        for st in f.body:
            m = ASSIGN_RE.match(st)
            if not m:
                continue
            lhs, rhs = m.group(1).strip(), m.group(2).strip()
            # a temporary assigned exactly once stands for its value
            r0 = strip_casts(rhs)
            if r0 in defs and len(defs[r0]) == 1:
                rhs = defs[r0][0]
            for objside, sside, direction in ((lhs, rhs, "lecture"), (rhs, lhs, "ecriture")):
                ob = strip_casts(objside)
                fld = field_of(f, lay, ob)
                if not fld:
                    continue
                sv = strip_casts(sside)
                sm = SREAD_RE.match(sv) or None
                loc = None
                if sm:
                    b = struct_expr(f, sm.group(2), structs, sp)
                    w = GHIDRA_W.get(sm.group(1))
                    if b and w:
                        loc = (b[0], b[1] + int(sm.group(3), 0) * elem_size(f, sm.group(2)), w)
                else:
                    sm = SREAD0_RE.match(sv)
                    if sm:
                        b = struct_expr(f, sm.group(2), structs, sp)
                        w = GHIDRA_W.get(sm.group(1))
                        if b and w:
                            loc = (b[0], b[1], w)
                    elif re.match(r"^\*(\w+)$|^(\w+)\[(0x[0-9a-f]+|\d+)\]$", sv):
                        im = re.match(r"^\*(\w+)$|^(\w+)\[(0x[0-9a-f]+|\d+)\]$", sv)
                        v = im.group(1) or im.group(2)
                        b = struct_expr(f, v, structs, sp)
                        es = elem_size(f, v)
                        if b and es in (1, 2, 4) and (f.vars.get(v) or "").strip().endswith("*"):
                            loc = (b[0], b[1] + (int(im.group(3), 0) * es if im.group(3) else 0), es)
                    else:
                        pm = re.match(r"^\(?(\w+)->([\w.]+)\)?((?:\.\w+)*)$", sv)
                        if pm and ptr_class(f.vars.get(pm.group(1))) in structs:
                            t = ptr_class(f.vars.get(pm.group(1)))
                            path = pm.group(2).split(".") + [x for x in pm.group(3).split(".") if x]
                            r = struct_member_off(structs, t, path)
                            if r and r[1] in PRIM:
                                loc = (t, r[0], PRIM[r[1]])
                if not loc:
                    continue
                row = lay.rows.get((fld[0], fld[1]))
                if not row or row["size"] != loc[2]:
                    continue
                path = struct_member_at(structs, loc[0], loc[1], loc[2])
                if not path:
                    continue
                nm = path_name(path)
                if not nm or BAD_NAMES.match(nm):
                    continue
                seeded = any((f.addr, p) in seeded_keys for t, p in f.params)
                out.append(Cand(fld[0], fld[1], nm, "", "handler-flow", "probable",
                                "%08X %s %s+0x%X %s (parametre type par %s)" % (
                                    f.addr, direction, loc[0], loc[1], ".".join(path),
                                    "graine SH-4" if seeded else "appels/export"),
                                ctx=struct_ctx(loc[0])))
    return out, len(sp)


# ---- TProtocol receive callbacks (pso-gc RECV_PACKET_HANDLERS) ------------------------------

PSO_GC = ROOT / "tools" / "external" / "pso-gc" / "include" / "pso"
TPROTOCOL_RECV = 0xB120


def src_protocol_handlers(funcs, lay):
    out = []
    path = PSO_GC / "TProtocol.h"
    if not path.is_file() or "TProtocol" not in lay.classes:
        return out
    text = path.read_text()
    blk = text[text.index("#define RECV_PACKET_HANDLERS"):]
    blk = blk[:blk.index("\n\n")]
    names = re.findall(r"\bo\((\w+),", blk)
    names = [n for n in names if n != "handle_D8_infoboard_packet"]   # absent on DC v2 (objects.h)
    size = lay.size.get("TProtocol", 0)
    # code check: cmd_XX_handler calls this->f_<slot>
    seen = collections.defaultdict(set)
    for f in funcs:
        m = re.match(r"^cmd_([0-9A-F]{2})_handler$", f.name)
        if not m:
            continue
        for cm in re.finditer(r"\(\*(?:\(code \*\))?this->(\w+)\)\s*\(", "\n".join(f.body)):
            r = lay.member("TProtocol", cm.group(1))
            if r:
                seen[r[1]].add(m.group(1))
    verified = {}
    for i, n in enumerate(names):
        off = TPROTOCOL_RECV + 4 * i
        cmds = seen.get(off, set())
        verified[i] = bool(cmds) and all(re.search(r"_%s(_|$)" % c, n) for c in cmds)
    for i, n in enumerate(names):
        off = TPROTOCOL_RECV + 4 * i
        if off + 4 > size:
            break
        cmds = seen.get(off, set())
        ok = verified[i]
        lvl = lay.owner("TProtocol", off)
        note = "pso-gc TProtocol.h RECV_PACKET_HANDLERS[%d] (sans handle_D8 sur DC v2)" % i
        if cmds:
            note += "; code: appele par %s" % " ".join("cmd_%s_handler" % c for c in sorted(cmds))
        if cmds and not ok or "unused" in n:
            continue
        if ok:
            conf = "certain"
        elif verified.get(i - 1) and verified.get(i + 1):
            conf = "probable"
            note += "; emplacement encadre par deux emplacements verifies"
        else:
            conf = "speculative"
        out.append(Cand(lvl, off, n, "void *", "pso-gc-layout", conf, note, size=4))
    return out


# ---- legacy names (objects.h before the phase 4 migration, commit 408474b) ------------------

LEGACY = [
    # class, offset, name, type, confidence, source
    ("TObjPlayer", 0x0020, "client_id", "u16", "probable",
     "revive (owner->client_id +0x20); code 8C024260 le copie dans un en-tete 6x29"),
    ("TObjPlayer", 0x0034, "entity_flags", "u32", "probable",
     "revive (+0x34 & 0xE00 = bits de mort); newserv 6x0A game_flags (0x10000000 = joueur)"),
    ("TObjPlayer", 0x01B6, "killer_entity_id", "u16", "certain",
     "mwshc-proof tests/mwshc/player_handlers.cpp (sub6x89 copie killer_entity_id)"),
    ("TObjPlayer", 0x0308, "player_type", "u16", "probable",
     "revive (1 local, 2 humain distant, 3 $npc, 6 PNJ de quete; npc_spawn_all ecrit 6)"),
    ("TObjPlayer", 0x03B8, "lock_on", "TLockOnCursor *", "probable",
     "revive (chaque joueur a un TLockOnCursor en +0x3B8)"),
    ("TObjPlayer", 0x0514, "shrink_flags", "u32", "certain",
     "mwshc-proof tests/mwshc/player_handlers.cpp (6x87 pose le bit 1, 6x88 l'efface)"),
    ("TObjPlayer", 0x0518, "shrink_size", "f32", "certain",
     "mwshc-proof tests/mwshc/player_handlers.cpp (6x87 stocke G_ShrinkPlayer_6x87.size)"),
    ("TObjPlayer", 0x0BC8, "ply_item", "TPlyItem *", "certain",
     "research 4.1-4.2 (objet TPlyItem, verifie sur 11 dumps)"),
    ("TPlyItem", 0x01AC, "item_list", "TItemList *", "certain",
     "research 4.1 (TItemList racine; enfants = un noeud par item)"),
    ("TItemList", 0x0020, "item", "TItem *", "certain",
     "research 4.1; TItemList_get_item 8C1698EC renvoie *(this+0x20)"),
    ("TLockOnCursor", 0x0040, "entries", "TLockOnEntry[4]", "probable",
     "revive (4 entrees de 0xFC en +0x40; TLockOnEntry de objects.h); octets 0x40-0x430 sans champ de code"),
]


def src_legacy(lay):
    out = []
    for cls, off, name, typ, conf, src in LEGACY:
        lvl = lay.owner(cls, off)
        if not lvl:
            continue
        w = type_width(typ) or (0xFC * 4 if typ == "TLockOnEntry[4]" else None)
        out.append(Cand(lvl, off, name, typ, "legacy", conf,
                        "objects.h (408474b) %s: %s%s" % (cls, src, "" if lvl == cls else "; niveau " + lvl),
                        size=w))
    return out


def vtable_class_names():
    """vt8CXXXXXX -> current class name (symbols/class-hierarchy.csv). Hand-written files keyed by
    an anonymous class keep working when the class gets a name (phase 7: vt8C26F70C became
    TObjBoss1Rock and its analysis fields were dropped)."""
    out = {}
    p = ROOT / "symbols" / "class-hierarchy.csv"
    if p.exists():
        with open(p) as f:
            for r in csv.DictReader(f):
                if r.get("class"):
                    out["vt" + r["vtable"]] = r["class"]
    return out


def src_analysis(lay):
    """Role names read in the code (symbols/analysis-fields.csv, provenance `analysis`): one row
    per class level and offset, with the evidence in the note. The class column is the level that
    holds the field; a row whose offset is not a field of that level is reported and dropped."""
    out, log = [], []
    if not ANALYSIS.exists():
        return out, log
    vt = vtable_class_names()
    for r in read_csv(ANALYSIS):
        cls, off = r["class"], int(r["offset"], 16)
        cls = cls if cls in lay.classes else vt.get(cls, cls)
        if (cls, off) not in lay.rows:
            log.append("analysis: %s+0x%X %s: pas de champ a ce decalage, ecarte" % (cls, off, r["name"]))
            continue
        out.append(Cand(cls, off, r["name"], r["type"].strip(), "analysis", r["confidence"], r["note"]))
    return out, log


# ---- pso-gc layouts checked on DC: TSocket, TProtocol strings -------------------------------

TSOCKET = "vt8C26C494"    # TSocket (ctor 8C010514, parent of TTcpSocket/TUdpSocket)
GC_TSOCKET = [            # DC offset = pso-gc offset + 4 (TObject 0x20) up to m_src_port, then
    # m_src_addr is absent on DC: the next members keep their GC offsets (checked by the widths)
    (0x0024, "dst_port", "u16", "TSocket_set_port 8C010728 (pso-gc set_port: m_dst_port)"),
    (0x0026, "src_port", "u16", "TSocket_set_src_port 8C010748 (m_src_port)"),
    (0x0028, "sock_fd", "s16", "pso-gc TSocket::m_sock_fd"),
    (0x002A, "is_invalid_packet", "u8", "pso-gc TSocket::m_is_invalid_packet"),
    (0x002B, "buffer_cleared", "u8", "pso-gc TSocket::m_buffer_cleared"),
    (0x002C, "size", "s16", "TSocket_is_empty 8C0107B4 (pso-gc is_empty: !m_size)"),
    (0x002E, "buffer_offset", "s16", "pso-gc TSocket::m_buffer_offset"),
    (0x0874, "stat_val", "s16", "pso-gc TSocket::m_stat_val (fin de m_packet_buffer[2048] = 0x74 + 0x800)"),
]
GC_TPROTOCOL = [          # pso-gc TProtocol members before m_character_data (DC +0xAF4, dumps) and
    # the client config after the strings (DC +0x3118): (offset, name, type, pso-gc member)
    (0x0A64, "smth", "u8[0x4]", "m_smth.m_smth[4]"), (0x0A68, "smth1", "u8[0x4]", "m_smth.m_smth1[4]"),
    (0x0A6C, "guildcard_tag", "u8[0x4]", "m_guildcard_tag (m_tag0, m_tag1, u16 m_tag2)"),
    (0x0A70, "guildcard_number", "u32", "m_guildcard_tag.m_guildcard_number"),
    (0x0A74, "sub_version", "u16", "m_sub_version"), (0x0A78, "regist_state", "u32", "m_regist_state"),
    (0x0A7C, "connected", "u32", "m_connected"), (0x0A80, "joined_game", "u32", "m_joined_game"),
    (0x0A84, "has_meet_user_settings", "u32", "m_has_meet_user_settings"),
    (0x0A88, "handle_pings_only", "u32", "m_handle_pings_only"), (0x0A8C, "entry_count", "u32", "m_entry_count"),
    (0x0A94, "lobby_list_count", "u32", "m_lobby_list_count"), (0x0A9C, "udp_disabled", "u32", "m_udp_disabled"),
    (0x0AA0, "language", "u32", "m_language"),
    (0x3118, "client_config_magic0", "u32", "m_client_config.config.magic[0]"),
    (0x311C, "client_config_magic1", "u32", "m_client_config.config.magic[1]"),
]
GC_TPROTOCOL_STR = [      # (offset, name, length): chars checked in the TProtocol of the dumps
    (0x3024, "serial_number_v1", 17), (0x3035, "access_key_v1", 17), (0x3046, "serial_number", 48),
    (0x3076, "access_key", 48), (0x30A6, "password", 64), (0x30E6, "player_name", 16),
    (0x30F6, "serial_number2", 17), (0x3107, "access_key2", 17),
]


def src_pso_gc_layout(lay, dumps):
    out = []
    if TSOCKET in lay.chain:
        for off, name, typ, src in GC_TSOCKET:
            row = lay.rows.get((TSOCKET, off))
            if not row or row["size"] != type_width(typ):
                continue
            out.append(Cand(TSOCKET, off, name, typ if row["type"][0] in "us" else "", "pso-gc-layout", "probable",
                            "pso-gc TSocket.h; %s; largeur DC %d (%s)" % (src, row["size"], row["type"])))
    # TProtocol scalars: pso-gc order, anchored on m_character_data (+0xAF4, newserv-struct) and on
    # the strings; every DC field must already exist with the same width
    if "TProtocol" in lay.classes:
        for off, name, typ, mem in GC_TPROTOCOL:
            lvl = lay.owner("TProtocol", off)
            row = lay.rows.get((lvl, off)) if lvl else None
            if not row or row["size"] != type_width(typ):
                continue
            keep = typ if (row["type"] == "union" or typ.endswith("]")) else ""
            out.append(Cand(lvl, off, name, keep, "pso-gc-layout", "probable",
                            "pso-gc TProtocol.h %s; decalage DC = m_character_data (+0xAF4: 0x41C octets copies par "
                            "TProtocol_send_chara_data_v2 8C02EDF8) - taille des membres suivants; largeur DC %d (%s)"
                            % (mem, row["size"], row["type"])))
    # TProtocol strings: the order of pso-gc TProtocol, anchored on the strings of the dumps
    if dumps is not None and "TProtocol" in lay.classes:
        insts = [(di, a) for (di, a) in dumps.inst.get("TProtocol", [])]
        for off, name, n in GC_TPROTOCOL_STR:
            ok = 0
            for di, a in insts:
                b = dumps.data[di][a - BASE + off: a - BASE + off + n]
                z = b.find(b"\0")
                s = b[:z] if z >= 0 else None
                if s and all(0x20 <= c < 0x7F for c in s):
                    ok += 1
            lvl = lay.owner("TProtocol", off)
            if ok < 2 or not lvl:
                continue
            # phase 19 (docs/85): TProtocol only lives in the patched (online) dumps
            out.append(Cand(lvl, off, name, "char[0x%X]" % n, "pso-gc-layout", "probable",
                            "pso-gc TProtocol.h m_%s (char[%d]); chaine ASCII terminee dans %d/%d TProtocol des dumps%s"
                            % (name, n, ok, len(insts),
                               " (dumps-patched)" if dumps.patched_only([di for di, a in insts]) else ""), size=n))
    return out


# ---- newserv character structs found in TObjPlayer -------------------------------------------

NS = "newserv src/"
STATS = [  # PlayerStatsT (LevelTable.hh:58) + CharacterStatsT (LevelTable.hh:15)
    (0x00, "atp", "u16"), (0x02, "mst", "u16"), (0x04, "evp", "u16"), (0x06, "hp", "u16"),
    (0x08, "dfp", "u16"), (0x0A, "ata", "u16"), (0x0C, "lck", "u16"), (0x0E, "esp", "u16"),
    (0x10, "attack_range", "f32"), (0x14, "knockback_range", "f32"), (0x18, "level", "u32"),
    (0x1C, "exp", "u32"), (0x20, "meseta", "u32"),
]
VISUAL = [  # PlayerVisualConfigV123T (PlayerSubordinates.hh:318) + PlayerVisualConfigSharedT (:30)
    (0x00, "char_name", "char[0x10]"), (0x10, "unknown_a2", "u8[0x8]"), (0x18, "name_color", "u32"),
    (0x1C, "extra_model", "u8"), (0x2C, "name_color_checksum", "u32"), (0x30, "section_id", "u8"),
    (0x31, "char_class", "u8"), (0x32, "validation_flags", "u8"), (0x33, "version", "u8"),
    (0x34, "class_flags", "u32"), (0x38, "costume", "u16"), (0x3A, "skin", "u16"), (0x3C, "face", "u16"),
    (0x3E, "head", "u16"), (0x40, "hair", "u16"), (0x42, "hair_r", "u16"), (0x44, "hair_g", "u16"),
    (0x46, "hair_b", "u16"), (0x48, "proportion_x", "f32"), (0x4C, "proportion_y", "f32"),
]
INVENTORY = [  # PlayerInventoryT (PlayerInventory.hh:120)
    (0x00, "num_items", "u8"), (0x01, "hp_from_materials", "u8"), (0x02, "tp_from_materials", "u8"),
    (0x03, "language", "u8"), (0x04, "inventory_items", "u8[0x348]"),
]
DISP_TAIL = [  # PlayerDispDataV123T (PlayerSubordinates.hh:371)
    (0x00, "config", "u8[0x48]"), (0x48, "technique_levels_v1", "u8[0x14]"),
]
CHAR_FILE_PART1 = 0x8C4EC4E0    # globals.csv: char_file_part1 -> PlayerInventory (0x34C) + PlayerDispData
LOCAL_SLOT = 0x8C428D48
PLAYER_ARRAY = 0x8C42D92C
ROOT_PROTOCOL = 0x8C429500
DISP_IN_PART1 = 0x34C           # sizeof(PlayerInventoryT) (PlayerInventory.hh:120)
# (class, prefix, [(block, offset in char_file_part1, size, members, anchored search)])
CHAR_BLOCKS = [
    ("TObjPlayer", "", [
        ("PlayerStats", DISP_IN_PART1 + 0x00, 0x24, STATS),
        ("PlayerVisualConfigV123", DISP_IN_PART1 + 0x24, 0x50, VISUAL),
    ]),
    # pso-gc TProtocol::m_character_data (TPlyCharData = TPlyInventory + TPlyDispData)
    ("TProtocol", "char_", [
        ("PlayerInventory", 0x00, 0x34C, INVENTORY),
        ("PlayerStats", DISP_IN_PART1 + 0x00, 0x24, STATS),
        ("PlayerVisualConfigV123", DISP_IN_PART1 + 0x24, 0x50, VISUAL),
        ("PlayerDispData.config", DISP_IN_PART1 + 0x74, 0x5C, DISP_TAIL),
    ]),
]


def char_objects(dumps, cls):
    """[(dump index, object address, char_file_part1 address)]: the local TObjPlayer or the
    root_protocol of each dump."""
    out = []
    for di, b in enumerate(dumps.data):
        u = lambda a: struct.unpack_from("<I", b, a - BASE)[0]
        part1 = u(CHAR_FILE_PART1)
        if cls == "TObjPlayer":
            slot = u(LOCAL_SLOT)
            if slot >= 12:
                continue
            p = u(PLAYER_ARRAY + 4 * slot)
        else:
            p = u(ROOT_PROTOCOL)
        if not (BASE <= p < BASE + 0x1000000 and BASE <= part1 < BASE + 0x1000000):
            continue
        if dumps.object_class(di, p) != cls:
            continue
        out.append((di, p, part1))
    return out


def local_players(dumps):
    return [(di, p, part1 + DISP_IN_PART1) for di, p, part1 in char_objects(dumps, "TObjPlayer")]


def src_newserv_struct(lay, dumps):
    out, log = [], []
    if dumps is None:
        return out, log
    for cls, prefix, blocks in CHAR_BLOCKS:
        if cls not in lay.classes:
            continue
        objs = char_objects(dumps, cls)
        size = lay.size.get(cls, 0)
        if len(objs) < 2:
            continue
        for sname, poff, bsize, members in blocks:
            # offset of the block in the object: the most nonzero bytes equal over all dumps
            # candidate offsets: where a nonzero 8-byte window of the block occurs in the object
            cand_k = set()
            for di, p, part1 in objs:
                b = dumps.data[di]
                x = b[part1 - BASE + poff: part1 - BASE + poff + bsize]
                y = b[p - BASE: p - BASE + size]
                for i in range(0, bsize - 8, 4):
                    w = x[i:i + 8]
                    if sum(1 for c in w if c) < 3:
                        continue
                    j = y.find(w)
                    while j >= 0:
                        if 0x20 <= j - i <= size - bsize and (j - i) % 2 == 0:
                            cand_k.add(j - i)
                        j = y.find(w, j + 1)
            best = None
            for k in sorted(cand_k) or [0x20]:
                score = 0
                for di, p, part1 in objs:
                    b = dumps.data[di]
                    x = b[part1 - BASE + poff: part1 - BASE + poff + bsize]
                    y = b[p - BASE + k: p - BASE + k + bsize]
                    score += sum(1 for i in range(bsize) if x[i] == y[i] and x[i])
                if best is None or score > best[0]:
                    best = (score, k)
            score, k = best
            nzb = sum(1 for di, p, part1 in objs for c in dumps.data[di][part1 - BASE + poff: part1 - BASE + poff + bsize] if c)
            log.append("%s %s: decalage +0x%X (%d/%d octets non nuls egaux, %d objets)" % (
                cls, sname, k, score, nzb, len(objs)))
            if not nzb or score < 0.6 * nzb:
                log.append("  bloc non retrouve, ignore")
                continue
            for moff, name, typ in members:
                w = type_width(typ)
                eq = nz = 0
                vals = set()
                for di, p, part1 in objs:
                    b = dumps.data[di]
                    x = b[part1 - BASE + poff + moff: part1 - BASE + poff + moff + w]
                    y = b[p - BASE + k + moff: p - BASE + k + moff + w]
                    eq += x == y
                    nz += any(x)
                    vals.add(bytes(x))
                off = k + moff
                lvl = lay.owner(cls, off)
                if not lvl:
                    continue
                n = name if not prefix or name.startswith(prefix) else prefix + name
                if eq * 3 < len(objs) * 2:
                    log.append("  %s+0x%X %s: egal dans %d/%d objets: rejete" % (cls, off, n, eq, len(objs)))
                    continue
                if nz == 0:
                    conf, why = "probable", "nul dans tous les dumps: position donnee par le bloc"
                elif eq == len(objs) and len(vals) >= 2:
                    conf, why = "certain", "%d valeurs distinctes" % len(vals)
                else:
                    conf, why = "probable", "%d valeur(s) distincte(s)" % len(vals)
                # phase 19 (docs/85): the character file of the online dumps comes from the server
                # (SetExtendedPlayerInfoDC.s); say when the virgin dump does not hold the equality
                vobj = [(di, p, part1) for di, p, part1 in objs if di in dumps.virgin]
                veq = sum(dumps.data[di][part1 - BASE + poff + moff: part1 - BASE + poff + moff + w] ==
                          dumps.data[di][p - BASE + k + moff: p - BASE + k + moff + w] for di, p, part1 in vobj)
                if not vobj:
                    why += "; dumps-patched: aucun objet dans pso-ram.bin"
                    if cls == "TProtocol":
                        why += " (bloc en +0xAF4: copie de 0x41C octets par TProtocol_send_chara_data_v2 8C02EDF8)"
                elif veq < len(vobj):
                    why += "; pso-ram.bin: different"
                out.append(Cand(lvl, off, n, typ, "newserv-struct", conf,
                                "%s%s+0x%X = char_file_part1+0x%X: egal dans %d/%d objets %s des dumps (%s)" % (
                                    NS, sname, moff, poff + moff, eq, len(objs), cls, why),
                                size=w))
            # pointer to the stats block (*(this+k) = &stats)
            if sname == "PlayerStats" and cls == "TObjPlayer":
                for (l, o), row in sorted(lay.rows.items()):
                    if l not in lay.chain[cls] or l == "TObject" or row["size"] != 4:
                        continue
                    ok = sum(1 for di, p, part1 in objs
                             if struct.unpack_from("<I", dumps.data[di], p - BASE + o)[0] == p + k)
                    if ok == len(objs):
                        out.append(Cand(l, o, "stats", "", "newserv-struct", "probable",
                                        "pointe sur le PlayerStats de l'objet (+0x%X) dans %d/%d %s des dumps"
                                        % (k, ok, len(objs), cls)))
    return out, log


# ---- debug labels --------------------------------------------------------------------------

PRINT_RE = re.compile(r"\b(njPrint|njPrintD|njPrintH|debug_printf)\((.*)\);\s*$")


def split_args(s):
    out, depth, cur = [], 0, ""
    for ch in s:
        if ch in "([":
            depth += 1
        elif ch in ")]":
            depth -= 1
        if ch == "," and depth == 0:
            out.append(cur.strip())
            cur = ""
        else:
            cur += ch
    if cur.strip():
        out.append(cur.strip())
    return out


def rom_string(rom, a):
    o = a - BASE
    if not 0 <= o < len(rom):
        return None
    z = rom.find(b"\0", o, o + 256)
    if z < 0:
        return None
    s = rom[o:z]
    if not s or not all(0x20 <= c < 0x7F for c in s):
        return None
    return s.decode()


def src_debug_labels(funcs, lay, rom):
    out = []
    for f in funcs:
        for ln in f.body:
            m = PRINT_RE.search(ln)
            if not m:
                continue
            args = split_args(m.group(2))
            fi = next((i for i, a in enumerate(args) if re.match(r"^s_\w+_8c[0-9a-f]{6}$", a)), None)
            if fi is None:
                continue
            fmt = rom_string(rom, int(args[fi][-8:], 16))
            if not fmt:
                continue
            parts = re.split(r"%[-+ #0]*\d*(?:\.\d+)?[hl]*[diuxXsfcp]", fmt)
            labels = parts[:-1]
            vals = args[fi + 1:]
            if len(labels) != len(vals):
                continue
            for lab, v in zip(labels, vals):
                lab2 = re.sub(r"[<>:=\-\[\]()]", " ", lab).strip()
                nm = clean_name(lab2)
                if not nm or len(nm) < 3 or BAD_NAMES.match(nm):
                    continue
                ex = strip_casts(v)
                im = re.match(r"^\(&\w+\)\[(.+)\]$", ex)
                if im:
                    ex = strip_casts(im.group(1))
                fld = field_of(f, lay, ex, False)
                if not fld:
                    continue
                out.append(Cand(fld[0], fld[1], nm, "", "debug-label", "probable",
                                "%08X %s(\"%s\")" % (f.addr, m.group(1), fmt.strip())))
    return out


# ---- accessors -----------------------------------------------------------------------------

def src_accessors(funcs, lay):
    out = []
    for f in funcs:
        m = re.match(r"^(T\w+?|vt8C[0-9A-F]{6})_(get|set)_(\w+)$", f.name)
        if not m:
            continue
        stmts = [ln.strip() for ln in f.body if ln.strip() and ln.strip() not in ("{", "}", "return;")
                 and not DECL_RE.match(ln)]
        accs = set(re.findall(r"\b(this|param_1)->(\w+)", " ".join(stmts)))
        accs = {a for a in accs if a[1] not in ("obj",)}
        if len(stmts) > 2 or len(accs) != 1:
            continue
        (var, mem), = accs
        # the field passed as an argument of a call is an object the accessor delegates to (phase 6:
        # TKeyBoardControl_set_priority calls TWindowBase_set_priority(this->f_0024)), not the value
        if re.search(r"\w+\([^;]*\b%s->%s\b" % (var, mem), " ".join(stmts)):
            continue
        fld = field_of(f, lay, "%s->%s" % (var, mem), False)
        if not fld:
            continue
        nm = clean_name(m.group(3))
        if not nm or BAD_NAMES.match(nm):
            continue
        out.append(Cand(fld[0], fld[1], nm, "", "accessor", "probable",
                        "%s %08X ne lit/ecrit que ce champ: %s" % (f.name, f.addr, " ".join(stmts)[:120])))
    return out


# ---- pointee type -------------------------------------------------------------------------

def pointee_name(cls):
    """TParticleCtrl -> particle_ctrl, TObjPlayer -> player (the Obj prefix of the entities is
    dropped), TItemMag -> item_mag."""
    if not cls or cls.startswith("vt8C") or cls in ("TObject",):
        return None
    return clean_name(re.sub(r"^T(?:Obj(?=[A-Z]))?(?=[A-Z])", "", cls))


def src_pointee(lay, dumps, h, funcs=()):
    out = []
    # value flow: obj->field = <expression of known class> (typed local, call returning a class
    # pointer, (T *) cast, typed field); every such assignment must give the same class
    flow = collections.defaultdict(collections.Counter)
    where = {}
    for f in funcs:
        for st in f.body:
            m = ASSIGN_RE.match(st)
            if not m:
                continue
            fld = field_of(f, lay, m.group(1).strip())
            if not fld or lay.rows[(fld[0], fld[1])]["size"] != 4:
                continue
            r = m.group(2).strip()
            if re.match(r"^\(?\w+ \*\)?0x0$|^0$", r):
                continue
            c = expr_class(f, r, lay)
            if c and c in lay.classes and c != "TObject" and not c.startswith("vt8C"):
                flow[(fld[0], fld[1])][c] += 1
                k = (fld[0], fld[1])
                where[k] = min(where.get(k, f.addr), f.addr)
            elif c is None and re.match(r"^\w+$", strip_casts(r)) is None:
                flow[(fld[0], fld[1])]["?"] += 0
    flowname = {}
    for k, cnt in flow.items():
        cs = [c for c in cnt if c != "?" and cnt[c]]
        if len(cs) == 1:
            flowname[k] = (cs[0], cnt[cs[0]])
    for (lvl, off), r in sorted(lay.rows.items()):
        if lvl == "TObject" or r["size"] != 4:
            continue
        pc = ptr_class(r["type"])
        if pc and pc in lay.classes:
            nm = pointee_name(pc)
            if nm:
                out.append(Cand(lvl, off, nm, "", "pointee-type", r["conf"],
                                "type %s du layout (%s)" % (r["type"], r["note"].split(";")[0])))
            continue
        if r["type"] not in ("u32", "void *", "TObject *"):
            continue
        if dumps is None:
            inst = []
        else:
            inst = [(di, a) for c in lay.descendants(lvl) for (di, a) in dumps.inst.get(c, [])]
        nn = []
        for di, a in inst:
            v = struct.unpack_from("<I", dumps.data[di], a - BASE + off)[0]
            if v:
                nn.append((di, v))
        classes = [dumps.object_class(di, v) for di, v in nn] if nn else []
        if len(nn) >= 2 and not any(c is None for c in classes):
            pass                        # dump evidence below (preferred: independent of the export)
        elif (lvl, off) in flowname:
            # value flow: the note gives no count and no C text (they change once the type is
            # applied in Ghidra), only the first function where the value is seen
            x, n = flowname[(lvl, off)]
            nm = pointee_name(x)
            if nm:
                out.append(Cand(lvl, off, nm, x + " *", "pointee-type", "probable",
                                "recoit une valeur de type %s * (expression typee de l'export); type code %s" % (
                                    x, r["type"])))
            continue
        if dumps is None:
            continue
        inst = [(di, a) for c in lay.descendants(lvl) for (di, a) in dumps.inst.get(c, [])]
        nn = []
        for di, a in inst:
            v = struct.unpack_from("<I", dumps.data[di], a - BASE + off)[0]
            if v:
                nn.append((di, v))
        if len(nn) < 2:
            continue
        classes = [dumps.object_class(di, v) for di, v in nn]
        if any(c is None for c in classes):
            continue
        x = h.lca(sorted(set(classes)))
        nm = pointee_name(x)
        if not nm or x not in lay.classes:
            continue
        out.append(Cand(lvl, off, nm, x + " *", "pointee-type", "probable",
                        "dumps: %d/%d valeurs non nulles pointent vers des %s (%s); type code %s%s" % (
                            len(nn), len(inst), x, " ".join(sorted(set(classes))[:3]), r["type"],
                            " (dumps-patched)" if dumps.patched_only([di for di, v in nn]) else "")))
    return out


# ------------------------------------------------------------------------------------------
# resolution

# two names seen on the same field of a base class shared by several kinds of objects: the more
# general one wins (newserv: the client ids 0..11 are the entity ids of the players)
GENERALIZE = {frozenset({"client_id", "entity_id"}): "entity_id"}


def _build_choice(by_field, k, best, others, conflicts):
    """Row of the field k named best (others: the other candidate names, kept in the note)."""
    cs = by_field[k]
    win = [c for c in cs if c.name == best]
    win.sort(key=lambda c: (-CONF_RANK[c.conf], -PROV_RANK[c.prov], c.note))
    w = win[0]
    # the note keeps one piece of evidence per source (the first in address order): more
    # evidence appears once Ghidra sees the applied types, the first one does not change
    per_prov = {}
    for c in sorted(win, key=lambda c: c.note):
        per_prov.setdefault(c.prov, c.note)
    note = "; ".join(per_prov[p] for p in sorted(per_prov, key=lambda p: -PROV_RANK[p]))
    if others:
        alt = ", ".join("%s (%s)" % (n, by_field[k][[c.name for c in cs].index(n)].prov) for n in others)
        note += "; autres noms: " + alt
        conflicts.append("%s+0x%X: %s retenu; %s" % (k[0], k[1], best, alt))
    typ = next((c.type for c in win if c.type), "")
    if not typ and w.prov == "analysis":
        # a role name read in the code replaces a type name: the type evidence (value flow,
        # dumps) still holds and is kept
        typ = next((c.type for c in cs if c.prov == "pointee-type" and c.type), "")
    size = next((c.size for c in win if c.size), None)
    provs = sorted({c.prov for c in win}, key=lambda p: -PROV_RANK[p])
    return dict(cls=k[0], off=k[1], name=best, type=typ, prov=provs[0],
                conf=max((c.conf for c in win), key=lambda x: CONF_RANK[x]),
                note=("[%s] " % "+".join(provs[1:]) if len(provs) > 1 else "") + note,
                ctx=w.ctx, size=size, rank=(CONF_RANK[w.conf], PROV_RANK[w.prov], len(win)))


def resolve(cands, lay):
    """One name per field; unique names along every class chain. Returns rows, conflicts."""
    conflicts = []
    by_field = collections.defaultdict(list)
    for c in cands:
        by_field[(c.cls, c.off)].append(c)
    chosen = {}
    alts = {}
    for k in sorted(by_field):
        cs = by_field[k]
        score = collections.defaultdict(lambda: [0, 0, 0, 0])
        for c in cs:
            s = score[c.name]
            s[0] = max(s[0], PROV_RANK[c.prov])
            s[1] = max(s[1], CONF_RANK[c.conf])
            s[2] += CONF_RANK[c.conf] == 2
            s[3] += 1
        names = sorted(score, key=lambda n: (-score[n][1], -score[n][0], -score[n][2], -score[n][3], n))
        best = names[0]
        # a hand-checked `legacy` name is replaced only by a `certain` name of a stronger source
        # (phase 22: the 6x70 body propagated to TObjPlayer_init_from_spawn_data names TObjBase+0x34
        # game_flags, probable, against entity_flags, legacy; a helper method gives TObjPlayer+0x3B8
        # the type TLockOnCursor *, pointee-type, against lock_on, legacy; docs/100)
        leg = sorted({c.name for c in cs if c.prov == "legacy"})
        if leg and best not in leg and not any(c.name == best and c.conf == "certain" and
                                               PROV_RANK[c.prov] > PROV_RANK["legacy"] for c in cs):
            best = leg[0]
            names = [best] + [n for n in names if n != best]
        for pair, general in GENERALIZE.items():
            if pair <= set(names):
                best = general
                names = [best] + [n for n in names if n != best]
        alts[k] = names[1:]
        chosen[k] = _build_choice(by_field, k, best, names[1:], conflicts)
    # unique names along every chain: the stronger field keeps the name, the other one is prefixed
    # by its context word (e.g. intra_map_warp_pos_x) or numbered (pointee-type), else dropped
    while True:
        clash = find_clash(chosen, lay)
        if not clash:
            break
        k1, k2, cls = clash
        if k1 not in chosen:          # reserved name (named field of class-fields.csv)
            loser, winner = k2, k1
        else:
            loser, winner = (k2, k1) if chosen[k1]["rank"] >= chosen[k2]["rank"] else (k1, k2)
        lr = chosen[loser]
        base = lr["name"]
        if lr["ctx"] and not base.startswith(lr["ctx"] + "_"):
            lr["name"] = lr["ctx"] + "_" + base
            lr["note"] += "; nom %s deja pris par %s+0x%X: prefixe par le contexte" % (base, winner[0], winner[1])
        elif lr["prov"] == "pointee-type":
            names_in = names_on_chains(chosen, lay, loser[0])
            m = re.match(r"^(.*?)_(\d+)$", base)
            stem = m.group(1) if m and lr.get("numbered") else base
            suffix = 2
            while "%s_%d" % (stem, suffix) in names_in:
                suffix += 1
            lr["name"] = "%s_%d" % (stem, suffix)
            lr["numbered"] = True
            lr["note"] += "; %s deja pris par %s+0x%X: numerote" % (base, winner[0], winner[1])
        else:
            conflicts.append("%s+0x%X: %s deja pris par %s+0x%X (chaine de %s): ecarte" % (
                loser[0], loser[1], base, winner[0], winner[1], cls))
            # the next candidate name of the field, if any, is tried instead (e.g. a debug label
            # plate_num already used by an ancestor, and an analysis name door_plate_num)
            rest = [n for n in alts.get(loser, []) if n != base]
            if rest:
                alts[loser] = rest[1:]
                nr = _build_choice(by_field, loser, rest[0], [base] + rest[1:], [])
                nr["note"] += "; %s deja pris par %s+0x%X: nom suivant" % (base, winner[0], winner[1])
                chosen[loser] = nr
            else:
                del chosen[loser]
    return [chosen[k] for k in sorted(chosen)], conflicts


def names_on_chains(chosen, lay, lvl):
    out = set()
    for cls in lay.descendants(lvl):
        for k, r in chosen.items():
            if k[0] in lay.chain[cls]:
                out.add(r["name"])
    return out


def find_clash(chosen, lay):
    by_level = collections.defaultdict(list)
    for k in sorted(chosen):
        by_level[k[0]].append(k)
    for cls in sorted(lay.chain):
        seen = {}
        # names already present in class-fields.csv and not produced here are reserved
        for lvl in lay.chain[cls]:
            if lvl == "TObject":
                continue
            for off, row in sorted(lay.by_level.get(lvl, {}).items()):
                if not row["name"].startswith("f_") and (lvl, off) not in chosen \
                        and not row["prov"].split("+")[-1] in PROV_RANK:
                    seen.setdefault(row["name"], (lvl, off))
        for lvl in lay.chain[cls]:
            for k in by_level.get(lvl, []):
                n = chosen[k]["name"]
                if n in seen and seen[n] != k:
                    return seen[n], k, cls
                seen[n] = k
    return None


# ------------------------------------------------------------------------------------------
# output

def csv_text(rows):
    out = io.StringIO()
    w = csv.writer(out, lineterminator="\n")
    w.writerow(HEADER)
    for r in rows:
        w.writerow([r["cls"], "0x%04X" % r["off"], r["name"], r["type"], r["prov"], r["conf"], r["note"]])
    return out.getvalue()


def collect(use_dumps=True):
    sys.path.insert(0, str(ROOT / "tools"))
    import class_layouts as CL
    funcs = parse_export()
    rom = (ROOT / "build" / "baserom.bin").read_bytes()
    structs = parse_commands_h()
    STRUCTS.update(structs)
    h = CL.Hierarchy(CL.Rom())
    dumps = CL.Dumps(h) if use_dumps and DUMPS.is_dir() else None
    bodies = [list(f.body) for f in funcs]
    # The export may show names of any earlier run. They are rewritten to f_XXXX through the
    # names of class-fields.csv, of the previous field-names.csv and of this run: the run is
    # repeated with the names it produced (and its unambiguous candidates) until its output no
    # longer changes, so that f(f(x)) = f(x) for a fixed export.
    extra = {}
    prev = None
    for it in range(6):
        for f, b in zip(funcs, bodies):
            f.body = list(b)
        res = _collect_once(CL, h, funcs, rom, structs, dumps, extra)
        rows, cands = res[0], res[5]
        key = csv_text(rows)
        new = dict(extra)
        for r in rows:
            new.setdefault((r["cls"], r["name"]), r["off"])
        offs = collections.defaultdict(set)
        for c in cands:
            offs[(c.cls, c.name)].add(c.off)
        kept = {(r["cls"], r["name"]) for r in rows}
        kept_names = {n for _c, n in kept}
        for k, o in sorted(offs.items()):
            # a losing candidate whose name is retained elsewhere must not become an alias: it
            # would shadow that field in derived classes (phase 7: vt8C26C7FC `angle` vs TObjPlayer.angle)
            if len(o) == 1 and not (k[1] in kept_names and k not in kept):
                new.setdefault(k, next(iter(o)))
        if key == prev and new == extra:
            break
        prev, extra = key, new
    res[2]["iterations (point fixe interne)"] = it + 1
    return res[:5]


def _collect_once(CL, h, funcs, rom, structs, dumps, extra):
    METHOD_CLASS.clear()
    INFERRED.clear()
    RET_CLASS.clear()
    lay = Layouts()
    for k, o in sorted(extra.items()):
        lay.alias.setdefault(k, o)
    cmdtypes = set(structs)
    stats = collections.OrderedDict()
    stats["fonctions de l'export"] = len(funcs)
    load_method_classes(CL, h)
    stats["fonctions avec this (class_layouts)"] = len(METHOD_CLASS)
    # a name replaced by a role name (analysis, note "ancien nom <source> <nom>") may still be shown
    # by an export produced before the replacement: it is read as an alias of the field
    if ANALYSIS.exists():
        for r in read_csv(ANALYSIS):
            cls = r["class"] if r["class"] in lay.classes else vtable_class_names().get(r["class"], r["class"])
            for old in re.findall(r"ancien nom [\w-]+ (\w+)", r["note"]):
                lay.alias.setdefault((cls, old), int(r["offset"], 16))
    canonicalize(funcs, lay)
    load_ret_classes(funcs, lay)
    stats["fonctions dont param_1 a une classe deduite des appels"] = infer_param1_classes(funcs, lay, h)
    cands = []
    nsp = []

    def struct_src():
        cs, n = src_struct_params(funcs, lay, structs)
        nsp.append(n)
        return cs
    src = [
        ("handler-flow", lambda: src_handler_flow(funcs, lay, cmdtypes)),
        ("send-flow", lambda: src_send_flow(funcs, lay, structs)),
        ("handler-flow (parametres types)", lambda: struct_src()),
        ("pso-gc-layout (TProtocol recv)", lambda: src_protocol_handlers(funcs, lay)),
        ("pso-gc-layout (TSocket, chaines)", lambda: src_pso_gc_layout(lay, dumps)),
        ("legacy", lambda: src_legacy(lay)),
        ("debug-label", lambda: src_debug_labels(funcs, lay, rom)),
        ("accessor", lambda: src_accessors(funcs, lay)),
        ("pointee-type", lambda: src_pointee(lay, dumps, h, funcs)),
    ]
    log = []
    for label, fn in src:
        cs = fn()
        stats["candidats " + label] = "%d (%d champs)" % (len(cs), len({(c.cls, c.off) for c in cs}))
        cands += cs
    ns, nlog = src_newserv_struct(lay, dumps)
    log += nlog
    stats["candidats newserv-struct"] = "%d (%d champs)" % (len(ns), len({(c.cls, c.off) for c in ns}))
    cands += ns
    # role names read in the code (phase 6): preferred to pointee-type and numbered names, but a
    # `certain` name of another source or a `legacy` name of the same field is kept
    an, alog = src_analysis(lay)
    log += alog
    stats["candidats analysis"] = "%d (%d champs)" % (len(an), len({(c.cls, c.off) for c in an}))
    strong = {(c.cls, c.off): c for c in cands if c.conf == "certain" or c.prov == "legacy"}
    for c in an:
        o = strong.get((c.cls, c.off))
        if o and o.name != c.name:
            log.append("analysis: %s+0x%X %s ecarte, nom %s (%s/%s) garde" % (c.cls, c.off, c.name, o.name, o.prov,
                                                                            o.conf))
            continue
        cands.append(c)
    # a candidate must fit the width of the field it names (or describe a new field)
    kept = []
    for c in cands:
        row = lay.rows.get((c.cls, c.off))
        if row and not row["name"].startswith("f_") and row["prov"].split("+")[-1] not in PROV_RANK:
            log.append("nom etabli: %s+0x%X %s (%s) garde, %s (%s) ecarte" % (
                c.cls, c.off, row["name"], row["prov"], c.name, c.prov))
            continue
        if row:
            w = type_width(c.type) if c.type else None
            if w is not None and w != row["size"]:
                log.append("largeur: %s+0x%X %s %s (%d) != champ %s (%d): ecarte" % (
                    c.cls, c.off, c.name, c.type, w, row["type"], row["size"]))
                continue
        elif not c.size:
            log.append("sans champ: %s+0x%X %s (%s): ecarte" % (c.cls, c.off, c.name, c.prov))
            continue
        kept.append(c)
    rows, conflicts = resolve(kept, lay)
    return rows, conflicts, stats, log, lay, cands


def summary(rows, stats, conflicts):
    by = collections.Counter((r["prov"], r["conf"]) for r in rows)
    print("field_names: %d champs nommes" % len(rows))
    for k, v in stats.items():
        print("field_names: %s: %s" % (k, v))
    for p in sorted({p for p, _ in by}, key=lambda p: -PROV_RANK[p]):
        print("field_names:   %-15s %4d  (certain %d, probable %d, speculative %d)" % (
            p, sum(v for (pp, _), v in by.items() if pp == p), by[(p, "certain")], by[(p, "probable")],
            by[(p, "speculative")]))
    conf = collections.Counter(r["conf"] for r in rows)
    print("field_names: confiance certain=%d probable=%d speculative=%d; nouveaux champs (hors class-fields) %d; "
          "conflits %d" % (conf["certain"], conf["probable"], conf["speculative"],
                           sum(1 for r in rows if r.get("new")), len(conflicts)))


def main():
    global DECOMP
    args = sys.argv[1:]
    if "--decomp" in args:               # another export (tests of the fixed point)
        DECOMP = Path(args[args.index("--decomp") + 1])
    rows, conflicts, stats, log, lay = collect()
    for r in rows:
        r["new"] = (r["cls"], r["off"]) not in lay.rows
    if "--sample" in args:
        n = int(args[args.index("--sample") + 1])
        seed = int(args[args.index("--seed") + 1]) if "--seed" in args else 2026
        rnd = random.Random(seed)
        for r in rnd.sample(rows, min(n, len(rows))):
            row = lay.rows.get((r["cls"], r["off"]))
            print("%s+0x%04X %s (%s) [%s %s] champ %s; %s" % (
                r["cls"], r["off"], r["name"], r["type"] or (row["type"] if row else "?"), r["prov"], r["conf"],
                row["name"] if row else "nouveau", r["note"]))
        return
    out = Path(args[args.index("--out") + 1]) if "--out" in args else OUT
    out.write_text(csv_text(rows))
    summary(rows, stats, conflicts)
    if "--stats" in args:
        for c in conflicts:
            print("field_names: conflit: " + c)
        for l in log:
            print("field_names: " + l)


if __name__ == "__main__":
    main()
