#!/usr/bin/env python3
"""Check the types and signatures of chantier 4 (US4). Exit 0 when everything is consistent.

1. Sizes and offsets: every "// size 0xNN" annotation on a struct/union line and every field
   offset annotation ("/* 0xNNNN */ type name;") in symbols/types/*.h is compared with what
   the host compiler computes (gcc -m32: 32-bit pointers, 4-byte int/long, like SH-4).
2. Signatures (symbols/signatures.csv): each prototype must parse, use only known types, and
   declare at least as many integer parameters as the function reads from r4..r7 before
   writing them (linear sweep of the DC code with sh-elf-objdump, up to the first call or
   return). Fewer declared parameters than registers read is an error; more is reported only.
   A variadic prototype (ending with `| ...`, docs/60-varargs.md) does not count its last named
   parameter, which CodeWarrior passes on the stack (docs/45 P2.2).
3. Field accesses (informational): for typed handlers, offsets accessed through the command
   pointer are read directly in the DC code (register tracking on build/baserom.bin, extent
   from tools/sh4feat.py) and compared with the struct size. The former version parsed the C
   export, which became useless once build/decomp was typed by ApplyTypes.

Usage: tools/check_types.py [-v]
"""
import csv
import os
import re
import subprocess
import sys
import tempfile

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
TYPES = os.path.join(ROOT, 'symbols', 'types')
HEADERS = ['base.h', 'objects.h', 'classes.h', 'commands.h', 'globals.h', 'sdk.h']   # globals.h: phase 8, sdk.h: phase 11 (docs/48), pointer types of the signatures
SIGS = os.path.join(ROOT, 'symbols', 'signatures.csv')
ROM = os.path.join(ROOT, 'build', 'baserom.bin')
FUNCS = os.path.join(ROOT, 'symbols', 'functions.csv')
BASE = 0x8C000000

FLOAT_TYPES = {'f32', 'f64', 'float', 'double'}
VERBOSE = '-v' in sys.argv


def log(*a):
    print(*a)


# ------------------------------------------------------------------------------- 1. layouts
STRUCT_RE = re.compile(r'^\s*(?:typedef\s+)?(struct|union)\s+(\w+)\s*\{\s*(?://\s*size\s+0x([0-9A-Fa-f]+))?')
FIELD_RE = re.compile(r'^\s*/\*\s*0x([0-9A-Fa-f]+)\s*\*/\s*([^;]*?)\b(\w+)\s*((?:\[[^\]]*\])*)\s*;')
TYPEDEF_RE = re.compile(r'^\s*typedef\s+[\w\s\*]+?\b(\w+)\s*;\s*//\s*size\s+0x([0-9A-Fa-f]+)')


def parse_annotations():
    """Return (structs, typedef sizes): structs = [(file, kind, name, size|None, [(off, field)])]."""
    structs, prims, names = [], [], set()
    for h in HEADERS:
        cur = None
        for ln, line in enumerate(open(os.path.join(TYPES, h), encoding='utf-8'), 1):
            m = STRUCT_RE.match(line)
            if m:
                cur = (h, m.group(1), m.group(2), int(m.group(3), 16) if m.group(3) else None, [], ln)
                structs.append(cur)
                names.add(m.group(2))
                continue
            m = TYPEDEF_RE.match(line)
            if m:
                prims.append((h, m.group(1), int(m.group(2), 16)))
                names.add(m.group(1))
                continue
            if cur is not None:
                if re.match(r'^\s*\}', line):
                    cur = None
                    continue
                m = FIELD_RE.match(line)
                if m:
                    cur[4].append((int(m.group(1), 16), m.group(3)))
    return structs, prims, names


