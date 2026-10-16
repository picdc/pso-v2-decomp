#!/usr/bin/env python3
"""Check the types and signatures of chantier 4 (US4). Exit 0 when everything is consistent.

1. Sizes and offsets: every "// size 0xNN" annotation on a struct/union line and every field
   offset annotation ("/* 0xNNNN */ type name;") in symbols/types/*.h is compared with what
   the host compiler computes (gcc -m32: 32-bit pointers, 4-byte int/long, like SH-4).
2. Signatures (symbols/signatures.csv): each prototype must parse, use only known types, and
   declare at least as many integer parameters as the function reads from r4..r7 before
   writing them (linear sweep of the DC code with sh-elf-objdump, up to the first call or
   return). Fewer declared parameters than registers read is an error; more is reported only.
3. Field accesses (informational): for typed handlers, offsets read through the command
   pointer in the pre-typing C export (build/decomp/*.c) are compared with the struct size.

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
HEADERS = ['base.h', 'objects.h', 'commands.h']
SIGS = os.path.join(ROOT, 'symbols', 'signatures.csv')
ROM = os.path.join(ROOT, 'build', 'baserom.bin')
FUNCS = os.path.join(ROOT, 'symbols', 'functions.csv')
DECOMP = os.path.join(ROOT, 'build', 'decomp')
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
        if mn in ('xor', 'sub') and len(operands) == 2 and operands[0] == operands[1]:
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
        for t in [ret] + [param_type(p) for p in params]:
            base = t.replace('const', '').replace('*', '').strip()
            if base not in known_types:
                errors += 1
                log('ERREUR type inconnu %r dans %s' % (base, name))
        int_params = [p for p in params if param_type(p).replace('*', '').strip() not in FLOAT_TYPES
                      or '*' in param_type(p)]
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
def check_accesses(rows, sizes):
    """Offsets read through the command pointer in the pre-typing export vs struct size."""
    if not os.path.isdir(DECOMP):
        log('[3] acces: build/decomp absent, verification sautee')
        return
    funcs = {}
    for fn in sorted(os.listdir(DECOMP)):
        if not fn.endswith('.c'):
            continue
        text = open(os.path.join(DECOMP, fn), encoding='utf-8', errors='replace').read()
        for m in re.finditer(r'^// ([0-9A-F]{8})  size \d+.*?\n\n(.*?)\n\{\n(.*?)\n\}\n', text, re.S | re.M):
            funcs[int(m.group(1), 16)] = (m.group(2), m.group(3))
    stats = {'sub6x': [0, 0, 0], 'cmd': [0, 0, 0]}
    outside = []
    for row in rows:
        name = row['name']
        if name.startswith('sub6x'):
            cat, pname, pidx = 'sub6x', 'param_1', 0
        elif name.startswith('cmd_'):
            cat, pname, pidx = 'cmd', 'param_2', 1
        else:
            continue
        a = int(row['address'], 16)
        if a not in funcs:
            continue
        sp = split_params(row['signature'])
        ptype = param_type(sp[2][pidx]).replace('*', '').strip()
        if ptype not in sizes:
            continue
        size = sizes[ptype]
        proto, body = funcs[a]
        offs = []
        for m in re.finditer(r'\*\((\w+) \*\)\(%s \+ (0x[0-9a-f]+|\d+)\)' % pname, body):
            t = m.group(1)
            w = {'byte': 1, 'char': 1, 'undefined1': 1, 'ushort': 2, 'short': 2, 'undefined2': 2,
                 'uint': 4, 'int': 4, 'undefined4': 4, 'float': 4}.get(t, 1)
            offs.append((int(m.group(2), 0), w))
        for m in re.finditer(r'\*\((\w+) \*\)%s\b' % pname, body):
            offs.append((0, 1))
        st = stats[cat]
        if not offs:
            continue
        st[0] += 1
        bad = [(o, w) for o, w in offs if o + w > size]
        if bad:
            st[2] += 1
            outside.append('%s %s (%s, 0x%X octets): %s' % (row['address'], name, ptype, size,
                                                           ' '.join('+0x%X' % o for o, w in sorted(set(bad)))))
        else:
            st[1] += 1
    for cat, (n, ok, ko) in sorted(stats.items()):
        log('[3] acces %-5s: %d handlers lisent des champs du pointeur de commande; %d entierement dans la '
            'structure, %d avec des lectures au-dela (longueur variable ou mauvais format)' % (cat, n, ok, ko))
    for o in outside:
        log('    au-dela: ' + o)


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
