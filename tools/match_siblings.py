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
  {iN}      the N-th masked immediate, signed ({nN}: its opposite, phase 14)
Every pool word that is an address is checked by "// @sym" in the template (relocations
verified, not masked); constants of the pool (sizes, offsets) are written in the source and
compared as code; "check" is a Python expression on the fields (phase 14: h16(address) reads a halfword
of the image, e.g. a local array copied from .rodata whose relocation is masked). "require" filters the members (a pool word or an immediate must have a given
value, e.g. the same callee as the representative).

Members already tagged by another proof source are left out. Declarations are emitted once;
a member whose declaration would conflict with another one (same first line, other text) is
left out.

Phase 13 (docs/57-units-6.md): kinds marked phase=13 have their representative written by hand in
tests/mwshc/families_p13_reps.cpp; without --kinds, a file named families_p13* receives the phase 13
kinds and any other file the phase 12 kinds.

Phase 14 (docs/64-units-7.md): kinds marked phase=14, representatives in
tests/mwshc/families_p14_reps.cpp, default kinds of a file named families_p14*. A template may use
{XN} (pool word N read as a float, written as an exact C literal) and {MN} (the N-th word addressed by
a mova, in order of first use, as an exact float literal: constants loaded by mova ; fmov @r0,frN).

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
    # Phase 13 (docs/57): representatives written by hand in tests/mwshc/families_p13_reps.cpp
    "shopcnt94": dict(
        phase=13,
        rep=0x8C18FA78, desc="quantite selon le niveau : cinq tranches [a, b], puis [c, +inf), -1 sinon (shop_*_count_for_level)",
        decls=[],
        body="extern \"C\" long {fn}(long lv) {{\n    if (lv >= {i0} && lv <= {i1})\n        return {i2};\n"
             "    if (lv >= {i3} && lv <= {i4})\n        return {i5};\n    if (lv >= {i6} && lv <= {i7})\n        return {i8};\n"
             "    if (lv >= {i9} && lv <= {i10})\n        return {i11};\n    if (lv >= {i12} && lv <= {i13})\n        return {i14};\n"
             "    if (lv >= {i15})\n        return {i16};\n    return {i17};\n}}"),
    "scrgoto14": dict(
        phase=13,
        rep=0x8C1CCA04, desc="ecran frontal suivant : deux globales recoivent deux constantes (frontend_screen_goto_*)",
        decls=["extern long {G0};\n// @sym {p0} {G0}", "extern long {G1};\n// @sym {p1} {G1}"],
        body="extern \"C\" void {fn}(void) {{\n    {G0} = {i0};\n    {G1} = {i1};\n}}"),
    "status34": dict(
        phase=13,
        rep=0x8C051D50, desc="mise a jour d'un etat d'ennemi : si le test rend vrai, reaction puis 1, sinon 0",
        require={"i0": 1, "i1": 0},
        decls=["extern \"C\" long {F0}(void *e);\n// @sym {p0} {F0}", "extern \"C\" void {F1}(void *e);\n// @sym {p1} {F1}"],
        body="extern \"C\" long {fn}(void *e) {{\n    if ({F0}(e)) {{\n        {F1}(e);\n        return 1;\n    }}\n    return 0;\n}}"),
    "qopscore48": dict(
        phase=13,
        rep=0x8C1709A8, desc="score de quete : flottant global = r[a] + r[a+1] / r[a+2] (registres de quete)",
        require={"p0": 0x8C4EBF08, "i0": 1, "i1": 1},
        decls=["extern long *quest_registers;\n// @sym 8C4EBF08 quest_registers", "extern float {G1};\n// @sym {p1} {G1}"],
        body="extern \"C\" void {fn}(unsigned char r) {{\n    long *regs = quest_registers;\n    float a = regs[r++];\n"
             "    float b = regs[r++];\n    float c = regs[r];\n    {G1} = a + b / c;\n}}"),
    "lineadd48": dict(
        phase=13,
        rep=0x8C1A0148, desc="ajout d'une ligne a un menu : si nombre (+0x82) < maximum (+0x86), remplit la ligne courante (+0x30)",
        require={"p0": 0x82, "p1": 0x86, "i0": 1},
        decls=["struct LineMenu {{\n    char _pad_0000[0x30];\n    void **lines;\n    char _pad_0034[0x82 - 0x34];\n    short count;\n"
               "    char _pad_0084[0x86 - 0x84];\n    short max;\n}};",
               "extern \"C\" void {F2}(void *line);\n// @sym {p2} {F2}"],
        body="extern \"C\" void {fn}(LineMenu *m) {{\n    if (!(m->count >= m->max)) {{\n        {F2}(m->lines[m->count]);\n"
             "        m->count++;\n    }}\n}}"),
    "subcancel54": dict(
        phase=13,
        rep=0x8C197DAC, desc="validation ou annulation d'une sous-fenetre : si le bit n'est pas pose, son puis bit de fin",
        require={"p1": 0x8C05FF54, "i2": 0},
        check="i0 == i3 == i4",
        decls=["extern \"C\" long snd_play_se(long id, void *pos, long a, long b);\n// @sym 8C05FF54 snd_play_se",
               "struct SW_{a} {{\n    char _pad_0000[{i0}];\n    signed char flags;\n}};"],
        body="extern \"C\" void {fn}(SW_{a} *w) {{\n    if (!(w->flags & {i1})) {{\n        snd_play_se({v0}, 0, 0, 0);\n"
             "        w->flags |= {i5};\n    }}\n}}"),
    "se30": dict(
        phase=13,
        rep=0x8C0E606C, desc="son d'un ennemi a sa position (+0x3C) puis decalage de hauteur (snd_pitch_last_se_ultimate)",
        require={"p1": 0x8C05FF54, "p3": 0x8C060ACC, "i0": 60, "i1": 0},
        decls=["extern \"C\" long snd_play_se(long id, void *pos, long a, long b);\n// @sym 8C05FF54 snd_play_se",
               "extern \"C\" void snd_pitch_last_se_ultimate(long d);\n// @sym 8C060ACC snd_pitch_last_se_ultimate",
               "struct EnemyPos {{ char _pad_0000[0x3C]; float pos[3]; }};"],
        body="extern \"C\" void {fn}(EnemyPos *e) {{\n    snd_play_se(0x{p0}, e->pos, 0, 0);\n"
             "    snd_pitch_last_se_ultimate((long)0x{p2});\n}}"),
    "phase24": dict(
        phase=13,
        rep=0x8C0553C8, desc="reaction d'un ennemi : si la phase +0x30A n'est pas k, passe a la phase k (TObjEnemy_set_phase)",
        require={"p0": 0x30A, "p1": 0x8C05A200},
        check="i0 == i1",
        decls=["extern \"C\" void TObjEnemy_set_phase(void *e, long s);\n// @sym 8C05A200 TObjEnemy_set_phase",
               "struct EnemyState {{ char _pad_0000[0x30A]; short state; }};"],
        body="extern \"C\" void {fn}(EnemyState *e) {{\n    if (e->state != {i0})\n        TObjEnemy_set_phase(e, {i0});\n}}"),
    "dtorfree30": dict(
        phase=13,
        rep=0x8C042C54, desc="destructeur vide d'une structure sans vtable, operator delete = free9 (8C011ED8)",
        require={"p0": 0x8C011ED8},
        decls=["extern \"C\" void free9(void *p);\n// @sym 8C011ED8 free9",
               "struct DF_{a} {{\n    long f_0000;\n    ~DF_{a}();\n    void operator delete(void *p) {{ free9(p); }}\n}};"],
        mangled="__dt__11DF_{a}",
        body="DF_{a}::~DF_{a}() {{}}"),
    "clear4f34": dict(
        phase=13,
        rep=0x8C14EF14, desc="quatre flottants consecutifs mis a 0 (couleur d'un objet photon)",
        check="v1 == v0 + 4 and v2 == v0 + 8 and v3 == v0 + 12",
        decls=["struct PC_{a} {{ char _pad_0000[0x{v0:X}]; float c[4]; }};"],
        body="extern \"C\" void {fn}(PC_{a} *p) {{\n    p->c[0] = 0.0f;\n    p->c[1] = 0.0f;\n    p->c[2] = 0.0f;\n"
             "    p->c[3] = 0.0f;\n}}"),
    "three26": dict(
        phase=13,
        rep=0x8C1CC088, desc="trois appels sans argument",
        decls=["extern \"C\" void {F0}(void);\n// @sym {p0} {F0}", "extern \"C\" void {F1}(void);\n// @sym {p1} {F1}",
               "extern \"C\" void {F2}(void);\n// @sym {p2} {F2}"],
        body="extern \"C\" void {fn}(void) {{\n    {F0}();\n    {F1}();\n    {F2}();\n}}"),
    "newtl32": dict(
        phase=13,
        rep=0x8C031328, desc="creation sans valeur rendue : new C(tl_N), taille en immediat",
        require={"p0": 0x8C4EA2E0, "p1": 0x8C122AC8},
        decls=["extern TObject *{G2};\n// @sym {p2} {G2}",
               "class {K3} : public TObject {{\npublic:\n    {K3}(TObject *parent);\n    char _pad_0020[{i0} - 0x20];\n}};\n// @sym {p3} {K3}::__ct"],
        body="extern \"C\" void {fn}(void) {{\n    new {K3}({G2});\n}}"),
    "qopret30": dict(
        phase=13,
        rep=0x8C16E9D8, desc="registre de quete r = valeur rendue par une fonction sans argument",
        require={"p1": 0x8C4EBF08},
        decls=["extern long *quest_registers;\n// @sym 8C4EBF08 quest_registers",
               "extern \"C\" long {F0}(void);\n// @sym {p0} {F0}"],
        body="extern \"C\" void {fn}(unsigned char r) {{\n    long v = {F0}();\n    quest_registers[r] = v;\n}}"),
    "relglob30": dict(
        phase=13,
        rep=0x8C054CC8, desc="liberation d'une ressource globale (delete, vptr en +8) puis globale = 0",
        require={"i0": 1, "i1": 0},
        decls=["struct RG_{a} {{\n    long f_0000, f_0004;\n    virtual ~RG_{a}();\n}};\nextern RG_{a} *{G0};\n// @sym {p0} {G0}"],
        body="extern \"C\" void {fn}(void) {{\n    delete {G0};\n    {G0} = 0;\n}}"),
    "plstatus42": dict(
        phase=13,
        rep=0x8C029FEC, desc="etat du joueur : 0 hors du terrain ou cache, sinon mise a jour de l'etat",
        require={"p0": 0x8C02A980, "p1": 0x8C02B008, "i0": 0},
        decls=["extern \"C\" long TObjPlayer_is_in_field(void *p);\n// @sym 8C02A980 TObjPlayer_is_in_field",
               "extern \"C\" long TObjPlayer_is_hidden(void *p);\n// @sym 8C02B008 TObjPlayer_is_hidden",
               "extern \"C\" long {F2}(void *p);\n// @sym {p2} {F2}"],
        body="extern \"C\" long {fn}(void *p) {{\n    if (!TObjPlayer_is_in_field(p) || TObjPlayer_is_hidden(p))\n        return 0;\n"
             "    return {F2}(p);\n}}"),
    "cmdtext42": dict(
        phase=13,
        rep=0x8C02E17C, desc="commande de serveur : texte (table 8C2F3738 + k) pose par le slot 4, puis rappel optionnel",
        require={"p0": 0x8C2F3738},
        decls=["extern char lobby_server_copyright[];\n// @sym 8C2F3738 lobby_server_copyright",
               "class CmdTarget : public TObject {{\npublic:\n    virtual void set_text(char *s);\n}};",
               "struct CT_{a} : public CmdTarget {{\n    char _pad_0020[0x{v2:X} - 0x20];\n    void (*callback)(void *arg);\n}};"],
        body="extern \"C\" void {fn}(CT_{a} *o, void *arg) {{\n    o->set_text(lobby_server_copyright + 0x{v1:X});\n"
             "    if (o->callback)\n        o->callback(arg);\n}}"),
    "seqcreate46": dict(
        phase=13,
        rep=0x8C10B3A0, desc="creation : return new C(tl_N, a), taille en immediat",
        require={"p0": 0x8C4EA2E0, "p1": 0x8C122AC8},
        decls=["extern TObject *{G2};\n// @sym {p2} {G2}",
               "class {K3} : public TObject {{\npublic:\n    {K3}(TObject *parent, void *a);\n    char _pad_0020[{i0} - 0x20];\n}};\n// @sym {p3} {K3}::__ct"],
        body="extern \"C\" {K3} *{fn}(void *a) {{\n    return new {K3}({G2}, a);\n}}"),
    "light22": dict(
        phase=13,
        rep=0x8C014874, desc="appel terminal avec trois flottants consecutifs d'une globale (lumiere de zone)",
        check="i1 == i2 + 4 and i0 == i2 + 8",
        decls=["extern float {G0}[];\n// @sym {p0} {G0}", "extern \"C\" void {F1}(float a, float b, float c);\n// @sym {p1} {F1}"],
        body="extern \"C\" void {fn}(void) {{\n    {F1}({G0}[{i2} / 4], {G0}[{i1} / 4], {G0}[{i0} / 4]);\n}}"),
    "vs2create60": dict(
        phase=13,
        rep=0x8C257644, desc="creation d'une epave VS2 : new C(rec) a constructeur inline (base TOVS2 8C257370, indice)",
        require={"p0": 0x8C4EA2E0, "p1": 0x108, "p2": 0x8C122AC8, "p3": 0x8C257370},
        decls=["class TOVS2 : public TObject {{\npublic:\n    TOVS2(void *rec, long kind);\n    char _pad_0020[0x108 - 0x20];\n}};\n"
               "// @sym 8C257370 TOVS2::__ct",
               "extern const char *{G5};\n// @sym {p5} {G5}\nclass {C4} : public TOVS2 {{\npublic:\n    {C4}(void *rec) : TOVS2(rec, {i0}) {{\n"
               "        m_name = {G5};\n        m_size = sizeof({C4});\n    }}\n    virtual ~{C4}();\n}};\n// @sym {p4} __vt__10{C4}"],
        body="extern \"C\" {C4} *{fn}(void *rec) {{\n    return new {C4}(rec);\n}}"),
    "itemrec30": dict(
        phase=13,
        rep=0x8C074B48, desc="requete sur l'enregistrement d'un objet : slot 31 dans une locale de 20 octets, puis fonction",
        require={"p0": 0x84, "i0": -20, "i1": 20},
        decls=["class ItemObj : public TObject {{\npublic:\n    virtual void v04(); virtual void v05(); virtual void v06(); virtual void v07();\n"
               "    virtual void v08(); virtual void v09(); virtual void v10(); virtual void v11(); virtual void v12();\n"
               "    virtual void v13(); virtual void v14(); virtual void v15(); virtual void v16(); virtual void v17();\n"
               "    virtual void v18(); virtual void v19(); virtual void v20(); virtual void v21(); virtual void v22();\n"
               "    virtual void v23(); virtual void v24(); virtual void v25(); virtual void v26(); virtual void v27();\n"
               "    virtual void v28(); virtual void v29(); virtual void v30();\n    virtual void get_record(void *out);\n}};\n"
               "struct ItemRecord {{ char data[20]; }};",
               "extern \"C\" long {F1}(ItemRecord *r);\n// @sym {p1} {F1}"],
        body="extern \"C\" long {fn}(ItemObj *o) {{\n    ItemRecord r;\n    o->get_record(&r);\n    return {F1}(&r);\n}}"),
    "sub6x32": dict(
        phase=13,
        rep=0x8C067588, desc="sous-commande 6x : ennemi d'id +2, puis traitement s'il existe",
        require={"p0": 0x8C012A14},
        decls=["struct Sub6x {{ short f_0000; short enemy_id; }};",
               "extern \"C\" void *get_enemy_by_id(short id);\n// @sym 8C012A14 get_enemy_by_id",
               "extern \"C\" void {F1}(void *e, Sub6x *c);\n// @sym {p1} {F1}"],
        body="extern \"C\" void {fn}(Sub6x *c) {{\n    void *e = get_enemy_by_id(c->enemy_id);\n    if (e)\n        {F1}(e, c);\n}}"),
    "lockon40": dict(
        phase=13,
        rep=0x8C084774, desc="verrouillage : en phase 0, offre l'objet s'il est actif (+0x380)",
        require={"p0": 0x30A, "p1": 0x380, "p2": 0x8C027090, "i0": 1},
        decls=["struct LockTarget {{\n    char _pad_0000[0x30A];\n    short phase;\n    char _pad_030C[0x380 - 0x30C];\n    long active;\n}};\n"
               "extern \"C\" void LockOn_offer_object_as_target(LockTarget *o);\n// @sym 8C027090 LockOn_offer_object_as_target"],
        body="extern \"C\" void {fn}(LockTarget *o) {{\n    switch (o->phase) {{\n    case 0:\n        if (o->active)\n"
             "            LockOn_offer_object_as_target(o);\n        break;\n    case 1:\n        break;\n    }}\n}}"),
    "ephase38": dict(
        phase=13,
        rep=0x8C0C2C78, desc="ennemi : memorise la phase et passe a la phase k si elle differe, puis bit 0 de +0x3A4",
        require={"p0": 0x30A, "p1": 0x39C, "p2": 0x390, "p3": 0x3A4, "i2": 1},
        check="i0 == i1",
        decls=["struct EnemyCustom {{\n    char _pad_0000[0x30A];\n    short phase;\n    char _pad_030C[0x390 - 0x30C];\n    long next_phase;\n"
               "    char _pad_0394[0x39C - 0x394];\n    long prev_phase;\n    char _pad_03A0[0x3A4 - 0x3A0];\n    unsigned long flags;\n}};"],
        body="extern \"C\" void {fn}(EnemyCustom *e) {{\n    long p = e->phase;\n    if (p != {i0}) {{\n        e->prev_phase = p;\n"
             "        e->next_phase = {i0};\n    }}\n    e->flags |= 1;\n}}"),
    # Phase 14 (docs/64): representatives written by hand in tests/mwshc/families_p14_reps.cpp
    "npcrel22": dict(
        phase=14,
        rep=0x8C11F8DC, desc="liberation du modele global d'un PNJ : TBinModel_release(g, 1) si g n'est pas nul (g garde)",
        require={"p1": 0x8C03DF84, "i0": 1},
        decls=["extern \"C\" void TBinModel_release(void *m, long free_self);\n// @sym 8C03DF84 TBinModel_release",
               "extern void *{G0};\n// @sym {p0} {G0}"],
        body="extern \"C\" void {fn}(void) {{\n    if ({G0})\n        TBinModel_release({G0}, 1);\n}}"),
    "npcload32": dict(
        phase=14,
        rep=0x8C1A43B0, desc="chargement d'un PNJ : fichier REL et textures nommes par deux chaines d'un tableau",
        require={"p1": 0x8C105264, "p3": 0x8C1188F0},
        decls=["extern \"C\" void *load_rel_file(const char *name);\n// @sym 8C105264 load_rel_file",
               "extern \"C\" void *LoadPvmFileTls(const char *name);\n// @sym 8C1188F0 LoadPvmFileTls",
               "extern char {G0}[];\n// @sym {p0} {G0}", "extern void *{G2};\n// @sym {p2} {G2}",
               "extern void *{G4};\n// @sym {p4} {G4}"],
        body="extern \"C\" void {fn}(void) {{\n    {G2} = load_rel_file({G0} + {i0});\n"
             "    {G4} = LoadPvmFileTls({G0} + {i1});\n}}"),
    "npcfree42": dict(
        phase=14,
        rep=0x8C1A43E4, desc="liberation d'un PNJ : njReleaseTexture et syFree des textures, puis rel_file_release si non nul",
        require={"p1": 0x8C38A474, "p2": 0x8C011EC0, "p4": 0x8C1056E8},
        decls=["extern \"C\" void njReleaseTexture(void *texlist);\n// @sym 8C38A474 njReleaseTexture",
               "extern \"C\" void syFree_wrap_8C011EC0(void *p);\n// @sym 8C011EC0 syFree_wrap_8C011EC0",
               "extern \"C\" void rel_file_release(void *rel);\n// @sym 8C1056E8 rel_file_release",
               "extern void *{G0};\n// @sym {p0} {G0}", "extern void *{G3};\n// @sym {p3} {G3}"],
        body="extern \"C\" void {fn}(void) {{\n    njReleaseTexture({G0});\n    syFree_wrap_8C011EC0({G0});\n"
             "    if ({G3})\n        rel_file_release({G3});\n}}"),
    "deadspot68": dict(
        phase=14,
        rep=0x8C10840C, desc="creation d'une zone de mort : new C(tl_05, pos, textures du modele commun (+0x42C, +0x0C), rayon (mova), "
        "2, arg), taille dans le pool",
        require={"p0": 0x8C4EA2E0, "p2": 0x8C122AC8, "p3": 0x8C45C998, "p4": 0x8C4E8680, "p5": 0x42C},
        decls=["extern TObject *tl_05;\n// @sym 8C45C998 tl_05",
               "struct DeadSpotOwner {{\n    char _pad_0000[0x42C];\n    struct DeadSpotModel {{\n        char _pad_0000[0x0C];\n"
               "        void *texlist;\n    }} *entry;\n}};\nextern DeadSpotOwner *enemy_common_model;\n// @sym 8C4E8680 enemy_common_model",
               "class {K6} : public TObject {{\npublic:\n    {K6}(TObject *parent, void *pos, void *texlist, float radius, long kind, long arg);\n"
               "    char _pad_0020[0x{v1:X} - 0x20];\n}};\n// @sym {p6} {K6}::__ct"],
        body="extern \"C\" void {fn}(void *pos, long arg) {{\n    new {K6}(tl_05, pos, enemy_common_model->entry->texlist, {M0}, {i0}, arg);\n}}"),
    "cont82": dict(
        phase=14,
        rep=0x8C08460C, desc="destructeur de conteneur : retrait de la liste des entites, spheres, puis parent vt8C270240 inline "
        "(membre +0x35C detruit avec -1) et TObjAction",
        require={"p1": 0x8C0542B0, "p2": 0x8C052480, "p3": 0x35C, "p4": 0x8C270240, "p5": 0x8C1F18F4, "p6": 0x8C043A3C,
                 "p7": 0x8C4EA2E0, "p8": 0x8C122B3C},
        decls=["extern \"C\" void entity_list_remove(void *e);\n// @sym 8C0542B0 entity_list_remove",
               "extern \"C\" void entity_free_collision_spheres(void *e);\n// @sym 8C052480 entity_free_collision_spheres",
               "class TObjAction : public TObject {{\npublic:\n    virtual ~TObjAction();\n}};\n// @sym 8C043A3C TObjAction::__dt\n"
               "class vt8C2834DC {{\npublic:\n    long f_0000;\n    ~vt8C2834DC();\n}};\n// @sym 8C1F18F4 vt8C2834DC::__dt\n"
               "class vt8C270240 : public TObjAction {{\npublic:\n    virtual ~vt8C270240() {{}}\n    char _pad_0020[0x35C - 0x20];\n"
               "    vt8C2834DC member;\n}};\n// @sym 8C270240 __vt__10vt8C270240",
               "class {C0} : public vt8C270240 {{\npublic:\n    virtual ~{C0}();\n}};\n// @sym {p0} __vt__10{C0}"],
        mangled="__dt__10{C0}",
        body="{C0}::~{C0}() {{\n    entity_list_remove(this);\n    entity_free_collision_spheres(this);\n}}"),
    "vs2dtor94": dict(
        phase=14,
        rep=0x8C2575C4, desc="destructeur nu d'une epave VS2 : parent TOVS2 inline (tache +0x100, liste, spheres), puis vt8C2735A0",
        require={"p1": 0x8C2890AC, "p2": 0x100, "p3": 0x8C0542B0, "p4": 0x8C052480, "p5": 0x8C0EECC8, "p6": 0x8C4EA2E0,
                 "p7": 0x8C122B3C, "i0": 0, "i1": 1, "i2": 0},
        decls=["extern \"C\" void entity_list_remove(void *e);\n// @sym 8C0542B0 entity_list_remove",
               "extern \"C\" void entity_free_collision_spheres(void *e);\n// @sym 8C052480 entity_free_collision_spheres",
               "class vt8C2735A0 : public TObject {{\npublic:\n    virtual ~vt8C2735A0();\n}};\n// @sym 8C0EECC8 vt8C2735A0::__dt\n"
               "class TOVS2 : public vt8C2735A0 {{\npublic:\n    virtual ~TOVS2() {{\n        if (task) {{\n            task->m_flags |= 1;\n"
               "            task = 0;\n        }}\n        entity_list_remove(this);\n        entity_free_collision_spheres(this);\n    }}\n"
               "    char _pad_0020[0x100 - 0x20];\n    TObject *task;\n}};\n// @sym 8C2890AC __vt__5TOVS2",
               "class {C0} : public TOVS2 {{\npublic:\n    virtual ~{C0}();\n}};\n// @sym {p0} __vt__10{C0}"],
        mangled="__dt__10{C0}",
        body="{C0}::~{C0}() {{}}"),
    "rock78": dict(
        phase=14,
        rep=0x8C1CF0D4, desc="destructeur de rocher : liste, spheres, puis deux destructeurs vides inline et TObjColli "
        "(#pragma inline_depth(2))",
        pragma="inline_depth(2)",
        require={"p1": 0x8C0542B0, "p2": 0x8C052480, "p4": 0x8C28223C, "p5": 0x8C052284, "p6": 0x8C4EA2E0, "p7": 0x8C122B3C},
        decls=["extern \"C\" void entity_list_remove(void *e);\n// @sym 8C0542B0 entity_list_remove",
               "extern \"C\" void entity_free_collision_spheres(void *e);\n// @sym 8C052480 entity_free_collision_spheres",
               "class TObjColli : public TObject {{\npublic:\n    virtual ~TObjColli();\n}};\n// @sym 8C052284 TObjColli::__dt",
               "class vt8C28223C : public TObjColli {{\npublic:\n    virtual ~vt8C28223C() {{}}\n}};\n// @sym 8C28223C __vt__10vt8C28223C",
               "class {C3} : public vt8C28223C {{\npublic:\n    virtual ~{C3}() {{}}\n}};\n// @sym {p3} __vt__10{C3}",
               "class {C0} : public {C3} {{\npublic:\n    virtual ~{C0}();\n}};\n// @sym {p0} __vt__10{C0}"],
        mangled="__dt__10{C0}",
        body="{C0}::~{C0}() {{\n    entity_list_remove(this);\n    entity_free_collision_spheres(this);\n}}"),
    "field66": dict(
        phase=14,
        rep=0x8C04FC60, desc="destructeur qui passe un champ non nul a une fonction, parent hors ligne",
        require={"p4": 0x8C4EA2E0, "p5": 0x8C122B3C, "i0": 0},
        decls=["extern \"C\" void {F2}(void *p);\n// @sym {p2} {F2}",
               "class {D3} : public TObject {{\npublic:\n    virtual ~{D3}();\n}};\n// @sym {p3} {D3}::__dt",
               "class {C0} : public {D3} {{\npublic:\n    virtual ~{C0}();\n    char _pad_0020[0x{v1:X} - 0x20];\n    void *field;\n}};\n"
               "// @sym {p0} __vt__10{C0}"],
        mangled="__dt__10{C0}",
        body="{C0}::~{C0}() {{\n    if (field)\n        {F2}(field);\n}}"),
    "qcol66": dict(
        phase=14,
        rep=0x8C19E5A8, desc="destructeur nu d'une collision de quete : parent inline (quest_col_count--), puis TObjColli",
        require={"p1": 0x8C27E130, "p2": 0x8C4ECFD8, "p3": 0x8C052284, "p4": 0x8C4EA2E0, "p5": 0x8C122B3C},
        decls=["extern long quest_col_count;\n// @sym 8C4ECFD8 quest_col_count",
               "class TObjColli : public TObject {{\npublic:\n    virtual ~TObjColli();\n}};\n// @sym 8C052284 TObjColli::__dt",
               "class TObjQuestColBase : public TObjColli {{\npublic:\n    virtual ~TObjQuestColBase() {{ quest_col_count--; }}\n}};\n"
               "// @sym 8C27E130 __vt__16TObjQuestColBase",
               "class {C0} : public TObjQuestColBase {{\npublic:\n    virtual ~{C0}();\n}};\n// @sym {p0} __vt__10{C0}"],
        mangled="__dt__10{C0}",
        body="{C0}::~{C0}() {{}}"),
    "child72": dict(
        phase=14,
        rep=0x8C07C1D4, desc="destructeur qui detruit (drapeau 1) et oublie un objet fils (deplacement > 60), parent TObject",
        require={"p1": 0x8C03311C, "p2": 0x8C4EA2E0, "p3": 0x8C122B3C, "i1": 0, "i2": 1, "i4": 0},
        check="i0 == i3",
        decls=["class {C0} : public TObject {{\npublic:\n    virtual ~{C0}();\n    char _pad_0020[{i0} - 0x20];\n"
               "    TObject *child;\n}};\n// @sym {p0} __vt__10{C0}"],
        mangled="__dt__10{C0}",
        body="{C0}::~{C0}() {{\n    if (child) {{\n        child->m_flags |= 1;\n        child = 0;\n    }}\n}}"),
    "member74": dict(
        phase=14,
        rep=0x8C0836CC, desc="destructeur d'objet a membre : liste, spheres, puis le membre (drapeau -1) et le parent hors ligne",
        require={"p1": 0x8C0542B0, "p2": 0x8C052480, "p6": 0x8C4EA2E0, "p7": 0x8C122B3C, "i0": -1, "i1": 0},
        decls=["extern \"C\" void entity_list_remove(void *e);\n// @sym 8C0542B0 entity_list_remove",
               "extern \"C\" void entity_free_collision_spheres(void *e);\n// @sym 8C052480 entity_free_collision_spheres",
               "class {D4} {{\npublic:\n    long f_0000;\n    ~{D4}();\n}};\n// @sym {p4} {D4}::__dt",
               "class {D5} : public TObject {{\npublic:\n    virtual ~{D5}();\n}};\n// @sym {p5} {D5}::__dt",
               "class {C0} : public {D5} {{\npublic:\n    virtual ~{C0}();\n    char _pad_0020[0x{v3:X} - 0x20];\n    {D4} member;\n}};\n"
               "// @sym {p0} __vt__10{C0}"],
        mangled="__dt__10{C0}",
        body="{C0}::~{C0}() {{\n    entity_list_remove(this);\n    entity_free_collision_spheres(this);\n}}"),
    "win72": dict(
        phase=14,
        rep=0x8C199470, desc="destructeur de fenetre : delete de deux objets a destructeur non virtuel (+k+4 puis +k), parent hors ligne",
        require={"p6": 0x8C4EA2E0, "p7": 0x8C122B3C, "i0": 1, "i1": 1, "i2": 0},
        check="v1 == v3 + 4",
        decls=["class {D2} {{\npublic:\n    long f_0000;\n    ~{D2}();\n}};\n// @sym {p2} {D2}::__dt",
               "class {D4} {{\npublic:\n    long f_0000;\n    ~{D4}();\n}};\n// @sym {p4} {D4}::__dt",
               "class {D5} : public TObject {{\npublic:\n    virtual ~{D5}();\n}};\n// @sym {p5} {D5}::__dt",
               "class {C0} : public {D5} {{\npublic:\n    virtual ~{C0}();\n    char _pad_0020[0x{v3:X} - 0x20];\n    {D4} *b;\n"
               "    {D2} *a;\n}};\n// @sym {p0} __vt__10{C0}"],
        mangled="__dt__10{C0}",
        body="{C0}::~{C0}() {{\n    delete a;\n    delete b;\n}}"),
    "warp94": dict(
        phase=14,
        rep=0x8C089828, desc="destructeur nu d'un portail : TObjAreaWarp et TObjWarpBase inline (slot 17 chacun), puis TObjColli",
        pragma="inline_depth(2)",
        require={"p1": 0x8C2705E0, "p2": 0x8C2706E0, "p3": 0x8C052284, "p4": 0x8C4EA2E0, "p5": 0x8C122B3C},
        decls=["class TObjColli : public TObject {{\npublic:\n    virtual ~TObjColli();\n}};\n// @sym 8C052284 TObjColli::__dt",
               "class TObjWarpBase : public TObjColli {{\npublic:\n    virtual ~TObjWarpBase() {{ release_effects(); }}\n"
               "    virtual void run_task();\n    virtual void render();\n    virtual void render_shadows();\n    virtual void v04();\n"
               "    virtual void v05();\n    virtual void v06();\n    virtual void v07();\n    virtual void v08();\n    virtual void v09();\n"
               "    virtual void v10();\n    virtual void v11();\n    virtual void v12();\n    virtual void v13();\n    virtual void v14();\n"
               "    virtual void release_effects();\n}};\n// @sym 8C2706E0 __vt__12TObjWarpBase\n"
               "class TObjAreaWarp : public TObjWarpBase {{\npublic:\n    virtual ~TObjAreaWarp() {{ release_effects(); }}\n}};\n"
               "// @sym 8C2705E0 __vt__12TObjAreaWarp",
               "class {C0} : public TObjAreaWarp {{\npublic:\n    virtual ~{C0}();\n}};\n// @sym {p0} __vt__10{C0}"],
        mangled="__dt__10{C0}",
        body="{C0}::~{C0}() {{}}"),
    "expl94": dict(
        phase=14,
        rep=0x8C1C0CEC, desc="destructeur nu d'une machine explosive : parent inline (deux tableaux de deux mots a 0), puis TObjBase",
        require={"p1": 0x8C280DC0, "p2": 0xA0, "p3": 0xA8, "p4": 0x8C01D2B0, "p5": 0x8C4EA2E0, "p6": 0x8C122B3C},
        decls=["class TObjBase : public TObject {{\npublic:\n    virtual ~TObjBase();\n}};\n// @sym 8C01D2B0 TObjBase::__dt",
               "class TOExplosiveMachine : public TObjBase {{\npublic:\n    virtual ~TOExplosiveMachine() {{\n"
               "        for (long i = 0; i < 2; i++) {{\n            a[i] = 0;\n            b[i] = 0;\n        }}\n    }}\n"
               "    char _pad_0020[0xA0 - 0x20];\n    long a[2];\n    long b[2];\n}};\n// @sym 8C280DC0 __vt__18TOExplosiveMachine",
               "class {C0} : public TOExplosiveMachine {{\npublic:\n    virtual ~{C0}();\n}};\n// @sym {p0} __vt__10{C0}"],
        mangled="__dt__10{C0}",
        body="{C0}::~{C0}() {{}}"),
    "contanc90": dict(
        phase=14,
        rep=0x8C1E48B8, desc="destructeur nu d'un conteneur antique : parent a destructeur inline (liste, spheres) sur vt8C270240 "
        "inline (#pragma inline_depth(2))",
        pragma="inline_depth(2)",
        require={"p2": 0x8C0542B0, "p3": 0x8C052480, "p4": 0x35C, "p5": 0x8C270240, "p6": 0x8C1F18F4, "p7": 0x8C043A3C,
                 "p8": 0x8C4EA2E0, "p9": 0x8C122B3C},
        decls=["extern \"C\" void entity_list_remove(void *e);\n// @sym 8C0542B0 entity_list_remove",
               "extern \"C\" void entity_free_collision_spheres(void *e);\n// @sym 8C052480 entity_free_collision_spheres",
               "class TObjAction : public TObject {{\npublic:\n    virtual ~TObjAction();\n}};\n// @sym 8C043A3C TObjAction::__dt\n"
               "class vt8C2834DC {{\npublic:\n    long f_0000;\n    ~vt8C2834DC();\n}};\n// @sym 8C1F18F4 vt8C2834DC::__dt\n"
               "class vt8C270240 : public TObjAction {{\npublic:\n    virtual ~vt8C270240() {{}}\n    char _pad_0020[0x35C - 0x20];\n"
               "    vt8C2834DC member;\n}};\n// @sym 8C270240 __vt__10vt8C270240",
               "class i{C1} : public vt8C270240 {{\npublic:\n    virtual ~i{C1}() {{\n        entity_list_remove(this);\n"
               "        entity_free_collision_spheres(this);\n    }}\n}};\n// @sym {p1} __vt__11i{C1}",
               "class {C0} : public i{C1} {{\npublic:\n    virtual ~{C0}();\n}};\n// @sym {p0} __vt__10{C0}"],
        mangled="__dt__10{C0}",
        body="{C0}::~{C0}() {{}}"),
    "tec106": dict(
        phase=14,
        rep=0x8C0B1284, desc="destructeur d'une technique a projectiles : chaque projectile (+0x14C) detruit, nombre selon le niveau "
        "(+0xCC) dans une table de niveaux, delete[] de la liste, parent vt8C271724",
        require={"p2": 0x14C, "p3": 0xCC, "p4": 0x8C18E370, "p5": 0x8C0BA04C, "p6": 0x8C4EA2E0, "p7": 0x8C122B3C},
        decls=["struct TecLevel {{ long f_0000; unsigned long count; }};",
               "extern TecLevel {G0}[];\n// @sym {p0} {G0}",
               "class vt8C271724 : public TObject {{\npublic:\n    virtual ~vt8C271724();\n}};\n// @sym 8C0BA04C vt8C271724::__dt",
               "class {C1} : public vt8C271724 {{\npublic:\n    virtual ~{C1}();\n    char _pad_0020[0xCC - 0x20];\n    long level;\n"
               "    char _pad_00D0[0x14C - 0xD0];\n    TObject **shots;\n}};\n// @sym {p1} __vt__10{C1}"],
        mangled="__dt__10{C1}",
        body="{C1}::~{C1}() {{\n    for (unsigned long i = 0; i < {G0}[level].count; i++)\n        shots[i]->m_flags |= 1;\n"
             "    delete[] shots;\n}}"),
    "season102": dict(
        phase=14,
        rep=0x8C1D8AF8, desc="destructeur d'objet saisonnier : fils detruit et oublie, parent TObjCity_Season inline, TObjColli",
        require={"p2": 0x8C282688, "p3": 0xDC, "p4": 0x8C0542B0, "p5": 0x8C052480, "p6": 0x8C052284, "p7": 0x8C4EA2E0,
                 "p8": 0x8C122B3C},
        decls=["extern \"C\" void entity_list_remove(void *e);\n// @sym 8C0542B0 entity_list_remove",
               "extern \"C\" void entity_free_collision_spheres(void *e);\n// @sym 8C052480 entity_free_collision_spheres", "class TObjColli : public TObject {{\npublic:\n    virtual ~TObjColli();\n}};\n// @sym 8C052284 TObjColli::__dt",
               "class TObjCity_Season : public TObjColli {{\npublic:\n    virtual ~TObjCity_Season() {{\n        if (registered) {{\n"
               "            entity_list_remove(this);\n            entity_free_collision_spheres(this);\n        }}\n    }}\n"
               "    char _pad_0020[0xDC - 0x20];\n    long registered;\n}};\n// @sym 8C282688 __vt__15TObjCity_Season",
               "class {C0} : public TObjCity_Season {{\npublic:\n    virtual ~{C0}();\n    char _pad_00E0[0x{v1:X} - 0xE0];\n"
               "    TObject *child;\n}};\n// @sym {p0} __vt__10{C0}"],
        mangled="__dt__10{C0}",
        body="{C0}::~{C0}() {{\n    if (child) {{\n        child->m_flags |= 1;\n        child = 0;\n    }}\n}}"),
    "confirm90": dict(
        phase=14, compiler="r3ide",
        rep=0x8C1D24D4, desc="menu de confirmation : menu a etiquette (groupe de textes 11), une ligne, bits 0x40 et 0x80 de "
        "l'etat u16 +0x80, taille par deux flottants (mova)",
        require={"p0": 0x8C477C80, "p3": 0x8C156FBC, "p5": 0x8C157114, "p6": 0x80, "p7": 0x8C157498, "i1": 0, "i2": 64},
        decls=["struct ConfirmMenu {{\n    char _pad_0000[0x80];\n    unsigned short menu_flags;\n}};",
               "extern char ***language_text;\n// @sym 8C477C80 language_text",
               "extern \"C\" ConfirmMenu *TWindowMenu_create_with_label(void *rect, long n, char *label);\n"
               "// @sym 8C156FBC TWindowMenu_create_with_label",
               "extern \"C\" void TWindowMenu_add_item(ConfirmMenu *m, char *text, long a, long b);\n// @sym 8C157114 TWindowMenu_add_item",
               "extern \"C\" void TWindowMenu_set_size_scrollable(ConfirmMenu *m, float a, float b);\n"
               "// @sym 8C157498 TWindowMenu_set_size_scrollable",
               "extern char {G1}[];\n// @sym {p1} {G1}"],
        body="extern \"C\" ConfirmMenu *{fn}(void) {{\n    ConfirmMenu *m = TWindowMenu_create_with_label({G1}, {i0}, "
             "language_text[11][0x{v2:X} / 4]);\n    TWindowMenu_add_item(m, language_text[11][0x{v4:X} / 4], 0, 0);\n"
             "    m->menu_flags |= 0x40;\n    m->menu_flags |= 0x80;\n    TWindowMenu_set_size_scrollable(m, {M1}, {M0});\n"
             "    return m;\n}}"),
    "key70": dict(
        phase=14,
        rep=0x8C1E3720, desc="touche de fonction du clavier : si ni bloquee ni validee et raccourci n defini, touche = n, bits 0x81",
        require={"p0": 0x8C21CBAC, "p1": 0x81, "i0": 106, "i1": 8, "i2": 104, "i3": 2, "i5": 109},
        check="i4 == i6",
        decls=["extern \"C\" long chat_shortcut_is_set(long n);\n// @sym 8C21CBAC chat_shortcut_is_set",
               "class KeyBoardBase {{\npublic:\n    char _pad_0000[0x68];\n    unsigned short state;\n    unsigned short lock;\n"
               "    char _pad_006C;\n    char key;\n    char _pad_006E[0xBC - 0x6E];\n    unsigned long options;\n"
               "    void insert_player_name(long a);\n}};\n// @sym 8C1E2CF0 KeyBoardBase::insert_player_name", "class KB_{a} : public KeyBoardBase {{\npublic:\n    void key_f();\n}};"],
        mangled="key_f__11KB_{a}",
        body="void KB_{a}::key_f() {{\n    if (!(lock & 8) && !(state & 2) && chat_shortcut_is_set({i4})) {{\n        key = {i4};\n"
             "        state |= 0x81;\n    }}\n}}"),
    "key90": dict(
        phase=14,
        rep=0x8C1E35DC, desc="touche de fonction du clavier (F1 a F3) : nom du joueur si le bit 0x20 de +0xBC est pose, sinon "
        "comme key70",
        require={"p0": 0xBC, "p1": 0x8C1E2CF0, "p2": 0x8C21CBAC, "p3": 0x81, "i0": 106, "i1": 8, "i2": 32, "i4": 104, "i5": 2, "i7": 109},
        check="i6 == i8",
        decls=["extern \"C\" long chat_shortcut_is_set(long n);\n// @sym 8C21CBAC chat_shortcut_is_set",
               "class KeyBoardBase {{\npublic:\n    char _pad_0000[0x68];\n    unsigned short state;\n    unsigned short lock;\n"
               "    char _pad_006C;\n    char key;\n    char _pad_006E[0xBC - 0x6E];\n    unsigned long options;\n"
               "    void insert_player_name(long a);\n}};\n// @sym 8C1E2CF0 KeyBoardBase::insert_player_name", "class KB_{a} : public KeyBoardBase {{\npublic:\n    void key_f();\n}};"],
        mangled="key_f__11KB_{a}",
        body="void KB_{a}::key_f() {{\n    if (!(lock & 8)) {{\n        if (options & 0x20)\n            insert_player_name({i3});\n"
             "        else if (!(state & 2) && chat_shortcut_is_set({i6})) {{\n            key = {i6};\n            state |= 0x81;\n"
             "        }}\n    }}\n}}"),
    "warprender264": dict(
        phase=14, compiler="r3ide",
        rep=0x8C08996C, desc="rendu d'un portail de zone : textures des noeuds selon la plaque (u16 {0, 1}), socle, anneaux "
        "tournants, mouvement",
        require={"p2": 0x90, "p3": 0x8C0345CC, "p5": 0x8C38F718, "p7": 0x8C397DA8, "p8": 0x8C38F980, "p9": 0x8C38AED0,
                 "p10": 0x8C3B6376, "p11": 0x8C39EBD4, "p12": 0x8C38ACFC, "p14": 0x8C38AC68, "p15": 0x8C397C50,
                 "p16": 0x8C39EC04, "p19": 0x8C3B947A},
        check="v13 == v18 + 4 and v4 == v18 + 8 and v1 == v18 + 12 and v17 == v18 + 16 and v6 == v18 + 20 "
              "and h16(v0) == 0 and h16(v0 + 2) == 1 and M0 == '20.0f' and M1 == '400.0f'",
        decls=["struct WarpModel {{ long f_0000; void *mesh; }};\nstruct WarpNode {{\n    long evalflags;\n    WarpModel *model;\n"
               "    float pos[3];\n    long ang[3];\n    float scl[3];\n    WarpNode *child;\n    WarpNode *sibling;\n}};",
               "extern \"C\" {{\nvoid cnk_model_set_texture_id(void *mesh, unsigned short id);\nvoid njSetTexture(void *texlist);\n"
               "void njPushMatrixEx(void);\nvoid njPopMatrixEx(void);\nvoid njTranslateEx(float *v);\nvoid njRotateX(void *m, long angle);\n"
               "void njRotateY(void *m, long angle);\nvoid njRotateXYZ(void *m, long x, long y, long z);\nvoid njCnkEasyDrawModel(void *model);\n"
               "void njCnkEasyDrawMotion(WarpNode *o, void *m, float frame);\nvoid FUN_8c39ebd4(void);\nvoid FUN_8c39ec04(void);\n}}\n"
               "// @sym 8C0345CC cnk_model_set_texture_id\n// @sym 8C38F718 njSetTexture\n// @sym 8C397DA8 njPushMatrixEx\n"
               "// @sym 8C397C50 njPopMatrixEx\n// @sym 8C38F980 njTranslateEx\n// @sym 8C38AC68 njRotateX\n// @sym 8C38AED0 njRotateY\n"
               "// @sym 8C38ACFC njRotateXYZ\n// @sym 8C3B6376 njCnkEasyDrawModel\n// @sym 8C3B947A njCnkEasyDrawMotion\n"
               "// @sym 8C39EBD4 FUN_8c39ebd4\n// @sym 8C39EC04 FUN_8c39ec04",
               "class WarpR : public TObject {{\npublic:\n    virtual void v04();\n    virtual void v05();\n    virtual void v06();\n"
               "    virtual void v07();\n    virtual void v08();\n    virtual void v09();\n    virtual void v10();\n"
               "    virtual long is_in_view(float dist, float radius);\n    char _pad_0020[0x3C - 0x20];\n    float pos[3];\n"
               "    char _pad_0048[0x64 - 0x48];\n    long angle_y;\n    char _pad_0068[0x90 - 0x68];\n    long plate_num;\n}};",
               "class W_{a} : public WarpR {{\npublic:\n    void render();\n    char _pad_0094[0x{v18:X} - 0x94];\n    float frame;\n"
               "    long spin_angle;\n    WarpNode *base;\n    WarpNode *anim_model;\n    void *anim_motion;\n    void *texlist;\n}};"],
        mangled="render__10W_{a}",
        body="void W_{a}::render() {{\n    if (is_in_view({M1}, {M0})) {{\n        unsigned short ids[2] = {{0, 1}};\n        WarpNode *o;\n"
             "        for (o = anim_model->child; o; o = o->child) {{\n            if (o->model)\n"
             "                cnk_model_set_texture_id(o->model->mesh, ids[plate_num]);\n        }}\n        WarpNode *b = base;\n"
             "        njSetTexture(texlist);\n        njPushMatrixEx();\n        njTranslateEx(pos);\n        njRotateY(0, angle_y);\n"
             "        njPushMatrixEx();\n        njTranslateEx(b->pos);\n        njCnkEasyDrawModel(b->model);\n        FUN_8c39ebd4();\n"
             "        for (o = b->child; o; o = o->sibling) {{\n            njPushMatrixEx();\n            njTranslateEx(o->pos);\n"
             "            njRotateXYZ(0, o->ang[0], o->ang[1], o->ang[2]);\n            njRotateX(0, spin_angle);\n"
             "            njCnkEasyDrawModel(o->model);\n            njPopMatrixEx();\n        }}\n        FUN_8c39ec04();\n"
             "        njPopMatrixEx();\n        FUN_8c39ebd4();\n        njCnkEasyDrawMotion(anim_model, anim_motion, frame);\n"
             "        FUN_8c39ec04();\n        njPopMatrixEx();\n    }}\n}}"),
    "memchk32": dict(
        phase=14,
        rep=0x8C0756A4, desc="controle : les 0x1000 mots de 8C004000 doivent etre nuls, sinon boucle sans fin",
        require={"p0": 0x8C004000, "p1": 0x1000, "i0": 0, "i1": 4, "i2": 1},
        decls=[],
        body="extern \"C\" void {fn}(void) {{\n    long *p = (long *)0x8C004000;\n    for (short i = 0; i < 0x1000u; i++) {{\n"
             "        if (*p++ != 0)\n            for (;;) {{\n            }}\n    }}\n}}"),
    "relz24": dict(
        phase=14,
        rep=0x8C0F8024, desc="liberation d'une globale par une fonction (drapeau 1), puis globale = 0, sans test",
        require={"i0": 1, "i1": 0},
        decls=["extern void *{G0};\n// @sym {p0} {G0}", "extern \"C\" void {F1}(void *p, long f);\n// @sym {p1} {F1}"],
        body="extern \"C\" void {fn}(void) {{\n    {F1}({G0}, 1);\n    {G0} = 0;\n}}"),
    "relnz28": dict(
        phase=14,
        rep=0x8C013FA4, desc="liberation d'une globale non nulle par une fonction, puis globale = 0",
        require={"i0": 0},
        decls=["extern void *{G0};\n// @sym {p0} {G0}", "extern \"C\" void {F1}(void *p);\n// @sym {p1} {F1}"],
        body="extern \"C\" void {fn}(void) {{\n    if ({G0}) {{\n        {F1}({G0});\n        {G0} = 0;\n    }}\n}}"),
    "reltex56": dict(
        phase=14,
        rep=0x8C10BB48, desc="liberation : texture [0] d'un tableau (njReleaseTexture, syFree), modele, puis delete[] du tableau",
        require={"p1": 0x8C38A474, "p2": 0x8C011EC0, "p4": 0x8C03DF84, "p5": 0x8C18E370, "i0": 1},
        decls=["extern \"C\" void njReleaseTexture(void *texlist);\n// @sym 8C38A474 njReleaseTexture",
               "extern \"C\" void syFree_wrap_8C011EC0(void *p);\n// @sym 8C011EC0 syFree_wrap_8C011EC0",
               "extern \"C\" void TBinModel_release(void *m, long free_self);\n// @sym 8C03DF84 TBinModel_release",
               "// @sym 8C18E370 __dla",
               "extern void **{G0};\n// @sym {p0} {G0}", "extern void *{G3};\n// @sym {p3} {G3}"],
        body="extern \"C\" void {fn}(void) {{\n    njReleaseTexture({G0}[0]);\n    syFree_wrap_8C011EC0({G0}[0]);\n    if ({G3})\n"
             "        TBinModel_release({G3}, 1);\n    if ({G0})\n        delete[] {G0};\n}}"),
    "relmt48": dict(
        phase=14,
        rep=0x8C080DD4, desc="liberation : modele (drapeau 1, sans test) puis texture, chaque globale remise a zero",
        require={"p1": 0x8C03DF84, "p3": 0x8C38A474, "p4": 0x8C011EC0, "i0": 1, "i1": 0, "i2": 0},
        decls=["extern \"C\" void njReleaseTexture(void *texlist);\n// @sym 8C38A474 njReleaseTexture",
               "extern \"C\" void syFree_wrap_8C011EC0(void *p);\n// @sym 8C011EC0 syFree_wrap_8C011EC0",
               "extern \"C\" void TBinModel_release(void *m, long free_self);\n// @sym 8C03DF84 TBinModel_release",
               "extern void *{G0};\n// @sym {p0} {G0}", "extern void *{G2};\n// @sym {p2} {G2}"],
        body="extern \"C\" void {fn}(void) {{\n    TBinModel_release({G0}, 1);\n    {G0} = 0;\n    njReleaseTexture({G2});\n"
             "    syFree_wrap_8C011EC0({G2});\n    {G2} = 0;\n}}"),
    "plsend60": dict(
        phase=14,
        rep=0x8C02688C, desc="envoi d'une sous-commande du joueur {k, 1, id}, sauf si le joueur est dans l'etat 2",
        require={"p0": 0x308, "p1": 0x8C036BEC, "i0": -4, "i1": 2, "i2": 26, "i3": 1, "i4": 32, "i6": 4},
        decls=["struct SendPlayer {{\n    char _pad_0000[0x20];\n    unsigned short id;\n    char _pad_0022[0x308 - 0x22];\n"
               "    short state;\n    long is_state2() {{ return state == 2; }}\n}};",
               "struct SubcommandHeader {{\n    unsigned char cmd;\n    unsigned char size;\n    unsigned short client;\n"
               "    SubcommandHeader() {{ cmd = 0x1A; size = 1; }}\n}};",
               "extern \"C\" void send_subcommand(void *p);\n// @sym 8C036BEC send_subcommand"],
        body="extern \"C\" void {fn}(SendPlayer *p) {{\n    if (!p || !p->is_state2()) {{\n        SubcommandHeader h;\n"
             "        h.cmd = {i5};\n        h.size = 1;\n        h.client = p->id;\n        send_subcommand(&h);\n    }}\n}}"),
    "run4_36": dict(
        phase=14,
        rep=0x8C0ECEC4, desc="quatre appels : le premier sans argument, les trois suivants avec l'objet",
        decls=["extern \"C\" void {F0}(void);\n// @sym {p0} {F0}", "extern \"C\" void {F1}(void *o);\n// @sym {p1} {F1}",
               "extern \"C\" void {F2}(void *o);\n// @sym {p2} {F2}", "extern \"C\" void {F3}(void *o);\n// @sym {p3} {F3}"],
        body="extern \"C\" void {fn}(void *o) {{\n    {F0}();\n    {F1}(o);\n    {F2}(o);\n    {F3}(o);\n}}"),
    "scroll84": dict(
        phase=14,
        rep=0x8C157700, desc="bornes de defilement d'un menu : {0, hauteur - 26 (- 2 si encadre)} passees a la barre (encadrement "
        "apres la barre)",
        require={"p2": 0x8C19A37C, "i0": -8, "i1": 0, "i2": 84, "i6": 120},
        check="M0 == '26.0f' and M1 == '2.0f' and v1 == v0 + 4 and v0 > 0x78",
        decls=["extern \"C\" void scroll_clamp_offset(void *scroll, void *pos, float *range);\n// @sym 8C19A37C scroll_clamp_offset",
               "struct SM_{a} {{\n    char _pad_0000[0x54];\n    float height;\n    char _pad_0058[0x78 - 0x58];\n"
               "    char pos[0x{v0:X} - 0x78];\n    void *scroll;\n    long framed;\n}};"],
        body="extern \"C\" void {fn}(SM_{a} *m) {{\n    if (m->scroll) {{\n        float r[2];\n        r[0] = 0.0f;\n"
             "        r[1] = m->height - 26.0f;\n        if (m->framed)\n            r[1] -= 2.0f;\n"
             "        scroll_clamp_offset(m->scroll, m->pos, r);\n    }}\n}}"),
    "scroll84b": dict(
        phase=14,
        rep=0x8C157700, desc="comme scroll84, encadrement avant la barre",
        require={"p2": 0x8C19A37C, "i0": -8, "i1": 0, "i2": 84, "i6": 120},
        check="M0 == '26.0f' and M1 == '2.0f' and v0 == v1 + 4 and v1 > 0x78",
        decls=["extern \"C\" void scroll_clamp_offset(void *scroll, void *pos, float *range);\n// @sym 8C19A37C scroll_clamp_offset",
               "struct SM_{a} {{\n    char _pad_0000[0x54];\n    float height;\n    char _pad_0058[0x78 - 0x58];\n"
               "    char pos[0x{v1:X} - 0x78];\n    long framed;\n    void *scroll;\n}};"],
        body="extern \"C\" void {fn}(SM_{a} *m) {{\n    if (m->scroll) {{\n        float r[2];\n        r[0] = 0.0f;\n"
             "        r[1] = m->height - 26.0f;\n        if (m->framed)\n            r[1] -= 2.0f;\n"
             "        scroll_clamp_offset(m->scroll, m->pos, r);\n    }}\n}}"),
    "dd262": dict(
        phase=14,
        rep=0x8C2146E0, desc="etat de liste de la fenetre de mots : selection, apercu, validation ou annulation, puis liste k",
        require={"p1": 0x8C2161D0, "p3": 0x8C21172C, "p6": 0x8C216398, "p7": 0x8C212A90, "p8": 0x8C20AC38, "p10": 0x8C05FF54,
                 "p11": 0x8C216230, "p12": 0x8C210BB8, "p15": 0x8C2138CC, "p16": 0x8C213D94, "p18": 0x8C213130},
        decls=["class TWindowDD_WS_Word;\nextern \"C\" {{\nlong TWindowDD_WS_Word_get_cursor(TWindowDD_WS_Word *w);\n"
               "short TWindowDD_WS_Word_get_cursor_word(TWindowDD_WS_Word *w);\nvoid TWindowDD_WS_Word_set_list(TWindowDD_WS_Word *w, long list);\n"
               "long input_pressed(long *depth, long button);\nlong word_select_get_number_kind(short word);\n"
               "long snd_play_se(long id, void *pos, long a, long b);\n}}\n// @sym 8C2161D0 TWindowDD_WS_Word_get_cursor\n"
               "// @sym 8C216230 TWindowDD_WS_Word_get_cursor_word\n// @sym 8C216398 TWindowDD_WS_Word_set_list\n"
               "// @sym 8C20AC38 input_pressed\n// @sym 8C210BB8 word_select_get_number_kind\n// @sym 8C05FF54 snd_play_se",
               "class TWindowDD : public TObject {{\npublic:\n    long list_depth;                 // +0x20\n    TWindowDD_WS_Word *windows[2];   // +0x24\n    char _pad_002C[0x88 - 0x2C];\n    long f_0088;                     // +0x88\n    long selection;                  // +0x8C\n    char _pad_0090[0x94 - 0x90];\n    unsigned long options;           // +0x94\n    char _pad_0098[0xB0 - 0x98];\n    long current_list_id;            // +0xB0\n    long list_to_open;               // +0xB4\n    long sub_state;                  // +0xB8\n    long resolve_selection(long list, long a, long cursor);   // 8C21172C\n    void preview_cursor_word();      // 8C212A90\n    void return_to_parent_list();    // 8C2138CC\n    long open_number_input();        // 8C213D94\n    void open_list();                // 8C213130\n    long accept_word(short word) {{\n        if (word_select_get_number_kind(word) != 7) {{\n            sub_state = 1;\n            return 1;\n        }}\n        return 0;\n    }}\n}};\n// @sym 8C21172C TWindowDD::resolve_selection\n// @sym 8C212A90 TWindowDD::preview_cursor_word\n// @sym 8C2138CC TWindowDD::return_to_parent_list\n// @sym 8C213D94 TWindowDD::open_number_input\n// @sym 8C213130 TWindowDD::open_list\n// @sym 8C21172C TWindowDD::resolve_selection\n// @sym 8C212A90 TWindowDD::preview_cursor_word\n"
               "// @sym 8C2138CC TWindowDD::return_to_parent_list\n// @sym 8C213D94 TWindowDD::open_number_input\n"
               "// @sym 8C213130 TWindowDD::open_list",
               "class DD_{a} : public TWindowDD {{\npublic:\n    void handle_list();\n}};"],
        mangled="handle_list__11DD_{a}",
        body="void DD_{a}::handle_list() {{\n    long done = 0;\n    switch (sub_state) {{\n    case 0: {{\n        long sel = resolve_selection(current_list_id, f_0088, TWindowDD_WS_Word_get_cursor(windows[list_depth]));\n        if (sel != selection) {{\n            selection = sel;\n            TWindowDD_WS_Word_set_list(windows[list_depth + 1], selection);\n        }}\n        preview_cursor_word();\n        if (input_pressed(&list_depth, 4)) {{\n            snd_play_se(0x50001, 0, 0, 0);\n            short word;\n            if (windows[list_depth])\n                word = TWindowDD_WS_Word_get_cursor_word(windows[list_depth]);\n            else\n                word = -1;\n            done = !accept_word(word);\n        }} else {{\n            long cancel = input_pressed(&list_depth, 2) || (options & 2);\n            if (cancel) {{\n                snd_play_se(0x50016, 0, 0, 0);\n                return_to_parent_list();\n            }}\n        }}\n        break;\n    }}\n    case 1:\n        done = open_number_input();\n        break;\n    }}\n    if (done) {{\n        list_to_open = {i18};\n        open_list();\n    }}\n}}"),
    "techit166": dict(
        phase=14, compiler="r3ide",
        rep=0x8C0AD554, desc="technique a impacts multiples : cible ignoree si son id est deja dans la liste, sinon ajoutee et "
        "attaquee par valeur {k, puissance} (slot 27)",
        require={"i0": -8, "i1": 0, "i2": 32, "i3": 1, "i4": 32, "i8": 31, "i9": 4, "i11": 108},
        check="v1 == v0 + 0x40 and 0x24 < v2 and v2 + 4 <= v3 and v3 + 4 <= v0",
        decls=["struct TecAttack {{ long kind; float power; }};",
               "class TecTarget : public TObject {{\npublic:\n    unsigned short id;\n    virtual void v04(); virtual void v05(); "
               "virtual void v06(); virtual void v07(); virtual void v08();\n    virtual void v09(); virtual void v10(); virtual void v11(); "
               "virtual void v12(); virtual void v13();\n    virtual void v14(); virtual void v15(); virtual void v16(); virtual void v17(); "
               "virtual void v18();\n    virtual void v19(); virtual void v20(); virtual void v21(); virtual void v22(); virtual void v23();\n"
               "    virtual void v24();\n    virtual void apply_attack(void *attacker, TecAttack a, long arg);\n}};",
               "class TH_{a} : public TObject {{\npublic:\n    void *owner;\n    char _pad_0024[0x{v2:X} - 0x24];\n"
               "    union {{ float power_; char _pad_p[0x{v3:X} - 0x{v2:X}]; }};\n    union {{ long attack_arg; char _pad_a[0x{v0:X} - 0x{v3:X}]; }};\n"
               "    unsigned short hit_ids[32];\n    long hit_count;\n    void on_hit_target(TecTarget *t);\n}};"],
        mangled="on_hit_target__11TH_{a}",
        body="void TH_{a}::on_hit_target(TecTarget *t) {{\n    long found = 0;\n    for (long i = 0; i < 32; i++) {{\n"
             "        if (hit_ids[i] == t->id)\n            found = 1;\n    }}\n    if (!found) {{\n        hit_ids[hit_count] = t->id;\n"
             "        hit_count++;\n        if (hit_count >= 32)\n            hit_count = 31;\n        TecAttack a;\n        a.power = power_;\n"
             "        a.kind = {i10};\n        t->apply_attack(owner, a, attack_arg);\n    }}\n}}"),
    "doorload162": dict(
        phase=14,
        rep=0x8C13297C, desc="chargement d'une porte a deux modeles : version ultime (8C2EE530 == 1 et difficulte 3 ou "
        "use_ultimate_maps) ou normale, PVM selon la version, texture [1] du modele",
        require={"p0": 0x8C18E3B4, "p2": 0x8C2EE530, "p3": 0x8C480EC0, "p4": 0x8C45C920, "p5": 0x440, "p6": 0x8C011ECC,
                 "p8": 0x8C03D954, "p11": 0x8C1188F0, "p13": 0x42C, "i0": 8, "i1": 1, "i2": 3, "i3": 1},
        decls=["extern long g_8C2EE530;\n// @sym 8C2EE530 g_8C2EE530", "extern long difficulty;\n// @sym 8C480EC0 difficulty",
               "extern long use_ultimate_maps;\n// @sym 8C45C920 use_ultimate_maps",
               "struct DoorBmlEntry {{ long f_0000, f_0004; void *object; void *texlist; }};\n"
               "struct DoorBinModel {{ char _pad_0000[0x42C]; DoorBmlEntry *entry; }};",
               "extern \"C\" void *malloc9(unsigned long size);\n// @sym 8C011ECC malloc9",
               "extern \"C\" void TBinModel_load_bml(void *m, long a, void *files, long b, long c, long d);\n"
               "// @sym 8C03D954 TBinModel_load_bml",
               "extern \"C\" void *LoadPvmFileTls(const char *name);\n// @sym 8C1188F0 LoadPvmFileTls",
               "// @sym 8C18E3B4 __nwa",
               "extern DoorBinModel *dm_{p10};\n// @sym {p10} dm_{p10}", "extern void **dx_{p1};\n// @sym {p1} dx_{p1}",
               "extern char {G7}[];\n// @sym {p7} {G7}", "extern char {G12}[];\n// @sym {p12} {G12}",
               "extern char {G9}[];\n// @sym {p9} {G9}"],
        body="extern \"C\" void {fn}(void) {{\n    dx_{p1} = new void *[2];\n"
             "    if (g_8C2EE530 == 1 && (difficulty == 3 || use_ultimate_maps == 1)) {{\n"
             "        DoorBinModel *m = (DoorBinModel *)malloc9(0x440);\n        if (m)\n            TBinModel_load_bml(m, 1, {G7}, 0, 0, 0);\n"
             "        dm_{p10} = m;\n        dx_{p1}[0] = LoadPvmFileTls({G9} + {i7});\n    }} else {{\n"
             "        DoorBinModel *m = (DoorBinModel *)malloc9(0x440);\n        if (m)\n            TBinModel_load_bml(m, 1, {G12}, 0, 0, 0);\n"
             "        dm_{p10} = m;\n        dx_{p1}[0] = LoadPvmFileTls({G9} + {i11});\n    }}\n    dx_{p1}[1] = dm_{p10}->entry->texlist;\n}}"),
    "empty4b": dict(
        phase=14,
        rep=0x8C0104FC, desc="fonction vide (rts ; nop) : membres apparus depuis la famille empty4 de match_candidates.py "
        "(phase 9), nommes d'apres leur adresse",
        decls=[],
        body="extern \"C\" void {fn}(void) {{}}"),
    "newtl34": dict(
        phase=14,
        rep=0x8C03D55C, desc="creation sans valeur rendue : new C(tl_N), taille dans le pool (variante de newtl32)",
        require={"p0": 0x8C4EA2E0, "p2": 0x8C122AC8},
        decls=["extern TObject *{G3};\n// @sym {p3} {G3}",
               "class {K4} : public TObject {{\npublic:\n    {K4}(TObject *parent);\n    char _pad_0020[0x{v1:X} - 0x20];\n}};\n"
               "// @sym {p4} {K4}::__ct"],
        body="extern \"C\" void {fn}(void) {{\n    new {K4}({G3});\n}}"),
    "objstate110": dict(
        phase=14,
        rep=0x8C0543C8, desc="envoi de l'etat d'un objet (6x0B) : position donnee ou lue dans map_object_states par l'indice "
        "de l'objet +0x84",
        require={"p0": 0x84, "p1": 0xB9F, "p2": 0x8C47F80C, "i0": -16, "i1": 11, "i2": 32, "i3": 3, "i4": 4, "i5": 16},
        decls=["struct ObjPos {{ short x, y; }};\nstruct ObjStateRef {{ char _pad_0000[4]; short index; }};\n"
               "struct StateObject {{\n    char _pad_0000[0x20];\n    unsigned short id;\n    char _pad_0022[0x84 - 0x22];\n"
               "    ObjStateRef *ref;\n}};\nstruct Sub6x0B {{\n    unsigned char cmd;\n    unsigned char size;\n    unsigned short client;\n"
               "    long x;\n    long index;\n}};\nextern ObjPos *map_object_states;\n// @sym 8C47F80C map_object_states",
               "extern \"C\" void {F3}(void *p);\n// @sym {p3} {F3}"],
        body="extern \"C\" void {fn}(StateObject *o, ObjPos *pos) {{\n    ObjPos p;\n    if (pos)\n        p = *pos;\n"
             "    else if (o->ref) {{\n        short k = o->ref->index;\n        if (k >= 0 && !(k > 0xB9F))\n"
             "            p = map_object_states[k];\n    }}\n    ObjStateRef *r = o->ref;\n    if (r) {{\n        Sub6x0B s;\n"
             "        s.cmd = 11;\n        s.size = 3;\n        s.client = o->id;\n        s.x = p.x;\n        s.index = r->index;\n"
             "        {F3}(&s);\n    }}\n}}"),
    "prow94": dict(
        phase=14,
        rep=0x8C0A9104, desc="ligne de l'editeur de particules : trois valeurs de l'objet edite affichees avec leurs libelles",
        require={"p0": 0x80, "p2": 0x8C0A8D08, "p3": 0x84, "p4": 0x400, "p5": 0x200, "i0": 4, "i3": 4, "i4": 44, "i7": 4,
                 "i8": 88, "i11": 4},
        check="i1 == i5 == i9",
        decls=["class ParticleEditorBase : public TObject {{\npublic:\n    char _pad_0020[0x80 - 0x20];\n    long row;\n    char *edited;\n"
               "    void print_value(void *value, char *label, long row, long flags);\n}};\n"
               "// @sym 8C0A8D08 ParticleEditorBase::print_value",
               "extern char {G1}[];\n// @sym {p1} {G1}",
               "class PE_{a} : public ParticleEditorBase {{\npublic:\n    void print_row();\n}};"],
        mangled="print_row__11PE_{a}",
        body="void PE_{a}::print_row() {{\n    print_value(edited + {i2}, {G1}, row - {n1}, 4);\n"
             "    print_value(edited + {i6}, {G1} + 44, row - {n1}, 0x400);\n    print_value(edited + {i10}, {G1} + 88, row - {n1}, 0x200);\n}}"),
    "photon254": dict(
        phase=14, compiler="r3ide",
        rep=0x8C1567EC, desc="rendu d'un photon : UV, position, etat Ninja sauve, modifie et restaure autour du dessin",
        require={"p1": 0x184, "p3": 0x8C0CD9A0, "p10": 0x8C58C910, "p18": 0x820, "p19": 0x800, "p22": 0x8C399030},
        check="v0 >= v21 + 16 and v21 >= 0x188",
        decls=["struct NjsArgb {{ float a, r, g, b; }};\nextern \"C\" {{\nvoid strip_uv_scroll_from_base(void *strip, short offset, long a);   // 8C0CD9A0\nvoid FUN_8c39ebd4(void);\nvoid FUN_8c39ec04(void);\nvoid njSetTexture(void *texlist);                       // 8C38F718\nvoid njPushMatrixEx(void);                              // 8C397DA8\nvoid njPopMatrixEx(void);                               // 8C397C50\nvoid njTranslate(void *m, float x, float y, float z);   // 8C38F8FC\nvoid njRotateY(void *m, long angle);                    // 8C38AED0\nvoid photon_set_draw_callback(void *o);                 // 8C13F2EC\nvoid njSetConstantAttr(unsigned long and_attr, unsigned long or_attr);   // 8C399026\nvoid njSetConstantMaterial(NjsArgb *m);                 // 8C399030\nvoid entity_draw_simple_motion(void *e);                // 8C01CC90\nvoid clear_object_node_callback(void *o);               // 8C13F320\n}}\n// @sym 8C0CD9A0 strip_uv_scroll_from_base\n// @sym 8C39EBD4 FUN_8c39ebd4\n// @sym 8C39EC04 FUN_8c39ec04\n// @sym 8C38F718 njSetTexture\n// @sym 8C397DA8 njPushMatrixEx\n// @sym 8C397C50 njPopMatrixEx\n// @sym 8C38F8FC njTranslate\n// @sym 8C38AED0 njRotateY\n// @sym 8C13F2EC photon_set_draw_callback\n// @sym 8C399026 njSetConstantAttr\n// @sym 8C399030 njSetConstantMaterial\n// @sym 8C01CC90 entity_draw_simple_motion\n// @sym 8C13F320 clear_object_node_callback\nextern unsigned long _nj_control_3d_flag_;      // 8C58C910\nextern NjsArgb _nj_constant_material_;          // 8C58C94C\nextern unsigned long _nj_constant_attr_and_;    // 8C58C944\nextern unsigned long _nj_constant_attr_or_;     // 8C58C948\nextern unsigned long saved_nj_control_3d_flag;  // 8C480060\nextern NjsArgb saved_nj_constant_material;      // 8C480064\nextern unsigned long saved_nj_constant_attr_and;   // 8C480074\nextern unsigned long saved_nj_constant_attr_or;    // 8C480078\n// @sym 8C58C910 _nj_control_3d_flag_\n// @sym 8C58C94C _nj_constant_material_\n// @sym 8C58C944 _nj_constant_attr_and_\n// @sym 8C58C948 _nj_constant_attr_or_\n// @sym 8C480060 saved_nj_control_3d_flag\n// @sym 8C480064 saved_nj_constant_material\n// @sym 8C480074 saved_nj_constant_attr_and\n// @sym 8C480078 saved_nj_constant_attr_or", "extern void *{G2};\n// @sym {p2} {G2}",
               "class PH_{a} : public TObject {{\npublic:\n    char _pad_0020[0x28 - 0x20];\n    void *texlist;\n"
               "    char _pad_002C[0x3C - 0x2C];\n    float pos[3];\n    char _pad_0048[0x64 - 0x48];\n    long angle_y;\n"
               "    char _pad_0068[0x184 - 0x68];\n    short uv_offset;\n    char _pad_0186[0x{v21:X} - 0x186];\n"
               "    union {{ NjsArgb color; char _pad_c[0x{v0:X} - 0x{v21:X}]; }};\n    long visible;\n    void render();\n}};"],
        mangled="render__11PH_{a}",
        body="void PH_{a}::render() {{\n    if (visible) {{\n        strip_uv_scroll_from_base({G2}, uv_offset, 0);\n        FUN_8c39ebd4();\n        njSetTexture(texlist);\n        njPushMatrixEx();\n        njTranslate(0, pos[0], pos[1], pos[2]);\n        njRotateY(0, angle_y);\n        photon_set_draw_callback(this);\n        saved_nj_control_3d_flag = _nj_control_3d_flag_;\n        saved_nj_constant_material = _nj_constant_material_;\n        saved_nj_constant_attr_and = _nj_constant_attr_and_;\n        saved_nj_constant_attr_or = _nj_constant_attr_or_;\n        _nj_control_3d_flag_ |= 0x820;\n        njSetConstantAttr(0xFFFFFFFF, 0x800);\n        njSetConstantMaterial(&color);\n        entity_draw_simple_motion(this);\n        _nj_constant_attr_and_ = saved_nj_constant_attr_and;\n        _nj_constant_attr_or_ = saved_nj_constant_attr_or;\n        _nj_constant_material_ = saved_nj_constant_material;\n        _nj_control_3d_flag_ = saved_nj_control_3d_flag;\n        clear_object_node_callback(this);\n        njPopMatrixEx();\n        FUN_8c39ec04();\n    }}\n}}"),
    "msg66": dict(
        phase=14,
        rep=0x8C1F1D14, desc="fenetre de message d'un avis : position et taille copiees de deux constantes, texte 0 du groupe k",
        require={"p2": 0x8C119A54, "p3": 0x8C477C80, "p4": 0x8C119B2C, "i0": -16, "i1": 8, "i2": 1, "i4": 16},
        check="i3 % 4 == 0 and i3 > 0",
        decls=["struct Size2f {{ float w, h; }};\nclass TWindowMessage;\nextern char ***language_text;\n// @sym 8C477C80 language_text\n"
               "extern \"C\" TWindowMessage *TWindowMessage_create_fit_height(Size2f *pos, Size2f *size);\n"
               "extern \"C\" void TWindowMessage_set_text(TWindowMessage *w, char *text, long a);\n"
               "// @sym 8C119A54 TWindowMessage_create_fit_height\n// @sym 8C119B2C TWindowMessage_set_text",
               "extern Size2f sz_{p0};\n// @sym {p0} sz_{p0}", "extern Size2f sz_{p1};\n// @sym {p1} sz_{p1}"],
        body="extern \"C\" TWindowMessage *{fn}(void) {{\n    Size2f pos = sz_{p0};\n    Size2f size = sz_{p1};\n"
             "    TWindowMessage *w = TWindowMessage_create_fit_height(&pos, &size);\n"
             "    TWindowMessage_set_text(w, language_text[{i3} / 4][0], 1);\n    return w;\n}}"),
    "pend58": dict(
        phase=14,
        rep=0x8C10688C, desc="attente d'un message de boutique : validation ou annulation, message suivant, etat suivant (+0x24)",
        require={"p0": 0x8C221174, "p1": 0x8C106B28, "p2": 0x8C106B60, "p4": 0x8C221014, "i0": 1},
        decls=["extern \"C\" long shop_message_window_is_idle(void);\n// @sym 8C221174 shop_message_window_is_idle",
               "extern \"C\" void shop_message_show(void *msg, long a);\n// @sym 8C221014 shop_message_show",
               "class ShopSeqBase : public TObject {{\npublic:\n    long state;\n    long next;\n    long pad_pressed_ok();\n"
               "    long pad_pressed_cancel();\n}};\n// @sym 8C106B28 ShopSeqBase::pad_pressed_ok\n"
               "// @sym 8C106B60 ShopSeqBase::pad_pressed_cancel",
               "extern void *{G3};\n// @sym {p3} {G3}", "extern long {G5};\n// @sym {p5} {G5}",
               "class SQ_{a} : public ShopSeqBase {{\npublic:\n    void show_pending_message();\n}};"],
        mangled="show_pending_message__11SQ_{a}",
        body="void SQ_{a}::show_pending_message() {{\n    if (shop_message_window_is_idle()) {{\n"
             "        if (pad_pressed_ok() || pad_pressed_cancel()) {{\n            shop_message_show({G3}, 1);\n            next = {G5};\n"
             "        }}\n    }}\n}}"),
    "yesno56": dict(
        phase=14, compiler="r3ide",
        rep=0x8C1D4278, desc="menu oui/non : priorite 30, curseur k, bit 0x10 de l'etat u16 +0x80",
        require={"p1": 0x8C157050, "p2": 0x8C0DC974, "p3": 0x8C1575B8, "p4": 0x80, "i1": 16},
        check="M0 == '30.0f'",
        decls=["struct ConfirmMenu {{\n    char _pad_0000[0x80];\n    unsigned short menu_flags;\n}};",
               "extern \"C\" ConfirmMenu *TWindowMenu_create_yes_no(void *items);\n// @sym 8C157050 TWindowMenu_create_yes_no",
               "extern \"C\" void TWindowBase_set_priority(ConfirmMenu *m, float p);\n// @sym 8C0DC974 TWindowBase_set_priority",
               "extern \"C\" void TWindowMenu_set_cursor(ConfirmMenu *m, long i);\n// @sym 8C1575B8 TWindowMenu_set_cursor",
               "extern char {G0}[];\n// @sym {p0} {G0}"],
        body="extern \"C\" ConfirmMenu *{fn}(void) {{\n    ConfirmMenu *m = TWindowMenu_create_yes_no({G0});\n"
             "    TWindowBase_set_priority(m, 30.0f);\n    TWindowMenu_set_cursor(m, {i0});\n    m->menu_flags |= 0x10;\n    return m;\n}}"),
    "phdtor82": dict(
        phase=14, compiler="r3ide",
        rep=0x8C14E740, desc="destructeur de photon : slot 18, particules, liste, spheres, parent TPhotonBlastBase",
        require={"p1": 0x8C13F240, "p2": 0x8C0542B0, "p3": 0x8C052480, "p4": 0x8C13EC90, "i0": 72},
        decls=["class TPhotonBlastBase : public TObject {{\npublic:\n    virtual ~TPhotonBlastBase();\n    virtual void v04(); virtual void v05(); "
               "virtual void v06(); virtual void v07(); virtual void v08();\n    virtual void v09(); virtual void v10(); virtual void v11(); "
               "virtual void v12(); virtual void v13();\n    virtual void v14(); virtual void v15();\n    virtual void release_effects();\n}};\n"
               "// @sym 8C13EC90 TPhotonBlastBase::__dt",
               "extern \"C\" void photon_free_particle_array(void *o);\n// @sym 8C13F240 photon_free_particle_array", "extern \"C\" void entity_list_remove(void *e);\n// @sym 8C0542B0 entity_list_remove",
               "extern \"C\" void entity_free_collision_spheres(void *e);\n// @sym 8C052480 entity_free_collision_spheres",
               "class {C0} : public TPhotonBlastBase {{\npublic:\n    virtual ~{C0}();\n}};\n// @sym {p0} __vt__10{C0}"],
        mangled="__dt__10{C0}",
        body="{C0}::~{C0}() {{\n    release_effects();\n    photon_free_particle_array(this);\n    entity_list_remove(this);\n"
             "    entity_free_collision_spheres(this);\n}}"),
    "phdtor70": dict(
        phase=14,
        rep=0x8C155E84, desc="destructeur de photon : slot 18, particules, parent TPhotonBlastBase",
        require={"p1": 0x8C13F240, "p2": 0x8C13EC90, "i0": 72},
        decls=["class TPhotonBlastBase : public TObject {{\npublic:\n    virtual ~TPhotonBlastBase();\n    virtual void v04(); virtual void v05(); "
               "virtual void v06(); virtual void v07(); virtual void v08();\n    virtual void v09(); virtual void v10(); virtual void v11(); "
               "virtual void v12(); virtual void v13();\n    virtual void v14(); virtual void v15();\n    virtual void release_effects();\n}};\n"
               "// @sym 8C13EC90 TPhotonBlastBase::__dt",
               "extern \"C\" void photon_free_particle_array(void *o);\n// @sym 8C13F240 photon_free_particle_array", "class {C0} : public TPhotonBlastBase {{\npublic:\n    virtual ~{C0}();\n}};\n// @sym {p0} __vt__10{C0}"],
        mangled="__dt__10{C0}",
        body="{C0}::~{C0}() {{\n    release_effects();\n    photon_free_particle_array(this);\n}}"),
    "killdt66": dict(
        phase=14,
        rep=0x8C0C6B24, desc="destructeur qui detruit (drapeau 1) un objet fils sans l'oublier, parent hors ligne",
        require={"p3": 0x8C4EA2E0, "p4": 0x8C122B3C, "i0": 1, "i1": 0},
        decls=["class {D2} : public TObject {{\npublic:\n    virtual ~{D2}();\n}};\n// @sym {p2} {D2}::__dt",
               "class {C0} : public {D2} {{\npublic:\n    virtual ~{C0}();\n    char _pad_0020[0x{v1:X} - 0x20];\n    TObject *child;\n}};\n"
               "// @sym {p0} __vt__10{C0}"],
        mangled="__dt__10{C0}",
        body="{C0}::~{C0}() {{\n    if (child)\n        child->m_flags |= 1;\n}}"),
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
            ok = bool(eval(k["check"], {"h16": lambda x: struct.unpack_from("<H", img, x - 0x8C000000)[0]},
                           fields(a, pool, imms, kind, mova_words(img, a, s))))
        if ok:
            out.append((a, pool, imms))
    return out


