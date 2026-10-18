#!/usr/bin/env python3
"""Check that every function which changes the FPU mode restores it (phase 14 US1, docs/62).

The calling convention __mw_fpscr (tools/ghidra/ApplyFpscrConvention.java) tells the decompiler
that a call leaves FPSCR.SZ, FPSCR.PR and FPSCR.FR unchanged. This is only true when every
function that writes those bits (fschg, frchg, lds Rm,FPSCR, lds.l @Rm+,FPSCR) gives the caller
its mode back before returning. This script proves it function by function on the image:

  * entry points: symbols/functions.csv (addresses only);
  * the code reachable from each entry is explored (branches, delay slots, tail jumps) by
    abstract interpretation. Each mode bit is E (value at entry), !E (inverted), 0, 1 or U
    (unknown). Registers and stack words remember a copy of FPSCR taken by `sts FPSCR,Rn` /
    `sts.l FPSCR,@-r15`, with the AND/OR/XOR masks applied to it (constants from `mov #imm` or a
    literal pool word), so that `lds Rn,FPSCR` restores what was saved;
  * a call (jsr/bsr) is assumed to preserve the mode (induction), except a call to a function
    that this script finds non-preserving: its exit summary is applied (fixed point);
  * SZ and PR are tracked as absolute values, 0 at entry (the game and the SDK keep SZ = PR = 0
    between calls; Ghidra assumes it too, SetupMemory.java); FR, never fixed, relative to the
    entry (E / !E). At each exit (rts, jmp @Rn used as a tail call) the mode must be SZ=0 PR=0
    FR=E. A call made in another mode is noted ("appels hors mode par defaut"): the callee's
    entry assumption does not hold there.

Output: CSV address,verdict,exit_mode,provenance,confidence,note (stdout or --out, sorted by
address; read by ApplyFpscrConvention.java). Verdicts:
  restores      the function writes the mode bits and gives them back (proved on every path)
  exception     some path returns with another mode, or the analysis cannot follow it
                (braf/jmp switch, unknown value loaded into FPSCR). Keeps the default convention.
  caller        no mode instruction itself, but calls an exception that changes the mode and
                returns without restoring it. Keeps the default convention.
Functions that never write the mode bits and call no exception are not listed.

Usage: fpscr_safety.py [--out FILE] [--rom build/baserom.bin] [--functions symbols/functions.csv]
"""
import argparse
import csv
import re
import subprocess
import sys

BASE = 0x8C000000
BITS = {"SZ": 20, "PR": 19, "FR": 21}
ORDER = ("SZ", "PR", "FR")
INSN = re.compile(r"^\s*([0-9a-f]+):\t(?:[0-9a-f]{2} [0-9a-f]{2}) *\t(\S+)\s*([^!]*?)\s*(?:!\s*(\S+))?$")
MODE_WRITE = re.compile(r"^(fschg|frchg)$")
DELAYED = {"bra", "bsr", "braf", "bsrf", "jmp", "jsr", "rts", "rte", "bt.s", "bf.s", "bt/s", "bf/s"}
MAX_STEPS = 200000
TRACE = None  # list: debugging, instructions that make a mode bit unknown


def disassemble(rom):
    out = subprocess.run(["sh-elf-objdump", "-D", "-b", "binary", "-m", "sh4", "-EL",
                          "--adjust-vma=0x%X" % BASE, str(rom)],
                         check=True, capture_output=True, text=True).stdout
    code = {}
    for line in out.splitlines():
        m = INSN.match(line)
        if m:
            ops = [o.strip() for o in split_ops(m.group(3))]
            code[int(m.group(1), 16)] = (m.group(2), ops, m.group(4))
    return code


def split_ops(s):
    # "@(r0,r15),r1" -> ["@(r0,r15)", "r1"]
    out, depth, cur = [], 0, ""
    for ch in s:
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        if ch == "," and depth == 0:
            out.append(cur)
            cur = ""
        else:
            cur += ch
    if cur:
        out.append(cur)
    return out


def writes_mode(insn):
    mn, ops, _ = insn
    if MODE_WRITE.match(mn):
        return True
    return mn in ("lds", "lds.l") and len(ops) == 2 and ops[1] == "fpscr"


# ---------------------------------------------------------------- abstract values
# bit value: "E", "!E" (FR only), "0", "1", "U"
def flip(b):
    return {"E": "!E", "!E": "E", "0": "1", "1": "0"}.get(b, "U")


def join_bit(a, b):
    return a if a == b else "U"


