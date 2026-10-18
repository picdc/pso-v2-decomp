"""SH-4 instruction decoder for register-level dataflow (phase 7, chantier signatures).

decode(pc, op, sz) -> Insn with the general and floating registers read / written, the memory
access (base register, displacement, width, store/load, float), branches and literals.
`sz` is FPSCR.SZ (fmov moves register pairs when set; toggled by fschg).
"""
import struct

BASE = 0x8C000000


class Insn:
    __slots__ = ('pc', 'op', 'mn', 'rd', 'wr', 'frd', 'fwr', 'mem', 'br', 'target', 'delayed',
                 'lit', 'imm', 'sp', 'ext', 'cmp', 'fschg', 'r0idx')

    def __init__(self, pc, op):
        self.pc = pc
        self.op = op
        self.mn = '?'
        self.rd = ()
        self.wr = ()
        self.frd = ()
        self.fwr = ()
        self.mem = None      # (base, disp, width, store, is_float, mode) mode: 'd' disp, 'r0' indexed, 'inc', 'dec', 'gbr', 'pc'
        self.br = None       # 'cond', 'bra', 'braf', 'jmp', 'call', 'callr', 'ret', 'trap'
        self.target = None
        self.delayed = False
        self.lit = None      # value of a PC-relative literal load
        self.imm = None
        self.sp = None
        self.ext = None      # 'extu.b' ... (source reg m, dest n)
        self.cmp = None      # 'eq', 'hs', 'ge', 'hi', 'gt', 'pz', 'pl', 'str', 'tst'
        self.fschg = False
        self.r0idx = None


def s8(v):
    return v - 0x100 if v & 0x80 else v


def s12(v):
    return v - 0x1000 if v & 0x800 else v


