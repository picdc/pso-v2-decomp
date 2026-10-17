"""Prototypes of the Katana SDK R10.1 headers, read OUT of the repository (phase 11, US3, docs/48).

The headers (162 files, found by US5, docs/50-toolchain-search.md §4) stay out of the repository.
`tools/signatures/katana_headers.py --refresh` reads them ($KATANA_INCLUDE, default
../misc/katana-sdk-r10.1-include/Include) and writes the API facts needed here (names, prototypes
mapped to our vocabulary, header of origin) to the versioned symbols/sdk-prototypes.csv. The
pipeline (synth.py, pointers.py) reads ONLY that CSV: the rebuild gives the same output with or
without the headers.

Types are mapped to the vocabulary of symbols/types (base.h scalars, structs of sdk.h / globals.h):
a pointer to a struct of sdk.h is written `void *` in the prototype with a *pointee* (seed) that
pointers.py checks against the accesses (rule (c) of docs/34) before typing it; handles declared by
the headers as pointer typedefs (ADXT, GDFS, LSC...) are treated the same way.
"""
import glob
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
DEFAULT = os.path.normpath(os.path.join(ROOT, '..', 'misc', 'katana-sdk-r10.1-include', 'Include'))

SCALARS = {
    'Sint8': 's8', 'signed char': 's8', 'Uint8': 'u8', 'unsigned char': 'u8', 'char': 'char', 'Char8': 'char',
    'Sint16': 's16', 'short': 's16', 'signed short': 's16', 'Uint16': 'u16', 'unsigned short': 'u16',
    'Sint32': 's32', 'Int': 'int', 'int': 'int', 'long': 'int', 'signed long': 'int', 'signed int': 'int',
    'Bool': 's32', 'Angle': 's32',
    'Uint32': 'u32', 'unsigned int': 'u32', 'unsigned long': 'u32', 'unsigned': 'u32', 'Uint': 'u32',
    'Float': 'f32', 'float': 'f32', 'Float32': 'f32', 'double': 'f64', 'Float64': 'f64',
    'void': 'void', 'Void': 'void',
}
# public structures rewritten in sdk.h / globals.h (pointee names)
STRUCTS = {
    'NJS_MATRIX': 'NjsMatrix', 'NJS_POINT3': 'NjsPoint3', 'NJS_VECTOR': 'NjsPoint3', 'NJS_POINT2': 'NjsPoint2',
    'NJS_SPHERE': 'NjsSphere', 'NJS_BOX': 'NjsBox', 'NJS_CAMERA': 'NjsCamera', 'NJS_MOTION': 'NjsMotion',
    'NJS_CNK_MODEL': 'NjsCnkModel', 'NJS_CNK_OBJECT': 'NjsCnkObject', 'NJS_CACTION': 'NjsCAction',
    'NJS_TEXANIM': 'NjsTexAnim', 'NJS_SPRITE': 'NjsSprite', 'NJS_QUAD_TEXTURE': 'NjsQuadTexture',
    'NJS_QUAD_TEXTURE_EX': 'NjsQuadTextureEx', 'NJS_TEXTURE_VTX': 'NjsTextureVtx',
    'NJS_POINT2COL': 'NjsPoint2Col', 'NJS_POINT3COL': 'NjsPoint3Col', 'NJS_TEXPALETTE': 'NjsTexPalette',
    'NJS_DIRECT_HEAD': 'NjsDirectHead', 'NJS_SCREEN': 'NjsScreen', 'NJS_TEXLIST': 'NjsTexList',
    'NJS_TEXNAME': 'NjsTexName', 'NJS_ARGB': 'NjsArgb', 'SYS_RTC_DATE': 'SysRtcDate',
    'BUS_BACKUPFILEHEADER': 'BusBackupFileHeader', 'SJCK': 'SjChunk', 'SYS_FBR_INFO': 'SysFbrInfo',
    'GDFS_HANDLE': 'GdfsHandle', 'LSC_OBJ': 'LscObj', 'ADX_TALK': 'AdxTalk', 'PDS_PERIPHERAL': 'PdsPeripheral',
}
# handles: pointer typedefs of the headers -> pointee
HANDLES = {
    'ADXT': 'AdxTalk', 'GDFS': 'GdfsHandle', 'LSC': 'LscObj', 'ADXF': 'AdxfObj', 'SDSHOT': 'SdShotObj',
    'SDPSTM': 'SdPstmObj', 'SDMIDI': 'SdMidiObj', 'SDMEMBLK': 'SdsMemblk', 'SYFBR': 'SysFbrInfo',
}

