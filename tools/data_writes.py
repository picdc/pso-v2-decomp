#!/usr/bin/env python3
"""Writes into game_data: which data of the mixed rodata/data block are variables (phase 115,
specs/114-mutability-1, docs/219).

Why: DreamcastRE.java (dc-re-ghidra, markReadOnlyAsConstant) gives the CONSTANT mutability to every
datum whose references are all reads. The decompiler then folds the value of the RAM image in place
of the read. Right for a table, a string or a float that is never written; wrong for a variable that
is written by base + offset (no write reference in Ghidra): TLobbyBall_render 8C24154C lost its
switch (docs/218 §3, docs/45 P1.25). tools/ghidra/ApplyMutability.java (right after DreamcastRE)
reads this file and gives the normal mutability back to every CONSTANT datum of game_data that
overlaps a row (the other writable blocks are reset without a list).

Evidence (one row per written range and kind):
  store    a store whose address is a constant: the base register holds a literal of a pool
           (mov.l/mov.w @(disp,PC), mova), maybe moved (mov), shifted by add #imm or by add of two
           constants; forms mov.{b,w,l} Rm,@Rn / @-Rn / @(disp,Rn) / @(R0,Rn) (R0 constant too),
           mov.{b,w} R0,@(disp,Rn), fmov FRm,@Rn / @-Rn / @(R0,Rn), movca.l, tas.b. Size = store size.
  indexed  a store through base + unknown index: @(R0,Rn) with one constant register, or @Rn where
           Rn = constant + unknown register, or a pointer walking in a loop (two constants that meet
           at a join, less than 64 KiB apart: struct copies, array resets). Row = from the base up to
           the next address of game_data that a pool literal points to (next object known to the
           code; flash_reg_load 8C23D7C4 copies 32 bytes to 8C345F78, the next object is 8C345F98).
  dumps    the word differs between the 23 RAM dumps.
  disc     the word of the image decoded from the disc (build/disc/disc-image.bin,
           tools/decode_disc_image.py) differs from build/baserom.bin: written at run time (static
           constructors, handler tables filled at boot). Optional input: without the disc image,
           the `disc` rows of the existing CSV are kept as they are (reconstruction identical without
           tools/external).

Read-only SDK data (phase 116, docs/220): the same `store` rows are written for the initialized
read-only blocks of RO_BLOCKS (sdk_text: SDK variables that keep one value in every dump, so
memory_map.py does not carve them out; _nj_direct_culling_mode_ 8C410D10, written by
njCnkDirectCullingMode). A store into a literal of a pool is not kept, except (phase 118, docs/222
§4) a store `mov.{b,w,l} Rm,@r0` whose r0 comes from a `mova` of that literal at most 4 instructions
before: the interrupt stubs syIntExpISRTop 8C3797AC and 8C37980A save r0 into their own pool word
(8C3797D8, 8C379834) and reload it with `mov.l @(disp,PC),r0` before jumping to the master handler
(the decompiler said "Read-only address is written"). ApplyMutability.java (call
`writable`) gives these data the WRITABLE mutability when a listed store is an instruction of a
function; without it, the decompiler folds the value of the dump (njCnkDirectTextureD8 lost
~360 bytes of code behind `_nj_direct_culling_mode_ == 0x8000000`).

Register tracking: data flow over the code of the r-x blocks of symbols/memory-map.csv (game_text,
sinit_text, sdk_text), decoded linearly; no function list is needed (no dependence on the previous
pass). Edges: fall-through, bt/bf (delay slot of bt.s/bf.s on both ways), bra, return of calls
(bsr, bsrf, jsr: r0-r7 are lost), switch cases of symbols/jump-tables.csv. A pool word or a jump
table is data: the flow stops there. Join: a register keeps a value only if every predecessor agrees
(pointers walking in a loop: see `indexed`). Entry of a block without predecessor: nothing known.
Not seen: writes by a callee through a pointer argument (memcpy, constructors, methods), GBR stores.
Those are caught by the dumps and the disc when the value changes.

CSV: symbols/data-writes.csv  start,size,kind,count,provenance,confidence,note
  start/size: written range (hex, bytes); count: number of stores (store/indexed) or words
  (dumps/disc); note: the first store addresses (at most 4).

Usage: tools/data_writes.py            write symbols/data-writes.csv
       tools/data_writes.py --check    exit 1 if the file differs from a fresh computation
       tools/data_writes.py --stats    counts only
Deterministic, no Ghidra.
"""
import argparse
import bisect
import csv
import io
import struct
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
B = 0x8C000000
BASEROM = ROOT / "build" / "baserom.bin"
DISC_IMAGE = ROOT / "build" / "disc" / "disc-image.bin"
OUT = ROOT / "symbols" / "data-writes.csv"
FIELDS = ["start", "size", "kind", "count", "provenance", "confidence", "note"]
CODE_BLOCKS = ("game_text", "sinit_text", "sdk_text")
TARGET_BLOCK = "game_data"
RO_BLOCKS = ("sdk_text",)  # phase 116: `store` rows only, read by ApplyMutability.java (writable)
WALK_SPAN = 0x10000  # two constants that meet at a join: a pointer walking an array

