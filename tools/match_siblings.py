#!/usr/bin/env python3
"""Families of functions whose code has the same shape as a proved representative (phase 12,
chantier US1, docs/52-units-5.md). Complements tools/match_candidates.py --emit-families.

A kind names a representative already proved in tests/mwshc (relocations checked) and gives a
source template. The members are the game functions of the same size whose instructions are
equal to the representative's once the 8-bit immediates (mov #imm, add #imm, cmp/eq #imm,
and/or/tst #imm) are masked; their literal pool may differ. Each member is written from the
template with:
  {fn}      <kind>_<address>: the function, named after its kind and address (independent of
            the export; one name space per kind, so that two kinds may declare the same callee
            with different prototypes)
  {a}       its address (8 hex digits)
  {pN}      pool word N (8 hex digits), {vN} its value (int)
  {FN}      <kind>_<pool word N>  (a callee), {GN} g_<pool word N> (a global), {CN} vt<pool word N>
            (a class named after its vtable), {DN} dt<pool word N> (a class named after its
            destructor), {KN} ct<pool word N> (a class named after its constructor)
  {iN}      the N-th masked immediate, signed
Every pool word that is an address is checked by "// @sym" in the template (relocations
verified, not masked); constants of the pool (sizes, offsets) are written in the source and
compared as code. "require" filters the members (a pool word or an immediate must have a given
value, e.g. the same callee as the representative).

Members already tagged by another proof source are left out. Declarations are emitted once;
a member whose declaration would conflict with another one (same first line, other text) is
left out.

Usage: python3 tools/match_siblings.py FILE [--kinds K1,K2] [--list]
"""

import re
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import match_candidates as mc  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


def tobject_class(name, parent="TObject", body=""):
    return f"class {name} : public {parent} {{\npublic:\n{body}}};"