def check_layouts():
    structs, prims, names = parse_annotations()
    with tempfile.TemporaryDirectory() as td:
        src = os.path.join(td, 'check.c')
        with open(src, 'w') as f:
            f.write('#include <stddef.h>\n#include <stdio.h>\n')
            for h in HEADERS:
                f.write('#include "%s"\n' % os.path.join(TYPES, h))
            f.write('int main(void) {\n')
            for h, name, size in prims:
                f.write('  printf("S %s %%u\\n", (unsigned)sizeof(%s));\n' % (name, name))
            for h, kind, name, size, fields, ln in structs:
                f.write('  printf("S %s %%u\\n", (unsigned)sizeof(%s %s));\n' % (name, kind, name))
                for off, fld in fields:
                    f.write('  printf("O %s.%s %%u\\n", (unsigned)offsetof(%s %s, %s));\n'
                            % (name, fld, kind, name, fld))
            f.write('  return 0;\n}\n')
        exe = os.path.join(td, 'check')
        r = subprocess.run(['gcc', '-m32', '-std=c11', '-Wall', '-Wno-unused', '-o', exe, src],
                           capture_output=True, text=True)
        if r.returncode != 0:
            log('ECHEC compilation gcc -m32 des en-tetes:')
            log(r.stderr[:4000])
            return 1, {}
        warnings = [l for l in r.stderr.splitlines() if 'warning' in l]
        out = subprocess.run([exe], capture_output=True, text=True, check=True).stdout
    got = {}
    for line in out.splitlines():
        k, name, v = line.split()
        got[(k, name)] = int(v)
    errors = 0
    n_size = n_off = 0
    for h, name, size in prims:
        n_size += 1
        if got[('S', name)] != size:
            errors += 1
            log('ERREUR taille %s (%s): annotee 0x%X, gcc 0x%X' % (name, h, size, got[('S', name)]))
    unsized = []
    for h, kind, name, size, fields, ln in structs:
        if size is None:
            unsized.append(name)
        else:
            n_size += 1
            if got[('S', name)] != size:
                errors += 1
                log('ERREUR taille %s (%s:%d): annotee 0x%X, gcc 0x%X' % (name, h, ln, size, got[('S', name)]))
        for off, fld in fields:
            n_off += 1
            g = got[('O', '%s.%s' % (name, fld))]
            if g != off:
                errors += 1
                log('ERREUR offset %s.%s (%s): annote 0x%X, gcc 0x%X' % (name, fld, h, off, g))
    per_file = {}
    for h, kind, name, size, fields, ln in structs:
        per_file[h] = per_file.get(h, 0) + 1
    log('[1] en-tetes: %d structures/unions (%s), %d tailles et %d offsets verifies, %d erreurs, '
        '%d avertissements gcc' % (len(structs), ', '.join('%s %d' % kv for kv in sorted(per_file.items())),
                                   n_size, n_off, errors, len(warnings)))
    log('    structures ouvertes (taille reelle inconnue, sans annotation): %s' % ' '.join(unsized))
    for w in warnings[:10]:
        log('    ' + w)
    sizes = {name: got[('S', name)] for h, kind, name, size, fields, ln in structs}
    for h, name, size in prims:
        sizes[name] = got[('S', name)]
    return errors, sizes


# ---------------------------------------------------------------------------- 2. signatures
def split_params(sig):
    m = re.match(r'^(.*?)\b(\w+)\s*\((.*)\)\s*$', sig)
    if not m:
        return None
    ret, name, params = m.group(1).strip(), m.group(2), m.group(3).strip()
    if params in ('', 'void'):
        return ret, name, []
    return ret, name, [p.strip() for p in params.split(' | ')]


def param_type(p):
    m = re.match(r'^(.*?)(\w+)$', p.strip())
    return m.group(1).strip() if m else p


def load_func_sizes():
    sizes = {}
    for row in csv.DictReader(open(FUNCS)):
        sizes[int(row['address'], 16)] = int(row['size'])
    return sizes


RMW_NOT = {'mov', 'mov.b', 'mov.w', 'mov.l', 'movt', 'mova', 'extu.b', 'extu.w', 'exts.b', 'exts.w',
           'neg', 'not', 'swap.b', 'swap.w', 'sts', 'stc', 'movca.l', 'fmov', 'fmov.s', 'flds', 'ftrc'}
STOP = {'jsr', 'jmp', 'rts', 'bsr', 'bsrf', 'braf', 'bra', 'rte'}


def split_ops(s):
    ops, cur, depth = [], '', 0
    for c in s:
        if c == '(':
            depth += 1
        elif c == ')':
            depth -= 1
        if c == ',' and depth == 0:
            ops.append(cur.strip())
            cur = ''
        else:
            cur += c
    if cur.strip():
        ops.append(cur.strip())
    return ops


