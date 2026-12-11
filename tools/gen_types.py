#!/usr/bin/env python3
"""Generate symbols/types/commands.h and symbols/signatures.csv (chantier 4, US4).

Inputs (all read-only):
  - newserv sources (tools/external/pso-solo-enhancement/newserv/src): packed protocol structs;
  - symbols/newserv-labels.txt, symbols/solo-enhancement-labels.txt: handler addresses;
  - build/baserom.bin: quest opcode dispatch table (getargs decoder of each qop_ handler);
  - symbols/analysis-signatures.csv (phase 7, docs/30-signatures.md): prototypes read in the code,
    merged by address with the current function names (symbols/functions.csv, function-names.csv);
    a signature produced here from newserv / manual sources is never overwritten;
  - symbols/proof-signatures.csv (phase 10, tools/proof_signatures.py, docs/43-proof-feedback.md):
    prototypes of the byte-identical recompilations, merged last, above every other source
    (provenance `proof`; pointer types kept from the existing signature).

Outputs (deterministic):
  - symbols/types/commands.h : DC v2 command / 6x subcommand structs, sizes verified against
    newserv's own size assertions (a struct whose computed size differs is never emitted);
  - symbols/signatures.csv   : address,name,signature,provenance,confidence,note
    (phase 13, docs/60-varargs.md: a variadic prototype ends with ` | ...`; ApplyTypes.java gives
    it the CodeWarrior storage, last named parameter on the stack, docs/45 P2.2)
  - a summary on stdout.

Usage: tools/gen_types.py [--newserv DIR] [--check]
  --check : do not write, exit 1 if the files on disk differ from what would be generated.
"""
import argparse
import csv
import os
import re
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from newserv_structs import Registry, Resolver, Unresolved, c_field_name, expected_size  # noqa: E402

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
NEWSERV_DEFAULT = os.path.normpath(os.path.join(ROOT, 'tools', 'external', 'pso-solo-enhancement', 'newserv'))
NEWSERV_FILES = ['StaticGameData.hh', 'Text.hh', 'CommonFileFormats.hh', 'ItemData.hh', 'Map.hh',
                 'PSOEncryption.hh', 'LevelTable.hh', 'PlayerSubordinates.hh', 'PlayerInventory.hh',
                 'SaveFileFormats.hh', 'PSOProtocol.hh', 'CommandFormats.hh']
BASE = 0x8C000000

# Version tags used in newserv struct names. A struct applies to DC v2 when it has no version tag,
# or when one of its tags covers DC v2.
VERSION_TAGS = {'DC', 'DCNTE', 'DCProtos', 'DCv1', 'DCv2', 'V1', 'V2', 'V3', 'V4', 'PC', 'GC', 'GCNTE',
                'XB', 'BB', 'Ep3', 'Ep3NTE', '112000', 'DC112000', 'NTE', 'Patch'}
# Subcommands whose handler receives a different struct than the one the generic rule would pick.
SUB_OVERRIDE = {
    # 6x6B-6x6E arrive BC0-compressed: the handler sees the header, not the *_Decompressed body.
    '6B': 'G_SyncGameStateHeader_6x6B_6x6C_6x6D_6x6E',
    '6C': 'G_SyncGameStateHeader_6x6B_6x6C_6x6D_6x6E',
    '6D': 'G_SyncGameStateHeader_6x6B_6x6C_6x6D_6x6E',
    '6E': 'G_SyncGameStateHeader_6x6B_6x6C_6x6D_6x6E',
    # sub6x60_handler (8C19547C) tests header.size == 5 (0x14-byte DC v1 format) and otherwise reads
    # effective_area at +0x14: DC v2 accepts the 0x18-byte format that newserv tags PC_V3_BB.
    '60': 'G_StandardDropItemRequest_PC_V3_BB_6x60',
}
DCV2_TAGS = {'DC', 'DCv2', 'V2'}

# ---------------------------------------------------------------------------------------------
# Server -> client commands handled by cmd_XX_handler(TProtocol *this, <packet> *pkt).
# The packet pointer points at the 4-byte DC header (verified: cmd_64 copies 0x80 bytes of
# Variations from pkt+4, cmd_01 passes pkt+0xC = text after SC_TextHeader to its callback).
# kind: 'body'    -> Pkt_<name> = { PSOCommandHeaderDCV3 header; <name> body; }
#       'entries' -> Pkt_<name> = { PSOCommandHeaderDCV3 header; <name> entries[1]; } (count = header.flag)
#       None      -> header only / free text: PSOCommandHeaderDCV3 *
# Each choice is justified by the newserv comment of the command (line given in the note).
CMD_MAP = {
    '01': ('SC_TextHeader_01_06_11_B0_EE', 'body', 'texte apres l en-tete'),
    '02': ('S_ServerInitDefault_DC_PC_V3_02_17_91_9B', 'body', ''),
    '03': (None, None, 'C->S seulement dans newserv; flag = etat'),
    '04': ('S_UpdateClientConfig_DC_PC_04', 'body', ''),
    '05': (None, None, 'Disconnect: en-tete seul'),
    '06': ('SC_TextHeader_01_06_11_B0_EE', 'body', 'chat'),
    '07': ('S_MenuItem_DC_V3_08_Ep3_E6', 'entries', 'meme format que 08 (newserv)'),
    '08': ('S_MenuItem_DC_V3_08_Ep3_E6', 'entries', ''),
    '0E': (None, None, 'pas de variante DC dans newserv (PC/GC/XB seulement)'),
    '11': ('SC_TextHeader_01_06_11_B0_EE', 'body', ''),
    '12': (None, None, 'valide mais ignore (newserv)'),
    '13': ('S_WriteFile_13_A7', 'body', ''),
    '14': (None, None, 'valide mais ignore (newserv)'),
    '16': (None, None, 'valide mais ignore (newserv)'),
    '17': ('S_ServerInitDefault_DC_PC_V3_02_17_91_9B', 'body', ''),
    '18': (None, None, 'resultat de verification: en-tete seul (flag)'),
    '19': ('S_Reconnect_19', 'body', ''),
    '1A': (None, None, 'texte libre apres l en-tete'),
    '1B': (None, None, 'valide mais ignore (newserv)'),
    '1C': (None, None, 'valide mais ignore (newserv)'),
    '1D': (None, None, 'ping: en-tete seul'),
    '1F': ('S_MenuItem_DC_V3_08_Ep3_E6', 'entries', 'meme format que 07 (newserv)'),
    '41': ('S_GuildCardSearchResult_DC_V3_41', 'body', ''),
    '44': ('S_OpenFile_DC_44_A6', 'body', ''),
    '60': (None, None, 'sous-commandes 6x apres l en-tete'),
    '64': ('S_JoinGame_DC_64', 'body', ''),
    '65': ('S_JoinLobby_DC_GC_65_67_68_Ep3_EB', 'body', 'entrees en nombre variable (flag)'),
    '66': ('S_LeaveLobby_66_69_Ep3_E9', 'body', ''),
    '67': ('S_JoinLobby_DC_GC_65_67_68_Ep3_EB', 'body', 'entrees en nombre variable (flag)'),
    '68': ('S_JoinLobby_DC_GC_65_67_68_Ep3_EB', 'body', 'entrees en nombre variable (flag)'),
    '69': ('S_LeaveLobby_66_69_Ep3_E9', 'body', ''),
    '6C': (None, None, 'sous-commandes 6x apres l en-tete'),
    '80': ('S_GenerateID_DC_PC_V3_80', 'body', ''),
    '81': ('SC_SimpleMail_DC_V3_81', 'body', ''),
    '83': ('S_LobbyListEntry_83', 'entries', ''),
    '88': ('S_ArrowUpdateEntry_88', 'entries', ''),
    '8A': (None, None, 'nom du lobby: texte libre'),
    '91': ('S_ServerInitDefault_DC_PC_V3_02_17_91_9B', 'body', ''),
    '92': (None, None, 'resultat d enregistrement: en-tete seul'),
    '95': (None, None, 'demande des donnees joueur: en-tete seul'),
    '97': (None, None, 'sauvegarde carte memoire: en-tete seul'),
    '9A': (None, None, 'resultat de verification: en-tete seul'),
    '9C': (None, None, 'resultat d enregistrement: en-tete seul'),
    'A2': ('S_QuestMenuEntry_DC_GC_A2_A4', 'entries', ''),
    'A3': (None, None, 'texte libre'),
    'A4': ('S_QuestMenuEntry_DC_GC_A2_A4', 'entries', ''),
    'A5': (None, None, 'texte libre'),
    'A6': ('S_OpenFile_DC_44_A6', 'body', ''),
    'A7': ('S_WriteFile_13_A7', 'body', ''),
    'B0': ('SC_TextHeader_01_06_11_B0_EE', 'body', ''),
    'B1': ('S_ServerTime_B1', 'body', ''),
    'B2': ('S_ExecuteCode_B2', 'body', ''),
    'C0': ('S_ChoiceSearchEntry_DC_V3_C0', 'entries', ''),
    'C4': ('S_ChoiceSearchResultEntry_DC_V3_C4', 'entries', ''),
    'C5': ('PlayerRecordsEntry_DC', 'entries', 'liste de PlayerRecordsEntry (newserv)'),
}