def decode(rom, pc, sz=False):
    o = pc - BASE
    if not (0 <= o <= len(rom) - 2):
        return None
    op = struct.unpack_from('<H', rom, o)[0]
    i = Insn(pc, op)
    hi, n, m, lo = op >> 12, (op >> 8) & 0xF, (op >> 4) & 0xF, op & 0xF
    low8 = op & 0xFF

    def lit32(addr):
        oo = addr - BASE
        if 0 <= oo <= len(rom) - 4:
            return struct.unpack_from('<I', rom, oo)[0]
        return None

    if hi == 0x0:
        if lo == 0x2:
            i.mn = 'stc'; i.wr = (n,)
        elif lo == 0x3:
            if m == 0x0:
                i.mn = 'bsrf'; i.rd = (n,); i.br = 'callr'; i.delayed = True
            elif m == 0x2:
                i.mn = 'braf'; i.rd = (n,); i.br = 'braf'; i.delayed = True
            elif m == 0xC:
                i.mn = 'movca.l'; i.rd = (0, n); i.mem = (n, 0, 4, True, False, 'd')
            else:
                i.mn = 'cacheop'; i.rd = (n,)
        elif lo in (4, 5, 6):
            w = {4: 1, 5: 2, 6: 4}[lo]
            i.mn = 'mov.%s' % 'bwl'[lo - 4]; i.rd = (m, 0, n); i.mem = (n, None, w, True, False, 'r0')
            i.r0idx = True
        elif lo == 0x7:
            i.mn = 'mul.l'; i.rd = (m, n)
        elif lo == 0x8:
            i.mn = 'clrt/sett'
        elif lo == 0x9:
            if m == 0x2:
                i.mn = 'movt'; i.wr = (n,)
            else:
                i.mn = 'nop'
        elif lo == 0xA:
            i.mn = 'sts'; i.wr = (n,)
        elif lo == 0xB:
            if m == 0:
                i.mn = 'rts'; i.br = 'ret'; i.delayed = True
            elif m == 2:
                i.mn = 'rte'; i.br = 'ret'; i.delayed = True
            else:
                i.mn = 'sleep'
        elif lo in (0xC, 0xD, 0xE):
            w = {0xC: 1, 0xD: 2, 0xE: 4}[lo]
            i.mn = 'mov.%s' % 'bwl'[lo - 0xC]; i.rd = (0, m); i.wr = (n,)
            i.mem = (m, None, w, False, False, 'r0'); i.r0idx = True
        elif lo == 0xF:
            i.mn = 'mac.l'; i.rd = (m, n); i.wr = (m, n)
        else:
            i.mn = 'unk0'
    elif hi == 0x1:
        i.mn = 'mov.l'; i.rd = (m, n); i.mem = (n, lo * 4, 4, True, False, 'd')
    elif hi == 0x2:
        if lo in (0, 1, 2):
            w = (1, 2, 4)[lo]
            i.mn = 'mov.%s' % 'bwl'[lo]; i.rd = (m, n); i.mem = (n, 0, w, True, False, 'd')
        elif lo in (4, 5, 6):
            w = (1, 2, 4)[lo - 4]
            i.mn = 'mov.%s' % 'bwl'[lo - 4]; i.rd = (m, n); i.wr = (n,); i.mem = (n, -w, w, True, False, 'dec')
        elif lo == 7:
            i.mn = 'div0s'; i.rd = (m, n)
        elif lo == 8:
            i.mn = 'tst'; i.rd = (m, n); i.cmp = 'tst'
        elif lo in (9, 0xA, 0xB, 0xD):
            i.mn = {9: 'and', 0xA: 'xor', 0xB: 'or', 0xD: 'xtrct'}[lo]
            if lo == 0xA and m == n:
                i.rd = (); i.wr = (n,); i.imm = 0
            else:
                i.rd = (m, n); i.wr = (n,)
        elif lo == 0xC:
            i.mn = 'cmp/str'; i.rd = (m, n); i.cmp = 'str'
        else:
            i.mn = 'mulw'; i.rd = (m, n)
    elif hi == 0x3:
        if lo in (0, 2, 3, 6, 7):
            i.cmp = {0: 'eq', 2: 'hs', 3: 'ge', 6: 'hi', 7: 'gt'}[lo]
            i.mn = 'cmp/' + i.cmp; i.rd = (m, n)
        elif lo in (5, 0xD):
            i.mn = 'dmul'; i.rd = (m, n)
        elif lo == 1:
            i.mn = 'unk3'
        else:
            i.mn = {4: 'div1', 8: 'sub', 0xA: 'subc', 0xB: 'subv', 0xC: 'add', 0xE: 'addc', 0xF: 'addv'}[lo]
            if lo == 8 and m == n:
                i.rd = (); i.wr = (n,); i.imm = 0
            elif lo == 0xA and m == n:
                # subc rN,rN = -T: does not depend on rN (predicate idiom, docs/45 P3.2)
                i.rd = (); i.wr = (n,)
            else:
                i.rd = (m, n); i.wr = (n,)
    elif hi == 0x4:
        if lo == 0xC or lo == 0xD:
            i.mn = 'shad' if lo == 0xC else 'shld'; i.rd = (m, n); i.wr = (n,)
        elif lo == 0xF:
            i.mn = 'mac.w'; i.rd = (m, n); i.wr = (m, n)
        elif low8 in (0x00, 0x01, 0x04, 0x05, 0x08, 0x09, 0x18, 0x19, 0x28, 0x29, 0x20, 0x21, 0x24, 0x25, 0x10):
            i.mn = {0x00: 'shll', 0x01: 'shlr', 0x04: 'rotl', 0x05: 'rotr', 0x08: 'shll2', 0x09: 'shlr2',
                    0x18: 'shll8', 0x19: 'shlr8', 0x28: 'shll16', 0x29: 'shlr16', 0x20: 'shal', 0x21: 'shar',
                    0x24: 'rotcl', 0x25: 'rotcr', 0x10: 'dt'}[low8]
            i.rd = (n,); i.wr = (n,)
        elif low8 in (0x11, 0x15):
            i.mn = 'cmp/pz' if low8 == 0x11 else 'cmp/pl'; i.rd = (n,); i.cmp = 'pz' if low8 == 0x11 else 'pl'
        elif lo in (2, 3):
            i.mn = 'sts.l/stc.l'; i.rd = (n,); i.wr = (n,); i.mem = (n, -4, 4, True, False, 'dec')
            if low8 == 0x22:
                i.mn = 'sts.l pr'
        elif lo in (6, 7):
            i.mn = 'lds.l/ldc.l'; i.rd = (n,); i.wr = (n,); i.mem = (n, 0, 4, False, False, 'inc')
            if low8 == 0x26:
                i.mn = 'lds.l pr'
        elif lo in (0xA, 0xE):
            i.mn = 'lds/ldc'; i.rd = (n,)
            if low8 == 0x5A:
                i.mn = 'lds fpul'
            if low8 == 0x6A:
                i.mn = 'lds fpscr'
        elif low8 == 0x0B:
            i.mn = 'jsr'; i.rd = (n,); i.br = 'call'; i.delayed = True
        elif low8 == 0x2B:
            i.mn = 'jmp'; i.rd = (n,); i.br = 'jmp'; i.delayed = True
        elif low8 == 0x1B:
            i.mn = 'tas.b'; i.rd = (n,); i.mem = (n, 0, 1, True, False, 'd')
        else:
            i.mn = 'unk4'; i.rd = (n,)
    elif hi == 0x5:
        i.mn = 'mov.l'; i.rd = (m,); i.wr = (n,); i.mem = (m, lo * 4, 4, False, False, 'd')
    elif hi == 0x6:
        if lo in (0, 1, 2):
            w = (1, 2, 4)[lo]
            i.mn = 'mov.%s' % 'bwl'[lo]; i.rd = (m,); i.wr = (n,); i.mem = (m, 0, w, False, False, 'd')
        elif lo == 3:
            i.mn = 'mov'; i.rd = (m,); i.wr = (n,)
        elif lo in (4, 5, 6):
            w = (1, 2, 4)[lo - 4]
            i.mn = 'mov.%s' % 'bwl'[lo - 4]; i.rd = (m,); i.wr = (n, m) if m != n else (n,)
            i.mem = (m, 0, w, False, False, 'inc')
        else:
            i.mn = {7: 'not', 8: 'swap.b', 9: 'swap.w', 0xA: 'negc', 0xB: 'neg', 0xC: 'extu.b', 0xD: 'extu.w',
                    0xE: 'exts.b', 0xF: 'exts.w'}[lo]
            i.rd = (m,); i.wr = (n,)
            if lo >= 0xC:
                i.ext = i.mn
    elif hi == 0x7:
        i.mn = 'add#'; i.rd = (n,); i.wr = (n,); i.imm = s8(low8)
    elif hi == 0x8:
        if n in (0, 1):
            w = 1 if n == 0 else 2
            i.mn = 'mov.%s' % 'bw'[n]; i.rd = (0, m); i.mem = (m, lo * w, w, True, False, 'd')
        elif n in (4, 5):
            w = 1 if n == 4 else 2
            i.mn = 'mov.%s' % 'bw'[n - 4]; i.rd = (m,); i.wr = (0,); i.mem = (m, lo * w, w, False, False, 'd')
        elif n == 8:
            i.mn = 'cmp/eq#'; i.rd = (0,); i.cmp = 'eq'; i.imm = s8(low8)
        elif n in (9, 0xB, 0xD, 0xF):
            i.mn = {9: 'bt', 0xB: 'bf', 0xD: 'bt/s', 0xF: 'bf/s'}[n]
            i.br = 'cond'; i.target = pc + 4 + s8(low8) * 2; i.delayed = n in (0xD, 0xF)
        else:
            i.mn = 'unk8'
    elif hi == 0x9:
        a = pc + 4 + low8 * 2
        oo = a - BASE
        v = struct.unpack_from('<H', rom, oo)[0] if 0 <= oo <= len(rom) - 2 else 0
        i.mn = 'mov.w@pc'; i.wr = (n,); i.lit = v - 0x10000 if v & 0x8000 else v
    elif hi == 0xA:
        i.mn = 'bra'; i.br = 'bra'; i.target = pc + 4 + s12(op & 0xFFF) * 2; i.delayed = True
    elif hi == 0xB:
        i.mn = 'bsr'; i.br = 'call'; i.target = pc + 4 + s12(op & 0xFFF) * 2; i.delayed = True
    elif hi == 0xC:
        if n in (0, 1, 2):
            i.mn = 'mov@gbr'; i.rd = (0,)
        elif n == 3:
            i.mn = 'trapa'
        elif n in (4, 5, 6):
            i.mn = 'mov@gbr'; i.wr = (0,)
        elif n == 7:
            i.mn = 'mova'; i.wr = (0,); i.lit = ((pc & ~3) + 4 + low8 * 4)
        elif n == 8:
            i.mn = 'tst#'; i.rd = (0,); i.cmp = 'tst'; i.imm = low8
        elif n in (9, 0xA, 0xB):
            i.mn = {9: 'and#', 0xA: 'xor#', 0xB: 'or#'}[n]; i.rd = (0,); i.wr = (0,); i.imm = low8
        else:
            i.mn = 'op.b@gbr'; i.rd = (0,)
    elif hi == 0xD:
        i.mn = 'mov.l@pc'; i.wr = (n,); i.lit = lit32((pc & ~3) + 4 + low8 * 4)
    elif hi == 0xE:
        i.mn = 'mov#'; i.wr = (n,); i.imm = s8(low8)
    else:  # 0xF FPU
        def fr(r, rd=True):
            if sz:
                if r & 1:
                    return ()           # XD bank register
                return (r, r + 1)
            return (r,)
        fw = 8 if sz else 4
        if lo in (0, 1, 2, 3):
            i.mn = {0: 'fadd', 1: 'fsub', 2: 'fmul', 3: 'fdiv'}[lo]; i.frd = (m, n); i.fwr = (n,)
        elif lo in (4, 5):
            i.mn = 'fcmp/eq' if lo == 4 else 'fcmp/gt'; i.frd = (m, n)
        elif lo == 6:
            i.mn = 'fmov.s'; i.rd = (0, m); i.fwr = fr(n); i.mem = (m, None, fw, False, True, 'r0'); i.r0idx = True
        elif lo == 7:
            i.mn = 'fmov.s'; i.rd = (0, n); i.frd = fr(m); i.mem = (n, None, fw, True, True, 'r0'); i.r0idx = True
        elif lo == 8:
            i.mn = 'fmov.s'; i.rd = (m,); i.fwr = fr(n); i.mem = (m, 0, fw, False, True, 'd')
        elif lo == 9:
            i.mn = 'fmov.s'; i.rd = (m,); i.wr = (m,); i.fwr = fr(n); i.mem = (m, 0, fw, False, True, 'inc')
        elif lo == 0xA:
            i.mn = 'fmov.s'; i.rd = (n,); i.frd = fr(m); i.mem = (n, 0, fw, True, True, 'd')
        elif lo == 0xB:
            i.mn = 'fmov.s'; i.rd = (n,); i.wr = (n,); i.frd = fr(m); i.mem = (n, -fw, fw, True, True, 'dec')
        elif lo == 0xC:
            i.mn = 'fmov'; i.frd = fr(m); i.fwr = fr(n)
        elif lo == 0xE:
            i.mn = 'fmac'; i.frd = (0, m, n); i.fwr = (n,)
        elif lo == 0xD:
            if m == 0:
                i.mn = 'fsts'; i.fwr = (n,)
            elif m == 1:
                i.mn = 'flds'; i.frd = (n,)
            elif m == 2:
                i.mn = 'float'; i.fwr = (n,)
            elif m == 3:
                i.mn = 'ftrc'; i.frd = (n,)
            elif m in (4, 5, 6, 7):
                i.mn = {4: 'fneg', 5: 'fabs', 6: 'fsqrt', 7: 'fsrra'}[m]; i.frd = (n,); i.fwr = (n,)
            elif m in (8, 9):
                i.mn = 'fldi0' if m == 8 else 'fldi1'; i.fwr = (n,)
            elif m == 0xA:
                i.mn = 'fcnvsd'; i.fwr = (n, n + 1) if n % 2 == 0 else (n,)
            elif m == 0xB:
                i.mn = 'fcnvds'; i.frd = (n, n + 1) if n % 2 == 0 else (n,)
            elif m == 0xE:
                vn, vm = (n >> 2) * 4, (n & 3) * 4
                i.mn = 'fipr'; i.frd = tuple(range(vm, vm + 4)) + tuple(range(vn, vn + 4)); i.fwr = (vn + 3,)
            elif m == 0xF:
                if op == 0xF3FD:
                    i.mn = 'fschg'; i.fschg = True
                elif op == 0xFBFD:
                    i.mn = 'frchg'
                elif n & 3 == 1:
                    vn = (n >> 2) * 4
                    i.mn = 'ftrv'; i.frd = tuple(range(vn, vn + 4)); i.fwr = tuple(range(vn, vn + 4))
                elif n & 1 == 0:
                    i.mn = 'fsca'; i.fwr = (n, n + 1)
                else:
                    i.mn = 'unkF'
            else:
                i.mn = 'unkF'
        else:
            i.mn = 'unkF'
    return i
