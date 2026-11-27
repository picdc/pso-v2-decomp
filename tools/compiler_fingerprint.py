#!/usr/bin/env python3
"""Empreinte du compilateur de PSO Ver.2 DC (chantier US3, tâches T017/T018).

Lit build/baserom.bin (RAM 8C000000..) et symbols/functions.csv, puis compare
le code du jeu (8C010000-8C26C140) aux bibliothèques SDK Katana reconnues par
signature (8C34D000-8C41F000) sur plusieurs familles d'indices :

  1. prologues / épilogues (ordre des sauvegardes, frame pointer r14, add #-N,r15)
  2. helpers arithmétiques (division, décalage, copie de bloc) : routines
     appelées, identification par signature CRC (dc-re-ghidra) et par motif
     (libgcc __sdivsi3_i4, __udivsi3, __ashlsi3, __movstr...), div1 en ligne
  3. literal pools et alignement des débuts de fonction
  4. conventions C++ : this dans r4, appels virtuels via +0x18, destructeurs,
     new/delete, chaînes du runtime C++
  5. delay slots de rts

Déterministe : aucune dépendance au hasard ni à l'ordre des dictionnaires.

Usage :
  python3 tools/compiler_fingerprint.py [--examples N] [--section NOM]
         [--sigs tools/external/dc-re-ghidra/sdk-symbols.txt]
"""
import argparse
import collections
import csv
import os
import re
import struct
import sys
import zlib

BASE = 0x8C000000
GAME = (0x8C010000, 0x8C26C140)
SDK = (0x8C34D000, 0x8C41F000)
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

# ---------------------------------------------------------------------------
# Décodeur SH-4 minimal (instructions 16 bits, little-endian)
# ---------------------------------------------------------------------------

def _s8(x):
    return x - 256 if x & 0x80 else x


def _s12(x):
    return x - 4096 if x & 0x800 else x


_ZERO = {0x0009: 'nop', 0x000B: 'rts', 0x0008: 'clrt', 0x0018: 'sett',
         0x0028: 'clrmac', 0x0019: 'div0u', 0x002B: 'rte', 0x001B: 'sleep',
         0x0048: 'clrs', 0x0058: 'sets', 0x0038: 'ldtlb',
         0xF3FD: 'fschg', 0xFBFD: 'frchg'}
_0N = {0x02: 'stc sr,r{n}', 0x12: 'stc gbr,r{n}', 0x22: 'stc vbr,r{n}',
       0x32: 'stc ssr,r{n}', 0x42: 'stc spc,r{n}', 0x03: 'bsrf r{n}',
       0x23: 'braf r{n}', 0x83: 'pref @r{n}', 0x93: 'ocbi @r{n}',
       0xA3: 'ocbp @r{n}', 0xB3: 'ocbwb @r{n}', 0xC3: 'movca.l r0,@r{n}',
       0x0A: 'sts mach,r{n}', 0x1A: 'sts macl,r{n}', 0x2A: 'sts pr,r{n}',
       0x3A: 'stc sgr,r{n}', 0x5A: 'sts fpul,r{n}', 0x6A: 'sts fpscr,r{n}',
       0xFA: 'stc dbr,r{n}', 0x29: 'movt r{n}'}
_0NM = {0x4: 'mov.b r{m},@(r0,r{n})', 0x5: 'mov.w r{m},@(r0,r{n})',
        0x6: 'mov.l r{m},@(r0,r{n})', 0x7: 'mul.l r{m},r{n}',
        0xC: 'mov.b @(r0,r{m}),r{n}', 0xD: 'mov.w @(r0,r{m}),r{n}',
        0xE: 'mov.l @(r0,r{m}),r{n}', 0xF: 'mac.l @r{m}+,@r{n}+'}
_2NM = ['mov.b r{m},@r{n}', 'mov.w r{m},@r{n}', 'mov.l r{m},@r{n}', None,
        'mov.b r{m},@-r{n}', 'mov.w r{m},@-r{n}', 'mov.l r{m},@-r{n}',
        'div0s r{m},r{n}', 'tst r{m},r{n}', 'and r{m},r{n}', 'xor r{m},r{n}',
        'or r{m},r{n}', 'cmp/str r{m},r{n}', 'xtrct r{m},r{n}',
        'mulu.w r{m},r{n}', 'muls.w r{m},r{n}']
_3NM = ['cmp/eq r{m},r{n}', None, 'cmp/hs r{m},r{n}', 'cmp/ge r{m},r{n}',
        'div1 r{m},r{n}', 'dmulu.l r{m},r{n}', 'cmp/hi r{m},r{n}',
        'cmp/gt r{m},r{n}', 'sub r{m},r{n}', None, 'subc r{m},r{n}',
        'subv r{m},r{n}', 'add r{m},r{n}', 'dmuls.l r{m},r{n}',
        'addc r{m},r{n}', 'addv r{m},r{n}']
_4N = {0x00: 'shll', 0x01: 'shlr', 0x02: 'sts.l mach,@-', 0x03: 'stc.l sr,@-',
       0x04: 'rotl', 0x05: 'rotr', 0x06: 'lds.l mach', 0x07: 'ldc.l sr',
       0x08: 'shll2', 0x09: 'shlr2', 0x0A: 'lds mach', 0x0B: 'jsr',
       0x0E: 'ldc sr', 0x10: 'dt', 0x11: 'cmp/pz', 0x12: 'sts.l macl,@-',
       0x13: 'stc.l gbr,@-', 0x15: 'cmp/pl', 0x16: 'lds.l macl',
       0x17: 'ldc.l gbr', 0x18: 'shll8', 0x19: 'shlr8', 0x1A: 'lds macl',
       0x1B: 'tas.b', 0x1E: 'ldc gbr', 0x20: 'shal', 0x21: 'shar',
       0x22: 'sts.l pr,@-', 0x23: 'stc.l vbr,@-', 0x24: 'rotcl',
       0x25: 'rotcr', 0x26: 'lds.l pr', 0x27: 'ldc.l vbr', 0x28: 'shll16',
       0x29: 'shlr16', 0x2A: 'lds pr', 0x2B: 'jmp', 0x2E: 'ldc vbr',
       0x52: 'sts.l fpul,@-', 0x56: 'lds.l fpul', 0x5A: 'lds fpul',
       0x62: 'sts.l fpscr,@-', 0x66: 'lds.l fpscr', 0x6A: 'lds fpscr'}
_6NM = ['mov.b @r{m},r{n}', 'mov.w @r{m},r{n}', 'mov.l @r{m},r{n}',
        'mov r{m},r{n}', 'mov.b @r{m}+,r{n}', 'mov.w @r{m}+,r{n}',
        'mov.l @r{m}+,r{n}', 'not r{m},r{n}', 'swap.b r{m},r{n}',
        'swap.w r{m},r{n}', 'negc r{m},r{n}', 'neg r{m},r{n}',
        'extu.b r{m},r{n}', 'extu.w r{m},r{n}', 'exts.b r{m},r{n}',
        'exts.w r{m},r{n}']