# kind: dict(rep=address, compiler=None|"r3ide", require={...}, decls=[templates], body=template,
#            desc=text)
KINDS = {
    "tail6": dict(
        rep=0x8C011E9C, desc="appel terminal sans toucher aux arguments (mov.l lit,r0 ; jmp @r0 ; nop)",
        decls=["extern \"C\" void {F0}(void);\n// @sym {p0} {F0}"],
        body="extern \"C\" void {fn}(void) {{\n    {F0}();\n}}"),
    "clr8": dict(
        rep=0x8C0DE788, desc="remise a zero d'une globale (mov.l lit,r1 ; mov #0,r2 ; rts ; mov.l r2,@r1)",
        decls=["extern long {G0};\n// @sym {p0} {G0}"],
        body="extern \"C\" void {fn}(void) {{\n    {G0} = {i0};\n}}"),
    "render82": dict(
        rep=0x8C1077F8, desc="rendu d'un objet de carte : test de visibilite (slot +0x34 avec deux flottants), "
        "njPushMatrixEx, njTranslateEx(pos), njRotateY(0, angle), njSetTexture, dessin de l'objet, njPopMatrixEx",
        check="v0 == v1 + 4",
        decls=["class MapObjR : public TObject {{\npublic:\n    virtual void v04();\n    virtual void v05();\n"
               "    virtual void v06();\n    virtual void v07();\n    virtual void v08();\n    virtual void v09();\n"
               "    virtual void v10();\n    virtual long is_in_view(float dist, float radius);   // +0x34\n"
               "    char _pad_0020[0x28 - 0x20];\n    void *texlist;                   // +0x28\n"
               "    char _pad_002C[0x38 - 0x2C];\n    void *model;                     // +0x38\n"
               "    float pos[3];                    // +0x3C\n    char _pad_0048[0x64 - 0x48];\n"
               "    long angle_y;                    // +0x64\n}};",
               "extern \"C\" void {F2}(void);\n// @sym {p2} {F2}",
               "extern \"C\" void {F3}(float *v);\n// @sym {p3} {F3}",
               "extern \"C\" void {F4}(void *m, long angle);\n// @sym {p4} {F4}",
               "extern \"C\" void {F5}(void *texlist);\n// @sym {p5} {F5}",
               "extern \"C\" void {F6}(void *object);\n// @sym {p6} {F6}",
               "extern \"C\" void {F7}(void);\n// @sym {p7} {F7}",
               "class R_{a} : public MapObjR {{\npublic:\n    char _pad_0068[0x{v1:X} - 0x68];\n    float dist;\n"
               "    float radius;\n    void render();\n}};"],
        mangled="render__10R_{a}",
        body="void R_{a}::render() {{\n    if (is_in_view(dist, radius)) {{\n        {F2}();\n        {F3}(pos);\n"
             "        {F4}(0, angle_y);\n        {F5}(texlist);\n        {F6}(model);\n        {F7}();\n    }}\n}}"),
    "dtor74": dict(
        rep=0x8C186338, desc="destructeur qui detruit (drapeau 1) et oublie une tache, puis destructeur du parent",
        require={"p3": 0x8C4EA2E0, "p4": 0x8C122B3C, "i0": 0, "i1": 1, "i2": 0},
        decls=["class {D2} : public TObject {{\npublic:\n    virtual ~{D2}();\n}};\n// @sym {p2} {D2}::__dt",
               "class {C0} : public {D2} {{\npublic:\n    virtual ~{C0}();\n    char _pad_0020[0x{v1:X} - 0x20];\n"
               "    TObject *task;\n}};\n// @sym {p0} __vt__10{C0}"],
        mangled="__dt__10{C0}",
        body="{C0}::~{C0}() {{\n    if (task) {{\n        task->m_flags |= 1;\n        task = 0;\n    }}\n}}"),
    "dtor64w": dict(
        rep=0x8C259614, desc="destructeur de fenetre qui detruit son selecteur (delete, destructeur non virtuel), "
        "puis destructeur du parent",
        require={"p3": 0x8C4EA2E0, "p4": 0x8C122B3C, "i1": 1, "i2": 0},
        decls=["class {D2} : public TObject {{\npublic:\n    virtual ~{D2}();\n}};\n// @sym {p2} {D2}::__dt",
               "class {D1} {{\npublic:\n    char _pad_0000[8];\n    ~{D1}();\n}};\n// @sym {p1} {D1}::__dt",
               "class {C0} : public {D2} {{\npublic:\n    virtual ~{C0}();\n    char _pad_0020[{i0} - 0x20];\n"
               "    {D1} *selector;\n}};\n// @sym {p0} __vt__10{C0}"],
        mangled="__dt__10{C0}",
        body="{C0}::~{C0}() {{\n    delete selector;\n}}"),
    "create58": dict(
        rep=0x8C221518, desc="creation : new C(a, b, c), taille en immediat",
        require={"p0": 0x8C4EA2E0, "p1": 0x8C122AC8},
        decls=["class {K2} : public TObject {{\npublic:\n    {K2}(void *a, void *b, void *c);\n"
               "    char _pad_0020[{i0} - 0x20];\n}};\n// @sym {p2} {K2}::__ct"],
        body="extern \"C\" {K2} *{fn}(void *a, void *b, void *c) {{\n    return new {K2}(a, b, c);\n}}"),
    "dtor56x": dict(
        rep=0x8C03C798, desc="destructeur qui appelle une fonction avec this (spheres de collision, liste...), "
        "puis destructeur du parent",
        require={"p3": 0x8C4EA2E0, "p4": 0x8C122B3C, "i0": 0},
        decls=["class {D2} : public TObject {{\npublic:\n    virtual ~{D2}();\n}};\n// @sym {p2} {D2}::__dt",
               "extern \"C\" void {F1}(void *o);\n// @sym {p1} {F1}",
               "class {C0} : public {D2} {{\npublic:\n    virtual ~{C0}();\n}};\n// @sym {p0} __vt__10{C0}"],
        mangled="__dt__10{C0}",
        body="{C0}::~{C0}() {{\n    {F1}(this);\n}}"),
    "dtor46r": dict(
        rep=0x8C11AC54, desc="destructeur vide d'une classe racine a vptr en +4 (delete = free9 8C011ED8)",
        require={"p2": 0x8C011ED8, "i0": 0},
        decls=["extern \"C\" void {F2}(void *p);\n// @sym {p2} {F2}",
               "class {D1} {{\npublic:\n    long f_0000;\n    virtual ~{D1}();\n"
               "    void operator delete(void *p) {{ {F2}(p); }}\n}};\n// @sym {p1} {D1}::__dt",
               "class {C0} : public {D1} {{\npublic:\n    virtual ~{C0}();\n}};\n// @sym {p0} __vt__10{C0}"],
        mangled="__dt__10{C0}",
        body="{C0}::~{C0}() {{}}"),
    "run24": dict(
        rep=0x8C0BA0AC, desc="deux appels successifs avec le meme premier argument",
        decls=["extern \"C\" void {F0}(void *o);\n// @sym {p0} {F0}",
               "extern \"C\" void {F1}(void *o);\n// @sym {p1} {F1}"],
        body="extern \"C\" void {fn}(void *o) {{\n    {F0}(o);\n    {F1}(o);\n}}"),
    "ctor34": dict(
        rep=0x8C106930, desc="constructeur nu : constructeur du parent, vtable, nom, taille en immediat",
        decls=["class {K0} : public TObject {{\npublic:\n    {K0}(TObject *parent);\n}};\n// @sym {p0} {K0}::__ct",
               "extern const char *{G2};\n// @sym {p2} {G2}",
               "class {C1} : public {K0} {{\npublic:\n    {C1}(TObject *parent);\n    virtual ~{C1}();\n"
               "    char _pad_0020[{i0} - 0x20];\n}};\n// @sym {p1} __vt__10{C1}"],
        mangled="__ct__10{C1}",
        body="{C1}::{C1}(TObject *parent) : {K0}(parent) {{\n    m_name = {G2};\n    m_size = sizeof({C1});\n}}"),
    "dtor72": dict(
        rep=0x8C1AB928, desc="destructeur qui confie une tache a une fonction de destruction puis l'oublie, "
        "puis destructeur du parent",
        require={"p4": 0x8C4EA2E0, "p5": 0x8C122B3C, "i0": 0, "i1": 0},
        decls=["class {D3} : public TObject {{\npublic:\n    virtual ~{D3}();\n}};\n// @sym {p3} {D3}::__dt",
               "extern \"C\" void {F2}(void *o);\n// @sym {p2} {F2}",
               "class {C0} : public {D3} {{\npublic:\n    virtual ~{C0}();\n    char _pad_0020[0x{v1:X} - 0x20];\n"
               "    TObject *task;\n}};\n// @sym {p0} __vt__10{C0}"],
        mangled="__dt__10{C0}",
        body="{C0}::~{C0}() {{\n    if (task) {{\n        {F2}(task);\n        task = 0;\n    }}\n}}"),
    "create50": dict(
        rep=0x8C21B348, desc="creation : new C(a, b), taille en immediat",
        require={"p0": 0x8C4EA2E0, "p1": 0x8C122AC8},
        decls=["class {K2} : public TObject {{\npublic:\n    {K2}(void *a, void *b);\n"
               "    char _pad_0020[{i0} - 0x20];\n}};\n// @sym {p2} {K2}::__ct"],
        body="extern \"C\" {K2} *{fn}(void *a, void *b) {{\n    return new {K2}(a, b);\n}}"),
    "retk": dict(
        rep=0x8C010510, desc="fonction qui rend une constante (rts ; mov #k,r0)",
        decls=[],
        body="extern \"C\" long {fn}(void) {{\n    return {i0};\n}}"),
    "tailk6": dict(
        rep=0x8C03D1E0, desc="appel terminal avec une constante en premier argument (mov #k,r4 dans le delai)",
        decls=["extern \"C\" void {F0}(long k);\n// @sym {p0} {F0}"],
        body="extern \"C\" void {fn}(void) {{\n    {F0}({i0});\n}}"),
    "two20": dict(
        rep=0x8C04C630, desc="deux appels sans argument",
        decls=["extern \"C\" void {F0}(void);\n// @sym {p0} {F0}",
               "extern \"C\" void {F1}(void);\n// @sym {p1} {F1}"],
        body="extern \"C\" void {fn}(void) {{\n    {F0}();\n    {F1}();\n}}"),
    "create42": dict(
        rep=0x8C096800, desc="creation : new C(parent), taille en immediat",
        require={"p0": 0x8C4EA2E0, "p1": 0x8C122AC8},
        decls=["class {K2} : public TObject {{\npublic:\n    {K2}(void *a);\n"
               "    char _pad_0020[{i0} - 0x20];\n}};\n// @sym {p2} {K2}::__ct"],
        body="extern \"C\" {K2} *{fn}(void *a) {{\n    return new {K2}(a);\n}}"),
    "winrender52": dict(
        rep=0x8C218504, desc="rendu d'une fenetre : etat (slot +0x1C), trois appels avec this, l'etat et les parties +0x2C",
        require={"i0": 44},
        decls=["class WinB : public TObject {{\npublic:\n    virtual void v04();\n    virtual long v05();   // +0x1C\n    char _pad_0020[0x2C - 0x20];\n    char parts[4];        // +0x2C\n}};",
               "extern \"C\" void {F0}(void *w);\n// @sym {p0} {F0}",
               "extern \"C\" void {F1}(void *w, long s);\n// @sym {p1} {F1}",
               "extern \"C\" void {F2}(void *w, void *parts, long s);\n// @sym {p2} {F2}",
               "class W_{a} : public WinB {{\npublic:\n    void render();\n}};"],
        mangled="render__10W_{a}",
        body="void W_{a}::render() {{\n    long s = v05();\n    {F0}(this);\n    {F1}(this, s);\n    {F2}(this, parts, s);\n}}"),
    "winrender46": dict(
        rep=0x8C1BD558, desc="rendu d'une fenetre : etat (slot +0x1C), un appel avec this et l'etat, rendu des parties +0x2C",
        require={"i0": 44},
        decls=["class WinB : public TObject {{\npublic:\n    virtual void v04();\n    virtual long v05();   // +0x1C\n    char _pad_0020[0x2C - 0x20];\n    char parts[4];        // +0x2C\n}};",
               "extern \"C\" void {F0}(void *w, long s);\n// @sym {p0} {F0}",
               "extern \"C\" void {F1}(void *w, void *parts, long s);\n// @sym {p1} {F1}",
               "class W_{a} : public WinB {{\npublic:\n    void render();\n}};"],
        mangled="render__10W_{a}",
        body="void W_{a}::render() {{\n    long st = v05();\n    {F0}(this, st);\n    {F1}(this, parts, st);\n}}"),
    "winrun34": dict(
        rep=0x8C1A68D8, desc="run_task d'une fenetre : deux appels avec this, puis les parties +0x2C",
        require={"i0": 44},
        decls=["class WinB : public TObject {{\npublic:\n    virtual void v04();\n    virtual long v05();   // +0x1C\n    char _pad_0020[0x2C - 0x20];\n    char parts[4];        // +0x2C\n}};",
               "extern \"C\" void {F0}(void *w);\n// @sym {p0} {F0}",
               "extern \"C\" void {F1}(void *w);\n// @sym {p1} {F1}",
               "extern \"C\" void {F2}(void *w, void *parts);\n// @sym {p2} {F2}",
               "class W_{a} : public WinB {{\npublic:\n    void run_task();\n}};"],
        mangled="run_task__10W_{a}",
        body="void W_{a}::run_task() {{\n    {F0}(this);\n    {F1}(this);\n    {F2}(this, parts);\n}}"),
    "debug56": dict(
        rep=0x8C188734, desc="dessin de debogage d'une zone : test de visibilite (slot +0x34, 200, 10), puis "
        "dessin d'un cercle de couleur globale, de rayon 2 * champ",
        decls=["class DbgB : public TObject {{\npublic:\n    virtual void v04();\n    virtual void v05();\n"
               "    virtual void v06();\n    virtual void v07();\n    virtual void v08();\n    virtual void v09();\n"
               "    virtual void v10();\n    virtual long is_in_view(float a, float b);   // +0x34\n"
               "    char _pad_0020[0x3C - 0x20];\n    float pos[3];                    // +0x3C\n}};",
               "extern \"C\" void {F2}(float *pos, void *color, float r);\n// @sym {p2} {F2}",
               "extern float {G1}[];\n// @sym {p1} {G1}",
               "class D_{a} : public DbgB {{\npublic:\n    char _pad_0048[0x{v0:X} - 0x48];\n    float radius;\n"
               "    void draw_debug();\n}};"],
        mangled="draw_debug__10D_{a}",
        body="void D_{a}::draw_debug() {{\n    if (is_in_view(200.0f, 10.0f)) {{\n        {F2}(pos, {G1}, radius * 2.0f);\n    }}\n}}"),
    "create60h": dict(
        rep=0x8C08B89C, desc="creation : new C(a, b, c), taille dans le pool, tas de la classe (obj_heap ou alt_heap)",
        require={"p2": 0x8C122AC8},
        decls=["extern THeap *{G0};\n// @sym {p0} {G0}",
               "class {K3} : public TObject {{\npublic:\n    void *operator new(unsigned long s) {{ return {G0}->heap_alloc(s); }}\n"
               "    {K3}(void *a, void *b, void *c);\n    char _pad_0020[0x{v1:X} - 0x20];\n}};\n// @sym {p3} {K3}::__ct"],
        body="extern \"C\" {K3} *{fn}(void *a, void *b, void *c) {{\n    return new {K3}(a, b, c);\n}}"),
    "shoot86": dict(
        rep=0x8C1C666C, desc="creation d'un tir : si f != 0, a non nul et tl_06 non nul, new C(a, b, c, f)",
        require={"p0": 0x8C45C99C, "p1": 0x8C4EA2E0, "p2": 0x8C122AC8, "i0": 0},
        decls=["extern TObject *tl_06;\n// @sym 8C45C99C tl_06",
               "class {K3} : public TObject {{\npublic:\n    {K3}(void *a, void *b, void *c, float f);\n"
               "    char _pad_0020[{i1} - 0x20];\n}};\n// @sym {p3} {K3}::__ct"],
        body="extern \"C\" {K3} *{fn}(void *a, void *b, void *c, float f) {{\n    {K3} *p = 0;\n"
             "    if (f != 0.0f && a && tl_06)\n        p = new {K3}(a, b, c, f);\n    return p;\n}}"),
    "shoot72": dict(
        rep=0x8C254360, desc="creation d'un tir : si a non nul, new C(a, b, c, f)",
        require={"p0": 0x8C4EA2E0, "p1": 0x8C122AC8, "i0": 0},
        decls=["class {K2} : public TObject {{\npublic:\n    {K2}(void *a, void *b, void *c, float f);\n"
               "    char _pad_0020[{i1} - 0x20];\n}};\n// @sym {p2} {K2}::__ct"],
        body="extern \"C\" {K2} *{fn}(void *a, void *b, void *c, float f) {{\n    {K2} *p = 0;\n"
             "    if (a)\n        p = new {K2}(a, b, c, f);\n    return p;\n}}"),
    "dtor84w2": dict(
        rep=0x8C198D40, desc="destructeur qui ferme et oublie deux fenetres (+0x24 puis +0x20), parent TObject",
        require={"p1": 0x8C0DCB58, "p2": 0x8C03311C, "p3": 0x8C4EA2E0, "p4": 0x8C122B3C},
        decls=["extern \"C\" void TWindowBase_close_and_destroy(void *w);\n// @sym 8C0DCB58 TWindowBase_close_and_destroy",
               "class {C0} : public TObject {{\npublic:\n    virtual ~{C0}();\n    TObject *message;   // +0x20\n"
               "    TObject *menu;      // +0x24\n}};\n// @sym {p0} __vt__10{C0}"],
        mangled="__dt__10{C0}",
        body="{C0}::~{C0}() {{\n    if (menu) {{\n        TWindowBase_close_and_destroy(menu);\n        menu = 0;\n    }}\n"
             "    if (message) {{\n        TWindowBase_close_and_destroy(message);\n        message = 0;\n    }}\n}}"),
    "dtor74c": dict(
        rep=0x8C191D88, desc="destructeur qui confie un objet a une fonction (fermeture, liberation) puis l'oublie, parent TObject",
        require={"p2": 0x8C03311C, "p3": 0x8C4EA2E0, "p4": 0x8C122B3C},
        check="i0 == i1",
        decls=["extern \"C\" void {F1}(void *o);\n// @sym {p1} {F1}",
               "class {C0} : public TObject {{\npublic:\n    virtual ~{C0}();\n    char _pad_0020[{i0} - 0x20];\n"
               "    void *obj;\n}};\n// @sym {p0} __vt__10{C0}"],
        mangled="__dt__10{C0}",
        body="{C0}::~{C0}() {{\n    if (obj) {{\n        {F1}(obj);\n        obj = 0;\n    }}\n}}"),
    "dtor68c": dict(
        rep=0x8C26A520, desc="destructeur qui detruit (drapeau 1) et oublie l'objet +0x28, parent TObject",
        require={"p1": 0x8C03311C, "p2": 0x8C4EA2E0, "p3": 0x8C122B3C, "i0": 0, "i1": 1, "i2": 0},
        decls=["class {C0} : public TObject {{\npublic:\n    virtual ~{C0}();\n    char _pad_0020[0x28 - 0x20];\n"
               "    TObject *child;   // +0x28\n}};\n// @sym {p0} __vt__10{C0}"],
        mangled="__dt__10{C0}",
        body="{C0}::~{C0}() {{\n    if (child) {{\n        child->m_flags |= 1;\n        child = 0;\n    }}\n}}"),
}


