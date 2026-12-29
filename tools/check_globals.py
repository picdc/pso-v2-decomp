#!/usr/bin/env python3
"""Check symbols/globals.csv (phase 3, US2) against the 23 RAM dumps. Exit 0 when everything is
consistent.

1. Layouts: symbols/types/globals.h is compiled with base.h and objects.h by gcc -m32 (same check
   as tools/check_types.py: every "// size" and every field offset annotation).
2. CSV: format of the contract (specs/002-functions-globals-proof/contracts/files.md), sorted and
   unique addresses, valid C names, known provenance/confidence, a type that resolves.
3. Values, in every dump (dumps/*.bin, base 0x8C000000), recursively along
   the type:
     - pointer: null or inside the DC RAM; a function pointer must be a function start of
       symbols/functions.csv; a pointer to a game class (struct whose first field is TObject obj)
       must reach an object whose vtable (+0x18) descends from that class in
       symbols/class-hierarchy.csv (any vtable of the hierarchy for TObject); when the class is
       exactly the struct and the struct has a size, the heap block size stored at object-4 must be
       align16(size + 8) (THeap block); a pointer to another struct is followed (depth 2);
     - struct by value: each annotated field is checked with its type; a game class stored by value
       must itself look like an object;
     - char[N]: a printable string of N-1 characters, NUL-terminated;
     - zero-terminated tables (TERMINATED below): last element null, the others not;
     - integers: the plausible range given in RANGES below, when there is one;
   plus cross-checks between globals (RELATIONS below) and constant data checked against the baserom.
4. Notes: every "<dump>.bin=0xVALUE" cited in the note is compared with the dump (natural size of the
   first scalar: 1, 2 or 4 bytes).
5. Information: number of functions whose literal pool holds an address inside the global.
6. Access width of the scalar globals: after each literal-pool load of the address, the first
   mov.b/w/l through that register must have the size of the type.

Phase 6 (docs/27-globals.md) adds:
   - RANGES of the new integer globals; signed types (s8/s16/s32) are compared as signed values;
   - the comparison of scalar arrays with the baserom only below DATA_INIT_END (initialized data); in the
     .bss an array of scalars (quest_flags, map_object_set_counts...) is a variable;
   - FN_TABLES_UNSPLIT: function-pointer tables whose targets Ghidra has not made into functions (listed);
   - relations: parameter files of the heap compared with the files of the disc (build/data-tables/, written
     by tools/data_tables.py --heap; skipped with a message when absent), root of ItemPMT against the newserv
     RootV2 offsets, slice of BattleParamEntry(_on).dat, battle-param entries cached per enemy (index read in
     the note: "entree <kind> 0xNN de battle_params"), map entity tables (entity_id = base + index, object
     count = sum of the per-floor counts), item_object_parent = tl_06.

Phase 8 (docs/35-globals-2.md) adds:
   - RANGES of the new integer globals (fields of the start-game command 64, language, lobby numbers);
   - STALE_POINTERS: model pointers that the game frees without clearing them (TBinModel_release only, e.g.
     8C11F8DC): in the dumps they are dangling, so only "null or inside the DC RAM" is checked (listed);
   - relations: every TBinModel * global (outside STALE_POINTERS) points to a model whose flags carry 0x100
     (a small bit field: below 0x10000) and whose model/motion counts are below 256 with a models array in RAM; every NjsTexList * global points
     to a list built by LoadPvmFileTls (textures = list + 8, 1..4096 textures); game_random_seed equals its
     copy; player_array[leader_slot] is a player whenever player_array[local_slot] is one; battle_rules,
     quest_battle_rules: every byte field within the bounds of its accessor (all zero in the dumps).

Phase 19 (docs/85-dumps-audit.md) adds:
   [0] the virgin and the patched dumps, found from the newserv 2OEF patch sites (client functions of
       tools/external/pso-solo-enhancement/newserv/system/client-functions; fallback: differences of the game text);
   [3b] and [4] count what the virgin dump (pso-ram.bin) checks on its own;
   [7] the class of every global: independant (code or external source), vierge (dump fact that holds
       in the virgin dump), patche (dump fact that only holds in patched dumps: the note must carry
       'dumps-patched'); the writes of the patches outside the game text that fall in a global must be
       cited in its note.

Usage: tools/check_globals.py [-v] [--csv OTHER.csv]
"""
import bisect
import csv
import glob
import os
import re
import struct
import sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import check_types as ct  # noqa: E402  (layout checker of phase 2)

TYPES = os.path.join(ROOT, 'symbols', 'types')
HEADERS = ['base.h', 'objects.h', 'classes.h', 'globals.h']
GLOBALS = os.path.join(ROOT, 'symbols', 'globals.csv')
HIER = os.path.join(ROOT, 'symbols', 'class-hierarchy.csv')
FUNCS = os.path.join(ROOT, 'symbols', 'functions.csv')
ROM = os.path.join(ROOT, 'build', 'baserom.bin')
DUMPS = os.path.normpath(os.path.join(ROOT, 'dumps'))
# Local stopgap (2026-11-27): only 13 of the 23 dumps are available, and the disc image (tdata02.iso) is another
# edition of the Ives disc (same game code, different ITEMPMT/BATTLEPARAMENTRY). With PSO_LOCAL_INPUTS=1, a note
# citing an absent dump is reported as not re-verifiable, and a heap file of the disc that does not match the
# dumps is a warning, instead of errors. Never set it for a reference run.
ALLOW_MISSING_DUMPS = os.environ.get('PSO_LOCAL_INPUTS') == '1'
BASE = 0x8C000000
RAM_END = 0x8D000000
VTABLE_ZONE = (0x8C26C000, 0x8C28E000)
# game text, static initializers (docs/07-compiler.md: 8C28D390..8C28FAE4, last one ending before the
# table 8C28FB30), SDK text (docs/02-memory-map.md)
CODE_ZONES = [(0x8C010000, 0x8C26C140), (0x8C28D390, 0x8C28FB30), (0x8C34D000, 0x8C41F000)]
PROVENANCES = {'newserv', 'solo-enhancement', 'sdk-signature', 'vtable', 'pso-gc', 'bb', 'manual',
               'string', 'ctor-caller', 'create-table', 'data-ref', 'callgraph', 'mwshc-proof',
               'analysis', 'sdk-island', 'sdk-reloc'}
# sdk-island: phase 14, relocation targets of the SHC islands (docs/63); sdk-reloc: phase 25, relocation
# targets of the exactly placed SDK functions and the layout of their library member (docs/111)
CONFIDENCES = {'certain', 'probable', 'speculative'}
# Check 6: reads narrower than the type, admitted one by one (global -> address of the mov).
# Phase 14 (docs/63): the SHC code of the PPP stack copies the int PPP_Executing into a short field
# (8C1FF914: mov.w @r2,r0 then mov.w r0,@(16,r4), in 8C1FF8E6): low half of a little-endian int.
NARROW_READS = {0x8C337F54: 0x8C1FF914}
SCALARS = {'u8': 1, 's8': 1, 'char': 1, 'u16': 2, 's16': 2, 'u32': 4, 's32': 4, 'f32': 4}
VERBOSE = '-v' in sys.argv
if '--csv' in sys.argv:  # alternative CSV (counter-tests, docs/13-globals.md)
    GLOBALS = sys.argv[sys.argv.index('--csv') + 1]