# Quest opcode argument decoders (qop_getargs_*), read from the decompiled DC code (docs/08-types.md):
# B = 1 byte (register number or I8), L = 4 bytes, W = 2 bytes, S = string copied to a stack buffer.
GETARGS_PROTO = {
    'qop_getargs_unnamed': [],
    'qop_getargs_B': ['u8 a1'],
    'qop_getargs_BB': ['u8 a1', 'u8 a2'],
    'qop_getargs_BL': ['u8 a1', 'u32 a2'],
    'qop_getargs_L': ['u32 a1'],
    'qop_getargs_LL': ['u32 a1', 'u32 a2'],
    'qop_getargs_LLS': ['u32 a1', 'u32 a2', 'char * str'],
    'qop_getargs_LB': ['u32 a1', 'u8 a2'],
    'qop_getargs_W': ['u16 a1'],
    'qop_getargs_BW': ['u8 a1', 'u16 a2'],
    'qop_getargs_BBW': ['u8 a1', 'u8 a2', 'u16 a3'],
    'qop_getargs_BLW': ['u8 a1', 'u32 a2', 'u16 a3'],
    'qop_getargs_WB': ['u16 a1', 'u8 * regs'],
    'qop_getargs_BW_1': ['u8 a1', 'u8 count', 'u16 * labels'],
    'qop_getargs_S': ['char * str'],
    'qop_getargs_LS': ['u32 a1', 'char * str'],
    'qop_getargs_BS': ['u8 a1', 'char * str'],
    'qop_getargs_W_1': ['u16 a1'],
    'qop_getargs_WB_1': ['u16 a1', 'u8 a2'],
}
# Letters of each decoder, to compare with newserv's argument lists (QuestScript.cc).
GETARGS_LETTERS = {
    'qop_getargs_unnamed': '', 'qop_getargs_B': 'B', 'qop_getargs_BB': 'BB', 'qop_getargs_BL': 'BL',
    'qop_getargs_L': 'L', 'qop_getargs_LL': 'LL', 'qop_getargs_LLS': 'LLS', 'qop_getargs_LB': 'LB',
    'qop_getargs_W': 'W', 'qop_getargs_BW': 'BW', 'qop_getargs_BBW': 'BBW', 'qop_getargs_BLW': 'BLW',
    'qop_getargs_WB': 'Wr', 'qop_getargs_BW_1': 'Bl', 'qop_getargs_S': 'S', 'qop_getargs_LS': 'LS',
    'qop_getargs_BS': 'BS', 'qop_getargs_W_1': 'W', 'qop_getargs_WB_1': 'WB',
}
NEWSERV_ARG_LETTER = {
    'R_REG': 'B', 'W_REG': 'B', 'I8': 'B', 'R_REG_SET_FIXED': 'B', 'W_REG_SET_FIXED': 'B',
    'R_REG32': 'L', 'W_REG32': 'L', 'R_REG32_SET_FIXED': 'L', 'W_REG32_SET_FIXED': 'L',
    'I16': 'W', 'LABEL16': 'W', 'SCRIPT16': 'W', 'DATA16': 'W', 'CSTRING_LABEL16': 'W',
    'I32': 'L', 'LABEL32': 'L', 'SCRIPT32': 'L', 'FLOAT32': 'L', 'CLIENT_ID': 'L', 'ITEM_ID': 'L',
    'FLOOR': 'L', 'CSTRING': 'S', 'LABEL16_SET': 'l', 'SCRIPT16_SET': 'l', 'R_REG_SET': 'r',
}
DCV2_QFLAGS = {'F_V0_V2', 'F_V0_V4', 'F_V05_V2', 'F_V05_V4', 'F_V1_V2', 'F_V1_V4', 'F_V2', 'F_V2_V3', 'F_V2_V4'}
# Handlers whose prototype is not the one of their decoder (checked in the DC code).
QOP_OVERRIDE = {
    # getargs_B leaves r5 = script read position (8C4EBF20 + 1); the handler saves r5 and uses its low
    # byte as a register number (8C16FF28 mov r5,r14 ... 8C16FF8C extu.b r14,r0). newserv: {regs[6], W_REG}.
    'qop_DE_item_detect_bank': (['u8 a1', 'u32 script_pos'], 'probable',
                                'r5 = position de lecture laissee par qop_getargs_B (8C16FF28)'),
}
QOP_TABLE = 0x8C3235C8   # pairs {getargs, handler}, indexed by opcode (handler read at +4 by getargs)
# Entries 0x000-0x0FF are the one-byte opcodes, entries 0x100-0x1FF the F8xx opcodes (F9xx do not exist on DC v2).

# Methods and functions with a hand-established prototype (sources in the note column).
MANUAL_SIGNATURES = [
    # address, name, signature, provenance, confidence, note
    ('8C16A5B8', 'TPlyItem_find_item_by_id', 'TItemList * TPlyItem_find_item_by_id(TPlyItem * this | u32 item_id)',
     'solo-enhancement', 'certain', 'pso-decompilation-research 4.1; parcours +0x1AC/+0x14/+0x0C/+0x20/+0xE8 verifie sur dumps'),
    ('8C1698EC', 'TItemList_get_item', 'TItem * TItemList_get_item(TItemList * this)',
     'solo-enhancement', 'certain', 'retourne *(this+0x20) (pso-decompilation-research 4.1)'),
    ('8C0E7650', 'TItemObj_use', 'void TItemObj_use(TItemObj * this | TObjPlayer * user)',
     'solo-enhancement', 'probable', 'vtable+0x78 appele avec le joueur par sub6x27'),
    ('8C0E7640', 'TItemObj_get_count', 'u32 TItemObj_get_count(TItemObj * this)',
     'solo-enhancement', 'certain', 'vtable+0x90: *(this+0x144) ^ (this+0x144); verifie sur 11 dumps'),
    ('8C0E76D4', 'TItemObj_remove_count', 'int TItemObj_remove_count(TItemObj * this | s32 n)',
     'solo-enhancement', 'probable', 'vtable+0x94 (pso-decompilation-research 4.3)'),
    ('8C0E7714', 'TItemObj_add_count', 'int TItemObj_add_count(TItemObj * this | u32 n)',
     'solo-enhancement', 'probable', 'vtable+0x98 (pso-decompilation-research 4.3)'),
    ('8C023008', 'TItem_get_count_default', 'u32 TItem_get_count_default(TItem * this)',
     'solo-enhancement', 'probable', 'vtable+0x90 par defaut des armes/armures'),
    ('8C01E920', 'TObjPlayer_ctor',
     'TObjPlayer * TObjPlayer_ctor(TObjPlayer * this | TObject * parent | u32 arg3 | u32 arg4 | void * arg5)',
     'manual', 'probable', 'appelants 8C01E790 et npc_spawn_all: alloc 0xC7C puis r4..r7 + 1 mot de pile; parent = *8C45C990'),
    ('8C023E44', 'TObjPlayer_equip_item', 'void TObjPlayer_equip_item(TObjPlayer * this | u32 arg2)',
     'solo-enhancement', 'speculative', 'pso-decompilation-research 3.2; r5 lu (role non etabli)'),
    ('8C0216F4', 'TObjPlayer_update', 'void TObjPlayer_update(TObjPlayer * this)',
     'solo-enhancement', 'probable', 'npc-revive-re'),
    ('8C021EF8', 'get_player_by_id', 'TObjPlayer * get_player_by_id(s32 client_id)',
     'solo-enhancement', 'probable', 'npc-revive-re (handler 6x33)'),
    ('8C027910', 'Player_revive', 'void Player_revive(TObjPlayer * this)',
     'solo-enhancement', 'probable', 'npc-revive-re (handler 6x31)'),
    ('8C03B930', 'Player_create_revivable_effect', 'void Player_create_revivable_effect(TObjPlayer * this)',
     'solo-enhancement', 'probable', 'npc-revive-re'),
    ('8C1EF868', 'send_6x4E_player_revivable', 'void send_6x4E_player_revivable(TObjPlayer * this)',
     'solo-enhancement', 'probable', 'npc-revive-re'),
    ('8C1EF9DC', 'Player_state_enter_dead_A', 'void Player_state_enter_dead_A(TObjPlayer * this)',
     'solo-enhancement', 'speculative', 'npc-revive-re'),
    ('8C1F12BC', 'Player_state_enter_dead_B', 'void Player_state_enter_dead_B(TObjPlayer * this)',
     'solo-enhancement', 'speculative', 'npc-revive-re'),
    ('8C029528', 'LocalPlayer_death_update', 'void LocalPlayer_death_update(TObjPlayer * this)',
     'solo-enhancement', 'speculative', 'npc-revive-re'),
    ('8C0D8FA4', 'TLockOnCursor_ctor', 'TLockOnCursor * TLockOnCursor_ctor(TLockOnCursor * this | u32 arg2 | u32 arg3)',
     'solo-enhancement', 'speculative', 'npc-revive-re; r5 et r6 lus (role non etabli)'),
    ('8C0D91E8', 'TLockOnCursor_dtor', 'void TLockOnCursor_dtor(TLockOnCursor * this | u32 flags)',
     'solo-enhancement', 'speculative', 'npc-revive-re; r5 lu (probablement le drapeau de liberation du destructeur)'),
    ('8C0D9330', 'TLockOnCursor_run_task', 'void TLockOnCursor_run_task(TLockOnCursor * this)',
     'solo-enhancement', 'probable', 'slot 1 de la vtable TObject (pso-gc run_task)'),
    ('8C0D93F8', 'TLockOnCursor_render', 'void TLockOnCursor_render(TLockOnCursor * this)',
     'solo-enhancement', 'probable', 'slot 2 de la vtable TObject (pso-gc render)'),
    ('8C1ED474', 'send_6x33_revive_player', 'void send_6x33_revive_player(u32 client_id | u32 target_client_id)',
     'solo-enhancement', 'speculative', 'npc-revive-re: construit 6x33 {client_id | client_id2}'),
    # Phase 137 (docs/241-sdksrc-3-lot4.md): rend un flottant en fr0, que infer_signatures ne voit pas (void).
    ('8C34F32C', 'mwPlyGetDispZ', 'f32 mwPlyGetDispZ(void * sfd)',
     'manual', 'certain', 'mov #124 r0; rts; fmov @(r0 r4) fr0: rend en fr0 le flottant +0x7C que mwPlySetDispZ '
     '8C34F332 ecrit depuis fr4; @addr 8C34F32C de tests/mwshc/sdksrc/mwsfd.c (float mwPlyGetDispZ(MWSFD *sfd); '
     'proof_signatures ne lit pas les .c SHC)'),
    # Phase 137 (integration, docs/241): memes fonctions a retour flottant en fr0 (P8.3201).
    ('8C35CEA6', 'ADXAMP_GetFrmLen', 'f32 ADXAMP_GetFrmLen(void * arg1)',
     'manual', 'certain', 'mov #36 r0; rts; fmov.s @(r0 r4) fr0: rend en fr0 le flottant +0x24'),
    ('8C35CEB2', 'ADXAMP_GetFrmPrd', 'f32 ADXAMP_GetFrmPrd(void * arg1)',
     'manual', 'certain', 'mov #40 r0; rts; fmov.s @(r0 r4) fr0: rend en fr0 le flottant +0x28'),
    ('8C239F2A', 'wave_difftime', 'f32 wave_difftime(u32 arg1 | u32 arg2)',
     'manual', 'probable', 'rts; fmov fr4 fr0 en fin: rend en fr0 un flottant calcule; arguments repris de l analyse'),
]