# Register value: None (unknown), int (exact constant), or ("d", base) = base + unknown offset.


def u16(rom, a):
    return rom[a - B] | (rom[a - B + 1] << 8)


def u32(rom, a):
    return struct.unpack_from("<I", rom, a - B)[0]


def read_map():
    with (ROOT / "symbols" / "memory-map.csv").open() as f:
        return [(int(r["start"], 16), int(r["end"], 16), r["name"], r["perms"]) for r in csv.DictReader(f)]


def read_tables():
    """jump address -> case targets; set of table byte addresses (data)."""
    jumps, data = {}, set()
    size = {"word": 4, "half": 2, "byte": 1}
    with (ROOT / "symbols" / "jump-tables.csv").open() as f:
        for r in csv.DictReader(f):
            jumps[int(r["jump"], 16)] = sorted({int(t, 16) for t in r["targets"].split()})
            t = int(r["table"], 16)
            n = size[r["format"]] * int(r["entries"])
            data.update(range(t & ~1, t + n, 2))
    return jumps, data


def join(a, b):
    if a == b:
        return a
    if a is None or b is None:
        return None
    ba = a if isinstance(a, int) else a[1]
    bb = b if isinstance(b, int) else b[1]
    if abs(ba - bb) < WALK_SPAN:
        return ("d", min(ba, bb))
    return None


def add(a, b):
    if isinstance(a, int) and isinstance(b, int):
        return (a + b) & 0xFFFFFFFF
    if isinstance(a, int):
        return ("d", a)
    if isinstance(b, int):
        return ("d", b)
    if a is not None:
        return a  # derived + something: still derived from the same base
    if b is not None:
        return b
    return None


def addimm(a, imm):
    if isinstance(a, int):
        return (a + imm) & 0xFFFFFFFF
    return a  # derived stays derived, None stays None