def regs_read_before_write(addr, size):
    """Linear sweep from the entry: set of r4..r7 read before being written."""
    end = addr + max(size, 2)
    r = subprocess.run(['sh-elf-objdump', '-D', '-b', 'binary', '-m', 'sh4', '-EL',
                        '--adjust-vma=0x%X' % BASE, '--start-address=0x%X' % addr,
                        '--stop-address=0x%X' % end, ROM], capture_output=True, text=True)
    first = {}
    stop_after = None
    for line in r.stdout.splitlines():
        m = re.match(r'^\s*([0-9a-f]+):\s+(?:[0-9a-f]{2} ){2}\s*(\S+)\s*(.*)$', line)
        if not m:
            continue
        mn, ops = m.group(2), m.group(3).split('!')[0].strip()
        operands = split_ops(ops)
        reads, writes = set(), set()
        if mn in ('xor', 'sub', 'subc') and len(operands) == 2 and operands[0] == operands[1]:
            writes.add(operands[1])
        else:
            for i, o in enumerate(operands):
                regs = re.findall(r'\br(\d+)\b', o)
                last = (i == len(operands) - 1)
                if last and re.fullmatch(r'r\d+', o) and (mn in RMW_NOT or mn.startswith('mov')):
                    writes.add(o)
                else:
                    for g in regs:
                        reads.add('r' + g)
            if mn in ('movt',) and operands:
                reads.discard(operands[0])
                writes.add(operands[0])
        for reg in ('r4', 'r5', 'r6', 'r7'):
            if reg in first:
                continue
            if reg in reads:
                first[reg] = 'read'
            elif reg in writes:
                first[reg] = 'write'
        if stop_after is not None:
            break          # delay slot of the call/return/jump just processed
        if mn in STOP:
            stop_after = True
    return {k for k, v in first.items() if v == 'read'}


def check_signatures(sizes_by_name):
    fsizes = load_func_sizes()
    known_types = set(sizes_by_name) | {'void', 'char', 'int', 'u8', 's8', 'u16', 's16', 'u32', 's32',
                                        'f32', 'f64', 'u64', 's64'}
    rows = list(csv.DictReader(open(SIGS)))
    errors = 0
    warn_more = []
    by_cat = {}
    seen = set()
    for row in rows:
        a = int(row['address'], 16)
        if a in seen:
            errors += 1
            log('ERREUR adresse en double %s' % row['address'])
        seen.add(a)
        sp = split_params(row['signature'])
        if sp is None or sp[1] != row['name']:
            errors += 1
            log('ERREUR signature illisible %s: %s' % (row['name'], row['signature']))
            continue
        ret, name, params = sp
        variadic = bool(params) and params[-1] == '...'
        if variadic:
            params = params[:-1]
        for t in [ret] + [param_type(p) for p in params]:
            base = t.replace('const', '').replace('*', '').strip()
            if base not in known_types:
                errors += 1
                log('ERREUR type inconnu %r dans %s' % (base, name))
        int_params = [p for p in params if param_type(p).replace('*', '').strip() not in FLOAT_TYPES
                      or '*' in param_type(p)]
        if variadic and int_params and params[-1] == int_params[-1]:
            # phase 13 (docs/60-varargs.md): the last named parameter of a variadic function goes on
            # the stack (docs/45 P2.2), so it uses no argument register
            int_params = int_params[:-1]
        n_decl = min(len(int_params), 4)
        size = fsizes.get(a, 0)
        read = regs_read_before_write(a, size if size > 1 else 64)
        n_read = max([int(r[1:]) - 3 for r in read], default=0)
        cat = 'sub6x' if name.startswith('sub6x') else ('cmd' if name.startswith('cmd_') else
                                                       ('qop' if name.startswith('qop_') else 'method'))
        st = by_cat.setdefault(cat, [0, 0, 0])
        st[0] += 1
        if n_read > n_decl:
            errors += 1
            log('ERREUR %s %s: %d parametre(s) entier(s) declare(s) mais r4..r%d lus' %
                (row['address'], name, n_decl, n_read + 3))
        elif n_read < n_decl:
            st[2] += 1
            warn_more.append('%s %s: %d declares, %d lus avant ecriture' % (row['address'], name, n_decl, n_read))
        else:
            st[1] += 1
    log('[2] signatures: %d lignes, %d erreurs' % (len(rows), errors))
    for cat, (n, eq, more) in sorted(by_cat.items()):
        log('    %-7s %4d signatures: %4d avec nb de parametres = registres lus, %3d avec plus de '
            'parametres que de registres lus (parametre inutilise ou lu apres un saut)' % (cat, n, eq, more))
    if VERBOSE:
        for w in warn_more:
            log('    info ' + w)
    return errors, rows


# --------------------------------------------------------------------------- 3. accesses
# Direct analysis of the DC code (no Ghidra export): the C export in build/decomp is typed since
# phase 2 (ApplyTypes), so its `*(type *)(param_1 + off)` patterns have become `cmd->field` and
# the former regex counted nothing. Here the command pointer is followed through registers.
W_LOAD = {0: 1, 1: 2, 2: 4}


def _s8(v):
    return v - 0x100 if v & 0x80 else v