def rom():
    return (ROOT / "build" / "baserom.bin").read_bytes()


MASK_HI = (0xE, 0x7)
MASK_OP = (0x8800, 0xC900, 0xCB00, 0xC800)


def shape(img, a, size):
    sk, imms = [], []
    for pc in range(a, a + size, 2):
        op, = struct.unpack_from("<H", img, pc - 0x8C000000)
        if op >> 12 in MASK_HI or (op & 0xFF00) in MASK_OP:
            v = op & 0xFF
            imms.append(v - 256 if v > 127 else v)
            op &= 0xFF00
        sk.append(op)
    return tuple(sk), imms


def tagged_addresses(target):
    out = set()
    base = ROOT / "tests" / "mwshc"
    for p in sorted(base.rglob("*.c*")):
        if "include" in p.relative_to(base).parts or p.resolve() == target:
            continue
        t = p.read_text()
        if "@expect-fail" in t:
            continue
        out |= {int(m.group(1), 16) for m in re.finditer(r"//\s*@addr\s+([0-9A-Fa-f]{8})", t)}
    return out


def members(img, kind, game, skip):
    k = KINDS[kind]
    rep = k["rep"]
    size = dict((a, s) for a, s, _n, _src in game)[rep]
    sk, _ = shape(img, rep, size)
    out = []
    for a, s, _n, _src in game:
        if s != size or a in skip:
            continue
        sk2, imms = shape(img, a, s)
        if sk2 != sk:
            continue
        pool = [v for _l, v in mc.literal_pool(img, a, s)]
        ok = True
        for key, val in k.get("require", {}).items():
            idx = int(key[1:])
            have = pool[idx] if key[0] == "p" else imms[idx]
            if have != val:
                ok = False
        if ok and "check" in k:
            ok = bool(eval(k["check"], {}, fields(a, pool, imms, kind)))
        if ok:
            out.append((a, pool, imms))
    return out