# Plausible ranges of integer globals (inclusive). Source of each bound in docs/13-globals.md.
RANGES = {
    'local_slot': (0, 3),                 # slot of a human client: 0..3
    'current_floor': (0, 0x11),           # the code tests current_floor < 0x12
    'dispatching_local_subcommand': (0, 1),
    'entity_count': (0, 396),             # length of entity_list
    'num_players': (0, 12),               # length of player_array
    'num_enemies': (0, 396),
    'item_table_count': (0, 1024),        # length of item_table
    'difficulty': (0, 3),
    'should_leave_game': (0, 1),
    'is_in_quest': (0, 1),
    'dat_source_type': (0, 15),
    'malloc9_heap_size': (1, RAM_END - 0x8C5DDC20),
    # phase 6 (docs/27-globals.md)
    'battle_param_difficulty': (0, 3),    # slices of BattleParamEntry*.dat: [4] difficulties
    # phase 10 (docs/43-proof-feedback.md): game_mode is a structure GameModeState (fields: 'global.field')
    'game_mode.mode': (0, 28),            # index in game_mode_table (29 entries)
    'game_mode.next_mode': (0, 28),
    'game_mode.exit_request': (0, 3),     # 8C01BBEC leaves the mode loop on 1, 2 or 3
    'quest_call_depth': (0, 16),          # quest_call_stack has 16 entries
    'quest_thread_state': (0, 15),
    'quest_failure_register': (-1, 255),  # -1 = none, else a register R0..R255
    'quest_success_register': (-1, 255),
    'quest_cancel_register': (-1, 255),
    'quest_exit_register': (-1, 255),
    'use_ultimate_maps': (0, 1),
    'quest_floor_maps_active': (0, 1),
    'sound_ports_open': (0, 1),
    'cm_character_active': (0, 1),
    'map_object_state_count': (0, 0xBA0), # map_object_states = calloc(0xBA0, 4)
    'current_map_variation': (0, 15),
    # phase 8 (docs/35-globals-2.md): fields of the start-game command 64 (newserv S_JoinGameT_DC_PC)
    'leader_slot': (0, 3),
    'disable_udp': (0, 1),
    'battle_mode': (0, 1),
    'challenge_mode': (0, 1),
    'section_id': (0, 9),                 # newserv: 10 section ids
    'game_event': (0, 14),                # newserv: holiday events 0..14
    'language': (0, 4),                   # switch of load_language_text 8C04C7A4
    'lobby_number': (0, 14),              # 15 lobbies per block
    'lobby_block_number': (0, 255),
    'game_mode.return_sequence': (0, 28), # game modes (game_mode_table)
    'game_mode.next_sequence': (0, 28),
    'floor_change_request': (0, 1),
    'lobby_reload_request': (0, 1),
    'quest_start_request': (0, 1),
    'next_enemy_entity_id': (0x1000, 0x3FFF),   # newserv: enemy entity ids from 0x1000, objects from 0x4000
    'next_object_entity_id': (0x4000, 0x7FFF),
    'bgm_playing': (0, 1),
    'bgm_active_adxt': (0, 1),            # index in bgm_adxt_handles[2]
    'warps_reversed': (0, 1),
}
# Phase 8: model pointers freed without being cleared (release function = TBinModel_release only); their
# value in the dumps is a dangling pointer: checked as "null or inside the DC RAM" only.
STALE_POINTERS = {
    'TObjNpcMaleTall_model', 'TObjNpcMaleBase_model', 'TObjNpcMaleChild_model', 'TObjNpcMaleDwarf_model',
    'TObjNpcMaleFat_model', 'TObjNpcMaleMacho_model', 'TObjNpcMaleOld_model', 'TObjNpcFemaleBase_model',
    'TObjNpcFemaleChild_model', 'TObjNpcFemaleDwarf_model', 'TObjNpcFemaleFat_model', 'TObjNpcFemaleMacho_model',
    'TObjNpcFemaleOld_model', 'TObjNpcFemaleTall_model', 'TObjNpcSoldierBase_model', 'TObjNpcGovernorBase_model',
    'TObjNpcSoldierMacho_model', 'TObjNpcCloakroomBase_model', 'TObjNpcExpertBase_model', 'TObjNpcNurseBase_model',
    'TObjNpcSecretaryBase_model', 'TObjNpcConnoisseur_model'}
SIGNED = {'s8', 's16', 's32'}
# End of the initialized data of the executable (docs/02-memory-map.md, disc image): an array of scalars
# below this address is constant data and must equal the baserom; above it (.bss), it is a variable.
DATA_INIT_END = 0x8C419060
# Parameter files of the disc that the game loads in the heap (docs/21-data-tables.md, docs/27-globals.md),
# extracted by tools/data_tables.py --heap into build/data-tables/.
HEAP_FILES_DIR = os.path.join(ROOT, 'build', 'data-tables')
# Tables of function pointers whose targets Ghidra has not made into functions (only reached through the
# table): a target in the game text that is not a function start is accepted if it is 2-aligned, and
# listed (docs/27-globals.md: game_mode_table).
FN_TABLES_UNSPLIT = set()  # phase 7: the 54 targets of game_mode_table are functions (function_bounds.py rule `table`)
# Zero-terminated tables: the last element is null, the others are not (first word).
TERMINATED = {'__sinit_table', 'subcommand_handlers'}


def log(*a):
    print(*a)


# ------------------------------------------------------------------- newserv patches (phase 19)
# docs/84, docs/85: 22 of the 23 dumps were taken online on a newserv server whose client patches
# (version 2OEF) rewrite code and data. The patched dumps are found from the patch sites, never from
# a hard-coded list: a dump is patched when the bytes of one WriteCodeBlocks site differ from the
# baserom (whose code is pso-ram.bin's, identical to the disc image, docs/01 and docs/15). The game
# text of each dump is also compared with the baserom: a difference outside the known sites is an
# older version of a patch (it also covers the case where the patch sources are absent).
PATCH_DIR = os.path.normpath(os.path.join(ROOT, 'tools', 'external', 'pso-solo-enhancement', 'newserv', 'system',
                                          'client-functions'))
PATCH_VERSION = '2OEF'
GAME_TEXT = (0x8C010000, 0x8C26C140)


def _patch_value(tok, idx):
    """'0x8C012980' or '<VERS a b c>' (value of version index idx); None when not a number."""
    tok = tok.strip()
    if tok.startswith('<VERS'):
        vals = tok[5:].rstrip('>').split()
        return int(vals[idx], 16) if idx is not None and idx < len(vals) else None
    try:
        return int(tok, 0)
    except ValueError:
        return None