def mova_words(img, a, size):
    """[value] of the words addressed by the mova @(disp,pc),r0 of a function, in order of first use."""
    out, seen = [], set()
    for pc in range(a, a + size, 2):
        op, = struct.unpack_from("<H", img, pc - 0x8C000000)
        if op >> 8 == 0xC7:
            lit = (pc & ~3) + 4 + (op & 0xFF) * 4
            if lit not in seen:
                seen.add(lit)
                out.append(struct.unpack_from("<I", img, lit - 0x8C000000)[0])
    return out


def float_literal(v):
    """Exact C literal of the float whose bits are v (phase 14: constants loaded by mova)."""
    x = struct.unpack("<f", struct.pack("<I", v))[0]
    if x != x or x in (float("inf"), float("-inf")):
        return "0.0f"

    def same(t):
        return struct.unpack("<f", struct.pack("<f", float(t)))[0] == x
    t = next((f"{x:.{d}f}" for d in range(0, 10) if same(f"{x:.{d}f}")), None)
    if t is None:
        t = next(f"{x:.{d}g}" for d in range(1, 18) if same(f"{x:.{d}g}"))
    if "e" not in t and "." not in t:
        t += ".0"
    return t + "f"


def fields(a, pool, imms, kind="", movas=()):
    f = {"fn": f"{kind}_{a:08X}", "a": f"{a:08X}"}
    for i, v in enumerate(movas):
        f[f"M{i}"] = float_literal(v)
    for i, v in enumerate(pool):
        f[f"p{i}"] = f"{v:08X}"
        f[f"v{i}"] = v
        f[f"F{i}"] = f"{kind}_{v:08X}"
        f[f"G{i}"] = f"g_{v:08X}"
        f[f"C{i}"] = f"vt{v:08X}"
        f[f"D{i}"] = f"dt{v:08X}"
        f[f"K{i}"] = f"ct{v:08X}"
        f[f"X{i}"] = float_literal(v)
    for i, v in enumerate(imms):
        f[f"i{i}"] = v
        f[f"n{i}"] = -v
    return f


