#!/usr/bin/env python3
"""Proof sources for the static initializers that fill tables of pointers to member functions
(phase 12, chantier US1, docs/52-units-5.md; patterns P4.16, P4.18 and P4.23 of docs/45).

The state machines of some enemies and bosses (TObjEneSlimeOne, TObjEnePanarms, TObjEnePanBARA,
TBoss4Type1/2/3, TBoss4DarkFalz) keep a global table of states; each state holds pointers to
member functions (12-byte triplets {this delta, vtable index, function}). mwshc cannot place
these triplets in initialized data: it emits a "__sinit" function that copies each triplet from
an anonymous constant (a null member pointer is copied from __ptmf_null, 8C292AE0). The copy
order is the order of the initializer, scheduled by the compiler.

This tool reads the sinit in build/baserom.bin with a small symbolic SH-4 interpreter (mov.l
loads and stores, address arithmetic, bra) to learn, for every state and every member-pointer
field, whether it is copied, and from which constant (the function is the third word of the
constant). It then writes a source that declares the class (methods named after their address,
f_8C0F90B4: independent of the names of the export), the state structure and the table, and
tags the sinit with "// @addr ADDR __sinit". The fields that are not member pointers (state
name, next state) are static data that the sinit never touches: they are declared as longs
initialized to 0. Member-pointer fields left out of an initializer (none in the image except
the end of an entry) are zero in .bss and not copied.

The anonymous constants are local data of the unit (relocations masked); the table itself and
__ptmf_null are checked by "@sym" (the table is declared extern and defined in another unit
of the proof: mw_compare.py compares code only).

Usage: python3 tools/match_sinit.py [--list] [NAME...] [-o FILE]
  without NAME: every table of TABLES; --list prints the layouts found in the image.
"""

import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PTMF_NULL = 0x8C292AE0

# name: (sinit address, size, class, table address, entry size, member-pointer offsets,
#        offsets of the other (long) fields, struct name, field names)
TABLES = {
    "TObjEneSlimeOne": (0x8C28D798, 618, "TObjEneSlimeOne", 0x8C315E94, 24, [0, 12], [],
                        ["enter", "update"]),
    "TObjEnePanarms": (0x8C28DB94, 578, "TObjEnePanarms", 0x8C31C5E8, 24, [0, 12], [],
                       ["enter", "update"]),
    "TObjEnePanBARA": (0x8C28DEAC, 698, "TObjEnePanBARA", 0x8C3226A0, 24, [0, 12], [],
                       ["enter", "update"]),
    "TBoss4Type2": (0x8C28E3E4, 870, "TBoss4Type2", 0x8C331D20, 44, [8, 20, 32], [0, 4],
                    ["enter", "host", "update"]),
    "TBoss4Type1": (0x8C28E86C, 692, "TBoss4Type1", 0x8C332314, 44, [8, 20, 32], [0, 4],
                    ["enter", "host", "update"]),
    "TBoss4DarkFalz": (0x8C28EBF0, 1278, "TBoss4DarkFalz", 0x8C332B50, 52, [4, 16, 28, 40], [0],
                       ["enter", "exit_", "host", "update"]),
    "TBoss4Type3": (0x8C28F268, 1056, "TBoss4Type3", 0x8C333180, 44, [8, 20, 32], [0, 4],
                    ["enter", "host", "update"]),
    # phase 19 (docs/87-units-12.md): menu of the character creation (10 entries of 20 bytes:
    # two words, then the handler cm_main_menu_open_*), class name descriptive only
    "CMMainMenu": (0x8C28D5C4, 220, "CMMainMenu", 0x8C30C830, 20, [8], [0, 4], ["handler"]),
}


# Phase 19 (docs/87-units-12.md): symbols/functions.csv gives the size of the code before the
# literal pool that the two largest sinits jump over ("bra"); the copies go on after the pool.
# The emulation covers the whole span (start of the next function minus this one).
SPAN = {"TBoss4DarkFalz": 0x8C28F268 - 0x8C28EBF0, "TBoss4Type3": 0x8C28F7F4 - 0x8C28F268}