class Analysis:
    def __init__(self, rom):
        self.rom = rom
        self.map = read_map()
        self.jumps, self.tabledata = read_tables()
        self.code = [(s, e) for s, e, n, p in self.map if n in CODE_BLOCKS]
        self.target = [(s, e) for s, e, n, p in self.map if n == TARGET_BLOCK]
        # phase 116: initialized read-only blocks (sdk_text: SDK data words that keep their value in
        # every dump, so they are not carved out by memory_map.py)
        self.readonly = [(s, e) for s, e, n, p in self.map if n in RO_BLOCKS and "w" not in p]

    def in_code(self, a):
        return any(s <= a < e for s, e in self.code)

    def in_target(self, a):
        return any(s <= a < e for s, e in self.target)

    def in_readonly(self, a):
        return any(s <= a < e for s, e in self.readonly)

    # ---- decoding -----------------------------------------------------------------------------
    def pool_words(self):
        """Addresses of literal pool halfwords (loaded by mov.l/mov.w @(disp,PC), mova) in code."""
        data = set(self.tabledata)
        objects = set()
        for s, e in self.code:
            for pc in range(s, e, 2):
                op = u16(self.rom, pc)
                hi = op >> 12
                if hi == 0xD:
                    a = (pc & ~3) + 4 + (op & 0xFF) * 4
                    if s <= a < e:
                        data.add(a); data.add(a + 2)
                        v = u32(self.rom, a)
                        if self.in_target(v):
                            objects.add(v)
                elif hi == 0x9:
                    a = pc + 4 + (op & 0xFF) * 2
                    if s <= a < e:
                        data.add(a)
        self.objects = sorted(objects)
        return data

    def run(self):
        rom = self.rom
        data = self.pool_words()
        self.pooldata = data
        # Successors. Delay slot j of a branch i carries the transfer of i.
        succ = {}
        call_after = set()  # edges j -> j+2 after a call: r0..r7 lost
        for s, e in self.code:
            pc = s
            while pc < e:
                if pc in data:
                    pc += 2
                    continue
                op = u16(rom, pc)
                hi = op >> 12
                nxt = [pc + 2]
                if op in (0x000B, 0x002B):                       # rts, rte
                    succ[pc] = [pc + 2]
                    succ[pc + 2] = []
                    pc += 4
                    continue
                if hi == 0xA:                                     # bra
                    d = op & 0xFFF
                    d = d - 0x1000 if d & 0x800 else d
                    succ[pc] = [pc + 2]
                    succ[pc + 2] = [pc + 4 + 2 * d]
                    pc += 4
                    continue
                if hi == 0xB or (hi == 0 and (op & 0xFF) == 0x03) or (hi == 4 and (op & 0xFF) == 0x0B):
                    # bsr, bsrf, jsr: delay slot then return
                    succ[pc] = [pc + 2]
                    succ[pc + 2] = [pc + 4]
                    call_after.add(pc + 2)
                    pc += 4
                    continue
                if (hi == 0 and (op & 0xFF) == 0x23) or (hi == 4 and (op & 0xFF) == 0x2B):  # braf, jmp
                    succ[pc] = [pc + 2]
                    succ[pc + 2] = list(self.jumps.get(pc, []))
                    pc += 4
                    continue
                if hi == 0x8 and ((op >> 8) & 0xF) in (0x9, 0xB, 0xD, 0xF):  # bt, bf, bt.s, bf.s
                    d = op & 0xFF
                    d = d - 0x100 if d & 0x80 else d
                    t = pc + 4 + 2 * d
                    if ((op >> 8) & 0xF) in (0xD, 0xF):
                        succ[pc] = [pc + 2]
                        succ[pc + 2] = [t, pc + 4]
                        pc += 4
                    else:
                        succ[pc] = [t, pc + 2]
                        pc += 2
                    continue
                succ[pc] = nxt
                pc += 2
        # Keep only edges to decoded instructions.
        for a in succ:
            succ[a] = [t for t in succ[a] if t in succ]
        preds = defaultdict(list)
        for a, ts in succ.items():
            for t in ts:
                preds[t].append(a)
        self.succ, self.preds, self.call_after = succ, preds, call_after
        self.flow()

    def flow(self):
        """Constant propagation, instruction by instruction, worklist in address order."""
        import heapq
        rom = self.rom
        succ, preds = self.succ, self.preds
        state_in = {}
        out = {}
        work = []
        for a in succ:
            if not preds.get(a):
                state_in[a] = (None,) * 16
            heapq.heappush(work, a)
        inwork = set(work)
        while work:
            a = heapq.heappop(work)
            inwork.discard(a)
            if preds.get(a):
                ins = []
                for p in preds[a]:
                    if p not in out:
                        continue
                    st = out[p]
                    if p in self.call_after and a == p + 2:
                        st = (None,) * 8 + st[8:]
                    ins.append(st)
                if not ins:
                    continue
                s = list(ins[0])
                for st in ins[1:]:
                    s = [join(x, y) for x, y in zip(s, st)]
                s = tuple(s)
            else:
                s = state_in[a]
            state_in[a] = s
            o = self.transfer(a, u16(rom, a), s, None)
            if out.get(a) != o:
                out[a] = o
                for t in succ[a]:
                    if t not in inwork:
                        inwork.add(t)
                        heapq.heappush(work, t)
        self.state_in = state_in

    def collect(self):
        stores = []  # (kind, address, size, pc)
        for a in sorted(self.state_in):
            self.transfer(a, u16(self.rom, a), self.state_in[a], stores)
        return stores

    def transfer(self, pc, op, s, stores):
        """State after instruction op at pc; append (kind, address, size, pc) for stores."""
        r = list(s)
        hi, n, m, lo = op >> 12, (op >> 8) & 0xF, (op >> 4) & 0xF, op & 0xF

        def st(addr_val, size):
            if stores is None or addr_val is None:
                return
            if isinstance(addr_val, int):
                stores.append(("store", addr_val, size, pc))
            else:
                stores.append(("indexed", addr_val[1], 0, pc))

        def idx(base, index, size):
            if stores is None:
                return
            if isinstance(base, int) and isinstance(index, int):
                stores.append(("store", (base + index) & 0xFFFFFFFF, size, pc))
            else:
                for v in (base, index):
                    if v is not None:
                        stores.append(("indexed", v if isinstance(v, int) else v[1], 0, pc))

        if hi == 0xD:                                            # mov.l @(disp,PC),Rn
            a = (pc & ~3) + 4 + (op & 0xFF) * 4
            r[n] = u32(self.rom, a)
        elif hi == 0x9:                                          # mov.w @(disp,PC),Rn
            a = pc + 4 + (op & 0xFF) * 2
            v = u16(self.rom, a)
            r[n] = (v - 0x10000 if v & 0x8000 else v) & 0xFFFFFFFF
        elif hi == 0xE:                                          # mov #imm,Rn
            v = op & 0xFF
            r[n] = (v - 0x100 if v & 0x80 else v) & 0xFFFFFFFF
        elif hi == 0x7:                                          # add #imm,Rn
            v = op & 0xFF
            r[n] = addimm(r[n], v - 0x100 if v & 0x80 else v)
        elif hi == 0xC:
            if n == 0x7:                                         # mova
                r[0] = (pc & ~3) + 4 + (op & 0xFF) * 4
            elif n in (0x4, 0x5, 0x6, 0x9, 0xA, 0xB):            # loads from GBR, and/xor/or #imm
                r[0] = None
        elif hi == 0x6:
            if lo == 0x3:                                        # mov Rm,Rn
                r[n] = r[m]
            else:
                r[n] = None
                if lo in (0x4, 0x5, 0x6) and m != n:             # @Rm+ : Rm changes
                    r[m] = addimm(r[m], 1 << (lo - 4))
        elif hi == 0x3:
            if lo == 0xC:                                        # add Rm,Rn
                r[n] = add(r[n], r[m])
            elif lo in (0x0, 0x2, 0x3, 0x5, 0x6, 0x7, 0xD):      # cmp, dmul: no Rn write
                pass
            else:
                r[n] = None
        elif hi == 0x2:
            if lo in (0x0, 0x1, 0x2):                            # mov.x Rm,@Rn
                st(r[n], 1 << lo)
            elif lo in (0x4, 0x5, 0x6):                          # mov.x Rm,@-Rn
                size = 1 << (lo - 4)
                r[n] = addimm(r[n], -size)
                st(r[n], size)
            elif lo in (0x7, 0x8, 0xC, 0xE, 0xF):                # div0s, tst, cmp/str, mulu, muls
                pass
            else:
                r[n] = None
        elif hi == 0x1:                                          # mov.l Rm,@(disp,Rn)
            st(addimm(r[n], lo * 4) if r[n] is not None else None, 4)
        elif hi == 0x5:                                          # mov.l @(disp,Rm),Rn
            r[n] = None
        elif hi == 0x8:
            if n in (0x0, 0x1):                                  # mov.{b,w} R0,@(disp,Rn)
                size = 1 << n
                st(addimm(r[m], lo * size) if r[m] is not None else None, size)
            elif n in (0x4, 0x5):                                # mov.{b,w} @(disp,Rm),R0
                r[0] = None
        elif hi == 0x0:
            if lo in (0x4, 0x5, 0x6):                            # mov.x Rm,@(R0,Rn)
                idx(r[n], r[0], 1 << (lo - 4))
            elif lo in (0xC, 0xD, 0xE, 0x2, 0xA):                # loads @(R0,Rm), stc, sts
                r[n] = None
            elif lo == 0x9 and m == 0x2:                         # movt
                r[n] = None
            elif lo == 0x3 and m == 0xC:                         # movca.l R0,@Rn
                st(r[n], 4)
            elif lo == 0xF:                                      # mac.l @Rm+,@Rn+
                r[n] = addimm(r[n], 4); r[m] = addimm(r[m], 4)
        elif hi == 0x4:
            low8 = op & 0xFF
            if low8 == 0x1B:                                     # tas.b @Rn
                st(r[n], 1)
            elif lo in (0x2, 0x3):                               # sts.l/stc.l to @-Rn
                r[n] = addimm(r[n], -4)
                st(r[n], 4)
            elif lo in (0x6, 0x7):                               # lds.l/ldc.l @Rn+
                r[n] = addimm(r[n], 4)
            elif lo in (0xA, 0xE) or low8 in (0x0B, 0x2B, 0x11, 0x15):  # lds, ldc, jsr, jmp, cmp/pz, cmp/pl
                pass
            elif lo == 0xF:                                      # mac.w @Rm+,@Rn+
                r[n] = addimm(r[n], 2); r[m] = addimm(r[m], 2)
            else:                                                # shifts, rotations, shad, shld
                r[n] = None
        elif hi == 0xF:
            if lo == 0xA:                                        # fmov FRm,@Rn
                st(r[n], 4)
            elif lo == 0xB:                                      # fmov FRm,@-Rn
                r[n] = addimm(r[n], -4)
                st(r[n], 4)
            elif lo == 0x7:                                      # fmov FRm,@(R0,Rn)
                idx(r[n], r[0], 4)
            elif lo == 0x9:                                      # fmov @Rm+,FRn
                r[m] = addimm(r[m], 4)
        # 0xA, 0xB: bra/bsr, no register written
        return tuple(r)