_FNM = ['fadd fr{m},fr{n}', 'fsub fr{m},fr{n}', 'fmul fr{m},fr{n}',
        'fdiv fr{m},fr{n}', 'fcmp/eq fr{m},fr{n}', 'fcmp/gt fr{m},fr{n}',
        'fmov.s @(r0,r{m}),fr{n}', 'fmov.s fr{m},@(r0,r{n})',
        'fmov.s @r{m},fr{n}', 'fmov.s @r{m}+,fr{n}', 'fmov.s fr{m},@r{n}',
        'fmov.s fr{m},@-r{n}', 'fmov fr{m},fr{n}', None,
        'fmac fr0,fr{m},fr{n}', None]
_FND = {0x0: 'fsts fpul,fr{n}', 0x1: 'flds fr{n},fpul',
        0x2: 'float fpul,fr{n}', 0x3: 'ftrc fr{n},fpul', 0x4: 'fneg fr{n}',
        0x5: 'fabs fr{n}', 0x6: 'fsqrt fr{n}', 0x7: 'fsrra fr{n}',
        0x8: 'fldi0 fr{n}', 0x9: 'fldi1 fr{n}', 0xA: 'fcnvsd fpul,dr{n}',
        0xB: 'fcnvds dr{n},fpul', 0xE: 'fipr fv{m},fv{n}'}


def decode(op, pc):
    """Retourne le texte d'une instruction SH-4 (pc = adresse de l'instruction)."""
    n = (op >> 8) & 15
    m = (op >> 4) & 15
    hi = op >> 12
    if op in _ZERO:
        return _ZERO[op]
    if hi == 0:
        lo = op & 0xFF
        if lo in _0N:
            return _0N[lo].format(n=n)
        if op & 0xF08F == 0x0082:
            return 'stc r%d_bank,r%d' % (m & 7, n)
        if (op & 15) in _0NM:
            return _0NM[op & 15].format(n=n, m=m)
    elif hi == 1:
        return 'mov.l r%d,@(%d,r%d)' % (m, (op & 15) * 4, n)
    elif hi == 2:
        t = _2NM[op & 15]
        if t:
            return t.format(n=n, m=m)
    elif hi == 3:
        t = _3NM[op & 15]
        if t:
            return t.format(n=n, m=m)
    elif hi == 4:
        lo = op & 0xFF
        if lo in _4N:
            t = _4N[lo]
            if t.endswith('@-'):
                return t + 'r%d' % n
            if t.startswith(('lds.l', 'ldc.l')):
                a, b = t.split()
                return '%s @r%d+,%s' % (a, n, b)
            if t.startswith(('lds ', 'ldc ')):
                a, b = t.split()
                return '%s r%d,%s' % (a, n, b)
            if t in ('jsr', 'jmp', 'tas.b'):
                return '%s @r%d' % (t, n)
            return '%s r%d' % (t, n)
        if op & 15 == 0xC:
            return 'shad r%d,r%d' % (m, n)
        if op & 15 == 0xD:
            return 'shld r%d,r%d' % (m, n)
        if op & 15 == 0xF:
            return 'mac.w @r%d+,@r%d+' % (m, n)
    elif hi == 5:
        return 'mov.l @(%d,r%d),r%d' % ((op & 15) * 4, m, n)
    elif hi == 6:
        return _6NM[op & 15].format(n=n, m=m)
    elif hi == 7:
        return 'add #%d,r%d' % (_s8(op & 0xFF), n)
    elif hi == 8:
        sub = (op >> 8) & 15
        d = op & 15
        if sub == 0:
            return 'mov.b r0,@(%d,r%d)' % (d, m)
        if sub == 1:
            return 'mov.w r0,@(%d,r%d)' % (d * 2, m)
        if sub == 4:
            return 'mov.b @(%d,r%d),r0' % (d, m)
        if sub == 5:
            return 'mov.w @(%d,r%d),r0' % (d * 2, m)
        if sub == 8:
            return 'cmp/eq #%d,r0' % _s8(op & 0xFF)
        if sub in (9, 0xB, 0xD, 0xF):
            name = {9: 'bt', 0xB: 'bf', 0xD: 'bt/s', 0xF: 'bf/s'}[sub]
            return '%s 0x%08X' % (name, pc + 4 + _s8(op & 0xFF) * 2)
    elif hi == 9:
        return 'mov.w @(0x%08X),r%d' % (pc + 4 + (op & 0xFF) * 2, n)
    elif hi == 0xA:
        return 'bra 0x%08X' % (pc + 4 + _s12(op & 0xFFF) * 2)
    elif hi == 0xB:
        return 'bsr 0x%08X' % (pc + 4 + _s12(op & 0xFFF) * 2)
    elif hi == 0xC:
        sub = (op >> 8) & 15
        i = op & 0xFF
        names = {0: 'mov.b r0,@(%d,gbr)' % i, 1: 'mov.w r0,@(%d,gbr)' % (i * 2),
                 2: 'mov.l r0,@(%d,gbr)' % (i * 4), 3: 'trapa #%d' % i,
                 4: 'mov.b @(%d,gbr),r0' % i, 5: 'mov.w @(%d,gbr),r0' % (i * 2),
                 6: 'mov.l @(%d,gbr),r0' % (i * 4),
                 7: 'mova @(0x%08X),r0' % (((pc + 4) & ~3) + i * 4),
                 8: 'tst #%d,r0' % i, 9: 'and #%d,r0' % i, 0xA: 'xor #%d,r0' % i,
                 0xB: 'or #%d,r0' % i, 0xC: 'tst.b #%d,@(r0,gbr)' % i,
                 0xD: 'and.b #%d,@(r0,gbr)' % i, 0xE: 'xor.b #%d,@(r0,gbr)' % i,
                 0xF: 'or.b #%d,@(r0,gbr)' % i}
        return names[sub]
    elif hi == 0xD:
        return 'mov.l @(0x%08X),r%d' % (((pc + 4) & ~3) + (op & 0xFF) * 4, n)
    elif hi == 0xE:
        return 'mov #%d,r%d' % (_s8(op & 0xFF), n)
    elif hi == 0xF:
        lo = op & 15
        if lo == 0xD:
            sub = m
            if sub in _FND:
                return _FND[sub].format(n=n, m=n & 3 if sub == 0xE else 0)
            if op & 0xF1FF == 0xF0FD:
                return 'fsca fpul,dr%d' % n
            if op & 0xF3FF == 0xF1FD:
                return 'ftrv xmtrx,fv%d' % (n & 0xC)
        elif _FNM[lo]:
            return _FNM[lo].format(n=n, m=m)
    return '.word 0x%04X' % op


# ---------------------------------------------------------------------------
# Accès à l'image
# ---------------------------------------------------------------------------