def join_val(a, b):
    if a == b:
        return a
    if a and b and a[0] == "fp" and b[0] == "fp":
        return ("fp", tuple(join_bit(x, y) for x, y in zip(a[1], b[1])))
    return None


class State:
    __slots__ = ("bits", "regs", "stack", "sp")

    def __init__(self, bits, regs, stack, sp):
        self.bits = bits      # dict SZ/PR/FR -> bit value
        self.regs = regs      # reg -> ("fp", bits-tuple) | ("k", int) | None
        self.stack = stack    # sp offset -> ("fp", bits-tuple)
        self.sp = sp          # offset of r15 from its entry value, or None

    def copy(self):
        return State(dict(self.bits), dict(self.regs), dict(self.stack), self.sp)

    def key(self):
        return (tuple(self.bits[k] for k in ORDER), tuple(sorted(self.regs.items())),
                tuple(sorted(self.stack.items())), self.sp)

    def join(self, o):
        bits = {k: join_bit(self.bits[k], o.bits[k]) for k in ORDER}
        regs = {r: j for r, v in self.regs.items() if (j := join_val(v, o.regs.get(r)))}
        stack = {s: j for s, v in self.stack.items() if (j := join_val(v, o.stack.get(s)))}
        sp = self.sp if self.sp == o.sp else None
        return State(bits, regs, stack, sp)


ENTRY = {"SZ": "0", "PR": "0", "FR": "E"}
ENTRY_T = tuple(ENTRY[k] for k in ORDER)


def entry_state():
    return State(dict(ENTRY), {}, {}, 0)


def bits_tuple(st):
    return tuple(st.bits[k] for k in ORDER)


def apply_mask(fp, op, k):
    bits = dict(zip(ORDER, fp))
    for name, pos in BITS.items():
        on = (k >> pos) & 1
        if op == "and" and not on:
            bits[name] = "0"
        elif op == "or" and on:
            bits[name] = "1"
        elif op == "xor" and on:
            bits[name] = flip(bits[name])
    return tuple(bits[k] for k in ORDER)


REG = re.compile(r"^r([0-9]|1[0-5])$")
STACK_DISP = re.compile(r"^@\((\d+),r15\)$")


def dest_reg(ops):
    if ops and REG.match(ops[-1]):
        return ops[-1]
    return None