def emit(path, kinds):
    img = rom()
    game = mc.game_functions()
    target = Path(path).resolve()
    skip = tagged_addresses(target)
    decls, seen, defs, count, externs = [], {}, [], {}, {}
    compilers = {KINDS[k].get("compiler") for k in kinds}
    if len(compilers) > 1:
        raise SystemExit("match_siblings: kinds of different compilers in one file")
    for kind in kinds:
        k = KINDS[kind]
        count[kind] = 0
        sizes = dict((a, s) for a, s, _n, _src in game)
        for a, pool, imms in members(img, kind, game, skip):
            f = fields(a, pool, imms, kind, mova_words(img, a, sizes[a]))
            try:
                ds = [d.format(**f) for d in k["decls"]]
                body = k["body"].format(**f)
            except (KeyError, IndexError, ValueError) as e:
                print(f"match_siblings: {kind} {a:08X}: template error {e!r}", file=sys.stderr)
                continue
            if any(seen.get(d.split("\n")[0], d) != d for d in ds):
                continue
            # phase 14: a global declared with another type by another kind (extern T g_X;) is a conflict too
            ext = {m.group(2): m.group(0) for d in ds for m in re.finditer(r"^extern (?!\")[^;(]*?\b(\**)(\w+)(\[\])?;", d, re.M)}
            if any(externs.get(n, e) != e for n, e in ext.items()):
                continue
            externs.update(ext)
            for d in ds:
                if d.split("\n")[0] not in seen:
                    seen[d.split("\n")[0]] = d
                    decls.append(d)
            mangled = k.get("mangled", "_{fn}").format(**f)
            defs.append(f"// @addr {a:08X} {mangled}\n{body}")
            count[kind] += 1
    comp = compilers.pop()
    # phase 14: a families_p14* file is a phase 14 product even when it replays older kinds (p14b)
    hphase = 14 if "families_p14" in Path(path).name else max(KINDS[k].get("phase", 12) for k in kinds)
    head = [
        "// @hypothesis Familles de fonctions de meme forme qu'un representant prouve (phase %d,"
        % hphase,
        "//   %s) : instructions egales a celles du representant, immediats 8 bits et literal"
        % {13: "docs/57-units-6.md, representants dans families_p13_reps.cpp",
           14: "docs/64-units-7.md, representants dans families_p14_reps*.cpp, ceux des familles des phases 12 et "
               "13 dans leurs fichiers d'origine"}.get(
               hphase, "docs/52-units-5.md"),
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
    ] + sorted({f"#pragma {KINDS[kk]['pragma']}" for kk in kinds if "pragma" in KINDS[kk]}) + [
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
    # phase 13 (docs/57): without --kinds, a file named families_p13* gets the phase 13 kinds and
    # any other file the phase 12 kinds (families_p12.cpp keeps its content when regenerated)
    name = Path(path).name
    phase = 14 if "families_p14" in name else 13 if "families_p13" in name else 12
    # phase 14 (docs/64): families_p14_r3ide* receives the phase 14 kinds compiled by the R3 plug-in,
    # families_p14* the others
    r3ide = phase == 14 and "r3ide" in name
    kinds = (args[args.index("--kinds") + 1].split(",") if "--kinds" in args
             else [k for k in KINDS if KINDS[k].get("phase", 12) == phase
                   and (phase != 14 or (KINDS[k].get("compiler") == "r3ide") == r3ide)])
    emit(path, kinds)
    return 0


if __name__ == "__main__":
    sys.exit(main())