_CACHE = {}
_TYPEDEFS = {}     # name -> ('enum' | 'ptr' | 'alias' | 'struct', target)


def _read_typedefs(texts):
    for t in texts:
        for m in re.finditer(r'typedef\s+enum\b[^;]*?\}\s*(\w+)\s*;', t, flags=re.S):
            _TYPEDEFS.setdefault(m.group(1), ('enum', None))
        for m in re.finditer(r'typedef\s+enum\s+\w+\s+(\w+)\s*;', t):
            _TYPEDEFS.setdefault(m.group(1), ('enum', None))
        for m in re.finditer(r'typedef\s+(?:struct|union)\b[^;]*?\}\s*(\w+)\s*;', t, flags=re.S):
            _TYPEDEFS.setdefault(m.group(1), ('struct', None))
        for m in re.finditer(r'typedef\s+([\w\s]+?)\s*(\*+)\s*(\w+)\s*;', t):
            _TYPEDEFS.setdefault(m.group(3), ('ptr', m.group(1).strip()))
        for m in re.finditer(r'typedef\s+((?:unsigned\s+|signed\s+)?\w+)\s+(\w+)\s*;', t):
            _TYPEDEFS.setdefault(m.group(2), ('alias', ' '.join(m.group(1).split())))


def include_dir():
    return os.environ.get('KATANA_INCLUDE', DEFAULT)


def _split(args):
    out, d, cur = [], 0, ''
    for ch in args:
        if ch == '(':
            d += 1
        elif ch == ')':
            d -= 1
        if ch == ',' and d == 0:
            out.append(cur.strip())
            cur = ''
        else:
            cur += ch
    if cur.strip():
        out.append(cur.strip())
    return out


def _type(p, named=True):
    """C parameter / return text -> (type, pointee or None) of our vocabulary, or None (unreadable).
    type is a scalar, `T *` for a scalar pointee, `void *` otherwise; pointee is set for a struct or
    handle of sdk.h / globals.h (checked by pointers.py)."""
    p = re.sub(r'\b(const|volatile|EXTERN|extern|static|register|struct|enum|union)\b', ' ', p)
    if '(' in p:
        return ('void *', None)                      # function pointer
    arr = '[' in p
    p = re.sub(r'\[[^\]]*\]', '', p)
    stars = p.count('*') + (1 if arr else 0)
    words = p.replace('*', ' ').split()
    if not words:
        return None
    if named and len(words) >= 2 and ' '.join(words) not in SCALARS:
        words = words[:-1]                           # drop the parameter name
    base = ' '.join(words)
    if base in HANDLES:
        stars += 1
        pointee = HANDLES[base]
        if stars == 1:
            return ('void *', pointee)
        if stars == 2:
            return ('void *', pointee + ' *')
        return ('void *', None)
    if base in _TYPEDEFS and base not in SCALARS and base not in STRUCTS:
        kind, target = _TYPEDEFS[base]
        if kind == 'enum':
            base = 'int'
        elif kind == 'ptr':
            stars += 1
            base = 'void'
            if stars == 1:
                return ('void *', None)
        elif kind == 'alias' and target in SCALARS:
            base = target
    if stars == 0:
        if base in SCALARS:
            return (SCALARS[base], None)
        return None                                  # struct by value or unknown type
    if stars == 1:
        if base in SCALARS and SCALARS[base] != 'void':
            return ('%s *' % SCALARS[base], None)
        if base in STRUCTS:
            return ('void *', STRUCTS[base])
        return ('void *', None)
    if stars == 2 and base in SCALARS and SCALARS[base] != 'void':
        return ('void *', SCALARS[base] + ' *')
    return ('void *', None)