def rom():
    return (ROOT / "build" / "baserom.bin").read_bytes()


def emulate(img, a, size):
    """{destination address: source address} of the 32-bit copies done by the sinit."""
    def w(x):
        return struct.unpack_from("<I", img, x - 0x8C000000)[0]

    def h(x):
        return struct.unpack_from("<H", img, x - 0x8C000000)[0]

    def s8(x):
        return x - 256 if x > 127 else x
    SP = 0x7FFF0000
    R = [None] * 16
    R[15] = ("c", SP)
    mem = {}

    def ld(x):
        return mem.get(x, ("m", x))

    def c(x):
        return x is not None and x[0] == "c"
    pc, target, done = a, None, False
    while pc < a + size:
        op = h(pc)
        if done:  # delay slot of the rts executed: the pool follows
            break
        n, m = (op >> 8) & 15, (op >> 4) & 15
        if op >> 12 == 0xA:  # bra over a literal pool
            d = op & 0xFFF
            target = pc + 4 + 2 * (d - 0x1000 if d >= 0x800 else d)
            pc += 2
            continue
        if op >> 12 == 0xD:
            R[n] = ("c", w((pc & ~3) + 4 + (op & 255) * 4))
        elif op >> 12 == 0xE:
            R[n] = ("c", s8(op & 255))
        elif op >> 12 == 0x7:
            R[n] = ("c", (R[n][1] + s8(op & 255)) & 0xFFFFFFFF) if c(R[n]) else None
        elif op & 0xF00F == 0x6003:
            R[n] = R[m]
        elif op & 0xF00F == 0x300C:
            R[n] = ("c", (R[n][1] + R[m][1]) & 0xFFFFFFFF) if c(R[n]) and c(R[m]) else None
        elif op & 0xF00F == 0x6002:
            R[n] = ld(R[m][1]) if c(R[m]) else None
        elif op >> 12 == 0x5:
            R[n] = ld(R[m][1] + (op & 15) * 4) if c(R[m]) else None
        elif op & 0xF00F == 0x000E:
            R[n] = ld(R[0][1] + R[m][1]) if c(R[0]) and c(R[m]) else None
        elif op & 0xF00F == 0x0006:
            mem[R[0][1] + R[n][1]] = R[m]
        elif op & 0xF00F == 0x2002:
            mem[R[n][1]] = R[m]
        elif op >> 12 == 0x1:
            mem[R[n][1] + (op & 15) * 4] = R[m]
        elif op & 0xF00F == 0x2006:
            R[n] = ("c", R[n][1] - 4)
            mem[R[n][1]] = R[m]
        elif op & 0xF00F == 0x6006:
            R[n] = ld(R[m][1])
            R[m] = ("c", R[m][1] + 4)
        elif op in (0x000B, 0x0009, 0x4F22, 0x4F26):
            pass
        else:
            raise SystemExit(f"match_sinit: unknown instruction {op:04X} at {pc:08X}")
        if target is not None:
            pc, target = target, None
            continue
        if op == 0x000B:
            done = None  # stop after the delay slot
        elif done is None:
            done = True
            break
        pc += 2
    return {k: v[1] for k, v in mem.items() if not (SP - 0x1000 <= k <= SP) and v and v[0] == "m"}