def mova_self_store(rom, pc, a):
    """Phase 118: the store at pc is `mov.{b,w,l} Rm,@r0` and r0 was set by a `mova` of the word of a
    at most 4 instructions before (a pool word used as a variable by its own code)."""
    op = u16(rom, pc)
    if op & 0xFF0C != 0x2000 or op & 3 == 3:
        return False
    for k in range(1, 5):
        o = u16(rom, pc - 2 * k)
        if o >> 8 == 0xC7:
            return ((pc - 2 * k) & ~3) + 4 + (o & 0xFF) * 4 == a & ~3
    return False


def code_rows(rom):
    an = Analysis(rom)
    an.run()
    stores = an.collect()
    by = defaultdict(list)
    for kind, a, size, pc in stores:
        if an.in_target(a) or (kind == "store" and an.in_readonly(a)
                               and (a not in an.pooldata or mova_self_store(rom, pc, a))):
            by[(a, size, kind)].append(pc)
    rows = []
    for (a, size, kind), pcs in by.items():
        pcs = sorted(set(pcs))
        note = "ecrit par " + " ".join(f"{p:08X}" for p in pcs[:4]) + (" ..." if len(pcs) > 4 else "")
        if kind == "indexed":
            # Unknown offset: up to the next address that a pool literal points to (next object
            # known to the code), at most the end of the block.
            i = bisect.bisect_right(an.objects, a)
            end = next(e for s, e in an.target if s <= a < e)
            nxt = min(an.objects[i], end) if i < len(an.objects) else end
            size = nxt - a
            note = f"indice inconnu: jusqu'au prochain objet cite {nxt:08X}; " + note
        rows.append({"start": f"{a:08X}", "size": f"{size}", "kind": kind, "count": str(len(pcs)),
                     "provenance": "code", "confidence": "probable" if kind == "indexed" else "certain",
                     "note": note})
    return rows, an