class Image:
    def __init__(self, path):
        with open(path, 'rb') as f:
            self.data = f.read()
        self.end = BASE + len(self.data)

    def u16(self, a):
        o = a - BASE
        return self.data[o] | (self.data[o + 1] << 8)

    def u32(self, a):
        return struct.unpack_from('<I', self.data, a - BASE)[0]

    def bytes(self, a, n):
        return self.data[a - BASE:a - BASE + n]

    def ins(self, a):
        return decode(self.u16(a), a)

    def listing(self, a, count, indent='      '):
        out = []
        for i in range(count):
            pc = a + 2 * i
            out.append('%s%08X: %04X  %s' % (indent, pc, self.u16(pc), self.ins(pc)))
        return '\n'.join(out)


def load_functions(path):
    funcs = []
    with open(path, newline='') as f:
        for row in csv.DictReader(f):
            funcs.append((int(row['address'], 16), int(row['size']), row['name'],
                          row['source']))
    funcs.sort()
    return funcs


def region(addr):
    if GAME[0] <= addr < GAME[1]:
        return 'game'
    if SDK[0] <= addr < SDK[1]:
        return 'sdk'
    return 'other'


SIGNED = re.compile(r'^r(8|9|10|11)\.(lib[^.]+)\.a\.(.+)$')


def sdk_lib(name):
    """Nom de bibliothèque si le nom vient d'une signature dc-re-ghidra."""
    m = SIGNED.match(name)
    return m.group(2) if m else None


# ---------------------------------------------------------------------------
# Préparation : fonctions, appels, sous-ensembles
# ---------------------------------------------------------------------------

def lit_addr(op, pc):
    """Adresse du littéral pour mov.l @(disp,PC),Rn (0xDndd)."""
    return ((pc + 4) & ~3) + (op & 0xFF) * 4


def collect_calls(img, funcs):
    """Cible -> liste des sites d'appel (jsr @Rn via littéral, ou bsr)."""
    calls = collections.defaultdict(list)
    for a, s, _, _ in funcs:
        lit = {}
        for pc in range(a, a + s, 2):
            op = img.u16(pc)
            hi = op >> 12
            if hi == 0xD:
                la = lit_addr(op, pc)
                if la + 4 <= img.end:
                    lit[(op >> 8) & 15] = img.u32(la)
                continue
            if op & 0xF0FF == 0x400B:
                r = (op >> 8) & 15
                if r in lit:
                    calls[lit[r]].append(pc)
            elif hi == 0xB:
                calls[pc + 4 + _s12(op & 0xFFF) * 2].append(pc)
            # toute autre écriture de Rn invalide le littéral suivi
            if hi in (0x5, 0x6, 0x7, 0x9, 0xE) or (hi == 0 and op & 15 in (0xC, 0xD, 0xE)):
                lit.pop((op >> 8) & 15, None)
    return calls


class Ctx:
    def __init__(self, args):
        self.img = Image(args.rom)
        self.funcs = load_functions(args.functions)
        self.n = args.examples
        self.calls = collect_calls(self.img, self.funcs)
        self.byaddr = {f[0]: f for f in self.funcs}
        self.starts = [f[0] for f in self.funcs]
        self.sigfile = args.sigs
        g = [f for f in self.funcs if region(f[0]) == 'game']
        self.game_libs = [f for f in g if sdk_lib(f[2])]
        self.sdk_signed = [f for f in self.funcs if region(f[0]) == 'sdk' and sdk_lib(f[2])]
        # îlots « 2 octets » dans le texte du jeu (cf. famille 3)
        mis = [f for f in g if f[0] % 4 == 2 and not sdk_lib(f[2])]
        self.islands = []
        for f in mis:
            if self.islands and f[0] - self.islands[-1][1] < 0x2000:
                self.islands[-1][1] = f[0] + f[1]
                self.islands[-1][2] += 1
            else:
                self.islands.append([f[0], f[0] + f[1], 1])
        self.islands = [i for i in self.islands if i[2] >= 5]
        hc = [f[0] for f in self.game_libs if sdk_lib(f[2]) == 'libsh4nlfzn']
        hc_end = max(f[0] + f[1] for f in self.game_libs if sdk_lib(f[2]) == 'libsh4nlfzn')
        # complète par CRC (toutes tailles) : les petites fonctions < 30 octets
        # ne sont pas renommées par dc-re-ghidra
        sigs = load_sigs(self.sigfile, {'libsh4nlfzn.a'})
        self.hitachi_crc = {}
        for a, s, nm, _ in g:
            for L, lst in sigs.items():
                h = zlib.crc32(self.img.bytes(a, L))
                for crc, v, lib, sym in lst:
                    if crc == h:
                        self.hitachi_crc.setdefault(a, set()).add(sym)
        hc += [a for a in self.hitachi_crc if abs(a - min(hc)) < 0x4000]
        libc = (min(hc), hc_end)
        self.libc = libc

        def in_island(a):
            return any(lo <= a < hi for lo, hi, _ in self.islands)
        self.in_island = in_island
        self.game_core = [f for f in g if not sdk_lib(f[2]) and not in_island(f[0])
                          and not (libc[0] <= f[0] < libc[1])]
        self.game_isl = [f for f in g if not sdk_lib(f[2]) and in_island(f[0])]
        self.sets = [('jeu-coeur', self.game_core), ('jeu-ilots', self.game_isl),
                     ('SDK-signé', self.sdk_signed)]

    def owner(self, pc):
        import bisect
        i = bisect.bisect_right(self.starts, pc) - 1
        return self.funcs[i] if i >= 0 else None

    def ex(self, lst):
        return ' '.join('%08X' % a for a in lst[:self.n])


def pct(a, b):
    return '%.1f%%' % (100.0 * a / b) if b else 'n/a'


def header(title):
    print()
    print('=' * 78)
    print(title)
    print('=' * 78)


# ---------------------------------------------------------------------------
# Famille 1 : prologues / épilogues
# ---------------------------------------------------------------------------

def prologue(img, a, s):
    """Liste ordonnée des sauvegardes sur la pile + nb d'instructions intercalées."""
    seq, inter, fp, adj = [], 0, False, None
    for pc in range(a, min(a + s, a + 48), 2):
        op = img.u16(pc)
        if op & 0xFF0F == 0x2F06:
            seq.append('r%d' % ((op >> 4) & 15))
        elif op == 0x4F22:
            seq.append('pr')
        elif op in (0x4F12, 0x4F02):
            seq.append('macl' if op == 0x4F12 else 'mach')
        elif op & 0xFF0F == 0xFF0B:
            seq.append('fr%d' % ((op >> 4) & 15))
        elif op & 0xFF80 == 0x7F80:
            adj = _s8(op & 0xFF)
            break
        elif op == 0x6EF3:
            fp = True
            break
        elif (op >> 12) in (0x8, 0xA, 0xB) or op & 0xF0FF in (0x400B, 0x402B, 0x0023, 0x0003) or op == 0x000B:
            break
        elif seq:
            inter += 1
    # les instructions intercalées après la dernière sauvegarde ne comptent pas
    return seq, inter, fp, adj


