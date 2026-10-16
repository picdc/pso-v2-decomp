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
         [--sigs ../misc/dc-re-ghidra/sdk-symbols.txt]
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
