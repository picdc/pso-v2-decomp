#!/usr/bin/env python3
"""Semantic method names from pso-gc (chantier US2, tasks T012-T014).

Reads
  tools/external/pso-gc/include/pso/*.h      reference: classes, virtual order, methods (T012)
  build/baserom.bin                   the DC image (all evidence is re-checked on it)
  symbols/functions.csv               function starts/sizes/current names (Ghidra export)
  symbols/classes.csv, vtables.csv    phase-1 class <-> vtable pairs and vtable inventory
  symbols/class-hierarchy.csv         optional (US1): class names and parents of vtables
Writes
  symbols/method-names.csv            address,name,class,slot,provenance,confidence,note

Method, in four layers (each entry records which one produced it):
 1. Class anchors: the DC vtables of TObject, TMainTask, TProtocol, TSocket,
    TTcpSocket (and TUdpSocket, a DC sibling) are found from the image itself
    (name strings stored by the constructors next to the vtable install, the
    destructor chain, pure-virtual slots) and cross-checked with classes.csv.
 2. Rules: one rule per pso-gc method found on DC. A rule locates the DC
    function (vtable slot, unique log string, or an address found during the
    analysis documented in docs/06-semantic-names.md) and lists evidence that is
    re-verified here on the binary: vtable slot, call graph, constants, fields,
    virtual-call offsets, strings. Confidence: `certain` when every evidence item
    holds and they cover at least two independent categories (position, call
    graph, constants, strings); `probable` with one category; any failing item
    turns the entry into `speculative` (never applied as a name).
 3. TProtocol log strings: every TProtocol method logs its own SEGA name
    ("SndLogin2", "RcvError"...). Rcv/Snd are mapped to pso-gc's recv_/send_
    naming; methods that also exist in pso-gc keep the pso-gc name.
 4. Propagation (T014): the names of TObject slots 0-4 and TSocket slots 5-9 are
    given to every function found at that slot in a vtable of the same family.
    The name is <DefiningClass>_<method>, where the defining class is the
    topmost vtable holding that function at that slot (class-hierarchy.csv when
    present, else the shortest vtable).
 4b. Slot roles (phase 10, docs/42-slot-names.md): symbols/slot-names.csv names a slot once,
    in the vtable that defines it; every function at that slot in that vtable or a
    descendant becomes <Owner>_<role> (provenance slot-analysis), Owner being the topmost
    holder (the owner of ApplyHierarchy's structural name <Owner>_vNN). Earlier layers,
    analysis-names.csv / sdk-analysis-names.csv and USER_DEFINED names win; a function
    shared with another slot is left alone (conflict). See slot_names().
 5. Slots past a NULL slot (phase 7): tools/find_vtables.py ends a vtable at its
    first non-code word, so a NULL slot (pure virtual) cuts it: TObjEneDD has 93
    slots in vtables.csv but its slots 94-108 follow a NULL at 93. A method
    defined there and inherited by the subclasses was then attributed to the
    shortest subclass (TObjEneBm3FlyNest_v95 for 8C05B4C8). Here the vtables of
    game_vtables are read on past single NULL words (two NULL words are the
    header of the next vtable); a function held at such a slot gets the
    structural name <TopmostHolder>_vNN (provenance vtable), applied after
    ApplyHierarchy by ApplyMethodNames.

Usage:
  python3 tools/pso_gc_match.py                 # write symbols/method-names.csv + stats
  python3 tools/pso_gc_match.py --report        # also print the markdown tables of the doc
  python3 tools/pso_gc_match.py --sample 20 --seed 2026
Deterministic: same inputs, same file.
"""

import argparse
import csv
import random
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sh4feat import Image  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SYM = ROOT / "symbols"
STRUCTURAL = re.compile(r"(_v\d{2,3}(_[0-9a-fA-F]{8})?$)|(^vt[0-9A-F]{8}_)")  # = tools/coverage.py
CONF_RANK = {"speculative": 0, "probable": 1, "certain": 2}

# --------------------------------------------------------------------------------------
# 1. pso-gc reference table (T012)
# --------------------------------------------------------------------------------------
GC_CLASSES = ["TObject", "TMainTask", "THeap", "TSocket", "TTcpSocket", "TProtocol",
              "PSOEncryption", "PSOV3Encryption", "PSOV3EncryptionTCP", "TMenuList"]
DECL = re.compile(
    r"^\s*(?P<virt>virtual\s+)?(?:static\s+)?(?:inline\s+)?(?P<ret>(?:const\s+)?[\w:<>]+[\s\*&]+)?"
    r"(?P<name>operator\s*\w+|~?\w+)\s*\((?P<args>[^()]*)\)\s*(?:const\s*)?(?P<pure>=\s*0)?\s*(?P<body>\{)?")


def parse_gc(gc_root):
    """{class: [method dicts in declaration order]} from pso-gc headers."""
    out = {}
    for h in sorted((gc_root / "include" / "pso").glob("*.h")):
        text = h.read_text(errors="replace")
        for m in re.finditer(r"^(?:template\s*<[^>]*>\s*)?class\s+(\w+)\s*(?::[^{]*)?\{", text, re.M):
            cls = m.group(1)
            if cls not in GC_CLASSES or cls in out:
                continue
            depth, i = 1, m.end()
            while depth and i < len(text):
                depth += {"{": 1, "}": -1}.get(text[i], 0)
                i += 1
            body = text[m.end():i - 1]
            methods, depth, skip = [], 0, 0
            for line in body.splitlines():
                s = line.strip()
                if s.startswith("#if"):
                    skip += 1
                    continue
                if s.startswith("#endif"):
                    skip = max(0, skip - 1)
                    continue
                if skip or s.startswith("#") or s.endswith("\\") or s.startswith("//"):
                    continue
                if depth == 0:
                    d = DECL.match(line)
                    if d and d.group("name") not in ("if", "for", "while", "return", "switch") \
                            and (d.group("ret") or d.group("name").lstrip("~") == cls
                                 or d.group("name").startswith("operator")):
                        args = [a for a in d.group("args").split(",") if a.strip() not in ("", "void")]
                        methods.append({
                            "name": d.group("name").replace(" ", "_"),
                            "n": len(args),
                            "virtual": bool(d.group("virt")),
                            "pure": bool(d.group("pure")),
                            "inline": bool(d.group("body")),
                            "decl": " ".join(s.split())[:90],
                        })
                depth += line.count("{") - line.count("}")
                depth = max(depth, 0)
            out[cls] = methods
    return out


def gc_key(cls, name, n):
    return f"{cls}::{name}/{n}"


# --------------------------------------------------------------------------------------
# helpers on the symbol files
# --------------------------------------------------------------------------------------
def read_csv(path):
    if not path.exists():
        return None
    with path.open() as f:
        return list(csv.DictReader(f))


class Vtables:
    """Vtable inventory. Class labels: dumps (vtables.csv, phase 1) count as `certain`
    (direct observation); class-hierarchy.csv (US1) labels keep their own confidence and
    are used only when >= probable."""

    def __init__(self, im, use_hierarchy=True):
        self.im = im
        self.n = {}
        self.label = {}
        self.label_conf = {}
        self.label_src = {}
        self.installers = {}
        # dumps labels from classes.csv (phase 139): the class column of vtables.csv also
        # carries the hand fixes of symbols/vtable-class-fixes.csv, which are not observations
        dumps = {}
        for r in read_csv(SYM / "classes.csv"):
            dumps.setdefault(int(r["vtable"], 16), r["class"])
        for r in read_csv(SYM / "vtables.csv"):
            v = int(r["vtable"], 16)
            self.n[v] = int(r["n_methods"])
            self.label[v] = dumps.get(v, "")
            if self.label[v]:
                self.label_conf[v] = "certain"
                self.label_src[v] = "dumps"
            self.installers[v] = [int(x, 16) for x in r["installers"].split()]
        self.parent = {}
        hier = read_csv(SYM / "class-hierarchy.csv") if use_hierarchy else None
        self.has_hierarchy = hier is not None
        if hier:
            for r in hier:
                v = int(r["vtable"], 16)
                if v not in self.n:
                    continue
                conf = r.get("confidence") or "speculative"
                # phase 7: the dumps label is the m_name; class-hierarchy.csv may show that this
                # constructor writes another class's name (shared name variable): its class wins
                shared = re.search(r"m_name ecrit (\S+)", r.get("note", ""))
                if shared and shared[1] == self.label.get(v) and CONF_RANK.get(conf, 0) >= 1:
                    self.label[v] = ""
                # phase 11 (docs/46, docs/43): when class-hierarchy.csv diverges from the dumps
                # label (a residual m_name such as THunterGuildSeqOnlineTask on 8C26D6EC, a name
                # inherited from an ancestor, TObject seen under 37 names), its class wins; an
                # unnamed row drops the dumps label (the methods keep vt<ADDR>)
                if self.label.get(v) and r.get("class", "") != self.label[v]:
                    self.label[v] = ""
                    self.label_conf.pop(v, None)
                    self.label_src.pop(v, None)
                if r.get("class") and CONF_RANK.get(conf, 0) >= 1 and not self.label.get(v):
                    self.label[v] = r["class"]
                    self.label_conf[v] = conf
                    self.label_src[v] = "class-hierarchy"
                if r.get("parent_vtable"):
                    self.parent[v] = int(r["parent_vtable"], 16)

        # slots past a NULL slot (layer 5): {vtable: {slot: pointer}} for i >= n
        heads = set(self.n)
        self.ext = {}
        for v in sorted(self.n):
            if not GAME_VTABLES[0] <= v < GAME_VTABLES[1]:
                continue
            ext, i = {}, self.n[v]
            while True:
                a = v + 8 + 4 * i
                x = self.im.u32(a)
                if is_code_ptr(x):
                    ext[i] = x
                elif not (x == 0 and a not in heads and is_code_ptr(self.im.u32(a + 4))):
                    break
                i += 1
            if ext:
                self.ext[v] = ext

    def slot(self, v, i):
        return self.im.u32(v + 8 + 4 * i)

    def slots(self, v):
        return [self.slot(v, i) for i in range(self.n[v])]