def step(insn, st, summaries, code_target):
    """Apply one (non-branch) instruction to st in place."""
    mn, ops, cmt = insn
    # register values pushed / popped / stored in the frame (a saved copy of FPSCR may go there)
    if mn == "mov.l" and len(ops) == 2 and REG.match(ops[0]) and st.sp is not None:
        m = STACK_DISP.match(ops[1])
        if ops[1] == "@-r15" or m:
            slot = st.sp - 4 if ops[1] == "@-r15" else st.sp + int(m.group(1))
            v = st.regs.get(ops[0])
            if v:
                st.stack[slot] = v
            else:
                st.stack.pop(slot, None)
    if mn == "mov.l" and len(ops) == 2 and REG.match(ops[1]) and st.sp is not None:
        m = STACK_DISP.match(ops[0])
        if ops[0] == "@r15+" or m:
            slot = st.sp if ops[0] == "@r15+" else st.sp + int(m.group(1))
            v = st.stack.get(slot)
            if ops[1] != "r15":
                if v:
                    st.regs[ops[1]] = v
                else:
                    st.regs.pop(ops[1], None)
            if ops[0] == "@r15+":
                st.sp += 4
            return
    # stack pointer bookkeeping
    for o in ops:
        if o == "@-r15":
            size = 4
            if mn.startswith("fmov") and st.bits["SZ"] != "0":
                size = 8 if st.bits["SZ"] == "1" else None
            if mn == "mov.w":
                size = 2
            elif mn == "mov.b":
                size = 1
            st.sp = st.sp - size if (st.sp is not None and size) else None
        elif o == "@r15+":
            size = 4
            if mn.startswith("fmov") and st.bits["SZ"] != "0":
                size = 8 if st.bits["SZ"] == "1" else None
            if mn == "mov.w":
                size = 2
            elif mn == "mov.b":
                size = 1
            if mn == "lds.l" and ops[-1] == "fpscr" and st.sp is not None:
                v = st.stack.get(st.sp)
                st.bits = dict(zip(ORDER, v[1])) if v else {k: "U" for k in ORDER}
            st.sp = st.sp + size if (st.sp is not None and size) else None
    if mn == "add" and len(ops) == 2 and ops[1] == "r15":
        if ops[0].startswith("#") and st.sp is not None:
            st.sp += int(ops[0][1:])
        else:
            st.sp = None
    elif dest_reg(ops) == "r15" and mn not in ("add",) and not ops[-1].startswith("@"):
        st.sp = None
    if mn == "sts.l" and ops == ["fpscr", "@-r15"] and st.sp is not None:
        st.stack[st.sp] = ("fp", bits_tuple(st))
    # mode bits
    if mn == "fschg":
        st.bits["SZ"] = flip(st.bits["SZ"])
        return
    if mn == "frchg":
        st.bits["FR"] = flip(st.bits["FR"])
        return
    if mn == "lds" and len(ops) == 2 and ops[1] == "fpscr":
        v = st.regs.get(ops[0])
        if v and v[0] == "fp":
            st.bits = dict(zip(ORDER, v[1]))
        elif v and v[0] == "k":
            st.bits = {k: str((v[1] >> BITS[k]) & 1) for k in ORDER}
        else:
            st.bits = {k: "U" for k in ORDER}
        return
    if mn == "lds.l" and len(ops) == 2 and ops[1] == "fpscr" and ops[0] != "@r15+":
        st.bits = {k: "U" for k in ORDER}
        return
    # registers
    d = dest_reg(ops)
    if mn == "sts" and ops[0] == "fpscr" and d:
        st.regs[d] = ("fp", bits_tuple(st))
        return
    if mn == "mov" and len(ops) == 2 and d:
        if ops[0].startswith("#"):
            st.regs[d] = ("k", int(ops[0][1:]) & 0xFFFFFFFF)
        elif REG.match(ops[0]):
            st.regs[d] = st.regs.get(ops[0])
        else:
            st.regs.pop(d, None)
        return
    if mn == "mov.l" and len(ops) == 2 and d and ops[0].startswith("0x") and cmt:
        st.regs[d] = ("k", int(cmt, 16) & 0xFFFFFFFF)
        return
    if mn == "mov.w" and len(ops) == 2 and d and ops[0].startswith("0x") and cmt:
        k = int(cmt, 16) & 0xFFFF
        st.regs[d] = ("k", (k - 0x10000 if k & 0x8000 else k) & 0xFFFFFFFF)
        return
    if mn in ("and", "or", "xor") and len(ops) == 2 and d:
        a, b = st.regs.get(ops[0]), st.regs.get(d)
        if ops[0].startswith("#"):
            a = ("k", int(ops[0][1:]) & 0xFF)
        if a and b and a[0] == "k" and b[0] == "fp":
            st.regs[d] = ("fp", apply_mask(b[1], mn, a[1]))
        elif a and b and a[0] == "fp" and b[0] == "k":
            st.regs[d] = ("fp", apply_mask(a[1], mn, b[1]))
        elif a and b and a[0] == "k" and b[0] == "k":
            k = {"and": a[1] & b[1], "or": a[1] | b[1], "xor": a[1] ^ b[1]}[mn]
            st.regs[d] = ("k", k)
        else:
            st.regs.pop(d, None)
        return
    if mn == "not" and d and REG.match(ops[0]):
        a = st.regs.get(ops[0])
        if a and a[0] == "k":
            st.regs[d] = ("k", ~a[1] & 0xFFFFFFFF)
        elif a and a[0] == "fp":
            st.regs[d] = ("fp", tuple(flip(b) for b in a[1]))
        else:
            st.regs.pop(d, None)
        return
    if mn in ("shll", "shll2", "shll8", "shll16") and d:
        a = st.regs.get(d)
        n = {"shll": 1, "shll2": 2, "shll8": 8, "shll16": 16}[mn]
        if a and a[0] == "k":
            st.regs[d] = ("k", (a[1] << n) & 0xFFFFFFFF)
        else:
            st.regs.pop(d, None)
        return
    if mn in ("jsr", "bsr", "jsr/n"):
        return
    # any other instruction whose last operand is a register clobbers it
    if d and not (mn.startswith("cmp") or mn.startswith("tst") or mn in ("jmp", "braf", "lds", "lds.l")):
        st.regs.pop(d, None)
    if mn in ("mov.l", "mov.w", "mov.b") and len(ops) == 2 and ops[0].endswith("+"):
        st.regs.pop(ops[0][1:-1], None)


def call_target(insn, prev_regs):
    mn, ops, _ = insn
    if mn == "bsr":
        return int(ops[0], 16)
    if mn == "jsr" and ops[0].startswith("@"):
        v = prev_regs.get(ops[0][1:])
        if v and v[0] == "k":
            return v[1]
    return None


