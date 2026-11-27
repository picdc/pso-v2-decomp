"""Prototypes of the Katana SDK headers, read OUT of the repository (phase 11 US3, docs/48; several
sources since phase 12 US5, docs/56-proof-feedback-2.md).

The headers stay out of the repository. `tools/signatures/katana_headers.py --refresh` reads them and
writes the API facts needed here (names, prototypes mapped to our vocabulary, source and header of
origin) to the versioned symbols/sdk-prototypes.csv. The pipeline (synth.py, pointers.py) reads ONLY
that CSV: the rebuild gives the same output with or without the headers (tools/external).

Sources (SOURCES below), each overridable by an environment variable; a missing one is skipped:
  R11b    Katana SDK R11b (Feb. 2001; $KATANA_INCLUDE_R11B, default tools/external/katana-sdk-r11b/x/Include).
          Its libraries are the game's: Ninja 01100114 (Jul 03 2000), ADXT 5.88 / ADXF 5.77,
          sd 2.02.08, mwPly 2.05 (May 30 2000), bu 1.51 (version strings of build/baserom.bin).
  SL2.20  SEGA Library 2.20 ($KATANA_INCLUDE_SL220, default tools/external/katana-sdk-2.00j/is3/429c5d0/Group2).
          Shinobi 2.20: gdFs 2.03 and syMalloc 2.01 built the same days as the game's gdFs 1.12
          (Sep 06 2000) and syMalloc 2.01 (Aug 09 2000). Its Ninja is Ninja 2 (NjCamera.h...), another
          API: never used for Ninja / Kamui.
  R10.1   Katana SDK R10.1 (May 2000; $KATANA_INCLUDE, default tools/external/katana-sdk-r10.1-include/Include).
For each function, the first source of the order of its family (order_of()) that declares it wins;
the note of the row names the source and says whether the other sources agree.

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
MISC = os.path.normpath(os.path.join(ROOT, 'tools', 'external'))
DEFAULT = os.path.join(MISC, 'katana-sdk-r10.1-include', 'Include')
# (label, environment variable, default directory, description written in the notes)
SOURCES = [
    ('R11b', 'KATANA_INCLUDE_R11B', os.path.join(MISC, 'katana-sdk-r11b', 'x', 'Include'),
     'Katana SDK R11b (fevrier 2001)'),
    ('SL2.20', 'KATANA_INCLUDE_SL220', os.path.join(MISC, 'katana-sdk-2.00j', 'is3', '429c5d0', 'Group2'),
     'SEGA Library 2.20'),
    ('R10.1', 'KATANA_INCLUDE', DEFAULT, 'Katana SDK R10.1 (mai 2000)'),
]


def order_of(header):
    """Sources to read, by priority, for a function declared in `header` (basename): the source
    whose library is closest to the one linked by the game (version strings of the image)."""
    h = os.path.basename(header).lower()
    if re.match(r'(ninja|nj|km|kamui|nindows)', h):
        return ['R11b', 'R10.1']            # Ninja 01100114 = R11b; SEGA Library 2.20 has Ninja 2
    if h in ('sg_gd.h', 'sg_maloc.h'):
        return ['SL2.20', 'R11b', 'R10.1']  # gdFs / syMalloc built the same days as the game's
    return ['R11b', 'SL2.20', 'R10.1']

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


def include_dir(label='R10.1'):
    for lab, env, default, desc in SOURCES:
        if lab == label:
            return os.environ.get(env, default)
    raise KeyError(label)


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


def _strip_if0(text):
    """Drop the dead branch of `#if 0 ... [#else ...] #endif` (R11b keeps the old `fad` field of
    ADX_FS under `#if 0`); nested conditionals inside a dead branch are skipped whole."""
    out, stack = [], []           # stack of 'dead' / 'live' / 'other' for each open #if
    for ln in text.split('\n'):
        m = re.match(r'\s*#\s*(if|ifdef|ifndef|elif|else|endif)\b(.*)', ln)
        dead = 'dead' in stack
        if m:
            d, rest = m.group(1), m.group(2).strip()
            if d in ('if', 'ifdef', 'ifndef'):
                stack.append('dead' if (d == 'if' and re.match(r'0\b', rest) and not dead) else
                             ('nested' if dead else 'other'))
            elif d in ('else', 'elif') and stack and stack[-1] == 'dead':
                stack[-1] = 'live'
            elif d == 'endif' and stack:
                stack.pop()
            continue
        if not dead:
            out.append(ln)
    return '\n'.join(out)


def parse_headers(label='R10.1'):
    """{function name: (header file, (return type, pointee), [(type, pointee, name)])} read in the
    headers of one source (SOURCES); variadic and unreadable prototypes are skipped. {} without them."""
    inc = include_dir(label)
    out = {}
    texts = []
    _TYPEDEFS.clear()
    for f in sorted(glob.glob(os.path.join(inc, '**', '*.h'), recursive=True)):
        t = open(f, 'rb').read().decode('latin-1').replace('\r', '')
        t = re.sub(r'/\*.*?\*/', ' ', t, flags=re.S)
        t = re.sub(r'//[^\n]*', ' ', t)
        t = _strip_if0(t)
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
HEADER = 'address,name,api_name,signature,arity,pointees,header,source,note'
SDK_LO, SDK_HI = 0x8C34D000, 0x8C420000


def _row_sig(api, entry):
    hfile, (rt, rpe), plist = entry
    sig = '%s %s(%s)' % (rt, api, ' | '.join('%s %s' % (t, n) for t, pe, n in plist) if plist else 'void')
    pe = (['ret=' + rpe] if rpe else []) + ['%d=%s' % (i + 1, x[1]) for i, x in enumerate(plist) if x[1]]
    return sig, ';'.join(pe)


def refresh():
    """Write symbols/sdk-prototypes.csv: one row per SDK function of symbols/functions.csv (Hitachi
    SHC range) whose name has a prototype in the headers. Only API facts: names and types mapped to
    the vocabulary of symbols/types (no text of the headers). Several sources (SOURCES): the first
    one of order_of(header) that declares the function wins; the note says which sources agree
    (same signature and pointees) or differ."""
    import csv as _csv
    hps = {}
    for label, env, default, desc in SOURCES:
        if os.path.isdir(include_dir(label)):
            hps[label] = parse_headers(label)
    if not any(hps.values()):
        raise SystemExit('katana_headers: en-tetes introuvables (%s)'
                         % ', '.join(include_dir(lab) for lab, e, d, x in SOURCES))
    desc_of = {lab: desc for lab, e, d, desc in SOURCES}
    rows = []
    stats = {}
    for r in _csv.DictReader(open(os.path.join(ROOT, 'symbols', 'functions.csv'))):
        a = int(r['address'], 16)
        if not SDK_LO <= a < SDK_HI:
            continue
        found = {}
        for lab, hp in hps.items():
            # phase 16 (docs/72 R5): `rNN.<lib>.a._<symbol>` names (sdk_names) -> <symbol>
            nm = re.sub(r'^r\d+\.\w+\.a\.', '', r['name'])
            api = nm if nm in hp else nm.lstrip('_')
            if api in hp:
                found[lab] = (api, hp[api])
        if not found:
            continue
        header = next(iter(found.values()))[1][0]
        src = next((lab for lab in order_of(header) if lab in found), None)
        if src is None:
            continue                  # only in a source excluded for this family (Ninja 2)
        api, entry = found[src]
        sig, pe = _row_sig(api, entry)
        plist = entry[2]
        nf = sum(1 for t, x, n in plist if t in ('f32', 'f64'))
        arity = '%d+%df' % (len(plist) - nf, nf)
        def shape(e):           # types and pointees, parameter names aside
            return (e[1], [(t, x) for t, x, n in e[2]])
        same = [lab for lab in order_of(entry[0]) if lab != src and lab in found
                and shape(found[lab][1]) == shape(entry)]
        diff = [lab for lab in order_of(entry[0]) if lab != src and lab in found and lab not in same]
        note = 'en-tete %s (hors depot)' % desc_of[src]
        if same:
            note += '; identique dans %s' % ' et '.join(same)
        if diff:
            note += '; different dans %s: %s' % (' et '.join(diff), ' / '.join(
                _row_sig(found[lab][0], found[lab][1])[0].replace(',', ' ') for lab in diff))
        note += '; types ramenes au vocabulaire de symbols/types'
        stats[src] = stats.get(src, 0) + 1
        if diff:
            stats['differents'] = stats.get('differents', 0) + 1
        rows.append((r['address'], r['name'], api, sig, arity, pe, entry[0].replace(os.sep, '/'), src, note))
    rows.sort()
    with open(CSV, 'w') as f:
        f.write(HEADER + '\n')
        for row in rows:
            assert all(',' not in x for x in row), row
            f.write(','.join(row) + '\n')
    print('katana_headers: %d prototypes ecrits dans %s (lus: %s; retenus: %s)'
          % (len(rows), os.path.relpath(CSV, ROOT),
             ', '.join('%s %d' % (lab, len(hp)) for lab, hp in hps.items()),
             ', '.join('%s %d' % kv for kv in sorted(stats.items()))))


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
            # header named with its source (`R11b cri_adxt.h`); rows of phase 11 have no source
            out[int(r['address'], 16)] = ('%s %s' % (r.get('source') or 'R10.1', r['header']),
                                          (rt, pe.get('ret')), plist)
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