def word_runs(mask, lo, kind, note):
    """Rows for runs of differing 4-byte words of game_data."""
    words = np.nonzero(mask.reshape(-1, 4).any(axis=1))[0]
    rows = []
    run = None
    for w in words.tolist():
        if run and w == run[1]:
            run[1] = w + 1
        else:
            if run:
                rows.append(run)
            run = [w, w + 1]
    if run:
        rows.append(run)
    return [{"start": f"{lo + 4 * a:08X}", "size": f"{4 * (b - a)}", "kind": kind, "count": str(b - a),
             "provenance": "image", "confidence": "certain", "note": note} for a, b in rows]


def image_rows(rom, an, dump_dir, old):
    rows = []
    for lo, hi in an.target:
        files = sorted(p for p in dump_dir.glob("*.bin") if p.stat().st_size == 0x1000000)
        S = np.stack([np.fromfile(p, dtype=np.uint8)[lo - B:hi - B] for p in files])
        var = ~(S == S[0]).all(axis=0)
        rows += word_runs(var, lo, "dumps", f"differe entre les {len(files)} vidages")
        if DISC_IMAGE.exists():
            disc = np.fromfile(DISC_IMAGE, dtype=np.uint8)[lo - B:hi - B]
            r = np.frombuffer(rom, dtype=np.uint8)[lo - B:hi - B]
            rows += word_runs(disc != r, lo, "disc", "image du disque differente du vidage")
    if not DISC_IMAGE.exists():
        print(f"warning: {DISC_IMAGE} absent: `disc` rows kept from "
              f"{OUT.relative_to(ROOT)}", file=sys.stderr)
        rows += [r for r in old if r["kind"] == "disc"]
    return rows