def after_call(st, tgt, summaries):
    s = summaries.get(tgt)
    st.regs = {r: v for r, v in st.regs.items() if r in ("r8", "r9", "r10", "r11", "r12", "r13", "r14", "r15")}
    if s is None:
        return
    new = {}
    for k, v in zip(ORDER, s):
        cur = st.bits[k]
        # summaries are relative to the callee's entry: SZ/PR absolute (entry 0), FR relative
        new[k] = {"E": cur, "!E": flip(cur)}.get(v, v)
    st.bits = new


def analyse(entry, code, summaries):
    """Return (verdict, exit bits tuple, note)."""
    states = {entry: entry_state()}
    work = [entry]
    exits = []
    problems = []
    steps = 0
    seen_write = False
    odd_calls = []
    while work:
        a = work.pop()
        st = states[a].copy()
        before = bits_tuple(st)
        steps += 1
        if steps > MAX_STEPS:
            return "exception", ("U",) * 3, "exploration trop longue"
        insn = code.get(a)
        if insn is None:
            problems.append("%08X non decode" % a)
            continue
        mn, ops, _ = insn
        if writes_mode(insn):
            seen_write = True
        succ = []
        if mn in DELAYED:
            slot = code.get(a + 2)
            regs_before = dict(st.regs)
            if slot is None:
                problems.append("%08X delai non decode" % a)
                continue
            if writes_mode(slot):
                seen_write = True
            step(slot, st, summaries, None)
            if mn == "rts" or mn == "rte":
                exits.append((a, bits_tuple(st)))
            elif mn in ("bra",):
                succ.append(int(ops[0], 16))
            elif mn in ("bt.s", "bf.s", "bt/s", "bf/s"):
                succ += [int(ops[0], 16), a + 4]
            elif mn in ("bsr", "jsr"):
                tgt = call_target(insn, regs_before)
                if bits_tuple(st) != ENTRY_T:
                    odd_calls.append("%08X->%s %s" % (a, "%08X" % tgt if tgt else ops[0],
                                     " ".join("%s=%s" % kv for kv in zip(ORDER, bits_tuple(st)))))
                after_call(st, tgt, summaries)
                succ.append(a + 4)
            elif mn == "jmp":
                tgt = call_target(("jsr", ops, None), regs_before)
                if tgt is not None or ops[0] in ("@r0", "@r1", "@r2", "@r3", "@r4", "@r5", "@r6", "@r7"):
                    # tail call: the callee returns to our caller
                    if tgt is not None and tgt in summaries:
                        after_call(st, tgt, summaries)
                    exits.append((a, bits_tuple(st)))
                else:
                    problems.append("%08X jmp %s" % (a, ops[0]))
            else:  # braf/bsrf: computed target
                if mn == "bsrf":
                    after_call(st, None, summaries)
                    succ.append(a + 4)
                else:
                    problems.append("%08X %s (cible calculee)" % (a, mn))
        elif mn in ("bt", "bf"):
            step(insn, st, summaries, None)
            succ += [int(ops[0], 16), a + 2]
        elif mn in ("sleep", "trapa"):
            problems.append("%08X %s" % (a, mn))
            continue
        else:
            step(insn, st, summaries, None)
            succ.append(a + 2)
        if TRACE is not None and any(x == "U" and y != "U" for x, y in zip(bits_tuple(st), before)):
            TRACE.append("%08X %s %s -> %s" % (a, mn, " ".join(ops), bits_tuple(st)))
        for s in succ:
            if s in states:
                j = states[s].join(st)
                if TRACE is not None and any(x == "U" and y != "U" for x, y in zip(bits_tuple(j), bits_tuple(states[s]))):
                    TRACE.append("jonction %08X depuis %08X: %s + %s" % (s, a, bits_tuple(states[s]), bits_tuple(st)))
                if j.key() != states[s].key():
                    states[s] = j
                    work.append(s)
            else:
                states[s] = st.copy()
                work.append(s)
    summary = None
    for _, b in exits:
        summary = b if summary is None else tuple(join_bit(x, y) for x, y in zip(summary, b))
    summary = summary or ENTRY_T
    odd = ("; appels hors mode par defaut: " + ", ".join(odd_calls[:3])) if odd_calls else ""
    if problems:
        return "exception", ("U",) * 3, "; ".join(problems[:3]) + odd
    bad = [(a, b) for a, b in exits if b != ENTRY_T]
    if not bad:
        return ("restores" if seen_write else "pure"), ENTRY_T, "%d sorties%s" % (len(exits), odd)
    # summary relative to the callee's entry, as after_call() reads it
    return "exception", summary, "sortie %08X avec %s%s" % (
        bad[0][0], " ".join("%s=%s" % kv for kv in zip(ORDER, bad[0][1])), odd)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rom", default="build/baserom.bin")
    ap.add_argument("--functions", default="symbols/functions.csv")
    ap.add_argument("--out")
    args = ap.parse_args()
    code = disassemble(args.rom)
    entries = sorted(int(r["address"], 16) for r in csv.DictReader(open(args.functions)))
    # functions that write the mode themselves: analyse them first (callers come later)
    sizes = {int(r["address"], 16): int(r["size"]) for r in csv.DictReader(open(args.functions))}
    # functions whose reachable code (branches followed, calls not) writes the mode bits
    writers = [e for e in entries if reaches_write(e, code)]
    summaries = {}
    verdicts = {}
    # fixed point: exceptions that change the mode taint their callers
    todo = list(writers)
    callers = None
    for _ in range(20):
        changed = False
        for e in todo:
            v, summ, note = analyse(e, code, summaries)
            old = verdicts.get(e)
            verdicts[e] = (v, summ, note)
            if v == "exception" and summ != ENTRY_T and summaries.get(e) != summ:
                summaries[e] = summ
                changed = True
            if old != verdicts[e]:
                changed = True
        if not changed:
            break
        # callers of the non-preserving exceptions (literal + jsr, bsr, tail jmp)
        if callers is None:
            callers = call_graph(code, entries, sizes)
        todo = sorted(set(writers) | {c for t in summaries for c in callers.get(t, ())})
    rows = []
    for e in sorted(verdicts):
        v, summ, note = verdicts[e]
        if v == "pure":
            continue
        if e not in writers:
            if v != "exception":
                continue
            v = "caller"
        # restores: proved on every path (certain); otherwise certain when the exit mode is a
        # known value other than the entry one, probable when the analysis lost track (U)
        conf = "certain" if v == "restores" or "U" not in summ else "probable"
        rows.append(("%08X" % e, v, " ".join("%s=%s" % kv for kv in zip(ORDER, summ)), "analysis",
                     conf, note))
    out = open(args.out, "w") if args.out else sys.stdout
    w = csv.writer(out, lineterminator="\n")
    w.writerow(["address", "verdict", "exit_mode", "provenance", "confidence", "note"])
    w.writerows(rows)
    if args.out:
        out.close()
    counts = {}
    for r in rows:
        counts[r[1]] = counts.get(r[1], 0) + 1
    print("fpscr_safety: %d fonctions ecrivent le mode; %s" % (
        len(writers), ", ".join("%s %d" % kv for kv in sorted(counts.items()))), file=sys.stderr)