# --------------------------------------------------------------------------------------
# 2. class anchors
# --------------------------------------------------------------------------------------
def nearest_vtable_before(im, vts, pc):
    """Vtable literal loaded closest before `pc` inside the same function."""
    start = im.containing(pc) or (pc - 0x40)
    best = None
    for q in range(start, pc, 2):
        op = im.u16(q)
        if op is not None and op >> 12 == 0xD:
            v = im.u32((q & ~3) + 4 + (op & 0xFF) * 4)
            if v in vts.n:
                best = v
    return best


def vtable_by_ctor_name(im, vts, name):
    """Constructors store `m_name = <Class>_name` right after installing their vtable:
    string -> data pointer -> code that loads it -> vtable installed just before."""
    found = set()
    for s in im.find_string(name):
        for p in im.data_pointers_to(s):
            for pc in im.literal_refs(p):
                v = nearest_vtable_before(im, vts, pc)
                if v:
                    found.add(v)
    return found


def find_anchors(im, vts, log):
    A, why = {}, {}
    rows = read_csv(SYM / "classes.csv")
    per_vt = Counter(int(r["vtable"], 16) for r in rows)
    by_name = {r["class"]: int(r["vtable"], 16) for r in rows}
    # TObject: the vtable that dumps show under the largest number of class names
    # (objects created as plain TObject and named afterwards, cf. docs/03).
    tob = per_vt.most_common(1)[0][0]
    A["TObject"] = tob
    why["TObject"] = f"vtable observee sous {per_vt[tob]} noms dans les dumps (classes.csv)"
    for cls in ("TMainTask", "TProtocol", "TTcpSocket", "TUdpSocket"):
        ctor = vtable_by_ctor_name(im, vts, cls)
        dump = by_name.get(cls)
        if len(ctor) == 1:
            A[cls] = next(iter(ctor))
            why[cls] = "chaine du nom stockee par le constructeur juste apres l'installation de la vtable"
            if dump is not None:
                why[cls] += " + dumps" if dump == A[cls] else f" (CONFLIT dumps: {dump:08X})"
        elif dump is not None:
            A[cls] = dump
            why[cls] = "dumps seulement"
    # TSocket: the TTcpSocket destructor re-installs its parent's vtable before calling up.
    tcp_dtor = vts.slot(A["TTcpSocket"], 0)
    parents = [v for v in im.features(tcp_dtor).lits if v in vts.n and v != A["TTcpSocket"]]
    if len(parents) == 1:
        A["TSocket"] = parents[0]
        pure = all(im.u32(parents[0] + 8 + 4 * (vts.n[parents[0]] + k)) == 0 for k in range(5))
        why["TSocket"] = ("vtable reinstallee par le destructeur de TTcpSocket"
                          + (" + 5 slots virtuels purs (0) apres les 5 slots TObject" if pure else ""))
    for k in sorted(A):
        log(f"  ancre {k:11} vtable {A[k]:08X} ({vts.n[A[k]]} slots) : {why[k]}")
    return A, why


# --------------------------------------------------------------------------------------
# 3. rules
# --------------------------------------------------------------------------------------
# Evidence categories: two different categories = two independent indices.
CATEGORY = {"slot": "position", "installs": "position",
            "calls": "graphe", "called_by": "graphe", "refd_by": "graphe", "ref_near": "graphe", "in_table": "graphe",
            "table_has": "graphe", "vcall_any": "constantes", "dispatch": "table",
            "recursive": "graphe",
            "imm": "constantes", "lit": "constantes", "field": "constantes", "vcall": "constantes",
            "empty": "constantes",
            "string": "chaines"}

# DC equivalents of pso-gc methods. `at` = ('slot', anchor, i) | ('addr', A[, size]) | ('log', s)
# `gc` = pso-gc method key (Class::name/nparams) or None for DC-only methods.
# Evidence targets may be ints, ('slot', anchor, i) or 'Name' of another rule.
R = []


def rule(cls, method, at, ev, gc=None, note="", cap=None, prov="pso-gc", dc_cls=None):
    R.append(dict(cls=dc_cls or cls, method=method, at=at, ev=ev, gc=gc, note=note, cap=cap, prov=prov))


OBJ_HEAP = 0x8C4EA2E0      # THeap *obj_heap (TMainTask ctor stores the first heap here)
ALT_HEAP = 0x8C4EA2E4
TL_FIRST = 0x8C45C984      # TL_00 ... (TObject *tl_xx globals written by the TMainTask ctor)
TCP_TABLE = 0x8C2EDB48     # TTcpSocket *tcp_socket_table[]
MALLOC, FREE, MEMSET, STRLEN, STRNCPY = 0x8C379C56, 0x8C379D24, 0x8C12BC64, 0x8C12B4B0, 0x8C12B538

# ---- TObject -------------------------------------------------------------------------
rule("TObject", "ctor", ("addr", 0x8C0330E4), [("installs", "TObject"), ("field", 0x10), ("field", 0x14),
     ("field", 0xC)], gc="TObject::TObject/1",
     note="installe vtable_TObject puis add_parent (m_prev/m_next/m_up/m_down)")
rule("TObject", "dtor", ("slot", "TObject", 0), [("installs", "TObject"), ("imm", 0x20), ("vcall", 0x8),
     ("calls", "THeap_heap_free")], gc="TObject::~TObject/0",
     note="DISALLOW_DESTRUCTION 0x20 + delete des enfants + remove_parent")
rule("TObject", "run_task", ("slot", "TObject", 1), [("empty",)], gc="TObject::run_task/0")
rule("TObject", "render", ("slot", "TObject", 2), [("empty",)], gc="TObject::render/0")
rule("TObject", "render_shadows", ("slot", "TObject", 3), [("empty",)], gc="TObject::render_shadows/0",
     cap="probable", note="3e virtuelle vide comme dans pso-gc; sur DC TMainTask y affiche des stats debug")
rule("TObject", "log", ("slot", "TObject", 4), [("calls", 0x8C011EFC)], gc="TObject::log/1",
     note="virtuelle sur DC (non virtuelle sur GC); appelee via +0x18 avec les messages Snd*/Rcv*/erreurs TCP; corps = debug_print vide")
rule("TObject", "delete_children", ("addr", 0x8C0331C0), [("field", 0x14), ("vcall", 0x8),
     ("called_by", 0x8C105244)], gc="TObject::delete_children/0",
     note="while (m_down) delete m_down")
rule("TObject", "run_tasks", ("addr", 0x8C0331E4), [("recursive",), ("called_by", ("slot", "TMainTask", 1)),
     ("imm", 0xF), ("imm", 0x20), ("vcall", 0xC), ("vcall", 0x8)], gc="TObject::run_tasks/0",
     note="DISALLOW_UPDATE 0xF / QUEUE_DESTRUCTION / CHILD_QUEUE_DESTRUCTION")