def prologue_true_inter(img, a, s):
    """Nombre d'instructions non-sauvegarde situées ENTRE deux sauvegardes."""
    pos = []
    for i, pc in enumerate(range(a, min(a + s, a + 48), 2)):
        op = img.u16(pc)
        if op & 0xFF0F == 0x2F06 or op == 0x4F22 or op & 0xFF0F == 0xFF0B or op in (0x4F12, 0x4F02):
            pos.append(i)
        elif (op >> 12) in (0x8, 0xA, 0xB) or op & 0xF0FF in (0x400B, 0x402B) or op == 0x000B:
            break
    if len(pos) < 2:
        return None
    return (pos[-1] - pos[0] + 1) - len(pos)


def fam_prologue(c):
    header('FAMILLE 1 : prologues et épilogues')
    img = c.img
    print('Règle GCC (sh.c, push_regs, identique de gcc-2.8.1 à gcc-3.4.6) :')
    print('  r0..r14 poussés par numéro CROISSANT, puis registres FP, puis PR en dernier.')
    for name, fl in c.sets:
        order = collections.Counter()
        orderex = collections.defaultdict(list)
        prpos = collections.Counter()
        frfirst = collections.Counter()
        pats = collections.Counter()
        patex = {}
        inter = collections.Counter()
        interex = []
        fp = []
        for a, s, nm, _ in fl:
            seq, _, f, adj = prologue(img, a, s)
            if f:
                fp.append(a)
            regs = [int(x[1:]) for x in seq if x[0] == 'r']
            if len(regs) >= 2:
                k = 'décroissant' if regs == sorted(regs, reverse=True) else (
                    'croissant' if regs == sorted(regs) else 'mixte')
                order[k] += 1
                orderex[k].append(a)
            gp = [x for x in seq if x == 'pr' or x[0] == 'r']
            if 'pr' in gp and len(gp) >= 2:
                i = gp.index('pr')
                prpos['PR en dernier' if i == len(gp) - 1 else ('PR en premier' if i == 0 else 'PR au milieu')] += 1
            frs = [i for i, x in enumerate(seq) if x.startswith('fr')]
            grs = [i for i, x in enumerate(seq) if x[0] == 'r']
            if frs and grs:
                k = 'FP avant GP' if max(frs) < min(grs) else ('FP après GP' if min(frs) > max(grs) else 'mêlés')
                frfirst[k] += 1
                orderex[k].append(a)
            p = ' '.join(seq) or '(rien)'
            pats[p] += 1
            patex.setdefault(p, a)
            ti = prologue_true_inter(img, a, s)
            if ti is not None:
                inter[ti > 0] += 1
                if ti > 0:
                    interex.append(a)
        tot = len(fl)
        print('\n[%s] %d fonctions' % (name, tot))
        print('  ordre des sauvegardes r8-r14 (fonctions avec >=2 registres) :')
        for k, v in order.most_common():
            print('    %-12s %5d  (%s)  ex: %s' % (k, v, pct(v, sum(order.values())), c.ex(orderex[k])))
        print('  position de PR :', ', '.join('%s=%d' % kv for kv in prpos.most_common()))
        for k, v in frfirst.most_common():
            print('  sauvegardes flottantes : %s = %d  ex: %s' % (k, v, c.ex(orderex[k])))
        print('  prologue entrelacé avec le corps (>=2 sauvegardes) : %d / %d (%s)  ex: %s' % (
            inter[True], inter[True] + inter[False], pct(inter[True], inter[True] + inter[False]), c.ex(interex)))
        print('  frame pointer « mov r15,r14 » dans le prologue : %d (%s)  ex: %s' % (
            len(fp), pct(len(fp), tot), c.ex(fp)))
        print('  motifs les plus fréquents :')
        for p, v in pats.most_common(8):
            print('    %5d  %-36s ex: %08X' % (v, p, patex[p]))
    # délais de rts
    print('\nContenu du delay slot des rts :')
    for name, fl in c.sets:
        ds = collections.Counter()
        tot = 0
        for a, s, _, _ in fl:
            for pc in range(a, a + s, 2):
                if img.u16(pc) == 0x000B:
                    t = img.ins(pc + 2)
                    k = 'nop' if t == 'nop' else ('dépilement mov.l @r15+' if t.startswith('mov.l @r15+') else (
                        'fmov.s @r15+' if t.startswith('fmov.s @r15+') else 'autre'))
                    ds[k] += 1
                    tot += 1
        print('  [%s] %s' % (name, ', '.join('%s=%d (%s)' % (k, v, pct(v, tot)) for k, v in ds.most_common())))
    a = c.game_core[0][0] if c.game_core else None
    ex = [f[0] for f in c.game_core if prologue(img, f[0], f[1])[0][:3] == ['r14', 'r13', 'pr']]
    if ex:
        a = ex[0]
        f = c.byaddr[a]
        print('\nExemple (jeu-coeur) %08X :' % a)
        print(img.listing(a, 8))


# ---------------------------------------------------------------------------
# Famille 2 : helpers arithmétiques
# ---------------------------------------------------------------------------

# Motifs libgcc (gcc-2.95.3 config/sh/lib1funcs.asm), opcodes obtenus en
# assemblant les sources avec sh-elf-as (cf. docs/07-compiler.md). None = joker.
GCC_PATTERNS = [
    ('__sdivsi3_i4 (SH4 double)', [0x445A, 0xF02D, 0x455A, 0xF22D, 0xF023, 0x000B, 0xF03D]),
    ('__sdivsi3_i4 (SH4 single)', [0x4F62, 0xE208, 0x6229, 0x426A, 0x445A, 0xF02D]),
    ('__udivsi3_i4 (entrée)', [0xE101, 0x3516, 'bf']),
    ('__sdivsi3 (non-i4)', [0x6143, 0x6053, 0x2008, None, 0xE200, 0x2127, 0x333A, 0x312A, 0x2307]),
    ('__udivsi3 (non-i4)', [0xE000, 0x0019, 0x4424, 0x3054, 0x4424, 0x3054]),
    ('__ashlsi3/__lshrsi3/__ashrsi3', [0xE01F, 0x2509, None, 0x055C]),
    ('__movstr (64 octets)', [0x505F, 0x140F, 0x505E, 0x140E]),
    ('__ashiftrt_r4_N (chaîne)', [0x4421, 0x4421, 0x4421, 0x000B, 0x4421]),
]