def reaches_write(entry, code):
    seen, work = set(), [entry]
    while work:
        a = work.pop()
        if a in seen or len(seen) > 20000:
            continue
        seen.add(a)
        i = code.get(a)
        if i is None:
            continue
        mn, ops, _ = i
        if writes_mode(i):
            return True
        if mn in DELAYED:
            slot = code.get(a + 2)
            if slot and writes_mode(slot):
                return True
            if mn in ("bra",):
                work.append(int(ops[0], 16))
            elif mn in ("bt.s", "bf.s", "bt/s", "bf/s"):
                work += [int(ops[0], 16), a + 4]
            elif mn in ("bsr", "jsr", "bsrf"):
                work.append(a + 4)
        elif mn in ("bt", "bf"):
            work += [int(ops[0], 16), a + 2]
        else:
            work.append(a + 2)
    return False


def call_graph(code, entries, sizes):
    callers = {}
    for e in entries:
        regs = {}
        a, end = e, e + max(sizes[e], 2)
        while a < end:
            i = code.get(a)
            if i:
                mn, ops, cmt = i
                if mn == "mov.l" and len(ops) == 2 and ops[0].startswith("0x") and cmt and REG.match(ops[1]):
                    regs[ops[1]] = int(cmt, 16)
                elif mn == "bsr":
                    callers.setdefault(int(ops[0], 16), set()).add(e)
                elif mn in ("jsr", "jmp") and ops[0][1:] in regs:
                    callers.setdefault(regs[ops[0][1:]], set()).add(e)
            a += 2
    return callers


if __name__ == "__main__":
    main()