rule("TObject", "render_nodes", ("addr", 0x8C0332A4), [("recursive",), ("called_by", ("slot", "TMainTask", 2)),
     ("imm", 0x10), ("vcall", 0x10)], gc="TObject::render_nodes/0", note="DISALLOW_RENDER 0x10")
rule("TObject", "render_shadows_for_each_node", ("addr", 0x8C0332D8), [("recursive",), ("vcall", 0x14)],
     gc="TObject::render_shadows_for_each_node/0", cap="probable",
     note="parcours recursif appelant le slot 3; sans le test 0x100 de GC")
rule("TObject", "set_parent", ("addr", 0x8C0333FC), [("field", 0x8), ("field", 0xC), ("field", 0x10),
     ("field", 0x14), ("called_by", 0x8C0230E4)], gc="TObject::set_parent/1",
     note="remove_parent puis add_parent(parent true)")
rule("TObject", "all_parents_unqueued_for_destruction", ("addr", 0x8C03347C, 0x1C),
     [("field", 0x10), ("imm", 1), ("called_by", 0x8C012FCC)],
     gc="TObject::all_parents_unqueued_for_destruction/0",
     note="remonte m_up tant que (m_flags & 1)==0; Ghidra coupe la fonction en 8C03347C (bra) + 8C033490")
# ---- TMainTask -----------------------------------------------------------------------
rule("TMainTask", "ctor", ("addr", 0x8C033498, 0x1B6), [("installs", "TMainTask"), ("calls", "TObject_ctor"),
     ("calls", "THeap_ctor"), ("calls", "THeap_heap_alloc"), ("lit", OBJ_HEAP), ("lit", TL_FIRST)],
     gc="TMainTask::TMainTask/0",
     note="init_main_task fusionnee: new THeap(0x60000 16) et (0x10000 16) puis les TL_xx; fonction absente de Ghidra")
rule("TMainTask", "dtor", ("slot", "TMainTask", 0), [("calls", "THeap_dtor"), ("lit", OBJ_HEAP),
     ("lit", ALT_HEAP)], gc="TMainTask::~TMainTask/0", note="delete_children puis delete alt_heap / obj_heap")
rule("TMainTask", "run_task", ("slot", "TMainTask", 1), [("calls", "TObject_run_tasks")], gc="TMainTask::run_task/0")
rule("TMainTask", "render", ("slot", "TMainTask", 2), [("calls", "TObject_render_nodes")], gc="TMainTask::render/0")
rule("TMainTask", "render_shadows", ("slot", "TMainTask", 3), [("calls", 0x8C011F00)],
     gc="TMainTask::render_shadows/0", cap="probable",
     note="slot 3 par position; le corps DC affiche Heap free size / Exec Time (debug) et non les ombres")
rule("TMainTask", "tl_delete_children", ("addr", 0x8C033878), [("lit", TL_FIRST), ("vcall", 0x8)],
     gc="TMainTask::tl_delete_children/0", note="delete_children inline sur les 9 TL_xx")
rule("TMainTask", "tl_clear_flag_3", ("addr", 0x8C033980), [("lit", TL_FIRST), ("imm", -9)],
     gc="TMainTask::tl_clear_flag_3/0", note="m_flags &= ~8 sur les 9 TL_xx")
rule("TMainTask", "tl_toggle_flag_3", ("addr", 0x8C033A10), [("lit", TL_FIRST), ("imm", 8)],
     gc="TMainTask::tl_toggle_flag_3/0", note="m_flags ^= 8 sur les 9 TL_xx")
# ---- THeap ---------------------------------------------------------------------------
rule("THeap", "ctor", ("addr", 0x8C122A50), [("calls", MALLOC), ("calls", MEMSET), ("field", 0x8),
     ("ref_near", 0x8C122A44, 0x20)], gc="THeap::THeap/2",
     note="align en +8 puis xmalloc+memset et deux heap_node")
rule("THeap", "dtor", ("addr", 0x8C122A98), [("calls", FREE), ("called_by", ("slot", "TMainTask", 0))],
     gc="THeap::~THeap/0", note="xfree(heap_nodes) + operator delete inline")
rule("THeap", "operator_new", ("addr", 0x8C122A44), [("calls", MALLOC), ("ref_near", 0x8C122A50, 0x20)],
     gc="THeap::operator_new/1", cap="probable", note="xmalloc; resultat passe a THeap::THeap")
rule("THeap", "heap_alloc", ("addr", 0x8C122AC8), [("field", 0x4), ("field", 0x8),
     ("called_by", 0x8C122B0C)], gc="THeap::heap_alloc/1", note="(size+align+7)&-align; first fit")
rule("THeap", "heap_zalloc", ("addr", 0x8C122B0C), [("calls", "THeap_heap_alloc"), ("calls", MEMSET)],
     gc="THeap::heap_zalloc/1")
rule("THeap", "heap_free", ("addr", 0x8C122B3C), [("field", 0x4), ("called_by", ("slot", "TObject", 0))],
     gc="THeap::heap_free/1", note="fusion avec les voisins libres")
# ---- TSocket -------------------------------------------------------------------------
rule("TSocket", "ctor", ("addr", 0x8C010514), [("installs", "TSocket"), ("calls", "TObject_ctor"),
     ("field", 0x24), ("field", 0x26)], gc="TSocket::TSocket/1", note="m_sock_fd=-1 m_buffer_cleared=1")
rule("TSocket", "dtor", ("slot", "TSocket", 0), [("installs", "TSocket"), ("calls", "TObject_dtor")],
     gc="TSocket::~TSocket/0")
rule("TSocket", "resolve_domain", ("addr", 0x8C0105B4), [("imm", 0x2E), ("vcall", 0x18),
     ("called_by", 0x8C02FE0C)], gc="TSocket::resolve_domain/1",
     note="adresse pointee (separateur '.') sinon resolution DNS")
rule("TSocket", "set_ip_address", ("addr", 0x8C0106F8), [("field", 0x20), ("field", 0x23),
     ("called_by", "TProtocol_send_login3")], gc="TSocket::set_ip_address/1")
rule("TSocket", "set_port", ("addr", 0x8C010728), [("field", 0x24), ("called_by", "TProtocol_send_login3")],
     gc="TSocket::set_port/1", note="m_dst_port = octets inverses")
rule("TSocket", "set_src_port", ("addr", 0x8C010748), [("field", 0x26)], gc=None, cap="probable",
     prov="heuristic:pso_gc_match", note="comme set_port mais sur m_src_port (+0x26 du layout pso-gc); absente de GC")
rule("TSocket", "next", ("addr", 0x8C010778), [("field", 0x2C), ("field", 0x2E),
     ("called_by", "TProtocol_parse_packet")], gc="TSocket::next/0",
     note="m_packet_buffer[m_buffer_offset++] et remise a zero en fin de buffer")
rule("TSocket", "is_empty", ("addr", 0x8C0107B4), [("field", 0x2C), ("called_by", "TProtocol_parse_packet")],
     gc="TSocket::is_empty/0", note="!m_size (sans le test des parents de GC)")
rule("TSocket", "packet_cursor", ("addr", 0x8C010768), [("field", 0x2E)], gc=None, cap="speculative",
     prov="heuristic:pso_gc_match", note="renvoie &m_packet_buffer[m_buffer_offset]; absente de GC")
# ---- TTcpSocket ----------------------------------------------------------------------
rule("TTcpSocket", "dtor", ("slot", "TTcpSocket", 0), [("vcall", 0x20), ("installs", "TSocket")],
     gc="TTcpSocket::~TTcpSocket/0", note="close() puis ~TSocket")
rule("TTcpSocket", "open", ("slot", "TTcpSocket", 5), [("imm", 120), ("calls", "TTcpSocket_stat"),
     ("calls", "TTcpSocket_some_stub"), ("lit", TCP_TABLE)], gc="TTcpSocket::open/0",
     note="ttl 120 puis attente stat>=4; tcp_socket_table[fd]=this")
rule("TTcpSocket", "close", ("slot", "TTcpSocket", 6), [("lit", TCP_TABLE), ("imm", -1)],
     gc="TTcpSocket::close/0")
rule("TTcpSocket", "recv", ("slot", "TTcpSocket", 7), [("imm", 0x800), ("calls", MEMSET)],
     gc="TTcpSocket::recv/0", note="memset(m_packet_buffer 0 0x800) puis tcp_receive(notify)")
rule("TTcpSocket", "send_cstr", ("slot", "TTcpSocket", 8), [("calls", STRLEN), ("vcall", 0x20)],
     gc="TTcpSocket::send/1", note="send(u8 *data) de GC: longueur par strlen; close() si erreur")