def layout(img, name):
    sa, size, cls, tab, esz, offs, longs, fields = TABLES[name]
    st = emulate(img, sa, SPAN.get(name, size))
    w = lambda x: struct.unpack_from("<I", img, x - 0x8C000000)[0]  # noqa: E731
    n = max(st) - tab
    count = n // esz + 1
    entries = []
    for i in range(count):
        e = []
        for o in offs:
            d = tab + i * esz + o
            if d not in st:
                e.append(None)              # omitted (zero in .bss, not copied)
                continue
            src = st[d]
            if any(st.get(d + k) != src + k for k in (4, 8)):
                raise SystemExit(f"match_sinit: {name}: triplet at {d:08X} not copied word by word")
            if src == PTMF_NULL:
                e.append(0)
            else:
                if (w(src), w(src + 4)) != (0, 0xFFFFFFFF):
                    raise SystemExit(f"match_sinit: {name}: constant {src:08X} is not a non-virtual ptmf")
                e.append(w(src + 8))
        while e and e[-1] is None:
            e.pop()
        if None in e:
            raise SystemExit(f"match_sinit: {name}: member pointer missing inside entry {i}")
        entries.append(e)
    return entries


def source(img, name):
    sa, size, cls, tab, esz, offs, longs, fields = TABLES[name]
    entries = layout(img, name)
    funcs = sorted({f for e in entries for f in e if f})
    stname = f"{cls}State"
    out = [
        f"// @hypothesis __sinit de la table d'etats de {cls} ({sa:08X}, {size} octets) : {len(entries)} etats de",
        f"//   {esz} octets ({', '.join(fields)} : pointeurs de membres) en {tab:08X} ; chaque pointeur non nul",
        "//   est copie depuis une constante anonyme, un pointeur nul depuis __ptmf_null (docs/45 P4.16, P4.18,",
        "//   P4.23 ; phase 12, docs/52-units-5.md).",
        f"// @confirms symbols/functions.csv {sa:08X}",
        "// @flags -O4",
        "// @compiler r3ide",
        "//   (l'ordre des chargements ne correspond qu'avec le plug-in R3 du 2 juin 2000)",
        "//",
        f"// GENERE par python3 tools/match_sinit.py {name} : ne pas modifier a la main.",
        "// Methodes nommees d'apres leur adresse ; champs non pointeurs (nom de l'etat, etat suivant) a 0.",
        "",
        f"class {cls} {{",
        "public:",
    ]
    out += [f"    void f_{f:08X}();" for f in funcs]
    out += ["};", f"typedef void ({cls}::*{cls}Func)();", f"struct {stname} {{"]
    flds = sorted([(o, "long", f"f_{o:02X}") for o in longs] + [(o, f"{cls}Func", fields[i]) for i, o in enumerate(offs)])
    pos = 0
    for o, t, nm in flds:
        assert o == pos, (name, o, pos)
        out.append(f"    {t} {nm};")
        pos = o + (4 if t == "long" else 12)
    assert pos == esz, (name, pos, esz)
    out.append("};")
    out.append(f"extern {stname} {cls[0].lower() + cls[1:]}_states[{len(entries)}];")
    tn = f"{cls[0].lower() + cls[1:]}_states"
    out.append(f"// @sym {tab:08X} {tn}")
    out.append(f"// @sym {PTMF_NULL:08X} __ptmf_null")
    out.append(f"{stname} {tn}[{len(entries)}] = {{")
    for e in entries:
        vals = ["0"] * len(longs) + [("0" if f == 0 else f"&{cls}::f_{f:08X}") for f in e]
        out.append("    {" + ", ".join(vals) + "},")
    out.append("};")
    out.append(f"// @addr {sa:08X} __sinit")
    return "\n".join(out) + "\n"


def main():
    args = sys.argv[1:]
    img = rom()
    path = None
    if "-o" in args:
        path = args[args.index("-o") + 1]
        del args[args.index("-o"): args.index("-o") + 2]
    if "--list" in args:
        for name in TABLES:
            ents = layout(img, name)
            print(name, len(ents), "states", sum(1 for e in ents for f in e if f == 0), "null",
                  sum(1 for e in ents for f in e if f), "functions")
        return 0
    names = args or list(TABLES)
    text = "".join(source(img, n) for n in names)
    if path:
        Path(path).write_text(text)
        print(" ".join(names), "->", path)
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