def _writes_rn(op):
    """True when the instruction writes general register Rn (bits 8-11), for alias tracking."""
    hi, n, lo = op >> 12, (op >> 8) & 0xF, op & 0xF
    if hi in (0x5, 0x6, 0x7, 0x9, 0xD, 0xE):
        return True
    if hi == 0x3:
        return lo not in (0, 2, 3, 6, 7)          # cmp/xx do not write
    if hi == 0x2:
        return lo in (4, 5, 6, 9, 0xA, 0xB, 0xD)  # pre-decrement stores, and/xor/or, xtrct
    if hi == 0x4:
        low8 = op & 0xFF
        if lo in (0xC, 0xD):                       # shad / shld
            return True
        return low8 in (0x00, 0x01, 0x04, 0x05, 0x08, 0x09, 0x10, 0x18, 0x19, 0x20, 0x21, 0x24,
                        0x25, 0x28, 0x29, 0x02, 0x03, 0x12, 0x13, 0x22, 0x23, 0x32, 0x33, 0x42,
                        0x43, 0x52, 0x53, 0x62, 0x63, 0xF2, 0x06, 0x07, 0x16, 0x17, 0x26, 0x27,
                        0x56, 0x57, 0x66, 0x67)    # shifts, dt, sts.l/stc.l @-Rn, lds.l @Rm+
    if hi == 0x0:
        return lo in (0x2, 0x9 if (op & 0xF0) == 0x20 else -1, 0xA, 0xC, 0xD, 0xE)
    return False


def command_accesses(img, start, reg):
    """Offsets/widths accessed through the pointer received in `reg` (4 = r4, 5 = r5).

    Linear sweep from the entry to the next function start (sh4feat extent), skipping literal
    pool words. The pointer is followed through register copies (`mov Rm,Rn`), `add #imm`,
    post-increment loads and @(R0,Rn) with a known R0; jsr/bsr clobber r0..r7 after their delay
    slot. Branches are not followed: it is a lower bound, like check [2]."""
    end = start + img.extent_of(start)
    pools = set()
    pc = start
    while pc < end:
        op = img.u16(pc)
        if op is None:
            break
        if op >> 12 == 0xD:
            la = (pc & ~3) + 4 + (op & 0xFF) * 4
            if start <= la < end:
                pools.update((la, la + 2))
        elif op >> 12 == 0x9:
            pools.add(pc + 4 + (op & 0xFF) * 2)
        pc += 2
    alias = {reg: 0}      # register -> offset from the command pointer
    const = {}            # register -> known small constant (for @(R0,Rn) and add Rm,Rn)
    acc = []
    clobber_at = None
    pc = start
    while pc < end:
        if pc in pools:
            pc += 2
            continue
        op = img.u16(pc)
        hi, n, m, lo = op >> 12, (op >> 8) & 0xF, (op >> 4) & 0xF, op & 0xF
        new_alias = None
        new_const = None
        if hi == 0x5 and m in alias:                                     # mov.l @(d,Rm),Rn
            acc.append((alias[m] + lo * 4, 4))
        elif hi == 0x8 and n in (4, 5) and m in alias:                   # mov.b/w @(d,Rm),R0
            w = 1 if n == 4 else 2
            acc.append((alias[m] + lo * w, w))
        elif hi == 0x8 and n in (0, 1) and m in alias:                   # mov.b/w R0,@(d,Rn)
            w = 1 if n == 0 else 2
            acc.append((alias[m] + lo * w, w))
        elif hi == 0x1 and n in alias:                                   # mov.l Rm,@(d,Rn)
            acc.append((alias[n] + lo * 4, 4))
        elif hi == 0x6 and lo in (0, 1, 2) and m in alias:               # mov.x @Rm,Rn
            acc.append((alias[m], W_LOAD[lo]))
        elif hi == 0x6 and lo in (4, 5, 6) and m in alias:               # mov.x @Rm+,Rn
            acc.append((alias[m], W_LOAD[lo - 4]))
            if m != n:
                alias[m] += W_LOAD[lo - 4]
        elif hi == 0x2 and lo in (0, 1, 2) and n in alias:               # mov.x Rm,@Rn
            acc.append((alias[n], W_LOAD[lo]))
        elif hi == 0x0 and lo in (0xC, 0xD, 0xE):                        # mov.x @(R0,Rm),Rn
            if m in alias and 0 in const:
                acc.append((alias[m] + const[0], W_LOAD[lo - 0xC]))
            elif m in const and 0 in alias:
                acc.append((alias[0] + const[m], W_LOAD[lo - 0xC]))
        elif hi == 0x0 and lo in (4, 5, 6):                              # mov.x Rm,@(R0,Rn)
            if n in alias and 0 in const:
                acc.append((alias[n] + const[0], W_LOAD[lo - 4]))
        elif hi == 0xF and lo in (8, 9) and m in alias:                  # fmov.s @Rm(+),FRn
            acc.append((alias[m], 4))
            if lo == 9:
                alias[m] += 4
        elif hi == 0xF and lo == 0xA and n in alias:                     # fmov.s FRm,@Rn
            acc.append((alias[n], 4))
        elif hi == 0xF and lo == 6 and m in alias and 0 in const:        # fmov.s @(R0,Rm),FRn
            acc.append((alias[m] + const[0], 4))
        # register effects
        if hi == 0x6 and lo == 3:                                        # mov Rm,Rn
            new_alias = alias.get(m)
            new_const = const.get(m)
        elif hi == 0x7 and n in alias:                                   # add #imm,Rn
            new_alias = alias[n] + _s8(op & 0xFF)
        elif hi == 0x7 and n in const:
            new_const = const[n] + _s8(op & 0xFF)
        elif hi == 0x3 and lo == 0xC:                                    # add Rm,Rn
            if n in alias and m in const:
                new_alias = alias[n] + const[m]
            elif m in alias and n in const:
                new_alias = alias[m] + const[n]
        elif hi == 0xE:                                                  # mov #imm,Rn
            new_const = _s8(op & 0xFF)
        elif hi == 0x9:                                                  # mov.w @(d,PC),Rn
            v = img.u16(pc + 4 + (op & 0xFF) * 2)
            new_const = v - 0x10000 if v & 0x8000 else v
        dst = None
        if hi == 0x8 and n in (4, 5) or hi == 0xC and n in (4, 5, 6, 7, 9, 0xA, 0xB):
            dst = 0
        elif _writes_rn(op):
            dst = n
        if hi == 0x6 and lo in (4, 5, 6) and m in alias and m != n:
            pass                                                         # post-increment kept above
        if dst is not None:
            alias.pop(dst, None)
            const.pop(dst, None)
            if new_alias is not None:
                alias[dst] = new_alias
            if new_const is not None:
                const[dst] = new_const
        if clobber_at == pc:
            for r in range(8):
                alias.pop(r, None)
                const.pop(r, None)
            clobber_at = None
        if hi == 0xB or (hi == 0x4 and op & 0xFF == 0x0B) or (hi == 0x0 and op & 0xFF == 0x03):
            clobber_at = pc + 2                                          # call: after delay slot
        pc += 2
    return acc