rule("TTcpSocket", "send", ("slot", "TTcpSocket", 9), [("calls", "PSOV2Encryption_encrypt"), ("vcall", 0x20)],
     gc="TTcpSocket::send/2", note="send(u8 *data size_t size): chiffre si m_is_encrypted")
rule("TTcpSocket", "stat", ("addr", 0x8C0109C8), [("called_by", ("slot", "TTcpSocket", 5)), ("imm", 0x884)],
     gc="TTcpSocket::stat/0", note="tcp_stat(&m_stat_val ...)")
rule("TTcpSocket", "some_stub", ("addr", 0x8C010A18), [("empty",), ("called_by", ("slot", "TTcpSocket", 5)),
     ("called_by", ("slot", "TProtocol", 1))], gc="TTcpSocket::some_stub/0")
rule("TTcpSocket", "test_connection", ("addr", 0x8C010A1C), [("imm", 0x708), ("imm", 0xFFF), ("imm", 0x884)],
     gc="TTcpSocket::test_connection/0",
     note="1800 essais et m_send_window>4095 comme GC; nom USER_DEFINED TProtocol_wait_send_drain conserve")
rule("TTcpSocket", "notify", ("addr", 0x8C010DE0, 0x74), [("refd_by", ("slot", "TTcpSocket", 7)),
     ("lit", TCP_TABLE)], gc="TTcpSocket::notify/2",
     note="callback de tcp_receive (label sans fonction dans Ghidra)")
# ---- TUdpSocket (DC sibling of TTcpSocket, not in pso-gc: virtual slot names only) ---
for i, m in ((0, "dtor"), (5, "open"), (6, "close"), (7, "recv"), (8, "send_cstr"), (9, "send")):
    rule("TUdpSocket", m, ("slot", "TUdpSocket", i), [("slot", "TUdpSocket", i)], gc=None, cap="probable",
         note=f"slot {i} de TSocket (classe absente de pso-gc; nom par position)")
# ---- TProtocol -----------------------------------------------------------------------
rule("TProtocol", "ctor", ("addr", 0x8C02CC88), [("installs", "TProtocol"), ("installs", "TTcpSocket"),
     ("calls", "TSocket_ctor"), ("calls", STRNCPY)], gc="TProtocol::TProtocol/6",
     note="TTcpSocket(parent) inline puis strncpy serial/access_key/password (0x30)")
rule("TProtocol", "dtor", ("slot", "TProtocol", 0), [("calls", "TTcpSocket_dtor")], gc="TProtocol::~TProtocol/0")
rule("TProtocol", "run_task", ("slot", "TProtocol", 1), [("calls", "TProtocol_parse_packet"),
     ("string", "Disconnect.."), ("vcall", 0x20)], gc="TProtocol::run_task/0",
     note="close() si paquet invalide sinon parse_packet() puis recv()")
rule("TProtocol", "render_shadows", ("slot", "TProtocol", 3), [("empty",)], gc=None, cap="probable",
     note="redefinition vide du slot 3; run_task l'appelle a la place du some_stub() non virtuel de GC")
rule("TProtocol", "log", ("slot", "TProtocol", 4), [("calls", "TObject_log")], gc=None, cap="probable",
     note="redefinition du slot 4 (log) qui rappelle TObject::log")
rule("TProtocol", "send", ("slot", "TProtocol", 9), [("calls", "TTcpSocket_send")], gc="TProtocol::send/2")
rule("TProtocol", "parse_packet", ("addr", 0x8C02D238), [("called_by", ("slot", "TProtocol", 1)),
     ("calls", "TProtocol_handle_command"), ("imm", 0x1D), ("imm", 0x8000)], gc="TProtocol::parse_packet/0",
     note="taille > 0x8000 => invalide; m_handle_pings_only ne traite que 0x1D")
rule("TProtocol", "handle_command", ("addr", 0x8C02D368), [("called_by", "TProtocol_parse_packet"),
     ("table_has", 0x8C02DAC4), ("vcall", 0x18)], gc="TProtocol::handle_command/1",
     note="table statique {commande pointeur de methode} initialisee au 1er appel")
# ---- PSOV3EncryptionTCP (GC) -> PSOV2Encryption (DC; algorithm of PC/DC v2, no vtable)
rule("PSOV3EncryptionTCP", "ctor", ("addr", 0x8C0380A0), [("calls", "PSOV2Encryption_init"),
     ("called_by", "TSocket_ctor")], gc="PSOV3EncryptionTCP::PSOV3EncryptionTCP/0", dc_cls="PSOV2Encryption",
     note="reset(0) de GC = init(0) sur DC; construit m_send_crypt/m_recv_crypt (+0x88c/+0x974)")
rule("PSOV3Encryption", "init", ("addr", 0x8C0380D0), [("imm", 0x37), ("imm", 0x15),
     ("calls", "PSOV2Encryption_update_stream")], gc="PSOV3Encryption::init/1", dc_cls="PSOV2Encryption",
     note="table de 56 mots: index (21*i) mod 55 puis 4 x update_stream (algorithme v2 de newserv)")
rule("PSOV3Encryption", "update_stream", ("addr", 0x8C038148), [("called_by", "PSOV2Encryption_init")],
     gc="PSOV3Encryption::update_stream/0", dc_cls="PSOV2Encryption", cap="probable")
rule("PSOV3Encryption", "next", ("addr", 0x8C038194), [("imm", 0x37), ("imm", 0x19)],
     gc="PSOV3Encryption::next/0", dc_cls="PSOV2Encryption", cap="probable",
     note="avance l'index et regenere le flux a 55")
rule("PSOV3EncryptionTCP", "encrypt", ("addr", 0x8C0381FC), [("called_by", ("slot", "TTcpSocket", 9)),
     ("calls", "PSOV2Encryption_update_stream")], gc="PSOV3EncryptionTCP::encrypt/2", dc_cls="PSOV2Encryption",
     note="xor mot a mot avec next() (sans bswap sur DC)")

# Non-found pso-gc methods: reason (documented; printed by --report).
UNMATCHED = {
    "inline": "methode inline de l'en-tete: pas de fonction separee attendue",
    "pure": "virtuelle pure, sans corps (slots nuls dans la vtable DC de TSocket; pas de vtable pour le chiffrement DC)",
    "absent": "aucun equivalent trouve sur DC (methode ajoutee apres v2 ou supprimee par l'editeur de liens)",
    "merged": "fusionnee dans une autre fonction sur DC",
    "be": "conversion big-endian propre a GC: inutile sur DC (little-endian)",
    "empty": "fonction vide: impossible a distinguer des autres fonctions vides sans appelant caracteristique",
}
UNMATCHED_WHY = {
    "TObject::operator_new/1": ("merged", "heap_alloc(obj_heap) appele directement aux sites d'allocation"),
    "TObject::operator_delete/1": ("merged", "heap_free(obj_heap) inline dans chaque destructeur"),
    "TObject::queue_destruction_for_each_node/0": ("absent", ""),
    "TObject::render_nodes2/0": ("absent", "aucun parcours testant BIT_9 0x200"),
    "TObject::empty_func/0": ("empty", ""),
    "TObject::empty_func2/0": ("empty", ""),
    "TObject::get_node_count/0": ("absent", ""),
    "TObject::toggle_flag_9_if_flag_10_is_clear/0": ("absent", ""),
    "TMainTask::init_main_task/0": ("merged", "dans TMainTask_ctor (8C033498)"),
    "TMainTask::render_screen_overlay/0": ("absent", "le moteur DC n'a pas les passes de rendu GC"),
    "TMainTask::some_empty_func/0": ("empty", ""),
    "TMainTask::tl_02_toggle_flag_3/0": ("absent", ""),
    "TMainTask::tl_02_clear_flag_3/0": ("absent", ""),
    "TMainTask::empty_render_screen_overlay_func/0": ("empty", ""),
    "TMainTask::run_tl_camera_tasks/0": ("absent", ""),
    "TMainTask::unused_render_func/0": ("empty", ""),
    "TMainTask::render_objects/0": ("absent", "TMainTask::render DC = render_nodes direct"),
    "TMainTask::render_ui/0": ("absent", ""),
    "TMainTask::render_particle_effects/0": ("absent", ""),
    "TMainTask::render_effects/0": ("absent", ""),
    "TMainTask::render_geometry/0": ("absent", ""),
    "TMainTask::func_80228bbc/0": ("absent", ""),
    "TMainTask::func_80228c44/1": ("absent", ""),
    "TMainTask::func_80228dbc/0": ("absent", ""),
    "TMainTask::render_clipout_and_fade/0": ("absent", ""),
    "THeap::operator_delete/1": ("merged", "free() inline dans THeap_dtor"),
    "TTcpSocket::TTcpSocket/1": ("merged", "constructeur inline (dans TProtocol_ctor)"),
    "TProtocol::some_stub/0": ("merged", "remplace par l'appel virtuel du slot 3 (TProtocol_render_shadows vide)"),
    "TProtocol::send_action/3": ("merged", "deux fonctions SndAction: voir TProtocol_send_action*"),
    "PSOEncryption::PSOEncryption/0": ("absent", "pas de classe de base virtuelle sur DC"),
    "PSOEncryption::~PSOEncryption/0": ("absent", "pas de vtable sur DC"),
    "PSOV3Encryption::PSOV3Encryption/0": ("merged", "dans PSOV2Encryption_ctor"),
    "PSOV3Encryption::~PSOV3Encryption/0": ("absent", "pas de destructeur appele sur DC"),
    "PSOV3EncryptionTCP::~PSOV3EncryptionTCP/0": ("absent", "pas de destructeur appele sur DC"),
    "PSOV3EncryptionTCP::reset/1": ("merged", "le ctor DC appelle init(0) directement"),
}