def parse_patch_file(path):
    """2OEF content of one newserv client function: (blocks, refs).
    blocks: WriteCodeBlocks blocks [(address, size, bytes or None)] (bytes known when the block only
    holds .data/.binary); refs: other 2OEF constants of the file that are RAM addresses (runtime
    functions such as ExitAnywhere: addresses they read or write)."""
    active, idx, lines = False, None, []
    for raw in open(path, encoding='utf-8', errors='replace'):
        s = raw.split('#', 1)[0].strip()
        if not s:
            continue
        if s.startswith('.versions'):
            vs = s.split()[1:]
            active = PATCH_VERSION in vs
            idx = vs.index(PATCH_VERSION) if active else None
            continue
        if s.startswith('.all_versions'):
            active, idx = True, None
            continue
        if active or s.startswith('.include'):
            lines.append((s, idx))
    blocks, refs = [], []
    if not any(s.startswith('.include') and 'WriteCodeBlocks' in s for s, _ in lines):
        for s, i in lines:
            if s.startswith('.data'):
                v = _patch_value(s[5:], i)
                if v is not None and BASE <= v < RAM_END:
                    refs.append(v)
        return blocks, refs
    k = next(j for j, (s, _) in enumerate(lines) if s.startswith('.include')) + 1
    while k < len(lines):
        s, i = lines[k]
        k += 1
        if not s.startswith('.data'):
            continue                      # .align, labels between blocks
        addr = _patch_value(s[5:], i)
        size_s, i2 = lines[k]
        k += 1
        if not addr:
            break                         # terminator .data 0 / .data 0
        size_expr = size_s[5:].strip()
        size = _patch_value(size_expr, i2)
        # content: count the bytes, record the labels (size = 'end - start' expressions)
        pos, labels, data, known = 0, {}, bytearray(), True
        while k < len(lines):
            s, i = lines[k]
            if size is None and '-' in size_expr:
                a_l, b_l = [x.strip() for x in size_expr.split('-')]
                if a_l in labels and b_l in labels:
                    size = labels[a_l] - labels[b_l]
            if size is not None and pos >= size:
                break
            k += 1
            if s.endswith(':'):
                labels[s[:-1]] = pos
            elif s.startswith('.align'):
                n = int(s.split()[1], 0)
                pad = (-pos) % n
                pos += pad
                data += bytes(pad)
            elif s.startswith('.data'):
                v = _patch_value(s[5:], i)
                data += (v or 0).to_bytes(4, 'little')
                known = known and v is not None
                pos += 4
            elif s.startswith('.binary'):
                h = s[7:].strip()
                if h.startswith('<VERS'):
                    h = h[5:].rstrip('>').split()[i]
                b = bytes.fromhex(h.replace(' ', ''))
                data += b
                pos += len(b)
            elif s.startswith('.'):
                continue
            else:
                pos += 2                  # one SH-4 instruction
                known = False
        if size is None:
            size = pos
        blocks.append((addr, size, bytes(data[:size]) if known else None))
    return blocks, refs


def load_patches():
    """{file: (blocks, refs)} of the 2OEF client functions, or {} when the sources are absent."""
    out = {}
    for path in sorted(glob.glob(os.path.join(PATCH_DIR, '**', '*.s'), recursive=True)):
        if PATCH_VERSION not in open(path, encoding='utf-8', errors='replace').read():
            continue
        out[os.path.relpath(path, PATCH_DIR)] = parse_patch_file(path)
    return out


def patch_status(dumps, rom, patches=None):
    """{dump name: [(file, address)] of the patch sites whose bytes differ from the baserom, plus
    ('texte (site hors des sources)', line) for the differing 16-byte lines of the game text that no
    known site explains}."""
    patches = load_patches() if patches is None else patches
    known = [(a - BASE, a - BASE + n) for blocks, _ in patches.values() for a, n, _d in blocks]
    out = {}
    for dn, d in dumps:
        hits = []
        for f, (blocks, _) in patches.items():
            for a, n, data in blocks:
                o = a - BASE
                if d[o:o + n] != rom[o:o + n]:
                    hits.append((f, a))
        # differences of the game text outside the known sites (older versions of a patch, e.g.
        # the first ExpShare on add_exp 8C02B258, docs/01): one hit per differing 16-byte line
        lo, hi = GAME_TEXT[0] - BASE, GAME_TEXT[1] - BASE
        for p in range(lo, hi, 0x1000):
            if d[p:p + 0x1000] == rom[p:p + 0x1000]:
                continue
            for o in range(p, p + 0x1000, 16):
                if d[o:o + 16] == rom[o:o + 16]:
                    continue
                diff = [x for x in range(o, o + 16) if d[x] != rom[x]]
                if any(not any(s <= x < e for s, e in known) for x in diff):
                    hits.append(('texte (site hors des sources)', BASE + o))
        out[dn] = hits
    return out


PATCHED_TAG = 'dumps-patched'
# Globals whose name or type is read in the dump values (relations, live objects), not in the code:
# their fact holds with the virgin dump, or only with the patched dumps (then the note carries
# PATCHED_TAG). Every other global must cite code (an address of the game or SDK text) or an
# external source (provenance below): the dumps only check it. docs/85.
DUMP_BASED = {
    'entity_list': 'joueurs puis ennemis puis objets; taille deduite de entity_count qui suit',
    'entity_count': 'nombre d entrees non nulles de entity_list',
    'num_players': 'nombre d entrees non nulles de player_array',
    'num_enemies': 'entrees de entity_list apres les joueurs',
    'item_table': 'item_table_count premieres entrees = objets TItem',
    'item_table_count': 'nombre d entrees de item_table',
}
EXTERNAL_PROV = {'newserv', 'solo-enhancement', 'sdk-signature', 'sdk-island', 'sdk-reloc', 'pso-gc', 'bb'}
CODE_ADDR_RE = re.compile(r'(?<![0-9A-Fa-fx])8C[0-9A-F]{6}\b')
UNIFORM_RE = re.compile(r'(nul|0|constante?|-1|identique|Normal)\b[^;]*dans (les|chacun des) \d+ dumps|'
                        r'\(\d+ dumps\)|\(0 dans les \d+ dumps')


def audit_dump_facts(entries, support, patches, rom):
    """[7] Class of each global (docs/85): independant (code or external source), vierge (dump
    fact that holds in the virgin dump), patche (dump fact that only holds in patched dumps: the
    note must carry PATCHED_TAG). Writes of the 2OEF patches outside the game text that fall in a
    global must be cited in its note. Returns the number of errors."""
    err = 0
    classes = {}
    # functions named in the note (constructor that stores this, loader, accessor...) count as code
    fnames = {r['name'] for r in csv.DictReader(open(FUNCS)) if not r['name'].startswith(('FUN_', 'thunk_'))}
    for a, name, t, prov, conf, note in entries:
        anchors = [x for x in CODE_ADDR_RE.findall(note)
                   if any(lo <= int(x, 16) < hi for lo, hi in CODE_ZONES)]
        anchors += [w for w in re.findall(r'[A-Za-z_]\w+', note) if w in fnames]
        ex_v, ex_p = support[name]
        if name not in DUMP_BASED and (anchors or prov in EXTERNAL_PROV or prov.startswith('heuristic:')):
            c = 'independant'
        elif ex_v:
            c = 'vierge'
        else:
            c = 'patche'
        classes[name] = c
        if c == 'patche' and PATCHED_TAG not in note:
            log('ERREUR audit %s: fait tire des seuls dumps patches (%d) sans la marque %s' % (name, ex_p, PATCHED_TAG))
            err += 1
    count = {c: sum(1 for v in classes.values() if v == c) for c in ('independant', 'vierge', 'patche')}
    uniform = [e[1] for e in entries if UNIFORM_RE.search(e[5])]
    log('[7] audit des faits tires des dumps (docs/85): %d globales: independant %d, vierge %d, patche %d; '
        '%d notes portent %s; %d notes affirment une valeur uniforme dans les dumps (non-resultats: le nom '
        'ne doit pas en dependre)' % (len(entries), count['independant'], count['vierge'], count['patche'],
                                      sum(1 for e in entries if PATCHED_TAG in e[5]), PATCHED_TAG, len(uniform)))
    for c in ('vierge', 'patche'):
        log('    %s: %s' % (c, ' '.join(sorted(n for n, v in classes.items() if v == c)) or '-'))
    if VERBOSE:
        for n in uniform:
            log('    valeur uniforme: %s (%s)' % (n, classes[n]))
    # writes of the patches outside the game text, and runtime references
    spans = sorted((a, a + ct_size(t), n, note) for a, n, t, prov, conf, note in entries)
    n_w = n_r = 0
    for f, (blocks, refs) in sorted(patches.items()):
        stem = os.path.splitext(os.path.basename(f))[0]
        for ad, n, data in blocks:
            if GAME_TEXT[0] <= ad < GAME_TEXT[1]:
                continue
            n_w += 1
            hit = [(gn, gnote) for lo, hi, gn, gnote in spans if lo < ad + n and ad < hi]
            for gn, gnote in hit:
                ok = stem in gnote
                log('    %s ecrit %08X..%08X dans la globale %s%s' % (stem, ad, ad + n, gn, '' if ok else ': ERREUR note muette'))
                err += not ok
        for ad in refs:
            n_r += 1
            for lo, hi, gn, gnote in spans:
                if lo <= ad < hi and VERBOSE:
                    log('    %s reference %08X (globale %s%s)' % (stem, ad, gn, '' if stem in gnote else '; note muette'))
    log('    patchs 2OEF: %d blocs ecrits hors du texte du jeu, %d adresses de RAM citees par les fonctions '
        'executees a la demande (docs/85 section 3)' % (n_w, n_r))
    return err