SIG_HEADER = 'address,name,signature,provenance,confidence,note'


C_IDENT = re.compile(r'[A-Za-z_]\w*')
SIG_NAME = re.compile(r'^(.*?)\b(\w+)(\s*\(.*\))\s*$')


def current_names():
    """address -> name the function will carry when ApplyTypes runs.

    Other tools rename functions between two passes (name_functions.py -> function-names.csv,
    applied by ApplyFunctionNames before ApplyTypes). The name of functions.csv (export of the
    previous pass) is the base; an entry of function-names.csv (this pass) replaces it unless the
    function's name is USER_DEFINED or IMPORTED (ApplyFunctionNames never renames those)."""
    names, source = {}, {}
    with open(os.path.join(ROOT, 'symbols', 'functions.csv')) as f:
        for r in csv.DictReader(f):
            a = int(r['address'], 16)
            names[a], source[a] = r['name'], r['source']
    fn = os.path.join(ROOT, 'symbols', 'function-names.csv')
    if os.path.exists(fn):
        with open(fn) as f:
            for r in csv.DictReader(f):
                a = int(r['address'], 16)
                if a in names and source[a] not in ('USER_DEFINED', 'IMPORTED'):
                    names[a] = r['name']
    return names


SDK_QUAL = re.compile(r'^r\d+\.\w+\.a\.(\w+)$')


def sdk_c_name(name):
    """Phase 16 (docs/72-signatures-3.md R5): C identifier of a library function named
    `rNN.<lib>.a._<symbol>`: the symbol without its leading underscore, a C++ decoration `__F...`
    dropped (same rule as c_name() of tools/signatures/synth.py). Only the prototype carries it:
    ApplyTypes.java never renames an `analysis` row."""
    m = SDK_QUAL.match(name) if name else None
    if not m:
        return name
    n = m.group(1)
    mm = re.fullmatch(r'(_\w+?)__F\w*', n)
    if mm:
        n = mm.group(1)
    return n[1:] if n.startswith('_') and len(n) > 1 else n


def analysis_signatures(taken):
    """Rows of symbols/analysis-signatures.csv (phase 7), keyed by address.

    Robust to renames: the name column and the name inside the prototype are replaced by the
    current name of the function at that address (current_names); a row whose address is no longer
    a function, or whose current name is not a C identifier, is dropped. A signature already
    produced above (newserv / manual / solo-enhancement) is never overwritten."""
    path = os.path.join(ROOT, 'symbols', 'analysis-signatures.csv')
    if not os.path.exists(path):
        return []
    names = current_names()
    out, dropped, kept_existing, renamed = [], 0, 0, 0
    with open(path) as f:
        for r in csv.DictReader(f):
            a = int(r['address'], 16)
            addr = '%08X' % a
            if addr in taken:
                kept_existing += 1
                continue
            name = sdk_c_name(names.get(a))
            m = SIG_NAME.match(r['signature'])
            if name is None or not C_IDENT.fullmatch(name) or m is None:
                dropped += 1
                continue
            if name != r['name']:
                renamed += 1
            sig = m.group(1) + name + m.group(3)
            out.append((addr, name, sig, r['provenance'], r['confidence'], r['note']))
    print('analysis-signatures.csv: %d retenues, %d deja signees (newserv/manual), %d ecartees '
          '(adresse ou nom), %d noms mis a jour' % (len(out), kept_existing, dropped, renamed))
    return out


def known_type_names():
    """Type names of the headers that check_types.py and ApplyTypes.java parse (their vocabulary).
    data.h is left out: ApplyDataTables.java parses it after ApplyTypes.java, so a signature naming
    one of its types (CreationEntry, phase 17) would not resolve (docs/77)."""
    known = {'void', 'char', 'int', 'u8', 's8', 'u16', 's16', 'u32', 's32', 'f32', 'f64', 'u64', 's64'}
    for fn in ('base.h', 'objects.h', 'classes.h', 'commands.h', 'globals.h', 'sdk.h'):
        if os.path.exists(os.path.join(ROOT, 'symbols', 'types', fn)):
            text = open(os.path.join(ROOT, 'symbols', 'types', fn)).read()
            known |= set(re.findall(r'typedef\s+(?:struct|union|enum)\s+\w+\s+(\w+)\s*;', text))
            known |= set(re.findall(r'^\}\s*(\w+)\s*;', text, flags=re.M))
            known |= set(re.findall(r'^typedef\s+[\w\s\*]+?\b(\w+)\s*;', text, flags=re.M))
    return known


def _params(sig):
    """'ret name(a | b)' -> (ret, [param texts]) or None."""
    m = SIG_NAME.match(sig)
    if m is None:
        return None
    inner = m.group(3).strip()[1:-1].strip()
    return m.group(1).strip(), ([] if inner in ('', 'void') else [p.strip() for p in inner.split(' | ')])


def _ptype(p):
    m = re.match(r'^(.*?)(\w+)$', p)
    return (m.group(1).strip(), m.group(2)) if m else (p, '')


def _is_ptr(t):
    return t.endswith('*')


NARROW_TYPES = ('s8', 'u8', 's16', 'u16', 'char')
_FLOW = {}