# ---- TProtocol log strings ------------------------------------------------------------
LOG_RE = re.compile(r"^(Snd|Rcv|Get|Put|Seq)([A-Z][A-Za-z0-9]*)$")
LOG_PREFIX = {"Snd": "send", "Rcv": "recv", "Get": "get", "Put": "put", "Seq": "seq"}
LOG_FIX = [("down_load", "download"), ("up_load", "upload"), ("log_out", "logout")]
GC_SPELLING = {"recv_baner": "recv_banner", "recv_baner_head": "recv_banner_head"}
# Two SndAction functions: the overload with the extra u8 flags argument is 8C02EB7C.
LOG_ADDR_NAME = {0x8C02EB7C: ("send_action_flags", "TProtocol::send_action/4")}


def log_to_snake(s):
    m = LOG_RE.match(s)
    words = re.findall(r"[A-Z]+(?=[A-Z][a-z]|\d|$)|[A-Z][a-z]*\d*|\d+", m.group(2))
    snake = LOG_PREFIX[m.group(1)] + "_" + "_".join(w.lower() for w in words)
    snake = re.sub(r"_(\d)", r"\1", snake)  # Login2 -> login2, but keep data_v2
    snake = snake.replace("datav2", "data_v2").replace("checkv2", "check_v2").replace("connectv2", "connect_v2") \
                 .replace("registv2", "regist_v2").replace("loginv2", "login_v2")
    for a, b in LOG_FIX:
        snake = snake.replace(a, b)
    return GC_SPELLING.get(snake, snake)


# ---- TProtocol dispatch table ---------------------------------------------------------
DISPATCH = []  # [(command, handler)] read from the DC image


def read_dispatch(im, handle_command):
    """handle_command copies, on first call, a static array of pointers to member functions
    (12-byte GCC 2.x PMF {delta, index, pfn}) next to a static array of command numbers
    (16-byte entries). Both arrays are literals of handle_command; pair them by index."""
    lits = sorted(v for v in im.features(handle_command).lits if 0x8C26C140 <= v < 0x8C5DDC20)

    def run(b, ok):
        i = 0
        while i < 256 and ok(b, i):
            i += 1
        return i
    pmfs = {b: run(b, lambda b, i: im.u32(b + 12 * i + 8) in im.funcs and im.u32(b + 12 * i + 4) == 0xFFFFFFFF)
            for b in lits}
    pmf = max(pmfs, key=lambda b: (pmfs[b], -b))
    n = pmfs[pmf]
    cmds = [b for b in lits if run(b, lambda b, i: 0 < (im.u32(b + 16 * i) or 0) < 0x100) == n]
    cmd = cmds[0] if len(cmds) == 1 and n >= 8 else None
    out = []
    if cmd:
        out = [(im.u32(cmd + 16 * i), im.u32(pmf + 12 * i + 8)) for i in range(n)]
    return out, pmf, cmd


def parse_gc_dispatch(gc_root):
    """{command: method} from pso-gc TProtocol::handle_command."""
    text = (gc_root / "src" / "pso" / "TProtocol.cpp").read_text(errors="replace")
    return {int(c, 16): m for c, m in re.findall(r"\{\s*(0x[0-9A-Fa-f]+),\s*&(\w+)\s*\}", text)}