def ct_size(t):
    """Size of a parsed type without a Ctx (scalars, pointers and arrays of them; structs: 4)."""
    if t.kind == 'scalar':
        return SCALARS[t.name]
    if t.kind == 'array':
        return t.n * ct_size(t.sub)
    return 4


def split_dumps(dumps, rom, patches=None):
    """(virgin dump names, patched dump names, status) from patch_status."""
    st = patch_status(dumps, rom, patches)
    return sorted(n for n, h in st.items() if not h), sorted(n for n, h in st.items() if h), st


# ------------------------------------------------------------------------------------ inputs
def load_dumps():
    files = sorted(glob.glob(os.path.join(DUMPS, '*.bin')))
    return [(os.path.basename(f), open(f, 'rb').read()) for f in files]


def rd(d, a, n=4):
    o = a - BASE
    if o < 0 or o + n > len(d):
        return None
    return int.from_bytes(d[o:o + n], 'little')


def cstr(d, a, maxlen=128):
    o = a - BASE
    if not 0 <= o < len(d):
        return None
    e = d.find(b'\0', o, o + maxlen)
    if e < 0:
        return None
    s = d[o:e]
    return s.decode('latin-1') if s and all(32 <= c < 127 for c in s) else None


STRUCT_RE = re.compile(r'^\s*(?:typedef\s+)?(struct|union)\s+(\w+)\s*\{\s*(?://\s*size\s+0x([0-9A-Fa-f]+))?')
FIELD_RE = re.compile(r'^\s*/\*\s*0x([0-9A-Fa-f]+)\s*\*/\s*([^;]*?)\b(\w+)\s*((?:\[[^\]]*\])*)\s*;')
FNPTR_RE = re.compile(r'^\s*typedef\s+[\w\s\*]+\(\s*\*\s*(\w+)\s*\)\s*\(')


def parse_headers():
    """structs: name -> {'size': int|None, 'fields': [(off, type_text, name)], 'file': h};
    fnptrs: set of function-pointer typedef names."""
    structs, fnptrs = {}, set()
    for h in HEADERS:
        cur = None
        for line in open(os.path.join(TYPES, h), encoding='utf-8'):
            m = FNPTR_RE.match(line)
            if m:
                fnptrs.add(m.group(1))
                continue
            m = STRUCT_RE.match(line)
            if m:
                cur = {'size': int(m.group(3), 16) if m.group(3) else None, 'fields': [], 'file': h}
                structs[m.group(2)] = cur
                continue
            if cur is not None:
                if re.match(r'^\s*\}', line):
                    cur = None
                    continue
                m = FIELD_RE.match(line)
                if m:
                    cur['fields'].append((int(m.group(1), 16), (m.group(2).strip() + ' ' + m.group(4)).strip(),
                                          m.group(3)))
    return structs, fnptrs


def load_hierarchy():
    parent, vt_of_class = {}, {}
    for r in csv.DictReader(open(HIER)):
        v = int(r['vtable'], 16)
        parent[v] = int(r['parent_vtable'], 16) if r['parent_vtable'] else None
        if r['class']:
            vt_of_class.setdefault(r['class'], set()).add(v)
    return parent, vt_of_class


def load_function_starts():
    return {int(r['address'], 16) for r in csv.DictReader(open(FUNCS))}


# ------------------------------------------------------------------------------------- types
TYPE_RE = re.compile(r'^\s*(\w+)\s*((?:\*\s*)*)((?:\[\s*(?:0x[0-9A-Fa-f]+|\d+)\s*\]\s*)*)$')


class T:
    """kind: scalar | struct | fnptr | void | ptr | array."""
    def __init__(self, kind, name=None, sub=None, n=None):
        self.kind, self.name, self.sub, self.n = kind, name, sub, n

    def __str__(self):
        if self.kind == 'ptr':
            return '%s *' % self.sub
        if self.kind == 'array':
            dims, t = [], self
            while t.kind == 'array':
                dims.append(t.n)
                t = t.sub
            return '%s%s' % (t, ''.join('[%d]' % n for n in dims))
        return self.name


def parse_type(text, structs, fnptrs):
    m = TYPE_RE.match(re.sub(r'\b(const|volatile)\b', '', text))
    if not m:
        raise ValueError('type illisible: %r' % text)
    base, stars, dims = m.group(1), m.group(2).count('*'), re.findall(r'\[\s*(\w+)\s*\]', m.group(3))
    if base in SCALARS:
        t = T('scalar', base)
    elif base == 'void':
        if stars == 0:
            raise ValueError('void sans pointeur')
        t = T('void', 'void')
    elif base in fnptrs:
        t = T('fnptr', base)
    elif base in structs:
        t = T('struct', base)
    else:
        raise ValueError('type inconnu: %s' % base)
    for _ in range(stars):
        t = T('ptr', sub=t)
    # C declarator: "X a[64][40]" is an array of 64 arrays of 40 X: build from the innermost dim
    for dim in reversed(dims):
        t = T('array', sub=t, n=int(dim, 0))
    return t


class Ctx:
    def __init__(self, structs, fnptrs, parent, vt_of_class, func_starts):
        self.structs, self.fnptrs = structs, fnptrs
        self.parent, self.vt_of_class, self.func_starts = parent, vt_of_class, func_starts
        self.ftypes = {}
        self.loose_fn = False  # set while checking a global of FN_TABLES_UNSPLIT
        self.unsplit = set()   # code addresses found in those tables that are not function starts

    def size(self, t):
        if t.kind == 'scalar':
            return SCALARS[t.name]
        if t.kind in ('ptr', 'fnptr'):
            return 4
        if t.kind == 'array':
            return t.n * self.size(t.sub)
        if t.kind == 'struct':
            return self.structs[t.name]['size']
        return None

    def first_scalar_size(self, t):
        while True:
            if t.kind == 'array':
                t = t.sub
            elif t.kind == 'struct':
                f = self.structs[t.name]['fields']
                if not f:
                    return 4
                t = self.field_type(t.name, f[0])
            else:
                return self.size(t)

    def field_type(self, sname, f):
        key = (sname, f[2])
        if key not in self.ftypes:
            off, text, name = f
            self.ftypes[key] = parse_type(text, self.structs, self.fnptrs)
        return self.ftypes[key]

    def is_class(self, sname):
        if sname == 'TObject':
            return True
        f = self.structs.get(sname, {}).get('fields')
        return bool(f) and f[0][2] == 'obj' and f[0][1] == 'TObject'

    def class_of_vtable(self, v):
        return [c for c, vs in self.vt_of_class.items() if v in vs]

    def descends(self, v, cls):
        """vtable v belongs to the hierarchy and has an ancestor (or itself) of class cls."""
        if v not in self.parent:
            return False
        if cls == 'TObject':
            return True
        targets = self.vt_of_class.get(cls, set())
        seen = set()
        while v is not None and v not in seen:
            if v in targets:
                return True
            seen.add(v)
            v = self.parent.get(v)
        return False