def parse_headers():
    """{function name: (header file, (return type, pointee), [(type, pointee, name)])} read in the
    headers ($KATANA_INCLUDE); variadic and unreadable prototypes are skipped. {} without them."""
    inc = include_dir()
    out = {}
    texts = []
    for f in sorted(glob.glob(os.path.join(inc, '**', '*.h'), recursive=True)):
        t = open(f, 'rb').read().decode('latin-1')
        t = re.sub(r'/\*.*?\*/', ' ', t, flags=re.S)
        t = re.sub(r'//[^\n]*', ' ', t)
        t = re.sub(r'^\s*#[^\n]*(\\\n[^\n]*)*', ' ', t, flags=re.M)
        texts.append((f, t))
    _read_typedefs([t for f, t in texts])
    for f, t in texts:
        for m in re.finditer(r'([A-Za-z_][\w \t\*]*?)\b([A-Za-z_]\w*)\s*\(([^;{}()]*(?:\([^()]*\)[^;{}()]*)*)\)\s*;', t):
            ret, name, args = m.group(1), m.group(2), ' '.join(m.group(3).split())
            if 'typedef' in ret or name in out or name in ('if', 'while', 'return', 'sizeof'):
                continue
            rt = _type(ret, named=False)
            if rt is None:
                continue
            ps = [] if args in ('', 'void', 'Void') else _split(args)
            if any('...' in p for p in ps):
                continue
            plist = []
            for i, p in enumerate(ps):
                ty = _type(p)
                if ty is None:
                    plist = None
                    break
                mm = re.search(r'([A-Za-z_]\w*)\s*(\[[^\]]*\])?\s*$', re.sub(r'\(.*', '', p))
                pname = mm.group(1) if mm and len(p.replace('*', ' ').split()) > 1 else 'arg%d' % (i + 1)
                if pname in SCALARS or pname in STRUCTS or pname in HANDLES:
                    pname = 'arg%d' % (i + 1)
                plist.append((ty[0], ty[1], pname))
            if plist is None:
                continue
            out[name] = (os.path.relpath(f, inc), rt, plist)
    return out


# ------------------------------------------------------------------------------- versioned facts
CSV = os.path.join(ROOT, 'symbols', 'sdk-prototypes.csv')
HEADER = 'address,name,api_name,signature,arity,pointees,header,note'
SDK_LO, SDK_HI = 0x8C34D000, 0x8C420000


def refresh():
    """Write symbols/sdk-prototypes.csv: one row per SDK function of symbols/functions.csv (Hitachi
    SHC range) whose name has a prototype in the headers. Only API facts: names and types mapped to
    the vocabulary of symbols/types (no text of the headers)."""
    import csv as _csv
    hp = parse_headers()
    if not hp:
        raise SystemExit('katana_headers: en-tetes introuvables (%s)' % include_dir())
    rows = []
    for r in _csv.DictReader(open(os.path.join(ROOT, 'symbols', 'functions.csv'))):
        a = int(r['address'], 16)
        if not SDK_LO <= a < SDK_HI:
            continue
        api = r['name'] if r['name'] in hp else r['name'].lstrip('_')
        if api not in hp:
            continue
        hfile, (rt, rpe), plist = hp[api]
        sig = '%s %s(%s)' % (rt, api, ' | '.join('%s %s' % (t, n) for t, pe, n in plist) if plist else 'void')
        pe = (['ret=' + rpe] if rpe else []) + ['%d=%s' % (i + 1, x[1]) for i, x in enumerate(plist) if x[1]]
        nf = sum(1 for t, x, n in plist if t in ('f32', 'f64'))
        arity = '%d+%df' % (len(plist) - nf, nf)
        rows.append((r['address'], r['name'], api, sig, arity, ';'.join(pe), hfile.replace(os.sep, '/'),
                     'en-tete Katana SDK R10.1 (hors depot); types ramenes au vocabulaire de symbols/types'))
    rows.sort()
    with open(CSV, 'w') as f:
        f.write(HEADER + '\n')
        for row in rows:
            assert all(',' not in x for x in row), row
            f.write(','.join(row) + '\n')
    print('katana_headers: %d prototypes ecrits dans %s (%d lus dans les en-tetes)'
          % (len(rows), os.path.relpath(CSV, ROOT), len(hp)))


def prototypes():
    """{address: (header file, (return type, pointee), [(type, pointee, name)])} read ONLY from
    symbols/sdk-prototypes.csv (written by --refresh). {} when the file is absent."""
    if 'p' in _CACHE:
        return _CACHE['p']
    import csv as _csv
    out = {}
    if os.path.exists(CSV):
        for r in _csv.DictReader(open(CSV)):
            m = re.match(r'^(.*?)\b(\w+)\s*\((.*)\)$', r['signature'])
            rt, inner = m.group(1).strip(), m.group(3).strip()
            ps = [] if inner == 'void' else inner.split(' | ')
            pe = dict(x.split('=', 1) for x in r['pointees'].split(';') if x)
            plist = []
            for i, x in enumerate(ps):
                mm = re.match(r'^(.*?)(\w+)$', x)
                plist.append((mm.group(1).strip(), pe.get(str(i + 1)), mm.group(2)))
            out[int(r['address'], 16)] = (r['header'], (rt, pe.get('ret')), plist)
    _CACHE['p'] = out
    return out


def lookup(addr):
    return prototypes().get(addr)


if __name__ == '__main__':
    import sys
    if '--refresh' in sys.argv[1:]:
        refresh()
    else:
        print(__doc__)