def fields(a, pool, imms, kind=""):
    f = {"fn": f"{kind}_{a:08X}", "a": f"{a:08X}"}
    for i, v in enumerate(pool):
        f[f"p{i}"] = f"{v:08X}"
        f[f"v{i}"] = v
        f[f"F{i}"] = f"{kind}_{v:08X}"
        f[f"G{i}"] = f"g_{v:08X}"
        f[f"C{i}"] = f"vt{v:08X}"
        f[f"D{i}"] = f"dt{v:08X}"
        f[f"K{i}"] = f"ct{v:08X}"
    for i, v in enumerate(imms):
        f[f"i{i}"] = v
    return f


def emit(path, kinds):
    img = rom()
    game = mc.game_functions()
    target = Path(path).resolve()
    skip = tagged_addresses(target)
    decls, seen, defs, count = [], {}, [], {}
    compilers = {KINDS[k].get("compiler") for k in kinds}
    if len(compilers) > 1:
        raise SystemExit("match_siblings: kinds of different compilers in one file")
    for kind in kinds:
        k = KINDS[kind]
        count[kind] = 0
        for a, pool, imms in members(img, kind, game, skip):
            f = fields(a, pool, imms, kind)
            try:
                ds = [d.format(**f) for d in k["decls"]]
                body = k["body"].format(**f)
            except (KeyError, IndexError, ValueError) as e:
                print(f"match_siblings: {kind} {a:08X}: template error {e!r}", file=sys.stderr)
                continue
            if any(seen.get(d.split("\n")[0], d) != d for d in ds):
                continue
            for d in ds:
                if d.split("\n")[0] not in seen:
                    seen[d.split("\n")[0]] = d
                    decls.append(d)
            mangled = k.get("mangled", "_{fn}").format(**f)
            defs.append(f"// @addr {a:08X} {mangled}\n{body}")
            count[kind] += 1
    comp = compilers.pop()
    head = [
        "// @hypothesis Familles de fonctions de meme forme qu'un representant prouve (phase 12,",
        "//   docs/52-units-5.md) : instructions egales a celles du representant, immediats 8 bits et literal",
        "//   pool exceptes ; chaque adresse du pool est verifiee par @sym, chaque constante est compilee.",
    ] + [f"//   {kk} ({count[kk]} fonctions, representant {KINDS[kk]['rep']:08X}) : {KINDS[kk]['desc']}."
         for kk in kinds] + [
        "// @confirms symbols/functions.csv families",
        "// @flags -O4 -cw_inline noauto",
        "//   (les membres s'appellent parfois entre eux : sans noauto, un appel terminal vers un autre membre",
        "//   serait inline, docs/45 P3.9)",
    ] + ([f"// @compiler {comp}"] if comp else []) + [
        "//",
        f"// GENERE par python3 tools/match_siblings.py {Path(path).as_posix()} --kinds {','.join(kinds)} :",
        "// ne pas modifier a la main. Fonctions nommees d'apres leur adresse.",
        '#include "include/tobject.h"',
        "",
    ]
    Path(path).write_text("\n".join(head + decls + [""] + defs) + "\n")
    print(" ".join(f"{kk}:{count[kk]}" for kk in kinds), "->", path)


def main():
    args = sys.argv[1:]
    if "--list" in args:
        img = rom()
        game = mc.game_functions()
        skip = tagged_addresses(Path("/nonexistent"))
        for kind in KINDS:
            m = members(img, kind, game, skip)
            print(f"{kind:12} {len(m):4} {sum(s for a, s, _n, _x in game if a in {x[0] for x in m})} bytes")
        return 0
    path = args[0]
    kinds = args[args.index("--kinds") + 1].split(",") if "--kinds" in args else list(KINDS)
    emit(path, kinds)
    return 0


if __name__ == "__main__":
    sys.exit(main())