def find_pattern(img, pat, lo=BASE, hi=None):
    hi = hi or img.end
    first = pat[0]
    out = []
    for pc in range(lo, hi - 2 * len(pat), 2):
        op = img.u16(pc)
        if first is not None and op != first:
            continue
        ok = True
        for i, p in enumerate(pat[1:], 1):
            if p is None:
                continue
            v = img.u16(pc + 2 * i)
            if p == 'bf':   # bf avec déplacement quelconque
                if v & 0xFF00 != 0x8B00:
                    ok = False
                    break
            elif v != p:
                ok = False
                break
        if ok:
            out.append(pc)
    return out


def helper_abi(img, a, s):
    """Classe une routine de division par la convention de ses arguments."""
    body = [img.u16(a + i) for i in range(0, s, 2)]
    nd = sum(1 for op in body if op & 0xF00F == 0x3004)
    if nd < 16:
        return None
    first = [img.ins(a + 2 * i) for i in range(4)]
    txt = ' ; '.join(first)
    if any(t in ('mov r5,r1', 'mov r4,r0', 'mov r5,r2', 'mov r4,r1') for t in first):
        abi = 'C (r4/r5)'
    elif first[0] == 'tst r0,r0' or 'r1' in txt:
        abi = 'Hitachi (r1/r0)'
    else:
        abi = '?'
    signed = any(img.u16(a + i) & 0xF00F == 0x2007 for i in range(0, 24, 2))
    unsigned = any(img.u16(a + i) == 0x0019 for i in range(0, 24, 2))
    return abi, nd, 'signé' if signed else ('non signé' if unsigned else '?')


def load_sigs(path, libs):
    sigs = collections.defaultdict(list)
    if not path or not os.path.exists(path):
        return sigs
    with open(path) as f:
        for line in f:
            parts = line.strip().split('@')
            if len(parts) != 5 or parts[3] not in libs:
                continue
            sigs[int(parts[1])].append((int(parts[0], 16), parts[2], parts[3], parts[4]))
    return sigs


def fam_helpers(c):
    header('FAMILLE 2 : helpers arithmétiques (division, décalage, copie)')
    img = c.img
    # 2a. motifs libgcc
    print('2a. Motifs libgcc GCC recherchés dans toute l\'image :')
    for name, pat in GCC_PATTERNS:
        hits = find_pattern(img, pat)
        print('  %-34s %d occurrence(s) %s' % (name, len(hits), c.ex(hits)))
    # 2b. routines de division appelées
    print('\n2b. Routines de division (>=16 div1) effectivement appelées :')
    rows = []
    for t in sorted(c.calls):
        f = c.byaddr.get(t)
        if not f or region(t) == 'other':
            continue
        h = helper_abi(img, t, f[1])
        if not h:
            continue
        cs = c.calls[t]
        cnt = collections.Counter()
        for pc in cs:
            o = c.owner(pc)
            if region(pc) == 'sdk':
                cnt['SDK'] += 1
            elif o and (c.in_island(o[0]) or c.libc[0] <= o[0] < c.libc[1]):
                cnt['jeu-ilots+libc'] += 1
            elif region(pc) == 'game':
                cnt['jeu-coeur'] += 1
        if sum(cnt.values()) < 2:
            continue
        rows.append((t, f, h, cnt))
        print('  %08X %-22s %-16s %-9s div1=%2d  appels: jeu-coeur=%d jeu-ilots+libc=%d SDK=%d' % (
            t, f[2][:22], h[0], h[2], h[1], cnt['jeu-coeur'], cnt['jeu-ilots+libc'], cnt['SDK']))
    for abi in ('C (r4/r5)', 'Hitachi (r1/r0)'):
        tot = collections.Counter()
        for t, f, h, cnt in rows:
            if h[0] == abi:
                tot.update(cnt)
        print('  => total convention %-16s jeu-coeur=%d jeu-ilots+libc=%d SDK=%d' % (
            abi, tot['jeu-coeur'], tot['jeu-ilots+libc'], tot['SDK']))
    ex = [r for r in rows if r[2][0] == 'C (r4/r5)']
    hx = [r for r in rows if r[2][0] == 'Hitachi (r1/r0)']
    if ex:
        print('\n  Exemple convention C %08X :' % ex[0][0])
        print(img.listing(ex[0][0], 8))
    if hx:
        print('  Exemple convention Hitachi %08X :' % hx[0][0])
        print(img.listing(hx[0][0], 8))
    # 2c. divisions par une puissance de 2 constante confiées au helper
    print('\n2c. Appels au helper de division signée (C r4/r5) avec diviseur constant :')
    sdiv = [r[0] for r in rows if r[2][0] == 'C (r4/r5)' and r[2][2] == 'signé']
    const = collections.Counter()
    constex = collections.defaultdict(list)
    for t in sdiv:
        for pc in c.calls[t]:
            if region(pc) != 'game':
                continue
            val = None
            for q in [pc + 2] + [pc - 2 * i for i in range(1, 6)]:
                op = img.u16(q)
                if op & 0xFF00 == 0xE500:
                    val = _s8(op & 0xFF)
                    break
                if op & 0x0F00 == 0x0500 and q != pc + 2:
                    break
            k = 'non constant' if val is None else ('puissance de 2' if val > 0 and val & (val - 1) == 0 else 'autre constante')
            const[k] += 1
            constex[k].append(pc)
    for k, v in const.most_common():
        print('  %-16s %4d  ex: %s' % (k, v, c.ex(constex[k])))
    if constex['puissance de 2']:
        pc = constex['puissance de 2'][0]
        print(img.listing(pc - 8, 7))
    # 2d. div1 en ligne (hors routines)
    print('\n2d. Instructions div1 hors routines de division :')
    helpers = set(r[0] for r in rows)
    for name, fl in c.sets:
        n1 = 0
        fx = []
        for a, s, _, _ in fl:
            if a in helpers:
                continue
            k = sum(1 for pc in range(a, a + s, 2) if img.u16(pc) & 0xF00F == 0x3004)
            if k:
                n1 += k
                fx.append(a)
        print('  [%s] %d div1 dans %d fonctions  ex: %s' % (name, n1, len(fx), c.ex(fx)))
    # 2e. helpers runtime Hitachi identifiés par signature (toutes tailles)
    print('\n2e. Routines de libsh4nlfzn (bibliothèque Hitachi SHC) reconnues par CRC')
    print('    (toutes tailles, aux cibles d\'appel), et qui les appelle :')
    sigs = load_sigs(c.sigfile, {'libsh4nlfzn.a', 'liblibcross.a'})
    if not sigs:
        print('  (fichier de signatures absent : %s)' % c.sigfile)
        return
    found = {}
    for t in sorted(set(c.calls) | set(f[0] for f in c.game_libs)):
        if not (BASE <= t < img.end) or t % 2:
            continue
        for L, lst in sigs.items():
            b = img.bytes(t, L)
            if len(b) < L:
                continue
            h = zlib.crc32(b)
            for crc, v, lib, sym in lst:
                if crc == h:
                    found.setdefault(t, set()).add(sym)
    agg = collections.Counter()
    for t in sorted(found):
        cnt = collections.Counter()
        for pc in c.calls.get(t, []):
            o = c.owner(pc)
            if region(pc) == 'sdk':
                cnt['SDK'] += 1
            elif o and (c.in_island(o[0]) or c.libc[0] <= o[0] < c.libc[1]):
                cnt['ilots+libc'] += 1
            elif region(pc) == 'game':
                cnt['coeur'] += 1
        syms = sorted(found[t])
        helper = any(s.startswith('__') and not s.startswith('___') for s in syms)
        if helper:
            agg.update({'helper ' + k: v for k, v in cnt.items()})
        print('  %08X %-28s jeu-coeur=%3d jeu-ilots+libc=%3d SDK=%3d' % (
            t, '/'.join(syms)[:28], cnt['coeur'], cnt['ilots+libc'], cnt['SDK']))
    print('  => appels aux helpers internes Hitachi (noms « __xxx ») : %s' % dict(sorted(agg.items())))