# ------------------------------------------------------------------------------------ checks
def check_object(ctx, d, p, sname, exact_size_check=True):
    """Return an error string or None for an object of class sname at p."""
    vt = rd(d, p + 0x18)
    if vt is None or not VTABLE_ZONE[0] <= vt < VTABLE_ZONE[1]:
        return 'objet %08X: vtable %s hors zone' % (p, 'None' if vt is None else '%08X' % vt)
    if not ctx.descends(vt, sname):
        return 'objet %08X: vtable %08X (%s) ne descend pas de %s' % (
            p, vt, '/'.join(ctx.class_of_vtable(vt)) or '?', sname)
    size = ctx.structs[sname]['size']
    if exact_size_check and size and vt in ctx.vt_of_class.get(sname, set()) and p >= 0x8C5DDC20:
        blk = rd(d, p - 4)
        want = (size + 8 + 15) & ~15
        if blk != want:
            return 'objet %08X (%s): bloc de tas 0x%X, attendu align16(0x%X + 8) = 0x%X' % (
                p, sname, blk or 0, size, want)
    return None


def check_value(ctx, d, a, t, depth, errs, path):
    """Check the value of type t stored at a in dump d; append errors to errs."""
    if t.kind == 'scalar':
        # phase 10: RANGES of a field of a struct global, keyed 'global.field'
        if '.' in path and path in RANGES and t.name in SCALARS:
            v = rd(d, a, SCALARS[t.name])
            if v is not None and t.name in SIGNED and v >= 1 << (8 * SCALARS[t.name] - 1):
                v -= 1 << (8 * SCALARS[t.name])
            lo, hi = RANGES[path]
            if v is None or not lo <= v <= hi:
                errs.append('%s = %s hors de [%d, %d]' % (path, v, lo, hi))
        return
    if t.kind == 'array':
        es = ctx.size(t.sub)
        if t.sub.kind == 'scalar':
            return
        for i in range(t.n):
            check_value(ctx, d, a + i * es, t.sub, depth, errs, '%s[%d]' % (path, i))
            if len(errs) > 5:
                return
        return
    if t.kind == 'struct':
        if ctx.is_class(t.name):
            e = check_object(ctx, d, a, t.name, exact_size_check=False)
            if e:
                errs.append('%s: %s' % (path, e))
                return
        for f in ctx.structs[t.name]['fields']:
            check_value(ctx, d, a + f[0], ctx.field_type(t.name, f), depth, errs, '%s.%s' % (path, f[2]))
        return
    v = rd(d, a)
    if v is None:
        errs.append('%s: hors dump' % path)
        return
    if v == 0:
        return
    if t.kind == 'fnptr':
        # the static initializers (8C28D390..8C28FAE4, docs/07-compiler.md) are code that Ghidra has
        # not made into functions: there, only the zone and the alignment are checked
        if CODE_ZONES[1][0] <= v < CODE_ZONES[1][1] or (
                ctx.loose_fn and CODE_ZONES[0][0] <= v < CODE_ZONES[0][1] and v not in ctx.func_starts):
            if ctx.loose_fn and v not in ctx.func_starts:
                ctx.unsplit.add(v)
            if v % 2:
                errs.append('%s: %08X impair' % (path, v))
        elif not any(lo <= v < hi for lo, hi in CODE_ZONES) or v not in ctx.func_starts:
            errs.append('%s: %08X n\'est pas un debut de fonction' % (path, v))
        return
    # pointer
    if not BASE <= v < RAM_END:
        errs.append('%s: %08X hors de la RAM DC' % (path, v))
        return
    sub = t.sub
    if sub.kind == 'struct':
        if ctx.is_class(sub.name):
            e = check_object(ctx, d, v, sub.name)
            if e:
                errs.append('%s: %s' % (path, e))
        elif depth > 0:
            check_value(ctx, d, v, sub, depth - 1, errs, path + '->')


NOTE_RE = re.compile(r'([\w.-]+\.bin)=0x([0-9A-Fa-f]+)')