def flow_reads():
    """{address: (int registers read, float registers read, stack words read)} of the callee
    itself, from build/signatures/flow.pkl (written by tools/infer_signatures.py, which runs just
    before this tool in tools/rebuild.sh); {} when absent."""
    if 'reads' in _FLOW:
        return _FLOW['reads']
    out = {}
    path = os.path.join(os.environ.get('SIG_BUILD') or os.path.join(ROOT, 'build', 'signatures'), 'flow.pkl')   # phase 22: SIG_BUILD (docs/90)
    if os.path.exists(path):
        import pickle
        sys.path.insert(0, os.path.join(ROOT, 'tools', 'signatures'))
        try:
            _params, infos = pickle.load(open(path, 'rb'))
            _FLOW['infos'] = infos
            for a, fi in infos.items():
                out[a] = (max(fi.iread) - 3 if fi.iread else 0, max(fi.fread) - 3 if fi.fread else 0,
                          max(fi.stack) // 4 + 1 if fi.stack else 0)
        except Exception:
            out = {}
    _FLOW['reads'] = out
    return out


_SLOTS = {}
_HIER = {}


def strict_descendant(sub, sup):
    """True when class `sub` derives (strictly) from class `sup` in symbols/class-hierarchy.csv
    (parents through parent_vtable)."""
    if 'p' not in _HIER:
        vt_cls, rows = {}, []
        with open(os.path.join(ROOT, 'symbols', 'class-hierarchy.csv')) as f:
            for r in csv.DictReader(f):
                vt_cls[r['vtable']] = r['class']
                rows.append(r)
        par = {}
        for r in rows:
            pc = vt_cls.get(r['parent_vtable'] or '')
            if r['class'] and pc and pc != r['class']:
                par.setdefault(r['class'], pc)
        _HIER['p'] = par
    par = _HIER['p']
    seen = set()
    c = par.get(sub)
    while c and c not in seen:
        if c == sup:
            return True
        seen.add(c)
        c = par.get(c)
    return False


def _more_derived(t, ot):
    """Phase 16 (docs/72 §5): `t` (proof) when both are single pointers to classes and the
    proof's class derives from the existing one (TObjControl * over TObject *)."""
    if t.count('*') != 1 or ot.count('*') != 1:
        return False
    return strict_descendant(t.replace('*', '').strip(), ot.replace('*', '').strip())


def vtable_slot_targets():
    """Addresses held by a slot of a vtable of symbols/vtables.csv (read on the image)."""
    if 'v' not in _SLOTS:
        rom = open(os.path.join(ROOT, 'build', 'baserom.bin'), 'rb').read()
        out = set()
        with open(os.path.join(ROOT, 'symbols', 'vtables.csv')) as f:
            for r in csv.DictReader(f):
                v = int(r['vtable'], 16) - 0x8C000000
                for i in range(int(r['n_methods'])):
                    o = v + 8 + 4 * i
                    if 0 <= o <= len(rom) - 4:
                        out.add(struct.unpack_from('<I', rom, o)[0])
        _SLOTS['v'] = out
    return _SLOTS['v']


def proof_signatures(rows, known):
    """Merge symbols/proof-signatures.csv (phase 10 US4, docs/43-proof-feedback.md) over `rows`.

    A byte-identical recompilation is the strongest source (FR-003): for a proved definition
    (`def`), its arity, the types of the parameters it reads and its return type replace the
    existing signature, whatever its provenance. Pointer types are kept from the existing signature
    when it has a pointer at the same place (typed by vtable, newserv or the call graph); otherwise
    the proof's type when symbols/types/ knows it, else `void *`. An unread parameter keeps the
    existing type. A trivial definition (empty body, `return k;`) proves nothing on its parameters:
    it only signs a function without signature, and only when it is a method or declares
    parameters. A declaration tied by @sym (`decl`, call site proved) only replaces an `analysis`
    signature (lower bound: the existing extra parameters and a non-void return are kept); it never
    signs an unsigned function (its arity may be too small). Variadic prototypes are left to
    variadic_signatures() (phase 13, docs/60-varargs.md).
    Names: the current name of the function at that address (export independent input)."""
    path = os.path.join(ROOT, 'symbols', 'proof-signatures.csv')
    if not os.path.exists(path):
        return rows, {}
    names = current_names()
    by_addr = {r[0]: i for i, r in enumerate(rows)}
    st = {}

    def count(k):
        st[k] = st.get(k, 0) + 1

    for r in csv.DictReader(open(path)):
        addr = r['address']
        a = int(addr, 16)
        flags = [x.strip() for x in r['note'].split(';')]
        kind, used_txt, trivial = flags[0], flags[1][4:], 'triviale' in flags
        used = set() if used_txt == '-' else {int(x) for x in used_txt.split('/')}
        name = names.get(a)
        if name is None or not C_IDENT.fullmatch(name):
            count('ecartee: pas de fonction a cette adresse')
            continue
        pp = _params(r['signature'])
        if pp is None:
            count('ecartee: illisible')
            continue
        if any(p == '...' for p in pp[1]):
            count('variadique: fusionnee par variadic_signatures (docs/60)')
            continue
        pret, pparams = pp
        old = rows[by_addr[addr]] if addr in by_addr else None
        hdr_agree = False
        if old is not None and kind == 'decl' and old[3] != 'analysis':
            count('decl: signature newserv/manuelle conservee')
            continue
        if kind == 'decl' and old is None:
            # the declared arity is a lower bound only (arguments already in place produce no
            # code: TItemShootParticle_create is declared with 1 parameter and reads r4..r6): the
            # declaration signs the function only when the callee reads no more registers / stack
            # words than declared (data flow of infer_signatures.py, build/signatures/flow.pkl)
            if 0x8C34D000 <= a < 0x8C420000:
                # SDK (Hitachi SHC, docs/45 P1.1): its prototypes come from the SDK headers applied
                # by DreamcastRE; a proof only declares what it needs of them. Phase 29 (docs/119
                # W6): unless the Katana header (symbols/sdk-prototypes.csv) declares the same
                # integer and float arity: two independent sources (the proved call site and the
                # library's header) agree, the flow (often blocked there by fschg) is not needed
                sys.path.insert(0, os.path.join(ROOT, 'tools', 'signatures'))
                import katana_headers
                h = katana_headers.lookup(a)
                hn = (sum(1 for t, pe, n_ in h[2] if t not in ('f32', 'f64')),
                      sum(1 for t, pe, n_ in h[2] if t in ('f32', 'f64'))) if h else None
                dn = (sum(1 for p in pparams if _ptype(p)[0] not in ('f32', 'f64')),
                      sum(1 for p in pparams if _ptype(p)[0] in ('f32', 'f64')))
                if hn != dn or 'f64' in [t for t, pe, n_ in h[2]] or dn[0] > 4:
                    count('decl: fonction du SDK sans signature existante, ignoree')
                    continue
                hdr_agree = True
                count('decl: fonction du SDK, arite de l en-tete Katana identique (docs/119 W6)')
            reads = flow_reads().get(a) if not hdr_agree else (0, 0, 0)
            ni_decl = sum(1 for p in pparams if _ptype(p)[0] not in ('f32', 'f64'))
            nf_decl = len(pparams) - ni_decl
            if reads is None:
                count('decl: pas de signature existante ni de flot, ignoree')
                continue
            ni_read, nf_read, nstack = reads
            if ni_read > min(ni_decl, 4) or nf_read > nf_decl or nstack > max(0, ni_decl - 4):
                count('decl: arite declaree < registres lus par l appele, ignoree')
                continue
        if trivial:
            if old is not None:
                count('triviale: signature existante conservee')
                continue
            if 'this' not in r['signature'] and not pparams:
                count('triviale: famille sans parametre, non signee')
                continue
        op = _params(old[2]) if old is not None else None
        oparams = op[1] if op else []

        def same_kind(lst, idx_kind, want_float):
            out = [p for p in lst if (_ptype(p)[0] == 'f32') == want_float]
            return out[idx_kind] if idx_kind < len(out) else None

        newp = []
        ni = nf = 0
        for k, p in enumerate(pparams, 1):
            t, pname = _ptype(p)
            isf = t in ('f32', 'f64')
            o = same_kind(oparams, nf if isf else ni, isf)
            if isf:
                nf += 1
            else:
                ni += 1
            ot = _ptype(o)[0] if o else None
            if _is_ptr(t) and ot in NARROW_TYPES:
                # a pointer is never extended: the existing narrow type was read in the code
                # (callee extension, docs/45 P2.4); a proof that only passes the value on may declare
                # it `void *` (unit_8C1A7764.cpp: p passed to char_class_sanitize, exts.b r4)
                t = ot
            elif _is_ptr(t):
                base = t.replace('*', '').strip()
                if kind == 'def' and pname == 'this' and k == 1 and base in known and t.count('*') == 1:
                    # phase 24: the class of a proved method is its `this`, whatever the flow
                    # guessed from field offsets (8C0F38B4: TObjEneDD_Damage, not TAdDialing)
                    pass
                elif ot and _is_ptr(ot) and ot != 'void *' and not (base in known and _more_derived(t, ot)):
                    t = ot
                elif base not in known:
                    t = ot if ot and _is_ptr(ot) else 'void ' + '*' * t.count('*')
            elif kind == 'decl' and t in NARROW_TYPES and ot in NARROW_TYPES and not (
                    not isf and old is not None and 'r%d %s: tous les appelants passent' % (3 + ni, ot) in old[5]):
                # (phase 17, docs/77 R11: a width read at the call sites says nothing of the sign;
                # the declaration's sign is kept then)
                # a declaration does not prove the signedness of a narrow argument (the call site
                # extends only to widen, docs/45 P2.4): the narrow type read in the callee wins
                # (get_entity_by_id 8C0540E0: `short` in TItemEffFlame.cpp, `unsigned short` proved
                # by TTecJelin.cpp under r3ide, docs/45 §9 case 6; phase 12, docs/56)
                t = ot
            elif (ot == 'void *' and k in used and not isf and t in ('int', 's32', 'u32') and old is not None
                  and old[3] == 'analysis' and any(
                      ('r%d void *: %s' % (3 + ni, w)) in old[5]
                      for w in ('seulement transmis', 'dernier parametre seulement transmis',
                                'lu sans usage qui le type', 'transmis dans un autre registre'))):
                # phase 20 (docs/90 R18): a `void *` the analysis gives by default to a parameter it
                # only sees relayed (docs/72 R3) is not read in the code: the proof's integer stays
                # (TItemEffFlame_create_timed 8C1C5F98 `int bone`); phase 22 (docs/99 R24): same for
                # a parameter read without a typing use (copy, addition, equality test); phase 23
                # (docs/103 R29): a parameter passed on in another argument register
                pass
            elif ot and (k not in used or (t == 'int' and (_is_ptr(ot) or ot in ('s32', 'u32')))):
                # unread parameter, or a 32-bit `long` of the proof where the existing signature has
                # a pointer or a signedness read in the code (the bytes do not tell a pointer from a
                # 32-bit integer, and a `long` of the proof is often written without checking it)
                t = ot
            if o and _ptype(o)[1] == 'this':
                pname = 'this'
            newp.append('%s %s' % (t, pname))
        this_unread = kind == 'def' and 'this-non-lu' in flags and len(pparams) == 1
        if this_unread and (old is None or old[3] == 'analysis'):
            # a non-virtual method that reads neither `this` nor a member compiles like a free
            # function without parameter (docs/45 P2.9): the lone `this` is not proved, the bytes
            # read nothing (local_player_get_meseta 8C1BD5A4, docs/49 contradiction 5, docs/56)
            newp = []
        decl_this_unread = False
        if (kind == 'decl' and len(pparams) == 1 and _ptype(pparams[0])[1] == 'this'
                and (old is None or old[3] == 'analysis') and not oparams
                and flow_reads().get(a) == (0, 0, 0) and a not in vtable_slot_targets()):
            # a member declaration whose callee reads no register and no stack word (data flow) and
            # fills no vtable slot: `this` is a convention of the proof's class, not a parameter
            # (weapon_draw_push_render_state 8C075040: declared member in item_weapon.h, called
            # without `this` by slot 57 of TItemWpnRabbitCane; docs/57 §7, phase 15, docs/69)
            newp = []
            decl_this_unread = True
        if kind == 'decl':
            # a call site proves a lower bound only: an argument already in its register (this in
            # r4 passed on) produces no code, so the existing extra parameters are kept
            oi = [p for p in oparams if _ptype(p)[0] not in ('f32', 'f64')]
            of = [p for p in oparams if _ptype(p)[0] in ('f32', 'f64')]
            newp += oi[ni:] + of[nf:]
        oret = op[0] if op else None
        if kind == 'decl' and pret == 'void' and oret and oret != 'void':
            pret = oret          # the caller ignores r0: the return type is not proved
        def_ret_used = False
        if kind == 'def' and pret == 'void' and oret and oret != 'void' and old is not None and \
                old[3] == 'analysis' and re.search(r'retour [^:]+: f?r0 [^;]* par [1-9]\d*/\d+ appelants', old[5]):
            # phase 24 (docs/107 V8): a `void` definition that leaves r0 / fr0 as its last call set it
            # compiles like `return g();`; the callers read that value (data flow): the return of the
            # analysis is kept (vec3_normalize_safe 8C04209C: fr0 of njUnitVector, read by 26 callers)
            pret = oret
            def_ret_used = True
        if oret and (_is_ptr(oret) or oret in ('s32', 'u32')) and pret == 'int':
            pret = oret
        if _is_ptr(pret):
            base = pret.replace('*', '').strip()
            if oret and _is_ptr(oret) and oret != 'void *' and not (base in known and _more_derived(pret, oret)):
                pret = oret
            elif base not in known:
                pret = oret if oret and _is_ptr(oret) else 'void *'
        sig = '%s%s%s(%s)' % (pret, ' ' if not pret.endswith('*') else ' ', name,
                              ' | '.join(newp) if newp else 'void')
        conf = 'certain' if kind == 'def' and not trivial and not def_ret_used else 'probable'
        note = 'preuve mwshc %s (%s)' % (flags[3] if trivial else flags[2], kind)
        if trivial:
            note += '; corps vide ou constant: arite non prouvee (docs/45 P2.12)'
        if this_unread and not newp:
            note += '; methode dont this n est pas lu: forme libre (docs/45 P2.9)'
            count('def: this non lu retire')
        if hdr_agree:
            note += '; fonction du SDK: arite de l en-tete Katana identique a celle du site d appel prouve (docs/119 W6)'
        if decl_this_unread:
            note += '; this declare non lu par l appele (flot: aucun registre lu): forme libre (docs/45 P2.9)'
            count('decl: this non lu retire')
        if def_ret_used:
            note += '; retour void de la definition non prouve: valeur laissee par le dernier appel et lue par les appelants (docs/107 V8)'
            count('def: retour void remplace par la valeur lue par les appelants')
        if old is not None:
            if old[2] == sig:
                count('%s: identique a la signature %s' % (kind, old[3]))
            else:
                count('%s: remplace une signature %s' % (kind, old[3]))
            note += '; avant: %s [%s]' % (old[2].replace(old[1], 'f', 1), old[3])
            rows[by_addr[addr]] = (addr, name, sig, 'proof', conf, note)
        else:
            count('%s: nouvelle signature' % kind)
            rows.append((addr, name, sig, 'proof', conf, note))
            by_addr[addr] = len(rows) - 1
    for k in sorted(st):
        print('proof-signatures.csv: %-50s %d' % (k, st[k]))
    return rows, st


# ------------------------------------------------------------------ variadic functions (phase 13)
# docs/60-varargs.md, docs/45 P2.2 / P2.11. CodeWarrior passes the LAST named parameter of a
# variadic function on the stack, like the variable arguments: njPrint(int loc, char *fmt, ...)
# reads loc in r4 and fmt at @r15 on entry. Three sources, by decreasing strength:
#   A. a `...` prototype of a byte-identical recompilation (symbols/proof-signatures.csv);
#   B. va_start in the body: `mov r15,rA` (or `add r15,rA`), `mov #3,rB`, `tst rA,rB ; bt` in the
#      first instructions (alignment test of the address of the first variable argument, as in
#      njPrint 8C399EC8 and sprintf 8C12B41A); the registers read come from the data flow;
#   C. an empty body (`rts ; nop`, debug stubs) whose every call site pushes at least one word and
#      leaves a string pointer on top of the stack (the format, last named parameter).
# Call sites are read in the image (literal + jsr), never through names.
VA_SCAN = 24          # instructions examined at the entry for va_start
VA_BACK = 10          # instructions examined before a jsr
VA_CODE_END = 0x8C420000   # call sites: game code and SDK (the literal index covers both)


def _va_regs_written(op):
    """Destination register of the SH-4 forms that write Rn (n field), else None."""
    hi = op >> 12
    n = (op >> 8) & 0xF
    if hi in (0x5, 0x6, 0x7, 0x9, 0xD, 0xE):
        return n
    if hi == 0x3 and (op & 0xF) not in (0x0, 0x2, 0x3, 0x6, 0x7):    # not cmp/xx
        return n
    if hi == 0x0 and (op & 0xF) in (0x2, 0x9, 0xA, 0xC, 0xD, 0xE):
        return n
    if hi == 0x4 and (op & 0xFF) in (0x00, 0x01, 0x04, 0x05, 0x08, 0x09, 0x18, 0x19, 0x28, 0x29,
                                     0x20, 0x21, 0x24, 0x25):
        return n
    return None


def _va_value(img, pc, reg, lo):
    """Value of `reg` just before `pc` when it is built by mov.l literal (+ add #k / add rM with a
    constant rM) in the few previous instructions; None otherwise."""
    acc = 0
    q = pc - 2
    while q >= lo and q >= pc - 2 * VA_BACK:
        op = img.u16(q)
        n = (op >> 8) & 0xF
        if op >> 12 == 0xD and n == reg:
            return (img.u32((q & ~3) + 4 + (op & 0xFF) * 4) + acc) & 0xFFFFFFFF
        if op >> 12 == 0x7 and n == reg:
            acc += (op & 0xFF) - (0x100 if op & 0x80 else 0)
        elif op & 0xF00F == 0x300C and n == reg and (op >> 4) & 0xF not in (reg, 15):   # add rM,rN
            rm = _va_value(img, q, (op >> 4) & 0xF, lo)
            if rm is None:
                return None
            acc += rm
        elif _va_regs_written(op) == reg:
            if op >> 12 == 0x9 and reg == 0:                 # mov.w literal into r0
                v = img.u16(q + 4 + (op & 0xFF) * 2)
                return ((v - 0x10000 if v & 0x8000 else v) + acc) & 0xFFFFFFFF
            if op >> 12 == 0xE:                              # mov #imm,rN
                v = op & 0xFF
                return ((v - 0x100 if v & 0x80 else v) + acc) & 0xFFFFFFFF
            return None
        q -= 2
    return None


def _va_is_string(img, a):
    """A NUL-terminated printable string (tabs and line feeds allowed: formats end with \\n)."""
    o = a - BASE
    if not (0x26C140 <= o < len(img.rom)):
        return False
    end = img.rom.find(b'\0', o, o + 256)
    return end > o and all(0x20 <= c < 0x7F or c in (9, 10, 13) for c in img.rom[o:end])


def _va_call_sites(img, target):
    """[(jsr pc, stack words released after the call, value of the last word pushed or None)]."""
    out = []
    for lp in img.literal_refs(target, hi=VA_CODE_END):
        op = img.u16(lp)
        reg = (op >> 8) & 0xF
        pc = lp + 2
        jsr = None
        for _ in range(VA_BACK):
            o = img.u16(pc)
            if o == 0x400B | (reg << 8):
                jsr = pc
                break
            if _va_regs_written(o) == reg or o >> 12 in (0x8, 0xA, 0xB) or o in (0x000B, 0x002B):
                break
            pc += 2
        if jsr is None:
            continue
        nxt = img.u16(jsr + 4)
        words = 0
        if nxt & 0xFF00 == 0x7F00 and not nxt & 0x80:
            words = (nxt & 0xFF) // 4
        elif nxt >> 12 == 0xA and img.u16(jsr + 6) & 0xFF00 == 0x7F00 and not img.u16(jsr + 6) & 0x80:
            words = (img.u16(jsr + 6) & 0xFF) // 4          # add in the delay slot of a bra
        top = None
        for q in [jsr + 2] + [jsr - 2 * k for k in range(1, VA_BACK + 1)]:
            o = img.u16(q)
            if o & 0xFF0F == 0x2F06:                         # mov.l rM,@-r15
                words = max(words, 1)    # the release may come later (SHC: one add for two calls)
                top = _va_value(img, q, (o >> 4) & 0xF, lp - 2 * VA_BACK)
                break
            if q < jsr and (o & 0xF0FF in (0x400B, 0x402B) or o >> 12 in (0xA, 0xB) or o >> 8 in (0x89, 0x8B, 0x8D, 0x8F)
                            or o in (0x000B, 0x002B)):
                break                                        # previous call or branch: not this call
        out.append((jsr, words, top))
    return out


def _va_reg_type(img, sites, reg):
    """Type of a named register parameter without existing signature: `int` when every value
    found at the call sites (literal or `mov #imm`, delay slot included) is a constant that is
    not an address, else `void *` (a buffer or a string computed by the caller)."""
    vals = [_va_value(img, jsr + 4, reg, jsr - 2 * VA_BACK) for jsr, _w, _t in sites]
    vals = [v for v in vals if v is not None]
    return 'int' if vals and all(not (0x8C000000 <= v < 0x8D000000) for v in vals) else 'void *'


def _va_start_at(img, a):
    """Address of the va_start alignment test (`tst rA,rB ; bt` with rB = 3 and rA = r15 + k,
    built by `mov r15,rA` or `add r15,rA` then `add #k,rA`), or None."""
    from_sp, threes = set(), set()
    for i in range(min(VA_SCAN, max(img.size_of(a), 2) // 2)):
        pc = a + 2 * i
        op = img.u16(pc)
        if op in (0x000B, 0x002B):
            return None
        n, m = (op >> 8) & 0xF, (op >> 4) & 0xF
        if op & 0xF00F == 0x2008:                                           # tst rM,rN
            if ((n in threes and m in from_sp) or (m in threes and n in from_sp)) \
                    and img.u16(pc + 2) >> 8 == 0x89:
                return pc
            continue
        if (op & 0xF00F == 0x6003 or op & 0xF00F == 0x300C) and m == 15:   # mov r15,rN / add r15,rN
            from_sp.add(n)
            threes.discard(n)
            continue
        if op >> 12 == 0xE and op & 0xFF == 3:                              # mov #3,rN
            threes.add(n)
            from_sp.discard(n)
            continue
        w = _va_regs_written(op)
        if w is not None and op >> 12 != 0x7:                               # add #k keeps r15 + k
            from_sp.discard(w)
            threes.discard(w)
    return None


def _va_c_name(name):
    """C identifier for the signature: the label of a library symbol `lib.a._name` keeps its last
    component (ApplyTypes never renames an IMPORTED / USER_DEFINED function anyway)."""
    if C_IDENT.fullmatch(name):
        return name
    last = name.rsplit('.', 1)[-1]
    return last if C_IDENT.fullmatch(last) else None


def variadic_signatures(rows):
    """Merge the variadic prototypes (sources A, B, C above) into `rows`; a variadic prototype
    replaces the existing signature of its address (whose arity cannot be right: it misses the
    named parameter passed on the stack). Returns the new rows."""
    try:
        from sh4feat import Image
    except ImportError:
        return rows
    img = Image()
    names = current_names()
    by_addr = {r[0]: i for i, r in enumerate(rows)}
    flow = flow_reads()
    infos = _FLOW.get('infos', {})
    st = {}

    def count(k):
        st[k] = st.get(k, 0) + 1

    def evidence(a):
        sites = _va_call_sites(img, a)
        stacked = [s for s in sites if s[1] > 0]
        fmt = [s for s in stacked if s[2] is not None and _va_is_string(img, s[2])]
        return sites, stacked, fmt

    def put(a, ret, params, prov, conf, note):
        addr = '%08X' % a
        name = _va_c_name(names[a])
        sig = '%s%s%s(%s)' % (ret, '' if ret.endswith('*') else ' ', name, ' | '.join(params + ['...']))
        if addr in by_addr:
            old = rows[by_addr[addr]]
            if old[2] == sig:
                count('identique a la signature %s' % old[3])
            else:
                note += '; avant: %s [%s]' % (old[2].replace(old[1], 'f', 1), old[3])
                count('remplace une signature %s' % old[3])
            rows[by_addr[addr]] = (addr, name, sig, prov, conf, note)
        else:
            rows.append((addr, name, sig, prov, conf, note))
            by_addr[addr] = len(rows) - 1
            count('nouvelle signature (%s)' % prov)

    def site_note(sites, stacked, fmt):
        return '%d appels; %d empilent des arguments; %d avec une chaine en tete de pile' % (
            len(sites), len(stacked), len(fmt))

    done = set()
    # A. recompilations
    path = os.path.join(ROOT, 'symbols', 'proof-signatures.csv')
    if os.path.exists(path):
        for r in csv.DictReader(open(path)):
            pp = _params(r['signature'])
            if pp is None or not pp[1] or pp[1][-1] != '...':
                continue
            a = int(r['address'], 16)
            if a not in names or not _va_c_name(names[a]):
                count('A: pas de fonction a cette adresse')
                continue
            named = pp[1][:-1]
            if not named:
                count('A: aucun parametre nomme, ignoree')
                continue
            flags = [x.strip() for x in r['note'].split(';')]
            kind = flags[0]
            sites, stacked, fmt = evidence(a)
            put(a, pp[0], named, 'proof', 'certain' if kind == 'def' else 'probable',
                'preuve mwshc %s (%s); variadique: dernier parametre nomme sur la pile (docs/45 P2.2); %s'
                % (flags[2], kind, site_note(sites, stacked, fmt)))
            done.add(a)
            count('A: preuve mwshc')
    # B. va_start in the body
    for a in sorted(img.funcs):
        if a in done or a not in names or not _va_c_name(names[a]):
            continue
        t = _va_start_at(img, a)
        if t is None:
            continue
        if a not in flow:
            count('B: va_start sans flot de donnees (build/signatures/flow.pkl), ignoree')
            continue
        nreg = flow[a][0]
        sites, stacked, fmt = evidence(a)
        old = rows[by_addr['%08X' % a]] if '%08X' % a in by_addr else None
        op = _params(old[2]) if old else None
        oparams = [p for p in (op[1] if op else []) if p != '...']
        params = [oparams[k] if k < len(oparams) and _ptype(oparams[k])[0] not in ('f32', 'f64')
                  else '%s arg%d' % (_va_reg_type(img, sites, 4 + k), k + 1) for k in range(nreg)]
        params.append('char * fmt' if stacked and len(fmt) * 2 > len(stacked) else 'int arg%d' % (nreg + 1))
        ret = op[0] if op else 'void'
        if not op:
            # returned value: r0 at every rts is the result of a callee that itself sets r0
            origins = getattr(infos.get(a), 'rts_r0', set())
            callees = {o[1] for org in origins for o in org if isinstance(o, tuple) and o[0] == 'C'}
            if origins and all(org and all(isinstance(o, tuple) and o[0] == 'C' for o in org) for org in origins) \
                    and all(c in infos and infos[c].rts_r0 and all('U' not in org for org in infos[c].rts_r0)
                            for c in callees):
                ret = 'int'
        put(a, ret, params, 'analysis', 'probable',
            'variadique: va_start en %08X (mov #3/tst sur r15+k); %d registre(s) lu(s); dernier parametre '
            'nomme sur la pile (docs/45 P2.2); %s' % (t, nreg, site_note(sites, stacked, fmt)))
        done.add(a)
        count('B: va_start')
    # C. empty bodies called with a format on top of the stack
    for a in sorted(img.funcs):
        if a in done or a not in names or not _va_c_name(names[a]):
            continue
        if not (0x8C010000 <= a < 0x8C26C140) or img.u16(a) != 0x000B or img.u16(a + 2) != 0x0009:
            continue
        sites, stacked, fmt = evidence(a)
        if not sites or len(stacked) < len(sites) or len(fmt) < len(sites):
            if stacked:
                count('C: corps vide, appels sans format en tete de pile partout, ignoree')
            continue
        old = rows[by_addr['%08X' % a]] if '%08X' % a in by_addr else None
        put(a, 'void', ['char * fmt'], 'analysis', 'probable',
            'variadique: corps vide; %s (docs/45 P2.2)' % site_note(sites, stacked, fmt))
        done.add(a)
        count('C: corps vide, format en tete de pile')
    for k in sorted(st):
        print('variadiques: %-55s %d' % (k, st[k]))
    print('variadiques: %d fonctions' % len(done))
    return rows


def load_labels(path):
    out = {}
    for line in open(path, encoding='utf-8'):
        line = line.split('#', 1)[0].strip()
        if not line:
            continue
        parts = line.split()
        out[parts[1]] = int(parts[0], 16)
    return out


def name_tags(name):
    """Split a newserv struct name: return (version tags, numbers) e.g. G_SendGuildCard_DC_6x06."""
    toks = name.split('_')[1:]
    tags = [t for t in toks if t in VERSION_TAGS]
    subs = [t[2:] for t in toks if re.fullmatch(r'6x[0-9A-F]{2}', t)]
    return tags, subs


def applies_to_dcv2(tags):
    if not tags:
        return True
    return any(t in DCV2_TAGS for t in tags)


class Generator:
    def __init__(self, newserv):
        self.newserv = newserv
        self.reg = Registry()
        for f in NEWSERV_FILES:
            self.reg.parse_file(os.path.join(newserv, 'src', f), f)
        self.res = Resolver(self.reg)
        self.emit = []           # ordered cnames to emit
        self.emit_set = set()
        self.wrappers = []       # (cname, inner cname, kind, size)
        self.notes = {}          # cname -> source note
        self.rejected = []       # (what, reason)

    def try_struct(self, name):
        """Resolve and verify a newserv struct; returns cname or None (reason recorded)."""
        try:
            cname = self.res.resolve(name)
        except Unresolved as e:
            self.rejected.append((name, str(e)))
            return None
        lay = self.res.layouts[cname]
        exp = expected_size(self.reg, lay)
        if exp is None:
            self.rejected.append((name, 'aucune taille affirmee par newserv'))
            return None
        if exp != lay.size:
            self.rejected.append((name, 'taille calculee 0x%X != 0x%X affirmee' % (lay.size, exp)))
            return None
        self._require(cname)
        return cname

    def _require(self, cname):
        if cname in self.emit_set:
            return
        lay = self.res.layouts[cname]
        for d in lay.deps:
            self._require(d)
        # every dependency must itself be verified when newserv asserts a size for it
        exp = expected_size(self.reg, lay)
        if exp is not None and exp != lay.size:
            raise RuntimeError('dependency %s has wrong size' % cname)
        self.emit_set.add(cname)
        self.emit.append(cname)

    # ---------------------------------------------------------------------------------- 6x
    def subcommand_structs(self):
        """Map subcommand number -> list of (struct name, tags) applicable to DC v2."""
        cands = {}
        names = set(self.reg.structs) | set(self.reg.aliases)
        for name in sorted(names):
            if not name.startswith('G_') or '::' in name:
                continue
            sd = self.reg.structs.get(name)
            if sd is not None and sd.params:
                continue   # templates are reached through their aliases
            tags, subs = name_tags(name)
            if not subs or not applies_to_dcv2(tags):
                continue
            for s in subs:
                cands.setdefault(s, []).append((name, tags))
        return cands

    @staticmethod
    def pick(cands):
        """Prefer an explicit DC tag, then untagged; among equals keep the shortest name."""
        def key(c):
            name, tags = c
            explicit = any(t in DCV2_TAGS for t in tags)
            return (0 if explicit else 1, 'Header' in name, len(name), name)
        return sorted(cands, key=key)

    # ------------------------------------------------------------------------------ output
    def c_decl(self, f):
        dims = ''.join('[%d]' % d for d in f.dims)
        return '%s %s%s' % (f.ctype, c_field_name(f.name), dims)

    def render_struct(self, cname):
        lay = self.res.layouts[cname]
        kw = 'union' if lay.is_union else 'struct'
        out = []
        sd = lay.sd
        if sd is not None:
            out.append('/* source: newserv src/%s:%d (%s) */' % (sd.file, sd.line, sd.qname))
        else:
            out.append('/* anonymous union of the enclosing newserv struct */')
        out.append('typedef %s %s { // size 0x%X' % (kw, cname, lay.size))
        off = 0
        for f in lay.fields:
            cmt = ' // big-endian (network order)' if f.comment == 'big-endian' else ''
            out.append('    /* 0x%04X */ %s;%s' % (0 if lay.is_union else off, self.c_decl(f), cmt))
            if not lay.is_union:
                off += f.size
        out.append('} %s;' % cname)
        return '\n'.join(out)


def qop_signatures(rom, labels_by_addr):
    """Read the quest opcode table: for each handler, the decoder used gives its prototype."""
    sigs = {}
    conflicts = []
    n = 0
    i = 0
    while True:
        a = QOP_TABLE + 8 * i
        if a + 8 - BASE > len(rom):
            break
        g, h = struct.unpack_from('<II', rom, a - BASE)
        if i >= 0x200:
            break
        if g == 0 and h == 0:
            i += 1
            continue
        if not (0x8C010000 <= g < 0x8C270000 and 0x8C010000 <= h < 0x8C270000):
            break
        gname = labels_by_addr.get(g)
        hname = labels_by_addr.get(h)
        n += 1
        if gname in GETARGS_PROTO and hname and hname.startswith('qop_') and not hname.startswith('qop_getargs'):
            proto = GETARGS_PROTO[gname]
            prev = sigs.get(h)
            op = i if i < 0x100 else 0xF800 + (i - 0x100)
            if prev and prev[1] != proto:
                conflicts.append((hname, prev[0], gname))
            elif not prev:
                sigs[h] = (gname, proto, op)
        i += 1
    for hname, g1, g2 in conflicts:
        pass
    bad = {labels_by_addr[h] for h in sigs} & {c[0] for c in conflicts}
    for h in list(sigs):
        if labels_by_addr[h] in bad:
            del sigs[h]
    return sigs, conflicts, n


def newserv_qop_letters(newserv):
    """opcode -> (name, letters) for DC v2, from newserv QuestScript.cc opcode_defs."""
    out = {}
    text = open(os.path.join(newserv, 'src', 'QuestScript.cc'), encoding='utf-8').read()
    for m in re.finditer(r'^\s*\{(0x[0-9A-Fa-f]+), \{"([^"]*)"[^}]*\}, \{(.*)\}, ([^}]*)\},\s*$', text, re.M):
        op, name, args, flags = int(m.group(1), 16), m.group(2), m.group(3), m.group(4)
        if not (set(re.findall(r'F_V\w+', flags)) & DCV2_QFLAGS):
            continue
        letters = ''
        depth, cur, items = 0, '', []
        for c in args + ',':
            if c == '{':
                depth += 1
            elif c == '}':
                depth -= 1
            if c == ',' and depth == 0:
                if cur.strip():
                    items.append(cur.strip())
                cur = ''
            else:
                cur += c
        for it in items:
            word = re.match(r'\{?\s*(\w+)', it).group(1)
            letters += NEWSERV_ARG_LETTER.get(word, '?')
        out[op] = (name, letters)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--newserv', default=NEWSERV_DEFAULT)
    ap.add_argument('--check', action='store_true')
    args = ap.parse_args()

    gen = Generator(args.newserv)
    labels = load_labels(os.path.join(ROOT, 'symbols', 'newserv-labels.txt'))
    labels_by_addr = {v: k for k, v in labels.items()}
    rom = open(os.path.join(ROOT, 'build', 'baserom.bin'), 'rb').read()

    sig_rows = []
    stats = {}

    def add_sig(addr, name, sig, prov, conf, note, cat):
        sig_rows.append((addr, name, sig, prov, conf, note))
        stats.setdefault((cat, conf), 0)
        stats[(cat, conf)] += 1

    # common headers always emitted
    for base_name in ('PSOCommandHeaderDCV3', 'G_ClientIDHeader', 'G_EntityIDHeader', 'G_ParameterHeader',
                      'G_UnusedHeader'):
        gen.try_struct(base_name)

    # ---- 6x subcommands
    cands = gen.subcommand_structs()
    sub_handlers = sorted((n, a) for n, a in labels.items() if re.fullmatch(r'sub6x[0-9A-F]{2}_handler', n))
    sub_choice = {}
    for name, addr in sub_handlers:
        num = name[5:7]
        chosen = None
        tried = []
        order = gen.pick(cands.get(num, []))
        if num in SUB_OVERRIDE:
            ov = SUB_OVERRIDE[num]
            order = [(ov, name_tags(ov)[0])] + [c for c in order if c[0] != ov]
        for cand, tags in order:
            cname = gen.try_struct(cand)
            tried.append(cand)
            if cname:
                chosen = (cname, tags)
                break
        if chosen:
            cname, tags = chosen
            explicit = any(t in DCV2_TAGS for t in tags)
            conf = 'probable'
            others = [c for c, _ in cands.get(num, []) if c != cname]
            note = 'newserv %s (%s)' % (cname, 'variante DC explicite' if explicit else 'format commun')
            if num in SUB_OVERRIDE:
                note = 'newserv %s (choisi d apres le code DC: voir docs/08-types.md)' % cname
            if others:
                note += '; autres candidats: ' + ' '.join(others)
            add_sig('%08X' % addr, name, 'void %s(%s * cmd)' % (name, cname), 'newserv', conf, note, 'sub6x')
            sub_choice[num] = cname
        else:
            reason = 'aucun format DC v2 dans newserv' if not tried else 'formats non verifiables: ' + ' '.join(tried)
            add_sig('%08X' % addr, name, 'void %s(G_ParameterHeader * cmd)' % name, 'newserv', 'probable',
                    'en-tete commun 4 octets seulement; ' + reason, 'sub6x')

    # ---- server commands
    cmd_handlers = sorted((n, a) for n, a in labels.items() if re.fullmatch(r'cmd_[0-9A-F]{2}_handler', n))
    for name, addr in cmd_handlers:
        num = name[4:6]
        sname, kind, why = CMD_MAP.get(num, (None, None, 'non classe'))
        ptype = 'PSOCommandHeaderDCV3'
        note = why
        if sname:
            cname = gen.try_struct(sname)
            if cname:
                wname = 'Pkt_%s' % cname
                if wname not in {w[0] for w in gen.wrappers}:
                    gen.wrappers.append((wname, cname, kind, 4 + gen.res.layouts[cname].size))
                ptype = wname
                note = ('newserv %s' % cname) + ('; ' + why if why else '')
            else:
                note = 'format %s non verifiable; en-tete seul' % sname
        add_sig('%08X' % addr, name, 'void %s(TProtocol * this | %s * pkt)' % (name, ptype), 'newserv',
                'probable', note, 'cmd')

    # ---- quest opcodes
    qsigs, qconf, nq = qop_signatures(rom, labels_by_addr)
    nsq = newserv_qop_letters(args.newserv)
    q_agree = q_disagree = q_absent = 0
    for h, (gname, proto, op) in sorted(qsigs.items()):
        name = labels_by_addr[h]
        note = 'decodeur %s (table 8C3235C8 opcode 0x%02X)' % (gname, op)
        if op in nsq and nsq[op][1] == GETARGS_LETTERS[gname]:
            conf = 'certain'
            q_agree += 1
            note += '; newserv %s concorde' % nsq[op][0]
        elif op in nsq:
            conf = 'probable'
            q_disagree += 1
            note += '; newserv %s attend %s' % (nsq[op][0], nsq[op][1] or 'aucun argument')
        else:
            conf = 'probable'
            q_absent += 1
            note += '; opcode absent de newserv pour DC v2'
        if name in QOP_OVERRIDE:
            proto, conf, why = QOP_OVERRIDE[name]
            note += '; ' + why
        params = ' | '.join(proto) if proto else 'void'
        add_sig('%08X' % h, name, 'void %s(%s)' % (name, params), 'manual', conf, note, 'qop')

    # ---- manual methods
    for row in MANUAL_SIGNATURES:
        add_sig(*row, cat='method')

    # ---- phase 7: prototypes read in the code (symbols/analysis-signatures.csv, docs/30-signatures.md)
    for row in analysis_signatures({r[0] for r in sig_rows}):
        add_sig(*row, cat='analysis')

    # ---- phase 10 US4: byte-identical recompilations (symbols/proof-signatures.csv, docs/43)
    sig_rows, _ = proof_signatures(sig_rows, known_type_names())
    # ---- phase 13 US4: variadic functions (docs/60-varargs.md)
    sig_rows = variadic_signatures(sig_rows)
    for r in sig_rows:
        if r[3] == 'proof':
            stats.setdefault(('proof', r[4]), 0)
            stats[('proof', r[4])] += 1

    sig_rows.sort(key=lambda r: r[0])
    # ---------------------------------------------------------------- render commands.h
    lines = []
    lines.append('/* symbols/types/commands.h -- GENERATED by tools/gen_types.py, do not edit by hand.')
    lines.append(' * DC v2 (2OEF) network command and 6x subcommand formats, from newserv')
    lines.append(' * (tools/external/pso-solo-enhancement/newserv/src). Every struct below has the size newserv asserts')
    lines.append(' * (__packed_ws__ / check_struct_size); tools/check_types.py re-checks sizes and offsets.')
    lines.append(' * All structs are packed (newserv: __attribute__((packed))). Requires base.h. */')
    lines.append('')
    lines.append('#pragma pack(push, 1)')
    lines.append('')
    for cname in gen.emit:
        lines.append(gen.render_struct(cname))
        lines.append('')
    lines.append('/* Packets as seen by cmd_XX_handler: 4-byte DC header followed by the newserv body.')
    lines.append(' * For "entries" packets the entry count is header.flag; entries[1] is a placeholder. */')
    for wname, cname, kind, size in gen.wrappers:
        lines.append('/* source: newserv PSOCommandHeaderDCV3 + %s (%s) */' % (cname, kind))
        lines.append('typedef struct %s { // size 0x%X' % (wname, size))
        lines.append('    /* 0x0000 */ PSOCommandHeaderDCV3 header;')
        if kind == 'entries':
            lines.append('    /* 0x0004 */ %s entries[1];' % cname)
        else:
            lines.append('    /* 0x0004 */ %s body;' % cname)
        lines.append('} %s;' % wname)
        lines.append('')
    lines.append('#pragma pack(pop)')
    lines.append('')
    commands_h = '\n'.join(lines)

    # Entries confirmed by a byte-identical recompilation become `certain` (symbols/proofs.csv).
    import proofs_lib
    proofs = proofs_lib.load('symbols/signatures.csv')
    sig_rows = [list(r) for r in sig_rows]
    for r in sig_rows:
        r[4], r[5] = proofs_lib.upgrade(proofs, int(r[0], 16), r[4], r[5])
    sig_csv = SIG_HEADER + '\n' + ''.join(','.join(r) + '\n' for r in sig_rows)
    for r in sig_rows:
        for field in r:
            assert ',' not in field, r

    out_h = os.path.join(ROOT, 'symbols', 'types', 'commands.h')
    out_s = os.path.join(ROOT, 'symbols', 'signatures.csv')
    if args.check:
        same = (open(out_h).read() == commands_h and open(out_s).read() == sig_csv)
        print('gen_types --check:', 'identique' if same else 'DIFFERENT')
        return 0 if same else 1
    open(out_h, 'w').write(commands_h)
    open(out_s, 'w').write(sig_csv)

    # global sanity statistic of the parser: every sized, non-template struct of CommandFormats.hh
    r2 = Resolver(gen.reg)
    ok = bad = unres = 0
    for q, sd in sorted(gen.reg.structs.items()):
        if sd.file != 'CommandFormats.hh' or sd.size_decl is None or sd.params:
            continue
        try:
            c = r2.resolve(sd.name, (), sd.scope)
            if r2.layouts[c].size == sd.size_decl:
                ok += 1
            else:
                bad += 1
        except Unresolved:
            unres += 1
    print('analyseur: structures non templates de CommandFormats.hh avec taille affirmee: %d conformes, '
          '%d divergentes, %d non resolues (Ep3, std::...)' % (ok, bad, unres))
    print('commands.h: %d structs newserv verifies + %d paquets Pkt_*' % (len(gen.emit), len(gen.wrappers)))
    print('sous-commandes 6x: %d handlers, %d avec structure dediee' % (len(sub_handlers), len(sub_choice)))
    print('qop: %d entrees dans la table, %d handlers signes, %d conflits' % (nq, len(qsigs), len(qconf)))
    print('qop vs newserv: %d concordent, %d different, %d absents de newserv' % (q_agree, q_disagree, q_absent))
    for (cat, conf), n in sorted(stats.items()):
        print('signatures %-7s %-11s %d' % (cat, conf, n))
    print('signatures total: %d' % len(sig_rows))
    rej = sorted(set(gen.rejected))
    print('structures rejetees: %d' % len(rej))
    for name, why in rej:
        print('  rejet %s: %s' % (name, why))
    return 0


if __name__ == '__main__':
    sys.exit(main())