# ---------------------------------------------------------------------------
# Famille 3 : alignement, padding, literal pools
# ---------------------------------------------------------------------------

def fam_layout(c):
    header('FAMILLE 3 : alignement des fonctions, padding, literal pools')
    img = c.img
    for name, fl in [('jeu (hors libs signées)', [f for f in c.funcs if region(f[0]) == 'game' and not sdk_lib(f[2])])] + c.sets:
        al = collections.Counter()
        alex = collections.defaultdict(list)
        pad = collections.Counter()
        padex = collections.defaultdict(list)
        pool = collections.Counter()
        poolex = collections.defaultdict(list)
        for a, s, nm, _ in fl:
            al[a % 4] += 1
            alex[a % 4].append(a)
            # fin de la fonction précédente sans pool : rts, slot, [pad], début
            if img.u16(a - 6) == 0x000B:
                k = 'pad 0x%04X' % img.u16(a - 2)
                pad[k] += 1
                padex[k].append(a)
            elif img.u16(a - 4) == 0x000B:
                pad['aucun (rts, slot, début)'] += 1
                padex['aucun (rts, slot, début)'].append(a)
            rts = [pc for pc in range(a, a + s, 2) if img.u16(pc) == 0x000B]
            tg = []
            for pc in range(a, a + s, 2):
                op = img.u16(pc)
                if op >> 12 == 0xD:
                    tg.append(lit_addr(op, pc))
                elif op >> 12 == 9:
                    tg.append(pc + 4 + (op & 0xFF) * 2)
            if not rts:
                continue
            if not tg:
                k = 'sans littéral'
            elif all(t > rts[-1] for t in tg):
                k = 'pool unique après le dernier rts'
            else:
                k = 'pool au milieu (après bra)'
            pool[k] += 1
            poolex[k].append(a)
        tot = len(fl)
        print('\n[%s] %d fonctions' % (name, tot))
        print('  début aligné sur 4 : %d (%s) ex: %s' % (al[0], pct(al[0], tot), c.ex(alex[0])))
        print('  début à 2 mod 4   : %d (%s) ex: %s' % (al[2], pct(al[2], tot), c.ex(alex[2])))
        print('  octets entre « rts ; slot » et la fonction suivante :')
        for k, v in pad.most_common(4):
            print('    %-28s %5d ex: %s' % (k, v, c.ex(padex[k])))
        print('  literal pools :', ', '.join('%s=%d' % kv for kv in pool.most_common()))
        if poolex['pool au milieu (après bra)']:
            print('    ex. pool au milieu :', c.ex(poolex['pool au milieu (après bra)']))
    print('\nÎlots du texte du jeu où les fonctions sont alignées sur 2 (>=5 fonctions à 2 mod 4,')
    print('écart < 0x2000 ; bornes = première/dernière fonction mal alignée, donc approximatives) :')
    for lo, hi, n in c.islands:
        fl = [f for f in c.funcs if lo <= f[0] < hi]
        print('  %08X-%08X  %3d fonctions dont %3d à 2 mod 4' % (lo, hi, len(fl), n))
    print('Bibliothèque C Hitachi (libsh4nlfzn) dans le texte du jeu : %08X-%08X' % c.libc)
    libs = collections.Counter()
    libex = {}
    for a, s, nm, _ in c.game_libs:
        k = (sdk_lib(nm), 'îlot' if c.in_island(a) else ('libc' if c.libc[0] <= a < c.libc[1] else 'coeur'))
        libs[k] += 1
        libex.setdefault(k, a)
    print('Fonctions signées SDK situées dans le texte du jeu :')
    for (lib, where), v in sorted(libs.items()):
        print('  %-14s %3d  zone=%-5s ex: %08X' % (lib, v, where, libex[(lib, where)]))
    # chaînes référencées par les îlots
    for lo, hi, _ in c.islands:
        ss = collections.Counter()
        for pc in range(lo, hi, 2):
            op = img.u16(pc)
            if op >> 12 == 0xD:
                p = img.u32(lit_addr(op, pc))
                if BASE <= p < img.end - 32:
                    m = re.match(rb'[A-Za-z][\x20-\x7e]{6,40}', img.bytes(p, 41))
                    if m and (b'\\' in m.group(0) or b' ' in m.group(0) or b'.' in m.group(0)):
                        ss[m.group(0).decode()] += 1
        print('  chaînes référencées par %08X : %s' % (lo, ' | '.join(k for k, _ in ss.most_common(6))))


# ---------------------------------------------------------------------------
# Famille 4 : conventions C++
# ---------------------------------------------------------------------------

def read_vtables(path):
    out = []
    with open(path, newline='') as f:
        for row in csv.DictReader(f):
            out.append((int(row['vtable'], 16), int(row['n_methods']), row['class']))
    return out