def main():
    errors = 0
    # ---------------------------------------------------------------- 1. layouts (gcc -m32)
    ct.HEADERS = HEADERS
    ct.log = (lambda *a: None) if not VERBOSE else log
    lay_err, gsizes = ct.check_layouts()
    structs, fnptrs = parse_headers()
    g_structs = [n for n, s in structs.items() if s['file'] == 'globals.h']
    log('[1] en-tetes base.h + objects.h + globals.h compiles par gcc -m32: %d erreurs de taille/offset; '
        'globals.h: %d structures, %d typedef de pointeur de fonction' % (lay_err, len(g_structs), len(fnptrs)))
    errors += lay_err

    parent, vt_of_class = load_hierarchy()
    ctx = Ctx(structs, fnptrs, parent, vt_of_class, load_function_starts())
    rom = open(ROM, 'rb').read()
    dumps = load_dumps()
    # phase 19 (docs/85): virgin dump(s) (no patch site rewritten: pso-ram.bin) and patched dumps
    patches = load_patches()
    virgin, patched, pstat = split_dumps(dumps, rom, patches)
    vset = set(virgin)
    log('[0] dumps: %d vierge(s) (%s), %d patche(s) par newserv (sites %s; %s)' % (
        len(virgin), ' '.join(virgin), len(patched),
        ' '.join('%d' % n for n in sorted({len(h) for h in pstat.values() if h})),
        '%d fonctions 2OEF lues dans %s' % (len(patches), os.path.relpath(PATCH_DIR, ROOT)) if patches
        else 'sources des patchs absentes: comparaison du texte du jeu'))
    unk = sorted({a for h in pstat.values() for f, a in h if f.startswith('texte')})
    if unk:
        log('    information: %d lignes du texte du jeu modifiees hors des sites des sources (version ancienne '
            'd\'un patch) dans %d dumps: %s' % (len(unk), sum(1 for h in pstat.values() if any(
                f.startswith('texte') for f, a in h)), ' '.join('%08X' % a for a in unk)))
    if not virgin:
        log('ERREUR aucun dump vierge: les faits ne peuvent pas etre separes (docs/85)')
        errors += 1

    # ---------------------------------------------------------------- 2. csv
    rows = list(csv.reader(open(GLOBALS, encoding='utf-8')))
    header, rows = rows[0], rows[1:]
    if header != ['address', 'name', 'type', 'provenance', 'confidence', 'note']:
        log('ERREUR en-tete CSV: %s' % header)
        errors += 1
    entries, prev, names = [], -1, set()
    for r in rows:
        if len(r) != 6:
            log('ERREUR ligne a %d colonnes: %s' % (len(r), r))
            errors += 1
            continue
        a_s, name, ty, prov, conf, note = r
        e = []
        if not re.fullmatch(r'[0-9A-F]{8}', a_s):
            e.append('adresse %r' % a_s)
        a = int(a_s, 16)
        if a <= prev:
            e.append('non trie ou doublon')
        prev = a
        if not re.fullmatch(r'[A-Za-z_]\w*', name) or name in names:
            e.append('nom invalide ou doublon')
        names.add(name)
        if prov not in PROVENANCES and not prov.startswith('heuristic:'):
            e.append('provenance %r' % prov)
        if conf not in CONFIDENCES:
            e.append('confiance %r' % conf)
        try:
            t = parse_type(ty, structs, fnptrs)
            if ctx.size(t) is None:
                e.append('type %r sans taille connue' % ty)
        except ValueError as ex:
            e.append(str(ex))
            t = None
        # valeur masquee (personnelle, derivee de la console) : admise, mais pas verifiable
        if not NOTE_RE.search(note) and not re.search(r'\.bin=0xX{8}', note):
            e.append('la note ne cite aucune valeur de dump')
        if e:
            log('ERREUR %s %s: %s' % (a_s, name, '; '.join(e)))
            errors += 1
            continue
        entries.append((a, name, t, prov, conf, note))
    by_name = {e[1]: e for e in entries}
    log('[2] globals.csv: %d globales (%s), %d erreurs de format' % (
        len(entries), ', '.join('%s %d' % (c, sum(1 for e in entries if e[4] == c)) for c in sorted(CONFIDENCES)),
        errors - lay_err))

    # overlaps
    spans = sorted((a, a + ctx.size(t), n) for a, n, t, *_ in entries)
    for (a1, e1, n1), (a2, e2, n2) in zip(spans, spans[1:]):
        if a2 < e1:
            log('ERREUR %s (%08X..%08X) chevauche %s (%08X)' % (n1, a1, e1, n2, a2))
            errors += 1

    # ---------------------------------------------------------------- 3. values
    log('[3] valeurs dans %d dumps (%s)' % (len(dumps), DUMPS))
    val_err = 0
    support = {}   # name -> (exercised in a virgin dump, number of patched dumps where it is exercised)
    for a, name, t, prov, conf, note in entries:
        bad = []
        nonnull = 0
        span = min(ctx.size(t), 0x1000)
        ex_v, ex_p = False, 0
        for dn, d in dumps:
            errs = []
            ctx.loose_fn = name in FN_TABLES_UNSPLIT
            if name in STALE_POINTERS:
                v = rd(d, a)
                if v and not BASE <= v < RAM_END:
                    errs.append('%s: %08X hors de la RAM DC' % (name, v))
            else:
                check_value(ctx, d, a, t, 2, errs, name)
            ctx.loose_fn = False
            if t.kind == 'scalar' and name in RANGES:
                v = rd(d, a, SCALARS[t.name])
                if t.name in SIGNED and v >= 1 << (8 * SCALARS[t.name] - 1):
                    v -= 1 << (8 * SCALARS[t.name])
                lo, hi = RANGES[name]
                if not lo <= v <= hi:
                    errs.append('%s = %d hors de [%d, %d]' % (name, v, lo, hi))
            if (t.kind == 'array' and t.sub.kind == 'scalar' or (t.kind == 'array' and t.sub.kind == 'array')) \
                    and a < DATA_INIT_END:
                # constant data: identical to the baserom
                n = ctx.size(t)
                if d[a - BASE:a - BASE + n] != rom[a - BASE:a - BASE + n]:
                    errs.append('%s: donnee differente de la baserom' % name)
                if t.sub.kind == 'scalar' and t.sub.name == 'char':
                    s = cstr(d, a, t.n + 1)
                    if s is None or len(s) != t.n - 1:
                        errs.append('%s: pas une chaine de %d caracteres' % (name, t.n - 1))
            if name in TERMINATED:
                es = ctx.size(t.sub)
                firsts = [rd(d, a + i * es, ctx.first_scalar_size(t.sub)) for i in range(t.n)]
                if firsts[-1] != 0 or 0 in firsts[:-1]:
                    errs.append('%s: table non terminee par son seul dernier element' % name)
            if rd(d, a) not in (0, None):
                nonnull += 1
            if any(d[a - BASE:a - BASE + span]):
                if dn in vset:
                    ex_v = True
                else:
                    ex_p += 1
            if errs:
                bad.append((dn, errs))
        support[name] = (ex_v and not any(dn in vset for dn, _ in bad), ex_p)
        status = 'OK' if not bad else 'ERREUR'
        if bad:
            val_err += 1
        if bad or VERBOSE:
            log('  %s %08X %-30s %-28s non nul dans %d/%d dumps' % (status, a, name, t, nonnull, len(dumps)))
            for dn, errs in bad[:3]:
                log('      %s: %s' % (dn, ' | '.join(errs[:3])))
    log('    %d globales incoherentes' % val_err)
    if ctx.unsplit:
        log('    information: %d cibles de %s ne sont pas des debuts de fonction de functions.csv: %s' % (
            len(ctx.unsplit), '/'.join(sorted(FN_TABLES_UNSPLIT)), ' '.join('%08X' % x for x in sorted(ctx.unsplit))))
    errors += val_err

    # ---------------------------------------------------------------- relations
    rel_err = 0
    rel_groups = {'vierge': [0, 0], 'patche': [0, 0]}   # checks, errors (dump name = start of msg)

    def rel(cond, msg):
        nonlocal rel_err
        g = rel_groups['vierge' if msg.split(':', 1)[0] in vset else 'patche']
        g[0] += 1
        if not cond:
            g[1] += 1
            rel_err += 1
            log('  ERREUR relation: ' + msg)

    def u(d, n, i=0, size=4):
        a = by_name[n][0]
        return rd(d, a + i * size, size)

    n_rel = 0
    for dn, d in dumps:
        if {'player_array', 'local_slot', 'num_players'} <= by_name.keys():
            pa = [u(d, 'player_array', i) for i in range(12)]
            ls = u(d, 'local_slot')
            rel(ls < 12 and pa[ls] != 0, '%s: player_array[local_slot] nul ou hors bornes' % dn)
            ls = ls if ls < 12 else 0
            rel(u(d, 'num_players') == sum(1 for p in pa if p), '%s: num_players != joueurs non nuls' % dn)
            n_rel += 2
            if 'current_floor' in by_name and pa[ls]:
                rel(u(d, 'current_floor') == rd(d, pa[ls] + 0x37C),
                    '%s: current_floor != joueur local +0x37C' % dn)
                n_rel += 1
        if {'entity_list', 'entity_count', 'num_players', 'num_enemies'} <= by_name.keys():
            cnt, npl = u(d, 'entity_count'), u(d, 'num_players')
            el = [u(d, 'entity_list', i) for i in range(by_name['entity_list'][2].n)]
            rel(all(el[:cnt]) and not any(el[cnt:]), '%s: entity_list != entity_count entrees non nulles' % dn)
            rel(all(check_object(ctx, d, p, 'TObjPlayer') is None for p in el[:npl]),
                '%s: les num_players premieres entrees de entity_list ne sont pas des TObjPlayer' % dn)
            rel(npl + u(d, 'num_enemies') <= cnt, '%s: num_players + num_enemies > entity_count' % dn)
            n_rel += 3
        if {'item_table', 'item_table_count'} <= by_name.keys():
            cnt = u(d, 'item_table_count')
            it = [u(d, 'item_table', i) for i in range(by_name['item_table'][2].n)]
            rel(all(it[:cnt]), '%s: item_table a une entree nulle avant item_table_count' % dn)
            n_rel += 1
        if {'malloc9_heap_start', 'malloc9_heap_size'} <= by_name.keys():
            rel(u(d, 'malloc9_heap_start') + u(d, 'malloc9_heap_size') == RAM_END,
                '%s: malloc9_heap_start + malloc9_heap_size != 0x8D000000' % dn)
            n_rel += 1
        if {'__global_destructor_chain', 'main_task'} <= by_name.keys():
            p, objs = u(d, '__global_destructor_chain'), []
            while p and len(objs) < 64:
                objs.append(rd(d, p + 8))
                p = rd(d, p)
            rel(by_name['main_task'][0] in objs, '%s: main_task absent de __global_destructor_chain' % dn)
            n_rel += 1
        if {'tl_su', 'main_task'} <= by_name.keys():
            rel(rd(d, by_name['main_task'][0] + 0x14) == u(d, 'tl_su'), '%s: main_task.down != tl_su' % dn)
            n_rel += 1
    # ---- phase 6 (docs/27-globals.md): parameter files in the heap, battle params, map entities
    heap = {}
    for fn in ('ITEMPMT.bin', 'ITEMMAGEDIT.bin', 'ITEMMAGMOTION.DAT', 'ITEMSHIELDENTRY.DAT', 'FOGENTRY.DAT',
               'PARTICLEENTRY.DAT', 'BATTLEPARAMENTRY.DAT', 'BATTLEPARAMENTRY_ON.DAT'):
        path = os.path.join(HEAP_FILES_DIR, fn)
        if os.path.exists(path):
            heap[fn] = open(path, 'rb').read()
    if len(heap) < 8:
        log('  (fichiers de parametres absents de %s: lancer tools/data_tables.py --heap; '
            'comparaisons de contenu sautees)' % os.path.relpath(HEAP_FILES_DIR, ROOT))

    def same_words(d, p, data):
        o = p - BASE
        return sum(d[o + i:o + i + 4] == data[i:i + 4] for i in range(0, len(data) - 3, 4)), len(data) // 4

    # pointer global -> (file, minimum share of identical words: the REL loader relocates some words)
    file_ptrs = {'item_mag_motion': ('ITEMMAGMOTION.DAT', 1.0), 'item_shield_entries': ('ITEMSHIELDENTRY.DAT', 1.0),
                 'fog_entries': ('FOGENTRY.DAT', 1.0), 'particle_entries': ('PARTICLEENTRY.DAT', 1.0)}
    rel_files = {'item_pmt': ('ITEMPMT.bin', 0.95), 'item_mag_edit': ('ITEMMAGEDIT.bin', 0.95)}
    # newserv ItemParameterTable.cc RootV2, DC v2 offsets of the root fields +0x04..+0x40
    pmt_offsets = [0x5AFC, 0x5A5C, 0x5A6C, 0x5A7C, 0x5A74, 0x3DF8, 0x2E4C, 0x32CC, 0x3E84, 0x40A8, 0x5F4C, 0x4378,
                   0x4540, 0x45E4, 0x58DC, 0x5704]
    bp_kinds = {'stats': ('battle_param_stats', 0x24), 'attack': ('battle_param_attacks', 0x30),
                'resist': ('battle_param_resists', 0x20), 'movement': ('battle_param_movements', 0x30)}
    bp_note = re.compile(r'entree (stats|attack|resist|movement) 0x([0-9A-F]{2}) de battle_params')
    for dn, d in dumps:
        for n, (fn, share) in list(file_ptrs.items()) + list(rel_files.items()):
            if n not in by_name or fn not in heap:
                continue
            p = u(d, n)
            if not p:
                continue
            if n in rel_files:
                p = rd(d, p)  # RelFile.data
            ok, tot = same_words(d, p, heap[fn])
            if ALLOW_MISSING_DUMPS and ok < share * tot:
                log('    AVERTISSEMENT (PSO_LOCAL_INPUTS): %s: %s ne pointe pas vers %s du disque local (%d/%d mots)'
                    % (dn, n, fn, ok, tot))
                n_rel += 1
                continue
            rel(ok >= share * tot, '%s: %s ne pointe pas vers %s (%d/%d mots)' % (dn, n, fn, ok, tot))
            n_rel += 1
        if {'item_pmt', 'item_pmt_root'} <= by_name.keys() and u(d, 'item_pmt'):
            data, root = rd(d, u(d, 'item_pmt')), rd(d, u(d, 'item_pmt') + 4)
            r = u(d, 'item_pmt_root')
            rel(r == root == data + 0x5F6C and rd(d, r) == 0x13 and
                [rd(d, r + 4 + 4 * i) - data for i in range(16)] == pmt_offsets,
                '%s: item_pmt_root != racine RootV2 de item_pmt' % dn)
            n_rel += 1
        if {'item_mag_edit', 'item_mag_edit_table'} <= by_name.keys() and u(d, 'item_mag_edit'):
            rel(u(d, 'item_mag_edit_table') == rd(d, rd(d, u(d, 'item_mag_edit') + 4)),
                '%s: item_mag_edit_table != *item_mag_edit->root' % dn)
            n_rel += 1
        if 'battle_params' in by_name and u(d, 'battle_params'):
            b = u(d, 'battle_params')
            rel([u(d, k) for k in ('battle_param_stats', 'battle_param_attacks', 'battle_param_resists',
                                   'battle_param_movements')] == [b, b + 0xD80, b + 0x1F80, b + 0x2B80],
                '%s: sous-tables de battle_params mal placees' % dn)
            n_rel += 1
            if 'BATTLEPARAMENTRY.DAT' in heap:
                k = u(d, 'battle_param_difficulty')
                buf = d[b - BASE:b - BASE + 0x3D80]
                ok = False
                for fn in ('BATTLEPARAMENTRY.DAT', 'BATTLEPARAMENTRY_ON.DAT'):
                    f = heap[fn]
                    sl = (f[k * 0xD80:][:0xD80] + f[0x3600 + k * 0x1200:][:0x1200] + f[0x7E00 + k * 0xC00:][:0xC00] +
                          f[0xAE00 + k * 0x1200:][:0x1200])
                    ok = ok or buf == sl
                rel(ok, '%s: battle_params != tranche %d de BattleParamEntry(_on).dat' % (dn, k))
                n_rel += 1
        for n, (a, name, t, prov, conf, note) in by_name.items():
            m = bp_note.search(note) if n.endswith(('_bp_stats', '_bp_attack', '_bp_resist', '_bp_movement')) else None
            if not m or bp_kinds[m.group(1)][0] not in by_name:
                continue
            v = u(d, n)
            base, size = bp_kinds[m.group(1)]
            rel(v == 0 or v == u(d, base) + int(m.group(2), 16) * size,
                '%s: %s != %s + 0x%s * 0x%X' % (dn, n, base, m.group(2), size))
            n_rel += 1
        if {'item_object_parent', 'tl_06'} <= by_name.keys():
            rel(u(d, 'item_object_parent') in (0, u(d, 'tl_06')), '%s: item_object_parent != tl_06' % dn)
            n_rel += 1
        for sets, counts, states, size, base_id in (
                ('map_object_sets', 'map_object_set_counts', 'map_object_state_count', 0x44, 0x4000),
                ('map_enemy_sets', 'map_enemy_set_counts', None, 0x48, 0x1000)):
            if not {sets, counts} <= by_name.keys() or not u(d, sets):
                continue
            total = sum(u(d, counts, i) for i in range(18))
            if states and states in by_name:
                rel(u(d, states) == total, '%s: %s != somme de %s' % (dn, states, counts))
                n_rel += 1
            p = u(d, sets)
            off = 8 if size == 0x44 else 0xA
            # objects: index = i; enemies: index counts the child slots too (strictly increasing);
            # both: entity_id = base_id + index (newserv Map.hh)
            idx = [rd(d, p + i * size + 4, 2) for i in range(total)]
            rel(all(rd(d, p + i * size + off, 2) == base_id + idx[i] for i in range(total)) and
                (idx == list(range(total)) if size == 0x44 else all(x < y for x, y in zip(idx, idx[1:]))),
                '%s: %s: index/entity_id incoherents' % (dn, sets))
            n_rel += 1
    # ---- phase 8 (docs/35-globals-2.md)
    models = [(n, e[0]) for n, e in by_name.items() if str(e[2]) == 'TBinModel *' and n not in STALE_POINTERS]
    texlists = [(n, e[0]) for n, e in by_name.items() if str(e[2]) == 'NjsTexList *']
    rule_bounds = {0: 1, 1: 2, 2: 3, 3: 1, 4: 2, 5: 1, 6: 1, 7: 2, 8: 1, 9: 1, 0xA: 1, 0xB: 1, 0xC: 2, 0xD: 1,
                   0xE: 1, 0x10: 99, 0x13: 99}  # battle_rules: byte offset -> max (accessors 8C244718..)
    for dn, d in dumps:
        for n, a in models:
            p = rd(d, a)
            if not p:
                continue
            fl, mp, mc, oc = rd(d, p), rd(d, p + 0x42C), rd(d, p + 0x434), rd(d, p + 0x438)
            rel(fl is not None and fl & 0x100 and fl < 0x10000 and mc < 256 and oc < 256 and (mc == 0 or BASE <= mp < RAM_END),
                '%s: %s ne pointe pas vers un TBinModel (flags %X; %s modeles)' % (dn, n, fl or 0, mc))
            n_rel += 1
        for n, a in texlists:
            p = rd(d, a)
            if not p:
                continue
            rel(rd(d, p) == p + 8 and 1 <= rd(d, p + 4) <= 0x1000,
                '%s: %s ne pointe pas vers une liste de LoadPvmFileTls' % (dn, n))
            n_rel += 1
        if {'game_random_seed', 'game_random_seed_copy'} <= by_name.keys():
            rel(u(d, 'game_random_seed') == u(d, 'game_random_seed_copy'), '%s: game_random_seed != copie' % dn)
            n_rel += 1
        if {'leader_slot', 'local_slot', 'player_array'} <= by_name.keys() and u(d, 'player_array', u(d, 'local_slot')):
            rel(u(d, 'player_array', u(d, 'leader_slot')) != 0, '%s: player_array[leader_slot] nul' % dn)
            n_rel += 1
        if 'battle_rules' in by_name:
            b = by_name['battle_rules'][0]
            rel(all(rd(d, b + o, 1) <= m for o, m in rule_bounds.items()), '%s: battle_rules hors bornes' % dn)
            n_rel += 1
    log('[3b] relations entre globales: %d verifications, %d erreurs (dumps vierges: %d verifications, %d erreurs; '
        'dumps patches: %d, %d)' % ((n_rel, rel_err) + tuple(rel_groups['vierge']) + tuple(rel_groups['patche'])))
    if STALE_POINTERS & by_name.keys():
        log('    information: %d pointeurs pendants (STALE_POINTERS) controles comme simples adresses de RAM'
            % len(STALE_POINTERS & by_name.keys()))
    errors += rel_err

    # ---------------------------------------------------------------- 4. notes
    note_err, n_notes, n_notes_v, n_notes_skipped, missing_cited = 0, 0, 0, 0, set()
    dmap = dict(dumps)
    for a, name, t, prov, conf, note in entries:
        n = ctx.first_scalar_size(t)
        for dn, val in NOTE_RE.findall(note):
            n_notes += 1
            n_notes_v += dn in vset
            if dn not in dmap:
                if ALLOW_MISSING_DUMPS:
                    missing_cited.add(dn)
                    n_notes_skipped += 1
                    continue
                log('ERREUR note %s: dump %s inconnu' % (name, dn))
                note_err += 1
                continue
            got = rd(dmap[dn], a, n)
            if got != int(val, 16):
                log('ERREUR note %s: %s=0x%s mais le dump contient 0x%0*X' % (name, dn, val, 2 * n, got))
                note_err += 1
    log('[4] valeurs citees dans les notes: %d (%d d\'un dump vierge), %d fausses' % (n_notes, n_notes_v, note_err))
    if missing_cited:
        log('    AVERTISSEMENT (PSO_LOCAL_INPUTS): %d valeurs non reverifiees, dumps absents: %s'
            % (n_notes_skipped, ' '.join(sorted(missing_cited))))
    errors += note_err

    # ---------------------------------------------------------------- 7. audit of the dump facts (phase 19)
    errors += audit_dump_facts(entries, support, patches, rom)

    # ---------------------------------------------------------------- 5. references (information)
    starts = sorted(ctx.func_starts)
    refs = {}
    spans_by_start = sorted((a, a + ctx.size(t), name) for a, name, t, *_ in entries)
    span_starts = [s[0] for s in spans_by_start]
    for lo, hi in (CODE_ZONES[0], CODE_ZONES[2]):
        for pc in range(lo, hi, 2):
            w = rd(rom, pc, 2)
            if w >> 12 != 0xD:
                continue
            v = rd(rom, (pc & ~3) + 4 + (w & 0xFF) * 4)
            i = bisect.bisect_right(span_starts, v) - 1
            if i >= 0 and v < spans_by_start[i][1]:
                f = starts[bisect.bisect_right(starts, pc) - 1]
                refs.setdefault(spans_by_start[i][2], set()).add(f)
    log('[5] fonctions (jeu et SDK) dont le literal pool pointe dans la globale (information):')
    for a, name, t, prov, conf, note in entries:
        log('    %08X %-30s %-28s %-9s %4d' % (a, name, t, conf, len(refs.get(name, ()))))
    log('    total: %d references (fonction, globale)' % sum(len(v) for v in refs.values()))

    # ---------------------------------------------------------------- 6. access width (scalars)
    # For each literal-pool load of the exact address of a scalar global into Rn, the first of the
    # next 5 instructions that reads or writes @Rn (mov.b/w/l @Rn,Rm = 6mn0/1/2, mov.b/w/l Rm,@Rn =
    # 2nm0/1/2) gives the access width, which must equal the size of the type.
    scal = {a: (name, SCALARS[t.name]) for a, name, t, *_ in entries if t.kind == 'scalar'}
    widths = {}
    narrow = 0
    for lo, hi in (CODE_ZONES[0], CODE_ZONES[2]):
        for pc in range(lo, hi, 2):
            w = rd(rom, pc, 2)
            if w >> 12 != 0xD:
                continue
            v = rd(rom, (pc & ~3) + 4 + (w & 0xFF) * 4)
            if v not in scal:
                continue
            n = (w >> 8) & 0xF
            for k in range(1, 6):
                y = rd(rom, pc + 2 * k, 2)
                if (y >> 12 == 6 and (y >> 4) & 0xF == n or y >> 12 == 2 and (y >> 8) & 0xF == n) \
                        and y & 0xF in (0, 1, 2):
                    if NARROW_READS.get(v) == pc + 2 * k:
                        narrow += 1
                        break
                    widths.setdefault(v, {}).setdefault(1 << (y & 0xF), 0)
                    widths[v][1 << (y & 0xF)] += 1
                    break
                # phase 25 (docs/111): stop when Rn is overwritten (mov Rm,Rn / mov #i,Rn / mov.x @..,Rn /
                # PC-relative load into Rn): the address was only passed on (e.g. as an argument)
                if (y >> 12 in (0x6, 0x9, 0xD, 0xE) and (y >> 8) & 0xF == n):
                    break
    w_err = 0
    for a, (name, size) in sorted(scal.items()):
        got = widths.get(a, {})
        bad = {k: c for k, c in got.items() if k != size}
        if bad:
            w_err += 1
            log('  ERREUR largeur %s (%d octets): acces %s' % (name, size, got))
        elif VERBOSE:
            log('  largeur %s: %s' % (name, got))
    log('[6] largeur des acces aux %d globales scalaires (mov @Rn apres chargement de l\'adresse): '
        '%d acces, %d globales en desaccord; %d lecture(s) etroite(s) admise(s) (NARROW_READS)'
        % (len(scal), sum(sum(v.values()) for v in widths.values()), w_err, narrow))
    errors += w_err

    log('check_globals: %s (%d erreurs)' % ('OK' if errors == 0 else 'ECHEC', errors))
    return 0 if errors == 0 else 1


if __name__ == '__main__':
    sys.exit(main())