def check_accesses(rows, sizes):
    """Offsets accessed through the command pointer, read directly in the DC code, vs struct size."""
    try:
        from sh4feat import Image
    except ImportError:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from sh4feat import Image
    if not os.path.exists(ROM):
        log('[3] acces: build/baserom.bin absent, verification sautee')
        return 0
    img = Image(ROM, FUNCS)
    stats = {'sub6x': [0, 0, 0, 0], 'cmd': [0, 0, 0, 0]}
    outside = []
    for row in rows:
        name = row['name']
        if name.startswith('sub6x'):
            cat, pidx = 'sub6x', 0
        elif name.startswith('cmd_'):
            cat, pidx = 'cmd', 1
        else:
            continue
        a = int(row['address'], 16)
        sp = split_params(row['signature'])
        if len(sp[2]) <= pidx:
            continue
        ptype = param_type(sp[2][pidx]).replace('*', '').strip()
        if ptype not in sizes:
            continue
        size = sizes[ptype]
        st = stats[cat]
        st[3] += 1
        offs = command_accesses(img, a, 4 + pidx)
        if not offs:
            continue
        st[0] += 1
        bad = [(o, w) for o, w in offs if o < 0 or o + w > size]
        if bad:
            st[2] += 1
            outside.append('%s %s (%s, 0x%X octets): %s' % (row['address'], name, ptype, size,
                                                           ' '.join('%+#x' % o for o, w in sorted(set(bad)))))
        else:
            st[1] += 1
    for cat, (n, ok, ko, tot) in sorted(stats.items()):
        log('[3] acces %-5s: %d/%d handlers accedent a des champs du pointeur de commande (code DC); '
            '%d entierement dans la structure, %d avec des acces au-dela (longueur variable ou mauvais '
            'format)' % (cat, n, tot, ok, ko))
    for o in outside:
        log('    au-dela: ' + o)
    return 0


def main():
    err1, sizes = check_layouts()
    if not sizes:
        return 1
    err2, rows = check_signatures(sizes)
    check_accesses(rows, sizes)
    total = err1 + err2
    log('check_types: %s (%d erreurs)' % ('OK' if total == 0 else 'ECHEC', total))
    return 0 if total == 0 else 1


if __name__ == '__main__':
    sys.exit(main())