# --------------------------------------------------------------------------------------
# engine
# --------------------------------------------------------------------------------------
class Matcher:
    def __init__(self, im, vts, anchors):
        self.im, self.vts, self.A = im, vts, anchors
        self.byname = {}

    def resolve(self, t):
        if isinstance(t, int):
            return t
        if isinstance(t, tuple) and t[0] == "slot":
            return self.vts.slot(self.A[t[1]], t[2])
        return self.byname.get(t)

    def feat(self, e):
        return self.im.features(e["addr"], e.get("size") or None)

    def check(self, e, ev):
        im, f = self.im, self.feat(e)
        kind = ev[0]
        a = e["addr"]
        if kind == "slot":
            ok = self.vts.slot(self.A[ev[1]], ev[2]) == a
            return ok, f"slot {ev[2]} de vtable_{ev[1]}"
        if kind == "installs":
            return self.A[ev[1]] in f.lits, f"charge vtable_{ev[1]}"
        if kind == "calls":
            t = self.resolve(ev[1])
            return t is not None and t in f.calls, f"appelle {self.label(ev[1], t)}"
        if kind == "called_by":
            t = self.resolve(ev[1])
            ok = t is not None and a in im.features(t, self.size_of(t)).calls
            return ok, f"appelee par {self.label(ev[1], t)}"
        if kind == "refd_by":
            t = self.resolve(ev[1])
            ok = t is not None and a in im.features(t, self.size_of(t)).lits
            return ok, f"referencee par {self.label(ev[1], t)}"
        if kind == "ref_near":
            t = self.resolve(ev[1])
            ok = any(abs(p - q) <= ev[2] for p in im.literal_refs(a) for q in im.literal_refs(t))
            return ok, f"chargee a moins de {ev[2]} octets de {self.label(ev[1], t)}"
        if kind == "vcall_any":
            return bool(f.vcalls & set(ev[1])), "appel virtuel slot " + "/".join(str((o - 8) // 4) for o in ev[1])
        if kind in ("in_table", "table_has"):
            # in_table: this function's address sits in a data table loaded by function ev[1];
            # table_has: a data table loaded by this function contains address ev[1].
            owner, target = (self.resolve(ev[1]), a) if kind == "in_table" else (a, self.resolve(ev[1]))
            ok = False
            if owner is not None and target is not None:
                for base in im.features(owner, self.size_of(owner)).lits:
                    if 0x8C26C140 <= base < 0x8C5DDC20 and any(
                            im.u32(base + k) == target for k in range(0, 0x400, 4)):
                        ok = True
                        break
            what = (f"pointeur dans la table de methodes de {self.label(ev[1], owner)}" if kind == "in_table"
                    else f"table de methodes contenant {self.label(ev[1], target)}")
            return ok, what
        if kind == "dispatch":
            cmds = sorted(c for c, fn in DISPATCH if fn == a)
            ok = bool(cmds) and (ev[1] is None or bool(set(cmds) & set(ev[1])))
            return ok, "table de dispatch: commande(s) " + "/".join(f"{c:02X}" for c in cmds)
        if kind == "recursive":
            return a in f.calls, "recursive"
        if kind == "imm":
            v = ev[1]
            return (v in f.imms or (v & 0xFFFFFFFF) in f.lits), f"constante {v:#x}" if v >= 0 else f"constante {v}"
        if kind == "lit":
            return ev[1] in f.lits, f"reference {ev[1]:08X}"
        if kind == "field":
            return ev[1] in f.fields, f"champ +{ev[1]:#x}"
        if kind == "vcall":
            return ev[1] in f.vcalls, f"appel virtuel slot {(ev[1] - 8) // 4}"
        if kind == "empty":
            return f.empty, "corps vide (rts)"
        if kind == "string":
            return ev[1] in f.strings.values(), f"chaine '{ev[1]}'"
        raise ValueError(kind)

    def size_of(self, t):
        for e in self.entries_by_addr.get(t, []):
            if e.get("size"):
                return e["size"]
        return None

    def label(self, spec, t):
        if isinstance(spec, str):
            return spec
        if isinstance(spec, tuple):
            return f"slot {spec[2]} de vtable_{spec[1]}"
        return f"{t:08X}" if t is not None else "?"

    def evaluate(self, e):
        results = [(ev, *self.check(e, ev)) for ev in e["ev"]]
        failed = [d for _, ok, d in results if not ok]
        cats = {CATEGORY[ev[0]] for ev, ok, _ in results if ok}
        if failed:
            conf = "speculative"
        elif len(cats) >= 2:
            conf = "certain"
        else:
            conf = "probable"
        if e.get("cap") and CONF_RANK[e["cap"]] < CONF_RANK[conf]:
            conf = e["cap"]
        just = "; ".join(d for _, ok, d in results if ok)
        if failed:
            just += " | ECHEC: " + "; ".join(failed)
        return conf, just


def build(im, vts, anchors, log):
    M = Matcher(im, vts, anchors)
    entries = []
    for r in R:
        at = r["at"]
        e = dict(r)
        if at[0] == "slot":
            if at[1] not in anchors:
                continue
            e["addr"], e["slot"] = vts.slot(anchors[at[1]], at[2]), at[2]
        else:
            e["addr"], e["slot"] = at[1], None
            e["size"] = at[2] if len(at) > 2 else None
        e["name"] = f"{e['cls']}_{e['method']}"
        e["layer"] = "regle"
        entries.append(e)
    # layer 3: TProtocol log strings
    taken = {e["addr"] for e in entries}
    gc_methods = {m["name"] for m in GC["TProtocol"]}
    for a in sorted(im.funcs):
        if not (0x8C010000 <= a < 0x8C26C140) or a in taken:
            continue
        f = im.features(a)
        if 0x18 not in f.vcalls:
            continue
        logs = sorted({s for s in f.strings.values() if LOG_RE.match(s)})
        if len(logs) != 1:
            continue
        s = logs[0]
        meth, forced_gc = LOG_ADDR_NAME.get(a, (log_to_snake(s), None))
        in_gc = meth in gc_methods or forced_gc is not None
        ev = [("string", s), ("vcall", 0x18)]
        if s.startswith("Snd") or s.startswith("Get") or s.startswith("Put"):
            ev.append(("vcall_any", (0x2C, 0x1C)))  # send(), or open() for SndLogin3 / SndRegistCheckV2
        if s.startswith("Rcv"):
            ev.append(("dispatch", sorted(c for c, mm in GC_DISPATCH.items() if mm == meth) or None))
        if s == "SeqJump":
            ev.append(("called_by", 0x8C21809C))
        n_gc = [m["n"] for m in GC["TProtocol"] if m["name"] == meth]
        entries.append(dict(cls="TProtocol", method=meth, addr=a, slot=None, size=None, ev=ev,
                            gc=forced_gc or (gc_key("TProtocol", meth, n_gc[0]) if in_gc else None),
                            cap=None if in_gc and not forced_gc else "probable",
                            prov="pso-gc" if in_gc else "heuristic:pso_gc_match",
                            note=(f"journal SEGA '{s}'; surcharge a 5 parametres (u8 flags) de send_action"
                                  if forced_gc else f"journal SEGA '{s}' = {meth} de pso-gc" if in_gc
                                  else f"journal SEGA '{s}'; methode absente de pso-gc"),
                            name=f"TProtocol_{meth}", layer="journal"))
    # layer 3b: dispatch-table handlers without a log string, named from pso-gc's table
    taken = {e["addr"] for e in entries}
    for c, fn in DISPATCH:
        meth = GC_DISPATCH.get(c)
        if fn in taken or not meth:
            continue
        cmds = sorted(c2 for c2, f2 in DISPATCH if f2 == fn)
        n_gc = [m["n"] for m in GC["TProtocol"] if m["name"] == meth]
        entries.append(dict(cls="TProtocol", method=meth, addr=fn, slot=None, size=None,
                            ev=[("dispatch", [c])], gc=gc_key("TProtocol", meth, n_gc[0]) if n_gc else None,
                            cap=None, prov="pso-gc", layer="table", name=f"TProtocol_{meth}",
                            note=f"commande {'/'.join(f'{x:02X}' for x in cmds)} -> {meth} dans la table de pso-gc"))
        taken.add(fn)
    M.entries_by_addr = defaultdict(list)
    for e in entries:
        M.entries_by_addr[e["addr"]].append(e)
        M.byname[e["name"]] = e["addr"]
    for e in entries:
        e["confidence"], e["just"] = M.evaluate(e)
    # layer 4: propagation over vtable families (T014)
    entries += propagate(im, vts, anchors, {e["addr"] for e in entries}, log)
    # layer 4b: slot roles of symbols/slot-names.csv (phase 10, docs/42)
    entries += slot_names(im, vts, {e["addr"] for e in entries}, log)
    # layer 5: slots past a NULL slot (phase 7)
    entries += past_null_slots(im, vts, {e["addr"] for e in entries}, log)
    return entries


TOBJ_SLOTS = ["dtor", "run_task", "render", "render_shadows", "log"]
TSOCK_SLOTS = {5: "open", 6: "close", 7: "recv", 8: "send_cstr", 9: "send"}


GAME_VTABLES = (0x8C26C140, 0x8C28D390)


def is_code_ptr(x):
    """Same test as tools/find_vtables.py."""
    return x % 2 == 0 and (0x8C010000 <= x < 0x8C26C140 or 0x8C34D000 <= x < 0x8C400000)


def past_null_slots(im, vts, taken, log):
    """Layer 5: functions held at a slot that lies past a NULL slot of the topmost holder."""
    holders = defaultdict(set)              # (slot, function) -> vtables
    for v in sorted(vts.n):
        for i, f in enumerate(vts.slots(v)):
            holders[(i, f)].add(v)
        for i, f in vts.ext.get(v, {}).items():
            holders[(i, f)].add(v)
    out = []
    for (i, f), hs in sorted(holders.items(), key=lambda kv: (kv[0][1], kv[0][0])):
        if f in taken or not (0x8C010000 <= f < 0x8C26C140):
            continue
        roots = sorted(v for v in hs if not any(p in hs for p in ancestors(vts, v)))
        if len(roots) != 1 or i not in vts.ext.get(roots[0], {}):
            continue
        owner = roots[0]
        cls = vts.label.get(owner) or f"vt{owner:08X}"
        conf = vts.label_conf.get(owner, "probable") if vts.label.get(owner) else "probable"
        conf = min(conf, "probable", key=CONF_RANK.get)
        nulls = [j for j in range(vts.n[owner], i) if j not in vts.ext[owner]]
        note = (f"slot {i} de vtable {owner:08X} ({len(hs) - 1} vtables filles qui en heritent); "
                f"au-dela du slot NULL {'/'.join(map(str, nulls))} (virtuelle pure) ou s'arrete "
                f"vtables.csv ({vts.n[owner]} slots)")
        out.append(dict(cls=cls, method=f"v{i:02d}", addr=f, slot=i, size=None, ev=[], gc=None, cap=None,
                        prov="vtable", note=note, name=f"{cls}_v{i:02d}", layer="slot-apres-null",
                        confidence=conf, just=""))
        taken.add(f)
    log(f"  slots apres un slot NULL: {len(vts.ext)} vtables prolongees "
        f"({' '.join(f'{v:08X}' for v in sorted(vts.ext))}); {len(out)} methodes")
    return out


def hierarchy_ident():
    """{vtable: class identifier} as tools/ghidra/ApplyHierarchy.java builds it (class of
    class-hierarchy.csv, suffixed with the vtable when the name is shared; vt<ADDR> when the
    class is unknown), so that a slot name replaces exactly the structural <Owner>_vNN."""
    rows = read_csv(SYM / "class-hierarchy.csv") or []
    use = Counter(r["class"] for r in rows if r["class"])
    out = {}
    for r in rows:
        v = int(r["vtable"], 16)
        c = r["class"]
        out[v] = (f"{c}_{v:08X}" if use[c] > 1 else c) if c else f"vt{v:08X}"
    return out


def slot_names(im, vts, taken, log):
    """Layer 4b (phase 10, docs/42-slot-names.md): roles of virtual slots.

    symbols/slot-names.csv (vtable,slot,name,provenance,confidence,note) names a slot once, in
    the class that DEFINES it: `vtable` is the first vtable of its hierarchy chain
    (class-hierarchy.csv parents) that has the slot, `slot` the index (vtable + 8 + 4*slot,
    the NN of the structural names <Class>_vNN). Every function held at that slot by that
    vtable or a descendant becomes <Owner>_<name>, where Owner is the topmost vtable holding
    that function at that slot (the owner of ApplyHierarchy's structural name). Never over an
    entry of the previous layers (pso-gc, rules, logs), a name of analysis-names.csv or
    sdk-analysis-names.csv, nor a USER_DEFINED/IMPORTED Ghidra name; a function that also sits
    at a slot named differently, or not named, by this file (shared code) is left alone and
    counted as a conflict."""
    rows = read_csv(SYM / "slot-names.csv")
    if not rows:
        return []
    ident = hierarchy_ident()
    keep = set()
    for name in ("analysis-names.csv", "sdk-analysis-names.csv"):
        keep |= {int(r["address"], 16) for r in read_csv(SYM / name) or []}

    def width(v):
        return max([vts.n[v]] + [i + 1 for i in vts.ext.get(v, {})])

    def at(v, i):
        x = vts.slot(v, i) if i < vts.n[v] else vts.ext.get(v, {}).get(i)
        return x if x and 0x8C010000 <= x < 0x8C26C140 else None

    def definer(v, i):
        d = v
        for a in ancestors(vts, v):
            if a in vts.n and i < width(a):
                d = a
        return d

    names, inter, bad = {}, {}, Counter()
    for r in rows:
        v, i = int(r["vtable"], 16), int(r["slot"])
        if v not in vts.n or i >= width(v) or r["confidence"] == "speculative":
            bad["ligne ignoree (vtable inconnue, slot hors vtable ou speculative)"] += 1
            continue
        # phase 11 (docs/49): a row on a vtable below the definer names the slot in that
        # intermediate class, for the functions held there and below only
        (names if definer(v, i) == v else inter)[(v, i)] = r
    occ = defaultdict(set)                  # function -> {(definer, slot)}
    holders = defaultdict(set)              # (function, slot) -> vtables
    for v in sorted(vts.n):
        for i in range(width(v)):
            f = at(v, i)
            if f is not None:
                occ[f].add((definer(v, i), i))
                holders[(f, i)].add(v)

    def row_of(f, k):
        # phase 16 (docs/75 section 2): an intermediate row wins over the definer's row for the
        # functions held below it (TItem 28 `use` vs TItemWeapon 28 `attack`); a function held
        # both below an intermediate row and outside of it is a conflict (None).
        rows_at, outside = set(), False
        for h in holders[(f, k[1])]:
            a = next((a for a in [h] + ancestors(vts, h) if (a, k[1]) in inter), None)
            if a is None:
                outside = True
            else:
                rows_at.add(a)
        if not rows_at:
            return names.get(k)
        if outside or len({inter[(a, k[1])]["name"] for a in rows_at}) != 1:
            return None
        return inter[(min(rows_at), k[1])]

    by_slot, nimpls = defaultdict(list), {}
    for g in occ:
        for k in occ[g]:
            by_slot[k[1]].append((g, k))
    out, skipped, named_slots = [], Counter(), set()
    for f in sorted(occ):
        keys = sorted(occ[f])
        hits = [k for k in keys if row_of(f, k)]
        if not hits:
            continue
        if f in taken:
            skipped["deja nomme par une couche precedente"] += 1
            continue
        if f in keep:
            skipped["nom d'analysis-names.csv / sdk-analysis-names.csv"] += 1
            continue
        if im.source_of(f) in ("USER_DEFINED", "IMPORTED"):
            skipped["nom USER_DEFINED/IMPORTED"] += 1
            continue
        if len(hits) != len(keys) or len({row_of(f, k)["name"] for k in hits}) != 1:
            skipped["conflit (fonction partagee par plusieurs slots)"] += 1
            log(f"    conflit slot-names: {f:08X} aux slots "
                + " ".join(f"{d:08X}/{i}={row_of(f, (d, i))['name'] if row_of(f, (d, i)) else '?'}"
                           for d, i in keys))
            continue
        d, i = hits[0]
        r = row_of(f, (d, i))
        d = int(r["vtable"], 16)
        hs = set()
        for k in keys:
            hs |= holders[(f, k[1])]
        roots = sorted(h for h in hs if not any(p in hs for p in ancestors(vts, h)))
        owner = sorted(roots, key=lambda h: (width(h), h))[0]
        cls = ident.get(owner, f"vt{owner:08X}")
        if id(r) not in nimpls:
            nimpls[id(r)] = len({g for g, k in by_slot[i] if row_of(g, k) is r})
        nimpl = nimpls[id(r)]
        note = (f"slot {i} (+0x{8 + 4 * i:X}) de vtable {d:08X} ({ident.get(d, f'vt{d:08X}')}) "
                f"= {r['name']} (symbols/slot-names.csv; {nimpl} impl.): {r['note']}")
        out.append(dict(cls=cls, method=r["name"], addr=f, slot=i, size=None, ev=[], gc=None, cap=None,
                        prov=r["provenance"] or "slot-analysis", note=note, name=f"{cls}_{r['name']}",
                        layer="slot-analysis", confidence=r["confidence"], just=""))
        taken.add(f)
        named_slots.add((d, i))
    log(f"  slot-names.csv: {len(names)} slots (+{len(inter)} intermediaires), {len(named_slots)} appliques; "
        f"{len(out)} methodes; "
        f"ignores {dict(sorted((skipped + bad).items()))}")
    return out


def families(vts, root_vts):
    """Union-find of vtables sharing a function at the same slot index."""
    par = {v: v for v in vts.n}

    def find(x):
        while par[x] != x:
            par[x] = par[par[x]]
            x = par[x]
        return x
    occ = defaultdict(list)
    for v in sorted(vts.n):
        for i, f in enumerate(vts.slots(v)):
            occ[(i, f)].append(v)
    for lst in occ.values():
        for v in lst[1:]:
            par[find(v)] = find(lst[0])
    return {v for v in vts.n if find(v) == find(root_vts)}, occ


def ancestors(vts, v):
    out = []
    while v in vts.parent and vts.parent[v] not in out:
        v = vts.parent[v]
        out.append(v)
    return out


def propagate(im, vts, anchors, taken, log):
    fam, occ = families(vts, anchors["TObject"])
    anchor_rank = {anchors[k]: i for i, k in enumerate(
        ["TObject", "TSocket", "TTcpSocket", "TUdpSocket", "TMainTask", "TProtocol"]) if k in anchors}
    names = {v: k for k, v in anchors.items()}
    sock = {anchors[k] for k in ("TSocket", "TTcpSocket", "TUdpSocket", "TProtocol") if k in anchors}
    sock_fns = {(i, vts.slot(v, i)) for v in sock for i in TSOCK_SLOTS if i < vts.n[v]}
    out = []
    done = set(taken)
    for (i, f), holders in sorted(occ.items(), key=lambda kv: (kv[0][1], kv[0][0])):
        holders = [v for v in holders if v in fam]
        if not holders or f in done or not (0x8C010000 <= f < 0x8C26C140):
            continue
        if i < 5:
            meth = TOBJ_SLOTS[i]
        elif (i, f) in sock_fns:
            meth = TSOCK_SLOTS[i]
        else:
            continue
        # defining class: topmost holder
        if vts.has_hierarchy:
            roots = [v for v in holders if not any(p in holders for p in ancestors(vts, v))]
        else:
            roots = holders
        owner = sorted(roots, key=lambda v: (anchor_rank.get(v, 99), vts.n[v], 0 if vts.label[v] else 1, v))[0]
        cls = names.get(owner) or vts.label[owner] or f"vt{owner:08X}"
        cls_conf = "certain" if owner in names else vts.label_conf.get(owner, "certain")
        others = sorted(set(holders) - {owner})
        slots_here = {j for (j, g) in occ if g == f}
        note = f"slot {i} de vtable {owner:08X}"
        if others:
            note += f" (+{len(others)} vtables filles qui en heritent)"
        if len(slots_here) > 1:
            note += f" CONFLIT: aussi aux slots {sorted(slots_here - {i})}"
        conf = "probable"
        just = f"position: slot {i} ({meth}) dans la famille de TObject ({len(fam)} vtables)"
        if meth == "dtor":
            lits = im.features(f).lits
            if owner in lits and (0x8C122B3C in im.features(f).calls or any(
                    vts.slot(v, 0) in im.features(f).calls for v in fam if v != owner)):
                conf = "certain"
                just += "; installe sa vtable + appelle heap_free ou le destructeur parent"
        if len(slots_here) > 1:
            conf = "speculative"
        if CONF_RANK[cls_conf] < CONF_RANK[conf]:
            conf = cls_conf
            just += f"; nom de classe {vts.label_src.get(owner)} {cls_conf}"
        out.append(dict(cls=cls, method=meth, addr=f, slot=i, size=None, ev=[], gc=None, cap=None,
                        prov="pso-gc", note=note, name=f"{cls}_{meth}", layer="propagation",
                        confidence=conf, just=just))
        done.add(f)
    log(f"  propagation: famille TObject = {len(fam)} vtables; {len(out)} methodes")
    return out


def uniquify(im, entries):
    """Duplicate names get an _<ADDR> suffix, except on the function that already bears
    the name (and the first by address otherwise). Existing names elsewhere in the
    program (not produced here) are also avoided."""
    by_name = defaultdict(list)
    for e in entries:
        by_name[e["name"]].append(e)
    existing = defaultdict(set)
    for a, r in im.funcs.items():
        existing[r["name"]].add(a)
    mine = {e["addr"] for e in entries}
    for name, lst in by_name.items():
        lst.sort(key=lambda e: (0 if im.name_of(e["addr"]) == name else 1, e["addr"]))
        foreign = existing.get(name, set()) - mine
        for k, e in enumerate(lst):
            if k > 0 or foreign:
                e["note"] += " (nom deja pris: suffixe adresse)"
                e["name"] = f"{name}_{e['addr']:08X}"


def clean(s):
    return s.replace(",", ";").replace("\n", " ")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--gc-root", default=str(ROOT / "tools" / "external" / "pso-gc"))
    ap.add_argument("--out", default=str(SYM / "method-names.csv"))
    ap.add_argument("--report", action="store_true", help="print the markdown tables used by docs/06")
    ap.add_argument("--sample", type=int, default=0)
    ap.add_argument("--seed", type=int, default=2026)
    ap.add_argument("--quiet", action="store_true")
    ap.add_argument("--no-hierarchy", action="store_true",
                    help="ignore symbols/class-hierarchy.csv (phase-1 class names only)")
    args = ap.parse_args()
    log = (lambda *a: None) if args.quiet else print

    global GC, GC_DISPATCH, DISPATCH
    GC = parse_gc(Path(args.gc_root))
    GC_DISPATCH = parse_gc_dispatch(Path(args.gc_root))
    im = Image()
    vts = Vtables(im, use_hierarchy=not args.no_hierarchy)
    log(f"class-hierarchy.csv: {'utilise' if vts.has_hierarchy else 'absent ou ignore'}")
    log("Ancres de classes:")
    anchors, _ = find_anchors(im, vts, log)
    hc = [r for r in R if r["method"] == "handle_command"][0]["at"][1]
    DISPATCH[:], pmf, cmd = read_dispatch(im, hc)
    log(f"Table de dispatch TProtocol: {len(DISPATCH)} entrees (PMF {pmf:08X}, commandes {cmd:08X}); "
        f"pso-gc: {len(GC_DISPATCH)} entrees")
    entries = build(im, vts, anchors, log)
    uniquify(im, entries)
    entries.sort(key=lambda e: e["addr"])

    import proofs_lib  # entries confirmed by a byte-identical recompilation become `certain`
    proofs = proofs_lib.load("symbols/method-names.csv")
    with open(args.out, "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["address", "name", "class", "slot", "provenance", "confidence", "note"])
        for e in entries:
            note = e["note"]
            if e.get("gc"):
                note = f"pso-gc {e['gc']}; " + note if note else f"pso-gc {e['gc']}"
            if e.get("just"):
                note = f"{note} [{e['just']}]" if note else f"[{e['just']}]"
            conf, note = proofs_lib.upgrade(proofs, e["addr"], e["confidence"], clean(note.strip("; ")))
            w.writerow([f"{e['addr']:08X}", e["name"], e["cls"], "-" if e["slot"] is None else e["slot"],
                        e["prov"], conf, note])
    log(f"{len(entries)} entrees ecrites dans {args.out}")
    stats(im, entries, log)
    if args.report:
        report(im, entries, anchors)
    if args.sample:
        sample(entries, args.sample, args.seed)


def classify(im, e):
    old = im.name_of(e["addr"])
    src = im.source_of(e["addr"])
    if e["confidence"] == "speculative":
        return "speculative (commentaire seulement)"
    if src in ("USER_DEFINED", "IMPORTED"):
        return "nom USER_DEFINED conserve (commentaire)"
    if old is None:
        return "fonction a creer"
    if old == e["name"]:
        return "deja ce nom"
    old_struct = STRUCTURAL.search(old) is not None
    new_struct = STRUCTURAL.search(e["name"]) is not None
    if src == "DEFAULT":
        return "FUN_ -> semantique" if not new_struct else "FUN_ -> methode de classe anonyme"
    if old_struct and not new_struct:
        return "structurel -> semantique"
    if old_struct and new_struct:
        return "structurel -> methode de classe anonyme (vtXXXX_methode)"
    return "semantique -> semantique (renommage)"


def stats(im, entries, log):
    log("\nPar confiance:", dict(sorted(Counter(e["confidence"] for e in entries).items())))
    log("Par provenance:", dict(sorted(Counter(e["prov"] for e in entries).items())))
    log("Par couche:", dict(sorted(Counter(e["layer"] for e in entries).items())))
    c = Counter(classify(im, e) for e in entries)
    log("Effet attendu dans Ghidra (nom actuel d'apres symbols/functions.csv):")
    for k, v in sorted(c.items(), key=lambda kv: -kv[1]):
        log(f"  {v:5}  {k}")
    gain = c["structurel -> semantique"] + c["FUN_ -> semantique"]
    log(f"Gain de noms semantiques (critere de tools/coverage.py): {gain}")


def report(im, entries, anchors):
    found = defaultdict(list)
    for e in entries:
        if e.get("gc"):
            found[e["gc"]].append(e)
    print("\n### Table de reference pso-gc (generee)\n")
    print("Colonnes: `ordre` = rang parmi les virtuelles declarees dans la classe (en-tete pso-gc);"
          " `type` = V virtuelle, pure, inline.\n")
    print("| Classe | ordre | Methode pso-gc (nb param.) | type | Equivalent DC | Confiance |")
    print("|---|---|---|---|---|---|")
    unmatched = []
    for cls in GC_CLASSES:
        vi = 0
        for m in GC.get(cls, []):
            k = gc_key(cls, m["name"], m["n"])
            flag = "pure" if m["pure"] else ("V" if m["virtual"] else ("inline" if m["inline"] else ""))
            slot = ""
            if m["virtual"]:
                slot = str(vi)
                vi += 1
            hits = found.get(k, [])
            if hits:
                dc = "<br>".join(f"`{e['addr']:08X}` {e['name']}" for e in hits)
                conf = "/".join(sorted({e["confidence"] for e in hits}))
            else:
                why = ("inline", "") if m["inline"] else ("pure", "") if m["pure"] else UNMATCHED_WHY.get(
                    k, ("absent", ""))
                dc = f"non retrouvee ({why[0]})"
                conf = "-"
                unmatched.append((k, why))
            print(f"| {cls} | {slot} | `{m['name']}`({m['n']}) | {flag} | {dc} | {conf} |")
    print("\n### Methodes pso-gc non retrouvees (generee)\n")
    print("| Methode | Raison | Detail |")
    print("|---|---|---|")
    for k, (why, det) in unmatched:
        print(f"| `{k}` | {UNMATCHED[why]} | {det} |")
    print(f"\n{len(unmatched)} methodes non retrouvees, "
          f"{sum(1 for k in found)} methodes pso-gc reliees a du code DC.")
    print("\n### Entrees par regle et journal (hors propagation)\n")
    print("| Adresse | Nom | Couche | Confiance | Justification |")
    print("|---|---|---|---|---|")
    for e in entries:
        if e["layer"] != "propagation":
            print(f"| `{e['addr']:08X}` | {e['name']} | {e['layer']} | {e['confidence']} | {clean(e['just'])} |")


def sample(entries, n, seed):
    pool = [e for e in entries if e["confidence"] != "speculative"]
    pick = sorted(random.Random(seed).sample(pool, min(n, len(pool))), key=lambda e: e["addr"])
    print(f"\nEchantillon --sample {n} --seed {seed} (parmi {len(pool)} noms applicables):")
    for e in pick:
        print(f"  {e['addr']:08X} {e['name']:40} {e['confidence']:9} {e['layer']:11} {e['note']} [{e['just']}]")


if __name__ == "__main__":
    main()