def fam_cpp(c, vtpath):
    header('FAMILLE 4 : conventions C++')
    img = c.img
    vts = read_vtables(vtpath) if os.path.exists(vtpath) else []
    hdr = collections.Counter((img.u32(v), img.u32(v + 4)) == (0, 0) for v, _, _ in vts)
    print('4a. vtables (symbols/vtables.csv) : %d ; en-tête de deux mots nuls : %d' % (len(vts), hdr[True]))
    print('    (critère de détection de find_vtables.py : constat, pas une preuve indépendante)')
    # appels virtuels
    disp = collections.Counter()
    vptr = collections.Counter()
    dex = collections.defaultdict(list)
    for name, fl in c.sets[:1]:
        for a, s, _, _ in fl:
            for pc in range(a, a + s - 2, 2):
                op = img.u16(pc)
                if op & 0xF000 != 0x5000:
                    continue
                n, m, d = (op >> 8) & 15, (op >> 4) & 15, (op & 15) * 4
                # mov.l @(d,Rm),Rn puis mov.l @(d2,Rn),Rk puis jsr @Rk
                for j in range(1, 4):
                    op2 = img.u16(pc + 2 * j)
                    if op2 & 0xF000 == 0x5000 and (op2 >> 4) & 15 == n:
                        k = (op2 >> 8) & 15
                        for jj in range(j + 1, j + 4):
                            op3 = img.u16(pc + 2 * jj)
                            if op3 == 0x400B | (k << 8):
                                vptr[d] += 1
                                if d == 0x18:
                                    disp[(op2 & 15) * 4] += 1
                                    dex[(op2 & 15) * 4].append(pc)
                                break
                        break
                    if op2 & 0x0F00 == n << 8:
                        break
    tot = sum(vptr.values())
    print('4b. appels indirects « mov.l @(A,Rm),Rn ; mov.l @(B,Rn),Rk ; jsr @Rk » (jeu-coeur) : %d' % tot)
    print('    décalage A du pointeur de table :', ', '.join('+0x%X=%d' % kv for kv in vptr.most_common(5)))
    print('    pour A=+0x18, décalage B dans la vtable :', ', '.join('%d=%d' % kv for kv in sorted(disp.items())[:10]))
    print('    B minimal = %s (slot 0 après l\'en-tête de 8 octets) ex: %s' % (
        min(disp) if disp else None, c.ex(dex[min(disp)]) if disp else ''))
    # this dans r4
    used = 0
    meth = sorted(set(img.u32(v + 8 + 4 * i) for v, n, _ in vts for i in range(n)))
    meth = [m for m in meth if region(m) == 'game' and m in c.byaddr]
    for m in meth:
        for i in range(12):
            t = img.ins(m + 2 * i)
            src = t.split(' ', 1)[1].split(',')[0] if ' ' in t else ''
            if 'r4' in src.replace('r14', ''):
                used += 1
                break
    print('4c. méthodes virtuelles du jeu lisant r4 (this) dans leurs 12 premières instructions : %d / %d (%s)' % (
        used, len(meth), pct(used, len(meth))))
    # destructeurs
    slot0 = sorted(set(img.u32(v + 8) for v, _, _ in vts))
    kinds = collections.Counter()
    kex = collections.defaultdict(list)
    null = 0
    retthis = 0
    deltgt = collections.Counter()
    for f in slot0:
        if f not in c.byaddr:
            continue
        s = c.byaddr[f][1]
        txt = [img.ins(f + 2 * i) for i in range(min(s // 2, 80))]
        mw = any(t.startswith('cmp/pl') for t in txt) and any(t.startswith('exts.w') for t in txt)
        gcc = any(t in ('tst #1,r0', 'and #1,r0') for t in txt)
        k = 'exts.w + cmp/pl (flag short > 0)' if mw and not gcc else (
            'tst/and #1 (flag & 1)' if gcc and not mw else ('les deux' if mw else 'aucun'))
        kinds[k] += 1
        kex[k].append(f)
        # cible de l'appel qui suit « cmp/pl ; bf » = libération de la mémoire
        for i, t in enumerate(txt):
            if t.startswith('cmp/pl'):
                lit = {}
                for j in range(i, min(i + 10, len(txt))):
                    pc = f + 2 * j
                    op = img.u16(pc)
                    if op >> 12 == 0xD:
                        lit[(op >> 8) & 15] = img.u32(lit_addr(op, pc))
                    elif op & 0xF0FF == 0x400B and (op >> 8) & 15 in lit:
                        deltgt[lit[(op >> 8) & 15]] += 1
                        break
                break
        if any(t.startswith('tst r') and t.split()[1].split(',')[0] == t.split()[1].split(',')[1] for t in txt[:8]):
            null += 1
        # valeur de retour = this : « mov rX,r0 » juste avant lds.l/rts où rX a reçu r4
        saved = [t.split()[1].split(',')[1] for t in txt[:8] if t.startswith('mov r4,')]
        for i, t in enumerate(txt):
            if t == 'rts':
                if any(txt[j] in ['mov %s,r0' % r for r in saved] for j in range(max(0, i - 6), min(i + 2, len(txt)))):
                    retthis += 1
                break
    print('4d. destructeurs (slot 0 des %d vtables, %d fonctions distinctes) :' % (len(vts), len(slot0)))
    for k, v in kinds.most_common():
        print('    %-34s %5d ex: %s' % (k, v, c.ex(kex[k])))
    print('    test « this != NULL » (tst rX,rX) dans les 8 premières instructions : %d' % null)
    print('    retour de this dans r0 (mov rX,r0 près du rts, rX = copie de r4) : %d' % retthis)
    print('    fonction appelée quand flag > 0 (libération) :', ', '.join(
        '%08X=%d' % kv for kv in deltgt.most_common(4)))
    if kex['exts.w + cmp/pl (flag short > 0)']:
        f = kex['exts.w + cmp/pl (flag short > 0)'][0]
        print('    Exemple %08X :' % f)
        print(img.listing(f, min(c.byaddr[f][1] // 2, 26)))
    # runtime C++ du compilateur
    print('\n4e. Routines du runtime C++ reconnues structurellement :')
    found = []
    # balayage de tout le texte du jeu (ces routines ne sont pas toutes des
    # fonctions Ghidra : __register_global_object n'est appelée que via des
    # pointeurs des initialiseurs statiques)
    for pc in range(GAME[0], GAME[1], 2):
        op = img.u16(pc)
        if op == 0x2612:      # mov.l r1,@r6  (regmem->next = chain)
            win = [img.ins(pc + 2 * k) for k in range(-6, 8)]
            if ('mov r4,r0' in win and 'mov.l r5,@(4,r6)' in win and 'mov.l r4,@(8,r6)' in win
                    and 'mov.l r6,@r3' in win and 'mov.l @r3,r1' in win):
                st = pc
                while st > pc - 16 and img.u16(st) != 0x2FE6:
                    st -= 2
                found.append((st, '__register_global_object(obj, dtor, regmem) [MW global_destructor_chain.c]'))
        elif op == 0x6042 and find_pattern(img, [0x6042, 0x2008, 'bf', 0x5041, 0x2008, 'bf', 0x5042, 0x2008], pc, pc + 20):
            st = pc - 4 if img.u16(pc - 4) == 0x2FE6 else pc
            found.append((st, '__ptmf_test(ptmf) [MW ptmf.c]'))
    # __destroy_global_chain : boucle « dtor(obj, -1) » sur la chaîne
    for pc in range(GAME[0], GAME[1], 2):
        if img.u16(pc) == 0xEDFF and img.u16(pc - 2) & 0xF000 == 0xA000:   # bra ; mov #-1,r13
            win = [img.ins(pc + 2 * k) for k in range(1, 12)]
            if 'mov r13,r5' in win and any(t.startswith('jsr') for t in win) and 'mov.l @(8,r3),r4' in win:
                st = pc
                while st > pc - 16 and img.u16(st) != 0x2FE6:
                    st -= 2
                found.append((st, '__destroy_global_chain() : dtor(obj, -1) [MW global_destructor_chain.c]'))
    # boucle des initialiseurs statiques : « jsr @r0 ; nop ; add #4,rX ; mov.l @rX,r0 ; tst r0,r0 »
    ctors = None
    for pc in range(GAME[0], GAME[1], 2):
        if img.u16(pc) == 0x400B and img.u16(pc + 2) == 0x0009 and img.u16(pc + 4) & 0xF0FF == 0x7004:
            rx = (img.u16(pc + 4) >> 8) & 15
            if img.u16(pc + 6) == 0x6002 | (rx << 4) and img.u16(pc + 8) == 0x2008:
                for q in range(pc - 20, pc, 2):
                    op = img.u16(q)
                    if op >> 12 == 0xD and (op >> 8) & 15 == rx:
                        ctors = (q, img.u32(lit_addr(op, q)))
                st = pc
                while st > pc - 24 and img.u16(st) != 0x2FE6:
                    st -= 2
                found.append((st, 'boucle d\'appel des initialiseurs statiques (table de pointeurs terminée par 0)'))
    for a, d in found:
        print('    %08X %s' % (a, d))
        print(img.listing(a, 12))
    if ctors:
        tab = ctors[1]
        ents = []
        while img.u32(tab + 4 * len(ents)) != 0 and len(ents) < 4096:
            ents.append(img.u32(tab + 4 * len(ents)))
        known = sum(1 for e in ents if e in c.byaddr)
        print('    table des initialiseurs statiques en %08X : %d entrées (%08X-%08X), dont %d débuts de fonction connus' % (
            tab, len(ents), min(ents), max(ents), known))
        print('      ex: %s' % ' '.join('%08X' % e for e in ents[:max(c.n, 3)]))
    for a, d in found:
        lit = None
        for i in range(0, 24, 2):
            op = img.u16(a + i)
            if op >> 12 == 0xD:
                lit = img.u32(lit_addr(op, a + i))
        if lit:
            refs = []
            for pc in range(GAME[0], GAME[1], 2):
                op = img.u16(pc)
                if op >> 12 == 0xD and img.u32(lit_addr(op, pc)) == lit:
                    refs.append(pc)
            print('    %08X : littéral %08X chargé par : %s' % (a, lit, ' '.join('%08X' % r for r in refs)))
        users = []
        w = img.data
        for off in range(0, len(w) - 3, 4):
            if struct.unpack_from('<I', w, off)[0] == a:
                users.append(BASE + off)
        print('    littéraux pointant vers %08X : %d ex: %s' % (a, len(users), c.ex(users)))


# ---------------------------------------------------------------------------
# Famille 5 : chaînes (mangling, runtime, marqueurs de toolchain)
# ---------------------------------------------------------------------------

STRING_PROBES = [
    ('GCC', [rb'gcc2_compiled', rb'GCC: ', rb'__gnu_compiled', rb'__tf[0-9A-Z]', rb'_vt\.[0-9]', rb'_vt\$',
             rb'__builtin_new', rb'__builtin_delete', rb'__pure_virtual', rb'__throw\x00',
             rb'__rtti_', rb'__dynamic_cast', rb'type_info', rb'libgcc', rb'Cygnus', rb'GNU']),
    ('Hitachi/Renesas', [rb'Hitachi', rb'HITACHI', rb'SHC', rb'Renesas', rb'__dt__', rb'__ct__']),
    ('Metrowerks', [rb'Metrowerks', rb'CodeWarrior', rb'MSL', rb'__ptmf', rb'!(bad_[a-z_]+|exception)!']),
    ('mangling cfront/GCC2', [rb'[A-Za-z_][A-Za-z0-9_]*__F[vicPUsfdl][A-Za-z0-9]*\x00',
                              rb'__[0-9]+[A-Z][A-Za-z0-9]+F', rb'__Q[0-9]']),
]


def fam_strings(c):
    header('FAMILLE 5 : chaînes de l\'image (marqueurs de toolchain, runtime C++)')
    img = c.img
    for fam, pats in STRING_PROBES:
        print('[%s]' % fam)
        for p in pats:
            hits = [m.start() + BASE for m in re.finditer(p, img.data)]
            sample = ''
            if hits:
                o = hits[0] - BASE
                sample = img.data[o:o + 40].split(b'\x00')[0].decode('latin-1')
            print('  %-50s %4d %s %s' % (p.decode('latin-1')[:50], len(hits), c.ex(hits), repr(sample) if hits else ''))
    m = re.search(rb'!bad_exception!!', img.data)
    if m:
        o = m.start()
        blob = img.data[o:o + 0x90]
        print('\nBloc des chaînes d\'exception C++ en %08X :' % (o + BASE))
        print('  ', [s.decode() for s in blob.split(b'\x00') if s])
        refs = collections.defaultdict(list)
        lo, hi = o + BASE, o + BASE + 0x90
        for off in range(0, len(img.data) - 3, 4):
            v = struct.unpack_from('<I', img.data, off)[0]
            if lo <= v < hi:
                refs[v].append(off + BASE)
        for v in sorted(refs):
            print('   %08X %-28r référencée depuis %s' % (v, img.data[v - BASE:v - BASE + 30].split(b'\x00')[0].decode(),
                                                          ' '.join('%08X' % r for r in refs[v][:self_n(c)])))


def self_n(c):
    return max(c.n, 3)


# ---------------------------------------------------------------------------

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--rom', default=os.path.join(ROOT, 'build', 'baserom.bin'))
    ap.add_argument('--functions', default=os.path.join(ROOT, 'symbols', 'functions.csv'))
    ap.add_argument('--vtables', default=os.path.join(ROOT, 'symbols', 'vtables.csv'))
    ap.add_argument('--sigs', default=os.path.join(ROOT, 'tools', 'external', 'dc-re-ghidra', 'sdk-symbols.txt'))
    ap.add_argument('--examples', type=int, default=3, help="nombre d'adresses d'exemple par mesure")
    ap.add_argument('--section', choices=['all', 'prologue', 'helpers', 'layout', 'cpp', 'strings'], default='all')
    args = ap.parse_args()
    c = Ctx(args)
    print('Image %s (%d octets), %d fonctions dans %s' % (args.rom, len(c.img.data), len(c.funcs), args.functions))
    print('Sous-ensembles : jeu-coeur=%d (texte du jeu hors libc Hitachi et hors îlots), jeu-ilots=%d, '
          'SDK-signé=%d (fonctions SDK nommées par signature dc-re-ghidra)' % (
              len(c.game_core), len(c.game_isl), len(c.sdk_signed)))
    sec = args.section
    if sec in ('all', 'prologue'):
        fam_prologue(c)
    if sec in ('all', 'helpers'):
        fam_helpers(c)
    if sec in ('all', 'layout'):
        fam_layout(c)
    if sec in ('all', 'cpp'):
        fam_cpp(c, args.vtables)
    if sec in ('all', 'strings'):
        fam_strings(c)


if __name__ == '__main__':
    main()