def render(rows):
    order = {"store": 0, "indexed": 1, "dumps": 2, "disc": 3}
    rows = sorted(rows, key=lambda r: (int(r["start"], 16), order[r["kind"]], int(r["size"])))
    buf = io.StringIO()
    w = csv.DictWriter(buf, FIELDS, lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    return buf.getvalue()


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("dumps", nargs="?", default=str(ROOT / "dumps"))
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--stats", action="store_true")
    args = ap.parse_args()
    rom = BASEROM.read_bytes()
    old = []
    if OUT.exists():
        with OUT.open() as f:
            old = list(csv.DictReader(f))
    rows, an = code_rows(rom)
    rows += image_rows(rom, an, Path(args.dumps), old)
    text = render(rows)
    kinds = defaultdict(int)
    for r in rows:
        kinds[r["kind"]] += 1
    summary = "data_writes: " + ", ".join(f"{k} {kinds[k]}" for k in ("store", "indexed", "dumps", "disc"))
    if args.stats:
        print(summary)
        return 0
    if args.check:
        if not OUT.exists() or OUT.read_text() != text:
            print(f"data_writes: {OUT.relative_to(ROOT)} differs from a fresh computation "
                  "(run tools/data_writes.py)", file=sys.stderr)
            return 1
        print(summary + " (check OK)")
        return 0
    OUT.write_text(text)
    print(summary)
    return 0


if __name__ == "__main__":
    sys.exit(main())
