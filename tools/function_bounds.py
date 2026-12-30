#!/usr/bin/env python3
"""Function bounds the Ghidra auto-analysis gets wrong -> symbols/function-bounds.csv.

Applied by tools/ghidra/ApplyBounds.java (pre-script right after SetupMemory for `create` and
`split`, post-script right after the auto-analysis for `delete`). Details and proofs:
docs/19-open-points.md.

Rules (static, on build/baserom.bin; symbols/functions.csv only tells which starts Ghidra
already has, and whether an address falls inside an existing body -> `split` vs `create`):

  sinit     the 41 entries of __sinit_table (8C28FB30, NULL-terminated): static initialisers
            in 8C28D390-8C28FB22, a code island inside game_data (rw-), never analysed.
  vtable    method pointers of symbols/vtables.csv that are not function starts (Ghidra
            refused to create them: inside the body of a neighbour).
  hierarchy ctor/dtor of symbols/class-hierarchy.csv that are not function starts.
  pool      32-bit literals of game_text (mov.l @(disp,PC)) pointing into game_text, used as
            a call target (jsr/jmp @Rn) or passed as an argument (callbacks: element ctor/dtor
            of __construct_array, task functions...), at a 4-aligned address that is not a
            literal itself and is not reachable by fall-through (preceded, pools and padding
            aside, by rts/jmp/bra/braf + delay slot). Since the foundation (read-only blocks,
            constant pools), the auto-analysis no longer turns these pool words into pointers,
            hence no function at their target (docs/02 "102 fonctions de moins").
  prologue  a strict prologue (sts.l pr,@-r15 / mov.l r8..r14,@-r15 / add #-n,r15) right after
            `rts` + delay slot (+ pool, padding), in game_text and sdk_text, not yet a function
            start (4-aligned in the MW core 8C010000-8C1F3000 / 8C240000-8C26C140, 2 elsewhere).
  call      target in game_text of a bsr or of a jsr through a literal (from game_text or
            sdk_text code), not reachable by fall-through (SHC islands: 2-aligned targets the
            analysis did not reach).
  table     targets of the function-pointer tables of symbols/globals.csv listed in FN_TABLES
            (game_mode_table 8C2EECB0: {init; run; release} x 29, read by the main loop
            8C01BBEC), only reached through the table (phase 7: the 54 targets that were not
            function starts, docs/19-open-points.md section 8).
  ptmf      (phase 12, docs/56-proof-feedback-2.md) targets in game_text of the pointers to member
            functions stored as data after game_text ({0, -1, function}: state tables read by
            __ptmf_scall, docs/45 P4.15), 4-aligned, right after an end of function.
  data      (phase 13, docs/59-bounds-units-names.md) targets in game_text of the 32-bit words of
            the static data (vtables, sinit, game_data, sdk_text pools, data_bss: 8C26C140-
            8C5DDC20, 4-aligned words) that are not function starts yet: callbacks stored in
            tables (8C2F7FE4..., docs/56 "piste"). Guards: aligned (4 in the MW core), right after
            an end of function (rts/jmp/bra + delay slot, pool and padding aside), not a literal
            nor a table of pointers, plausible SH-4 entry (linear decode up to the first end:
            valid opcodes, no zero word, no bsr / mov.w @(disp,PC) / braf in the MW core [45] P1.1,
            no lds.l @r15+,pr before sts.l pr,@-r15, no pop without push [45] P1.2), not inside
            the body of a proved function (tests/mwshc @addr).
  island    (phase 14, docs/63-islands-integration.md) starts of the network-library functions
            placed in the SHC islands of the game text by tools/match_sdk_libs.py --islands (rows of
            provenance sdk-island of symbols/sdk-analysis-names.csv, speculative excluded): small
            stubs and members the analysis did not reach. Guard: right after an end of function.
  entry     (phase 19, docs/88) the entry point 8C010000 of 1ST_READ.BIN, always (it was only
            reached through the MAINANA payload, now a data block).
  manual    SDK entries no rule sees (MANUAL below), lost when the analysis order changes.
  proof     (phase 10, docs/43-proof-feedback.md) starts tagged `// @addr` in a byte-identical
            recompilation of tests/mwshc (xfail_* excluded): provenance `proof`, `certain`. Read in
            tests/mwshc/*.cpp, units/*.cpp, shc/*.c (phase 112) and sdksrc/*.c (phase 136).
  thunk     delete: a function whose start is the target of the `bra` that opens the previous
            function (MW loop rotation: `bra cond; nop` at the entry), not preceded by an end
            of function and referenced by nothing else. Ghidra reads the `bra` as a tail call
            and splits the loop (all_parents_unqueued_for_destruction 8C03347C/8C033490,
            8C0C30FC/8C0C310A...). Searched in game_text and sdk_text. Phase 113 (docs/217): also
            after an `rts` of the loop body when a conditional branch after the start jumps back
            to the loop body (entry + 4): SHC waveMail_strncmp 8C23984C / 8C239868.
  tail      (phase 114, docs/218) delete: a target of the `pool` rule only reached by far jumps
            (`mov.l lit,rN ; jmp @rN`, no jsr, no argument use) whose code is not a plausible
            entry: it pops registers or PR it never pushed (entry_problem, [45] P1.2), i.e. the
            shared epilogue of the function that jumps there. The `pool` rule no longer proposes
            such a target, and a sticky `create` row of it is replaced by the `delete` row:
            TObjAction_receive_player_attack 8C048F80 / 8C04A718 ([45] P1.24).
  early     (phase 129, docs/233) delete: the starts of EARLY_RETURN_STARTS, proposed by the `prologue`
            rule after an early `rts` but reached by a forward conditional branch of the previous
            function, whose registers they read (njCreateLight 8C399134 / 8C39914C). The row replaces
            the sticky `split`. The `thunk` rule also takes a start named by analysis (ANALYSIS
            source: fm_mem_equal 8C3856F0), not only a DEFAULT one.
  trim      (phase 135, docs/239-sdksrc-1-lot4.md) action `trim` at an existing start of
            TRIM_STARTS: hand-written assembly that falls through a conditional branch into the next
            symbol (njTexMemCopy 8C38F3A0 -> njTexMemCopy32). Ghidra adds to its body the tst ; bf
            code its branch chain reaches after the neighbours' rts; ApplyBounds post cuts the body
            at the next start and gives each range to the function whose entry is the last before it.

Existing rows of the CSV are kept (sticky): the file stays a fixed point once Ghidra has the
starts. Exception (phase 114, docs/218): a `tail` delete row replaces the `create` row of the same
address. Exception (phase 19, docs/88): no row inside a `payload_*` block of memory-map.csv (code
copied elsewhere before it runs, [45] P1.16); such rows are dropped and refused by --check. Output sorted by address, deterministic.

Usage: tools/function_bounds.py [--functions F]  add the missing bounds seen from the export F
                                                (default symbols/functions.csv) to
                                                symbols/function-bounds.csv, print stats
       tools/function_bounds.py --check          re-verify every row on the image, and that every
                                                proved start is a row or a function of
                                                symbols/functions.csv (exit 1 on error)
       tools/function_bounds.py --compare A B    effect of the bounds: export A (without) vs B (with)
       tools/function_bounds.py --explain-lost A B   functions of export A missing in export B
"""
import bisect
import csv
import struct
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
B = 0x8C000000
GAME_TEXT = (0x8C010000, 0x8C26C140)
SDK_TEXT = (0x8C34D000, 0x8C418C84)
SINIT_TABLE = 0x8C28FB30
SINIT_CODE = (0x8C28D390, 0x8C28FB30)
OUT = ROOT / "symbols" / "function-bounds.csv"
MANUAL = [
    (0x8C12C314, "entree secondaire: r11.libsh4nlfzn.a._quick_strcpy1 (signature dc-re-ghidra), "
                 "atteinte par continuite depuis _quick_strcpy 8C12C310 et appelee depuis 8C12C3F4"),
    (0x8C3D1EE4, "entree secondaire: r10.libtcp.a._UDP_SetASR (signature dc-re-ghidra), feuille sans "
                 "prologue, pointeur en 8C3DAB40 et dans la table 8C3DAC2C"),
    (0x8C3D36B2, "entree secondaire: r10.libtcp.a._IP_SetASR (signature dc-re-ghidra), feuille sans "
                 "prologue, pointeur en 8C3DAB4E et dans la table 8C3DAC30"),
    (0x8C35801C, "entree secondaire: prologue add #-12,r15 apres le bra de fin de 8C357FBA (appel "
                 "terminal), fonction de la reconstruction de reference"),
    (0x8C357E9C, "entree SDK (libsofdec) apres rts, prologue precede de mov r4,r6, fonction de la "
                 "reconstruction de reference perdue selon l'ordre d'analyse"),
    (0x8C357EC8, "entree SDK (libsofdec) apres le jmp terminal de 8C357E9C, fonction de la "
                 "reconstruction de reference perdue selon l'ordre d'analyse"),
    (0x8C238FEA, "entree SHC (miniwave) apres le pool des tests kanji 8C238FDE, fin de l'objet : "
                 "waveMail_convert_to_internal_text, near (phase 112, docs/216)"),
    (0x8C2300D4, "entree SHC (bn) apres le pool de l'objet des decalages : ssl_bn_sub_word, near "
                 "(phase 112, docs/216)"),
    (0x8C38F3AA, "entree secondaire: njTexMemCopy32 (libninja njTexMemCopy_.obj.elf R10.1 identique a l'octet) "
                 "atteinte par continuite depuis njTexMemCopy 8C38F3A0 (bf non pris en 8C38F3A8 ; phase 123 ; docs/227)"),
    (0x8C38F3D8, "entree secondaire: njTexMemCopy16 (meme membre) atteinte par continuite (bf non pris en "
                 "8C38F3D6 ; phase 123 ; docs/227)"),
    (0x8C38F3F6, "entree secondaire: njTexMemCopy8 (meme membre) atteinte par continuite (bf non pris en "
                 "8C38F3F4 ; phase 123 ; docs/227)"),
    (0x8C38F40E, "entree secondaire: njTexMemCopy4 (meme membre) atteinte par continuite (bf non pris en "
                 "8C38F40C ; phase 123 ; docs/227)"),
    (0x8C38F422, "entree secondaire: njTexMemCopy2 (meme membre) atteinte par continuite (bf non pris en "
                 "8C38F420 ; phase 123 ; docs/227)"),
    # phase 129 (docs/233-near-10-lot6.md, lot 5 docs/233-near-10-lot5.md): ASK functions of the SHC
    # island proved byte-identical by the NETSDK104 library ASK.LIB (SYSROF), after an rts + pool:
    # no rule sees them (not called by bsr/jsr from game_text with a literal the rules accept).
    (0x8C1F5536, "entree SHC (ASK) apres le pool de ask_reading_byte_length : _del_kana_buf (NETSDK104 ASK.LIB "
                 "module roman identique a l'octet ; phase 129 ; docs/233)"),
    (0x8C1F55D4, "entree SHC (ASK) apres le pool de ask_reading_span : statique de tete du module connect_ "
                 "(NETSDK104 ASK.LIB, @head:_goku_connect[0x0:0x1E] ; phase 129 ; docs/233)"),
    (0x8C1F8CCC, "entree SHC (ASK) apres ask_word_ref_release_wrap : _dic_setgaku (NETSDK104 ASK.LIB module "
                 "dic_main identique a l'octet ; phase 129 ; docs/233)"),
    # phase 129 (docs/233-near-10-lot6.md): entries of static functions of byte-identical Katana SDK
    # R10.1 members (section equal to the image, relocations masked), given by an R_SH_DIR32
    # relocation of the member to its code section (section symbol + addend, no symbol of its own):
    # a function-pointer table of the data section DSG, or a pool literal stored as a callback / an
    # interrupt vector. No rule sees them: in sdk_text the `data` rule is off, and the prologues
    # (fmov fr15,@-r15 ; or none for a leaf) are not strict.
    (0x8C397314, "entree SDK statique: libninja njMotSrc_.obj.elf PSG+0x1184, mot DSG 8C40CD60 "
                 "(relocation R_SH_DIR32 vers PSG) ; apres le jmp terminal de njMotionObjScale (phase 129 ; docs/233)"),
    (0x8C397334, "entree SDK statique: libninja njMotSrc_.obj.elf PSG+0x11A4, mot DSG 8C40CD64 "
                 "(relocation R_SH_DIR32 vers PSG) ; apres un jmp terminal (phase 129 ; docs/233)"),
    (0x8C39A9B4, "entree SDK statique: libninja njDrawLine2D_.obj.elf PSG+0x0 (code avant _njDrawLine2D), "
                 "mot DSG 8C40CDB8 ; prologue fmov fr15 apres rts (phase 129 ; docs/233)"),
    (0x8C39AA00, "entree SDK statique: libninja njDrawLine2D_.obj.elf PSG+0x4C, mot DSG 8C40CDBC ; "
                 "prologue fmov fr15 apres rts (phase 129 ; docs/233)"),
    (0x8C39B4FC, "entree SDK statique: libninja njDrawPolygon2D_.obj.elf PSG+0x0 (code avant _njDrawPolygon2D), "
                 "mot DSG 8C40CDE8 ; prologue fmov fr15 apres le pool (phase 129 ; docs/233)"),
    (0x8C39B548, "entree SDK statique: libninja njDrawPolygon2D_.obj.elf PSG+0x4C, mot DSG 8C40CDEC ; "
                 "prologue fmov fr15 apres rts (phase 129 ; docs/233)"),
    (0x8C39BD66, "entree SDK statique: libninja njDrawPolygon2D_.obj.elf PSG+0x86A, mot DSG 8C40CDF4 ; "
                 "apres le bra terminal de njdrawpolygon2d_outline_color (phase 129 ; docs/233)"),
    (0x8C39D300, "entree SDK statique: libninja njDrawTriangle2D_.obj.elf PSG+0x0 (code avant _njDrawTriangle2D), "
                 "mot DSG 8C40CE10 ; prologue fmov fr15 apres le pool (phase 129 ; docs/233)"),
    (0x8C39D34C, "entree SDK statique: libninja njDrawTriangle2D_.obj.elf PSG+0x4C, mot DSG 8C40CE14 ; "
                 "prologue fmov fr15 apres rts (phase 129 ; docs/233)"),
    (0x8C39E1D4, "entree SDK statique: libninja njDrawTriangle2D_.obj.elf PSG+0xED4, mot DSG 8C40CE40 ; "
                 "apres le pool (phase 129 ; docs/233)"),
    (0x8C39E3A6, "entree SDK statique: libninja njDrawTriangle2D_.obj.elf PSG+0x10A6, mot DSG 8C40CE28 ; "
                 "apres rts (phase 129 ; docs/233)"),
    (0x8C37B76C, "entree SDK statique: libshinobi sh4tmr_.obj.elf PSG+0x15C, litteral 8C37B754 ecrit dans la "
                 "table de VBR (gestionnaire d'interruption) ; apres le pool (phase 129 ; docs/233)"),
    (0x8C37B790, "entree SDK statique: libshinobi sh4tmr_.obj.elf PSG+0x180, gestionnaire d'interruption "
                 "(litteral ecrit dans la table de VBR depuis 8C37B7E6) ; apres un jmp terminal (phase 129 ; docs/233)"),
    (0x8C3C3492, "entree SDK statique: libninja kmcalbac_kamui_lib_.obj.elf PSG+0x552, rappel vide (rts) "
                 "range comme rappel par defaut en 8C3C2F46 (phase 129 ; docs/233)"),
    (0x8C3C3496, "entree SDK statique: libninja kmcalbac_kamui_lib_.obj.elf PSG+0x556, rappel vide (rts) "
                 "range en 8C3C2F4E (phase 129 ; docs/233)"),
    (0x8C3C349A, "entree SDK statique: libninja kmcalbac_kamui_lib_.obj.elf PSG+0x55A, rappel vide (rts) "
                 "range en 8C3C2F56 (phase 129 ; docs/233)"),
    (0x8C3C34C0, "entree SDK statique: libninja kmcalbac_kamui_lib_.obj.elf PSG+0x580, rappel vide (rts) "
                 "range en 8C3C2F5E (phase 129 ; docs/233)"),
    (0x8C3C34C4, "entree SDK statique: libninja kmcalbac_kamui_lib_.obj.elf PSG+0x584, rappel vide (rts) "
                 "range en 8C3C2F66 (phase 129 ; docs/233)"),
    (0x8C3C34C8, "entree SDK statique: libninja kmcalbac_kamui_lib_.obj.elf PSG+0x588, rappel vide (rts) "
                 "range en 8C3C2F6E (phase 129 ; docs/233)"),
    (0x8C3C34CC, "entree SDK statique: libninja kmcalbac_kamui_lib_.obj.elf PSG+0x58C, rappel vide (rts) "
                 "range en 8C3C2F76 (phase 129 ; docs/233)"),
    (0x8C3DE7A6, "entree SDK (modem atcom) apres rts sans prologue : atcom_cmd_answer ; cible du bra "
                 "terminal du cas 'A' d'atcom_basic_command (8C3DE5DA) et du jmp terminal de 8C3E15BC ; "
                 "Sregisters[1] = 0 puis bra vers _answer_modem_on_pstn__Fv (phase 118 ; docs/222)"),
    # phase 131 (docs/235-near-12-lot5.md): two static functions of the member fballoc_kamui_lib_ of
    # libninja (R10.1), never called (no bsr/bra/relocation of the member reaches them), proved by the
    # slices _kmiFBGarbageCollect[0x1792:0x1872] and [0x1872:0x18F0] of tests/mwshc/sdk/katana_libninja.c.
    # No rule sees them: the `prologue` rule only gives `probable`.
    (0x8C3C1400, "entree SDK statique: libninja fballoc_kamui_lib_.obj.elf PSG+0x2460 (tranche "
                 "_kmiFBGarbageCollect[0x1792:0x1872] identique) ; apres rts en 8C3C13C4 + nop, pool 8C3C13E0 "
                 "et nop d'alignement (jamais atteinte par continuite) ; prologue complet r14..r8 et pr "
                 "(phase 131 ; docs/235)"),
    (0x8C3C14E0, "entree SDK statique: libninja fballoc_kamui_lib_.obj.elf PSG+0x2540 (tranche "
                 "_kmiFBGarbageCollect[0x1872:0x18F0] identique) ; apres rts en 8C3C14A6 + slot, pool 8C3C14C0 "
                 "et nop d'alignement (jamais atteinte par continuite) ; prologue complet r14..r10 et pr "
                 "(phase 131 ; docs/235)"),
    # phase 135 (docs/239-sdksrc-1-lot4.md): two static functions of the member gdfs_ of libshinobi
    # (R10.1), at _gdFsReadWG+0x3E and +0x58 (symbol ranges of the member), passed as interrupt handlers
    # to syChainAddHandler 8C378B04 by gdfs_mount_disc (literals 8C3758EC and 8C3758E4 loaded into r5).
    # No rule sees them: in sdk_text the `pool` and `data` rules are off.
    (0x8C37577E, "entree SDK statique: libshinobi gdfs_ (R10.1) _gdFsReadWG+0x3E ; litteral 8C3758EC charge dans r5 "
                 "en 8C375834 avant jsr syChainAddHandler 8C378B04 (rappel d'interruption) ; apres rts en 8C37577A "
                 "+ nop (phase 135 ; docs/239)"),
    (0x8C375798, "entree SDK statique: libshinobi gdfs_ (R10.1) _gdFsReadWG+0x58 ; litteral 8C3758E4 charge dans r5 "
                 "en 8C37581E avant jsr syChainAddHandler 8C378B04 (rappel d'interruption) ; apres jmp en 8C375794 "
                 "+ nop (phase 135 ; docs/239)"),
    # phase 135 (docs/239): three static functions of the member gdctl_ of libshinobi (R11b, section
    # equal to the image up to its 13 relocations), entries 5, 6 and 17 of its interface table CSG
    # 8C403C18 (relocations PSG+0x1C4, +0x1CA, +0x304); the other 17 entries are already starts.
    (0x8C3752AC, "entree SDK statique: libshinobi gdctl_ (R11b) PSG+0x1C4 ; entree 5 de la table 8C403C18 (mot "
                 "8C403C2C ; relocation CSG vers PSG) ; saut terminal vers gdGdcReadAbort ; apres rts en 8C3752A8 "
                 "(phase 135 ; docs/239)"),
    (0x8C3752B2, "entree SDK statique: libshinobi gdctl_ (R11b) PSG+0x1CA ; entree 6 de la table 8C403C18 (mot "
                 "8C403C30) ; gdGdcReqCmd(0x1B) ; apres le jmp terminal de 8C3752AC (phase 135 ; docs/239)"),
    (0x8C3753EC, "entree SDK statique: libshinobi gdctl_ (R11b) PSG+0x304 ; entree 17 de la table 8C403C18 (mot "
                 "8C403C5C) ; saut terminal vers gdGdcReset ; apres rts en 8C3753E8 (phase 135 ; docs/239)"),
    # phase 135 (docs/239): SHC functions of the islands written in tests/mwshc/shc/ and byte-identical
    # when tagged (tools/mw_compare.py on a copy with the @addr tag), left untagged because their start
    # was missing; files of another lot: the tags are proposed in pso/scratch/p135/lot4/shc-tags.patch.
    (0x8C22FC4A, "entree SHC: ssl_bn_delete ; recompilation SHC identique a l'octet avec // @addr dans tests/mwshc/shc/dricas_bn_base.c "
                 "(etiquette a poser) ; apres le jmp terminal de ssl_bn_free 8C22FC46 (phase 135 ; docs/239)"),
    (0x8C22FD84, "entree SHC: ssl_bn_zero ; recompilation SHC identique a l'octet avec // @addr dans tests/mwshc/shc/dricas_bn_base.c "
                 "(etiquette a poser) ; apres le rts de ssl_bn_fix_len (phase 135 ; docs/239)"),
    (0x8C233D52, "entree SHC: ssl_random_clear ; recompilation SHC identique a l'octet avec // @addr dans tests/mwshc/shc/dricas_random.c "
                 "(etiquette a poser) ; apres le rts de ssl_random_generate (phase 135 ; docs/239)"),
    (0x8C235682, "entree SHC: ssl_return_zero_8C235682 ; recompilation SHC identique a l'octet avec // @addr dans tests/mwshc/shc/dricas_ssl_setup.c "
                 "(etiquette a poser) ; apres le rts de ssl_set_options (phase 135 ; docs/239)"),
    (0x8C238EF4, "entree SHC: waveMail_strncmp_a ; recompilation SHC identique a l'octet avec // @addr dans tests/mwshc/shc/dricas_miniwave.c "
                 "(etiquette a poser) ; apres le rts de waveMail_atotime_substring (phase 135 ; docs/239)"),
    (0x8C238F1C, "entree SHC: waveMail_format_substring_a ; recompilation SHC identique a l'octet avec // @addr dans tests/mwshc/shc/dricas_miniwave.c "
                 "(etiquette a poser) ; apres le rts de waveMail_strncmp_a (phase 135 ; docs/239)"),
    (0x8C238F20, "entree SHC: waveMail_strstr_substring_a ; recompilation SHC identique a l'octet avec // @addr dans tests/mwshc/shc/dricas_miniwave.c "
                 "(etiquette a poser) ; apres le bra terminal de 8C238F1C (phase 135 ; docs/239)"),
    (0x8C238F34, "entree SHC: waveMail_strncmp_nocase_a ; recompilation SHC identique a l'octet avec // @addr dans tests/mwshc/shc/dricas_miniwave.c "
                 "(etiquette a poser) ; apres le pool de 8C238F20 (phase 135 ; docs/239)"),
    (0x8C239A6C, "entree SHC: wave_empty_8C239A6C ; recompilation SHC identique a l'octet avec // @addr dans tests/mwshc/shc/dricas_miniwave.c "
                 "(etiquette a poser) ; apres le rts de waveMail_skip_keyword_nocase (phase 135 ; docs/239)"),
    # phase 136 (docs/240-sdksrc-2-lot4.md): functions of sdk_text compiled in tests/mwshc/sdksrc/ (objects
    # proved whole) and left untagged because their start was missing. Leaves without prologue right after
    # an rts + slot, never referenced (no bsr/bra/pool word): no rule sees them. Names in
    # symbols/sdk-analysis-names.csv.
    (0x8C34F32C, "entree SDK: mwPlyGetDispZ (libsofdec mwsfd.obj R10.1/R11b entre mwPlyGetBrightOfst et "
                 "mwPlySetDispZ ; memes 6 octets : flottant lu en ply+0x7C) ; apres le rts de "
                 "mwPlyGetBrightOfst 8C34F326 ; compilee dans tests/mwshc/sdksrc/mwsfd.c (phase 136 ; docs/240)"),
    (0x8C387186, "entree SDK: syExtChkModemCountry (libshinobi sg_exck_ R11b PSG+0x20A ; lit DSG+0xC = "
                 "8C40CAEC) ; apres le rts de syextchk_get_device_stat ; compilee dans tests/mwshc/sdksrc/sg_exck.c "
                 "(phase 136 ; docs/240)"),
    (0x8C38718C, "entree SDK: syExtChkModemSpeed (libshinobi sg_exck_ R11b PSG+0x210 ; lit DSG+0x8 = "
                 "8C40CAE8) ; apres le rts de 8C387186 ; compilee dans tests/mwshc/sdksrc/sg_exck.c (phase 136 ; docs/240)"),
    (0x8C3DD424, "entree SDK: dl_get_stats (pilote LAN dl_*) ; copie les 19 mots de dl_ctrl+44 par _quick_mvn "
                 "(jsr 8C12C250 r0=76) ; apres le rts de dl_get_config 8C3DD40E ; octets identiques dans "
                 "tests/mwshc/sdksrc/dl_card.c (phase 136 ; docs/240)"),
    (0x8C3FFF36, "entree SDK: syDds_8C3FFF36 (objet sg_syDds de l image) ; lit l octet 8C0080FC puis rend -1 ; "
                 "apres le rts de syDdsSetAppTno 8C3FFF1A ; compilee dans tests/mwshc/sdksrc/sydds.c (phase 136 ; docs/240)"),
    (0x8C3FFF42, "entree SDK: syDds_8C3FFF42 (objet sg_syDds de l image) ; meme corps que 8C3FFF36 ; apres son rts ; "
                 "compilee dans tests/mwshc/sdksrc/sydds.c (phase 136 ; docs/240)"),
]
# Bodies to trim (phase 135, docs/239-sdksrc-1-lot4.md): hand-written assembly whose entry falls
# through a conditional branch into the next symbol, and whose branch targets are the heads of the
# following labels' tails (tst ; bf chains after their rts). Ghidra puts those heads in the body of the
# entry (4 chunks of 4 bytes: njTexMemCopy 26 bytes instead of 10). `trim` (ApplyBounds post): the
# body becomes [address, next function start) and each chunk cut off goes to the function whose entry
# is the last one before it (the symbol range of the library member). address -> next start.
TRIM_STARTS = {
    0x8C38F3A0: (0x8C38F3AA, "corps borne: njTexMemCopy (libninja njTexMemCopy_.obj.elf R10.1 symbole de 10 o.) "
                             "tombe par bf non pris en 8C38F3A8 dans njTexMemCopy32 ; les tetes tst/bf 8C38F3D4 "
                             "8C38F3F2 8C38F40A 8C38F41E (apres rts) vont a njTexMemCopy32/16/8/4 (phase 135 ; docs/239)"),
    0x8C12C400: (0x8C12C408, "corps borne: _slow_strcmp1 (libsh4nlfzn __strcmp.obj R10.1 symbole de 8 o.) tombe par "
                             "bf non pris en 8C12C406 dans _quick_strcmp1 ; la boucle d'octets 8C12C474 (cible du bf "
                             "apres rts) va a _quick_strcmp1 (phase 135 ; docs/239)"),
}
# Function-pointer tables of symbols/globals.csv: name -> field names of one entry (pointer words).
FN_TABLES = {"game_mode_table": ("init", "run", "release")}
# Tables of counter sequences of Pioneer 2 (phase 12, docs/56; lecteur L): records of 0x14 bytes
# {char *name, 4 function pointers}, names "WEAPON STORE", "MEDICAL CENTER", ..., "HUNTER GUILD",
# "CHECK ROOM", "JUDGMENT"; address -> number of records (checked: name = ASCII string).
SEQ_TABLES = {0x8C3176C0: 7}
FIELDS = ["address", "action", "provenance", "confidence", "note"]
ENTRY = GAME_TEXT[0]
# Buffers in the system area that the analysis takes for a 1-byte function (phase 23, docs/88):
# deleted by ApplyBounds post; the decompiler failed on them ("Unable to resolve constructor").
DATA_BUFFERS = {
    0x8C008300: "tampon de donnees: maigo.bin y est lu par dp_program_launch avant le lancement d'un "
                "autre programme (docs/88 1); pas une fonction",
}
# Starts that the `prologue` rule proposes but that no source function has (phase 123, docs/227):
# a prologue patched in the image ([45] P9.85: the first two instructions of SHC UA_Query 8C23859C
# became `rts ; mov #0,r0`); the code after them pops r13/r14 it never pushed. Deleted by ApplyBounds
# post, like the false starts of the `thunk` rule.
PATCHED_STARTS = {
    0x8C2385A0: "faux debut: suite du prologue patche de UA_Query 8C23859C (rts et mov #0 vers r0 a la place "
                "des deux premiers empilements) : depile r13/r14 sans les empiler ([45] P9.85 ; docs/227)",
}
# Starts that the `prologue` rule proposes after an early `rts` but that continue the previous
# function (phase 129, docs/233): the code after the rts is reached by a forward conditional branch
# of the previous function and reads registers that function set (no entry of its own; one global
# symbol over both in the byte-identical Katana SDK member). Deleted by ApplyBounds post; the row
# replaces the sticky `split` of the prologue rule.
EARLY_RETURN_STARTS = {
    0x8C39914C: "faux debut: suite de njCreateLight 8C399134 apres son rts anticipe (bf.s en 8C39913E ; lit r0 "
                "r1 r2 r3 poses avant) ; un seul symbole _njCreateLight sur les deux dans libninja "
                "njCreateLight_.obj.elf (phase 129 ; docs/233)",
}
ENTRY_NOTE = ("point d'entree de 1ST_READ.BIN (debut de game_text; pointee par le mot 8C008474 de IP.BIN et "
              "par la charge utile MAINANA)")


def payload_blocks():
    """Code copied elsewhere before it runs ([45] P1.16, docs/88): blocks `payload_*` of
    symbols/memory-map.csv (tools/memory_map.py PAYLOAD_MAINANA). Never a function start here:
    every rule skips them, and existing rows inside are dropped (an exception to stickiness)."""
    with (ROOT / "symbols" / "memory-map.csv").open() as f:
        return [(int(r["start"], 16), int(r["end"], 16), r["name"]) for r in csv.DictReader(f)
                if r["name"].startswith("payload_")]


PAYLOADS = payload_blocks()


def in_payload(a):
    return next((n for lo, hi, n in PAYLOADS if lo <= a < hi), None)

rom = (ROOT / "build" / "baserom.bin").read_bytes()


def u16(a):
    return struct.unpack_from("<H", rom, a - B)[0]


def u32(a):
    return struct.unpack_from("<I", rom, a - B)[0]


def literal_pool(ranges):
    """Words read by PC-relative loads (same forward sweep as class_hierarchy.py)."""
    lits = set()
    for lo, hi in ranges:
        for pc in range(lo, hi, 2):
            if pc in lits:
                continue
            op = u16(pc)
            if op >> 12 == 0xD:
                a = (pc & ~3) + 4 + (op & 0xFF) * 4
                lits.update((a, a + 2))
            elif op >> 12 == 0x9:
                lits.add(pc + 4 + (op & 0xFF) * 2)
            elif op >> 8 == 0xC7:
                a = (pc & ~3) + 4 + (op & 0xFF) * 4
                lits.update((a, a + 2))
                k = a + 4
                while k < hi and lo <= u32(k) < hi and abs(u32(k) - pc) < 0x10000:
                    lits.update((k, k + 2))
                    k += 4
    return lits


LITS = literal_pool((GAME_TEXT, SDK_TEXT, SINIT_CODE))


def is_end(op):
    """rts, jmp @Rn, bra, braf Rn, rte."""
    return op == 0x000B or op & 0xF0FF == 0x402B or op >> 12 == 0xA or op & 0xF0FF == 0x0023 \
        or op == 0x002B


def follows_end(a):
    """Preceded (literal pool and padding aside) by an unconditional end + delay slot."""
    b = a - 2
    while b in LITS or u16(b) in (0x0009, 0x0000):
        b -= 2
    return is_end(u16(b)) or is_end(u16(b - 2))


def jmp_end(pc):
    """Address after the delay slot of the jmp @Rn that follows the mov.l at pc (None if none)."""
    n = (u16(pc) >> 8) & 0xF
    for k in range(1, 6):
        o = u16(pc + 2 * k)
        if (o >> 8) & 0xF == n and o & 0xF0FF == 0x402B:
            return pc + 2 * k + 4
    return None


def next_code(a):
    """First address at or after a that is neither a literal nor padding (None for None)."""
    if a is None:
        return None
    while a in LITS or u16(a) in (0x0009, 0x0000):
        a += 2
    return a


def after_rts(a):
    b = a - 2
    while b in LITS or u16(b) in (0x0009, 0x0000):
        b -= 2
    return u16(b) == 0x000B or u16(b - 2) == 0x000B


CORE = ((0x8C010000, 0x8C1F3000), (0x8C240000, 0x8C26C140))


def aligned(a):
    """MW core code starts on 4 bytes (docs/07); SHC islands and the SDK on 2."""
    return a % 4 == 0 if any(lo <= a < hi for lo, hi in CORE) else a % 2 == 0


def strict_prologue(a):
    op = u16(a)
    return (op == 0x4F22 or (op & 0xFF0F == 0x2F06 and 8 <= (op >> 4) & 0xF <= 14)
            or (op & 0xFF80) == 0x7F80)


def load_functions(path=None):
    funcs = {}
    with Path(path or ROOT / "symbols" / "functions.csv").open() as f:
        for r in csv.DictReader(f):
            funcs[int(r["address"], 16)] = (int(r["size"]), r["name"], r["source"])
    return funcs


class Bodies:
    def __init__(self, funcs):
        self.funcs = funcs
        self.starts = sorted(funcs)

    def containing(self, a):
        i = bisect.bisect_right(self.starts, a) - 1
        if i < 0:
            return None
        s = self.starts[i]
        return s if s < a < s + max(self.funcs[s][0], 1) else None


def sinit_entries():
    out, k = [], SINIT_TABLE
    while u32(k):
        out.append((u32(k), (k - SINIT_TABLE) // 4))
        k += 4
    return out


def fn_table_targets():
    """[(target, note)] of the non-null words of the FN_TABLES globals that point into game_text."""
    import re
    out = []
    with (ROOT / "symbols" / "globals.csv").open() as f:
        for r in csv.DictReader(f):
            if r["name"] not in FN_TABLES:
                continue
            fields = FN_TABLES[r["name"]]
            m = re.fullmatch(r"\w+\[(\d+)\]", r["type"])
            base = int(r["address"], 16)
            for i in range(int(m.group(1))):
                for j, fld in enumerate(fields):
                    t = u32(base + 4 * (len(fields) * i + j))
                    if GAME_TEXT[0] <= t < GAME_TEXT[1]:
                        out.append((t, "cible de table de fonctions %s %08X[%d].%s" % (r["name"], base, i, fld)))
    return out


def seq_table_targets():
    """[(target, note)] of the function words of SEQ_TABLES (records {name, f1..f4})."""
    out = []
    for base, n in sorted(SEQ_TABLES.items()):
        for i in range(n):
            rec = base + 0x14 * i
            p = u32(rec)
            name = rom[p - B:p - B + 32].split(b"\0")[0]
            if not (len(name) >= 2 and all(32 <= c < 127 for c in name)):
                continue
            for j in range(1, 5):
                t = u32(rec + 4 * j)
                if GAME_TEXT[0] <= t < GAME_TEXT[1]:
                    out.append((t, "cible de table de sequences %08X[%d].f%d (%s)" % (base, i, j, name.decode())))
    return out


_PTMF = {}


def ptmf_targets():
    """{target: first table word} of the pointers to member functions stored as data
    (__ptmf {this delta 0, vtable offset -1, function}, docs/45 P4.15/P4.16/P4.23): state tables of
    the enemies (TObjEnePanBARA 8C3226A0...), read by __ptmf_scall; scanned after game_text,
    4-aligned. Phase 12 (docs/56): 90 such targets were not function starts."""
    if not _PTMF:
        for off in range(GAME_TEXT[1] - B, len(rom) - 12, 4):
            if u32(B + off) == 0 and u32(B + off + 4) == 0xFFFFFFFF:
                t = u32(B + off + 8)
                if GAME_TEXT[0] <= t < GAME_TEXT[1] and t % 2 == 0:
                    _PTMF.setdefault(t, B + off)
        _PTMF[None] = None
    return {k: v for k, v in _PTMF.items() if k is not None}


ISLAND_NOTE = "debut de fonction de bibliotheque place dans un ilot SHC"


def island_starts():
    """{address: name} of the rows sdk-island (probable or certain) of symbols/sdk-analysis-names.csv
    (tools/match_sdk_libs.py --islands, phase 14, docs/63)."""
    p = ROOT / "symbols" / "sdk-analysis-names.csv"
    if not p.exists():
        return {}
    with p.open() as f:
        return {int(r["address"], 16): r["name"] for r in csv.DictReader(f)
                if r["provenance"] == "sdk-island" and r["confidence"] != "speculative"}


_PROOF_STARTS = {}


def proof_starts():
    """{address: first proof file} of the `// @addr` tags of tests/mwshc (xfail_* excluded), SHC
    islands (tests/mwshc/shc/*.c) included since phase 112, C sources of sdk_text
    (tests/mwshc/sdksrc/*.c, indicator sdk_src) since phase 136 (docs/240-sdksrc-2-lot4.md).
    Counter-proofs are excluded: file name starting with or containing `xfail` (sdksrc/dl_xfail_card.c)
    or carrying `// @expect-fail`. Read once (cached)."""
    import re
    if _PROOF_STARTS:
        return dict(_PROOF_STARTS)
    out = _PROOF_STARTS
    tests = ROOT / "tests" / "mwshc"
    for p in sorted(list(tests.glob("*.cpp")) + list(tests.glob("units/*.cpp")) + list(tests.glob("shc/*.c"))
                    + list(tests.glob("sdksrc/*.c"))):
        if "xfail" in p.name:
            continue
        text = p.read_text()
        if re.search(r"^\s*//\s*@expect-fail", text, flags=re.M):
            continue
        for m in re.finditer(r"^\s*// @addr ([0-9A-F]{8}) ", text, flags=re.M):
            out.setdefault(int(m.group(1), 16), str(p.relative_to(ROOT)))
    return dict(out)


# ----------------------------------------------------------------------------- data pointers
DATA_RANGE = (0x8C26C140, 0x8C5DDC20)       # static data after game_text (memory-map.csv)
_OP4 = {0x00, 0x01, 0x02, 0x03, 0x04, 0x05, 0x06, 0x07, 0x08, 0x09, 0x0A, 0x0B, 0x0E, 0x10, 0x11, 0x12,
        0x13, 0x15, 0x16, 0x17, 0x18, 0x19, 0x1A, 0x1B, 0x1E, 0x20, 0x21, 0x22, 0x23, 0x24, 0x25, 0x26,
        0x27, 0x28, 0x29, 0x2A, 0x2B, 0x2E, 0x32, 0x33, 0x37, 0x3E, 0x43, 0x47, 0x4E, 0x52, 0x56, 0x5A,
        0x62, 0x66, 0x6A, 0xF2, 0xF6, 0xFA}


def valid_op(op):
    """SH-4 opcode defined (compact table; undefined: 0x0000, 3nm1, 8A.., FnmF...)."""
    h, lo, lb = op >> 12, op & 0xF, op & 0xFF
    if h == 0:
        if lo in (4, 5, 6, 7, 0xC, 0xD, 0xE, 0xF):
            return True
        if lo == 2:
            return (lb >> 4) in (0, 1, 2, 3, 4) or (lb >> 4) >= 8
        if lo == 3:
            return (lb >> 4) in (0, 2, 8, 9, 0xA, 0xB, 0xC)
        if lo == 8:
            return lb in (0x08, 0x18, 0x28, 0x48, 0x58)
        if lo == 9:
            return lb in (0x09, 0x19, 0x29)
        if lo == 0xA:
            return (lb >> 4) in (0, 1, 2, 3, 5, 6, 0xF)
        return op in (0x000B, 0x001B, 0x002B)
    if h == 2:
        return lo != 3
    if h == 3:
        return lo not in (1, 9)
    if h == 4:
        return lb in _OP4 or lo in (0xC, 0xD, 0xF) or (lo in (3, 7, 0xE) and (lb >> 4) >= 8)
    if h == 8:
        return (op >> 8) & 0xF in (0, 1, 4, 5, 8, 9, 0xB, 0xD, 0xF)
    if h == 0xF:
        return lo != 0xF and not (lo == 0xD and (op >> 4) & 0xF in (7, 0xC))
    return True


def in_core(a):
    return any(lo <= a < hi for lo, hi in CORE)


def entry_problem(t):
    """None when t is a plausible SH-4 function entry, else the reason: linear decode up to the
    first unconditional end + delay slot (docs/45 P1.1, P1.2)."""
    pushes, pr, a, core = 0, False, t, in_core(t)
    while a < t + 0x1000:
        op = u16(a)
        if a in LITS:
            return "litteral avant la fin"
        if op == 0:
            return "mot nul avant la fin"
        if not valid_op(op):
            return "opcode indefini %04X" % op
        if core and (op >> 12 in (0x9, 0xB) or op & 0xF0FF in (0x0003, 0x0023)):
            return "bsr/mov.w pc/braf dans le coeur mwshc"
        if op & 0xFF0F == 0x2F06 or op & 0xFF0F == 0xFF0B:
            pushes += 1
        if op == 0x4F22:
            pr = True
        if op == 0x4F26 and not pr:
            return "lds.l @r15+,pr sans sts.l pr"
        if op & 0xF0FF == 0x60F6 and (op >> 8) & 0xF != 15:
            if not pushes:
                return "depilement sans empilement"
            pushes -= 1
        if is_end(op):
            d = u16(a + 2)
            return None if d and valid_op(d) and not is_end(d) else "delai invalide"
        a += 2
    return "pas de fin en 4 Kio"


_DATAPTR = {}


def data_pointer_targets():
    """{target: first referencing word} of the 4-aligned words of DATA_RANGE pointing into
    game_text (even address)."""
    if not _DATAPTR:
        lo, hi = GAME_TEXT
        for o in range(DATA_RANGE[0] - B, DATA_RANGE[1] - B, 4):
            v = struct.unpack_from("<I", rom, o)[0]
            if lo <= v < hi and v % 2 == 0:
                _DATAPTR.setdefault(v, B + o)
        _DATAPTR[None] = None
    return {k: v for k, v in _DATAPTR.items() if k is not None}


def is_ptr(v):
    return 0x8C000000 <= v < 0x8D000000


def data_pointer_problem(t, proved_bodies=()):
    """None when the data pointer target t passes the guards of the `data` rule, else the reason."""
    if not aligned(t):
        return "alignement"
    if t in LITS:
        return "litteral de pool"
    if is_ptr(u32(t)) and is_ptr(u32(t + 4)):
        return "table de pointeurs"
    if not follows_end(t):
        return "ne suit pas une fin de fonction"
    for s, e in proved_bodies:
        if s < t < e:
            return "dans une fonction prouvee %08X" % s
    return entry_problem(t)


DATA_REJECTS = Counter()


def candidates(funcs):
    """{address: (action, provenance, confidence, note)} proposed on this image."""
    bodies = Bodies(funcs)
    rows = {}

    def add(a, conf, note, action=None):
        if in_payload(a):
            return
        if a in funcs and action is None:
            return
        if a in rows:
            return
        if action is None:
            action = "split" if bodies.containing(a) else "create"
        rows[a] = (action, "bounds-fix", conf, note)

    # entry (phase 19, docs/88): the entry point of 1ST_READ.BIN, unconditionally. Before the
    # MAINANA payload became a data block, the auto-analysis reached it only through the payload
    # (pools 8C407E74 / 8C408F10: the loader jumps there); the other pointers (8C008474 in IP.BIN,
    # 8C400018) are data words of non-analysed blocks.
    rows[ENTRY] = ("create", "bounds-fix", "certain", ENTRY_NOTE)
    # sinit: all 41 entries, even an existing start (8C28D390 is a 1-byte undefined body)
    for a, i in sinit_entries():
        if not (a in funcs and funcs[a][0] > 1):
            rows[a] = ("create", "bounds-fix", "certain",
                       "initialiseur statique: __sinit_table 8C28FB30[%d]" % i)
    # vtable targets
    with (ROOT / "symbols" / "vtables.csv").open() as f:
        vt_rows = list(csv.DictReader(f))
    for r in vt_rows:
        v = int(r["vtable"], 16)
        for i in range(int(r["n_methods"])):
            t = u32(v + 8 + 4 * i)
            add(t, "certain", "cible de vtable %08X slot %d" % (v, i))
    # ctor/dtor of the hierarchy
    with (ROOT / "symbols" / "class-hierarchy.csv").open() as f:
        for r in csv.DictReader(f):
            for k in ("ctor", "dtor"):
                for x in filter(None, r[k].split(";")):
                    add(int(x, 16), "probable", "%s de la vtable %s (class-hierarchy.csv)" % (k, r["vtable"]))
    # function-pointer tables (first entry referencing a target wins the note)
    for a, note in fn_table_targets():
        add(a, "certain", note)
    # counter sequence tables (phase 12, docs/56)
    for a, note in seq_table_targets():
        if follows_end(a) and aligned(a):
            add(a, "certain", note)
    # ptmf (phase 12, docs/56): targets of pointers to member functions stored as data, right
    # after an end of function (the lecteur L of phase 12 found the PanBARA state table)
    for t, at in sorted(ptmf_targets().items()):
        if follows_end(t) and aligned(t):
            add(t, "certain", "pointeur de membre (ptmf {0, -1, f}) en %08X" % at)
    # proof (phase 10 US4, docs/43-proof-feedback.md): a function tagged `// @addr` in a
    # byte-identical recompilation (tests/mwshc, counter-proofs excluded) starts at that address
    for a, src in proof_starts().items():
        if a not in funcs and a not in rows:
            rows[a] = ("split" if bodies.containing(a) else "create", "proof", "certain",
                       "debut prouve par recompilation a l'octet: @addr dans %s" % src)
    # data (phase 13, docs/59): targets of data words, with guards (data_pointer_problem)
    proofs = proof_starts()
    proved = [(a, a + funcs[a][0]) for a in proofs if a in funcs]
    DATA_REJECTS.clear()
    for t, at in sorted(data_pointer_targets().items()):
        if t in funcs or t in rows:
            continue
        bad = data_pointer_problem(t, proved)
        if bad:
            DATA_REJECTS[bad.split(" %")[0].split(" 8C")[0].split(" 4")[0] if not bad.startswith("opcode") else "opcode indefini"] += 1
            continue
        add(t, "probable", "pointeur de donnees en %08X, apres une fin de fonction" % at)
    # island (phase 14, docs/63): library functions placed in the SHC islands
    for a, name in sorted(island_starts().items()):
        if a not in funcs and a not in rows and follows_end(a):
            rows[a] = ("split" if bodies.containing(a) else "create", "sdk-island", "probable",
                       "%s: %s (symbols/sdk-analysis-names.csv, tools/match_sdk_libs.py --islands)"
                       % (ISLAND_NOTE, name))
    # manual: SDK entries no rule can see (secondary entry reached by fall-through, leaf only
    # referenced from a table, prologue after a tail `bra`); lost when the analysis order
    # changes, kept here (measured, docs/19 section 3.4)
    for a, note in MANUAL:
        if a not in funcs:
            rows.setdefault(a, ("split" if bodies.containing(a) else "create", "bounds-fix",
                                "certain", note))
    # literal-pool code pointers
    lo, hi = GAME_TEXT
    uses = pool_uses()
    for v in sorted(uses):
        if tail_problem(v) is None:
            # phase 114 (docs/218): shared epilogue reached by far jumps, not a function (even
            # when Ghidra has a function there: the row deletes it)
            rows[v] = ("delete", "bounds-fix", "probable", tail_note(v))
            continue
        if v in funcs or not follows_end(v):
            continue
        refs = uses[v]
        owner = bodies.containing(v)
        # phase 15 (docs/69 §3): `mov.l lit(v),rN ; jmp @rN ; slot` followed by nothing but its
        # literal pool and padding up to v: a tail call (docs/45 P2.7) into the next function, which
        # the analysis merged into the caller (8C1C3A3C -> 8C1C3A48: g(this, a, b, 1.0f))
        tail = [(pc, k) for pc, k in refs if k == "jmp" and next_code(jmp_end(pc)) == v]
        # a far jump inside its own function is a label, not a function
        ext = [(pc, k) for pc, k in refs
               if not (k == "jmp" and (bodies.containing(pc) == owner or abs(pc - v) < 0x400))]
        if tail and not ext:
            add(v, "probable", "cible d'un saut terminal juste avant son pool (jmp en %08X): fonction "
                "suivante fondue dans l'appelant" % tail[0][0])
            continue
        if not ext:
            continue
        if owner is not None and not strict_prologue(v):
            continue          # inside a body: only a real prologue justifies a split
        kinds = Counter(k for _, k in ext)
        add(v, "probable", "pointeur de pool (%s), p. ex. charge en %08X" %
            (" ".join("%s x%d" % kv for kv in sorted(kinds.items())), ext[0][0]))
    # strict prologue right after rts (game_text and sdk_text)
    for rlo, rhi in (GAME_TEXT, SDK_TEXT):
        for pc in range(rlo, rhi, 2):
            if u16(pc) != 0x000B or pc in LITS:
                continue
            a = pc + 4
            while a < rhi and (a in LITS or u16(a) in (0x0009, 0x0000)):
                a += 2
            if a < rhi and aligned(a) and strict_prologue(a) and a not in funcs:
                add(a, "probable", "prologue apres rts en %08X" % pc)
    # call targets (jsr through a literal, bsr) in game_text, not reachable by fall-through.
    # Not in sdk_text: data tables there decode as bsr (8C408338...: "desassemblage impossible")
    for rlo, rhi in (GAME_TEXT, SDK_TEXT):
        for pc in range(rlo, rhi, 2):
            if pc in LITS:
                continue
            op = u16(pc)
            t = None
            if op >> 12 == 0xB:
                d = op & 0xFFF
                d = d - 0x1000 if d & 0x800 else d
                t = pc + 4 + 2 * d
            elif op >> 12 == 0xD:
                n = (op >> 8) & 0xF
                for k in range(1, 6):
                    o = u16(pc + 2 * k)
                    if (o >> 8) & 0xF == n and o & 0xF0FF == 0x400B:
                        t = u32((pc & ~3) + 4 + (op & 0xFF) * 4)
                        break
                    if (o >> 8) & 0xF == n and o >> 12 in (0x5, 0x6, 0x7, 0x9, 0xD, 0xE):
                        break
            if t is None or not (lo <= t < hi) or t in funcs or t in LITS or not aligned(t):
                continue
            if follows_end(t):
                add(t, "probable", "cible d'appel depuis %08X" % pc)
    # false starts: bra at the entry of the previous function (loop rotation)
    starts = bodies.starts
    for rng in (GAME_TEXT, SDK_TEXT):
        for i, a in enumerate(starts):
            if not (rng[0] <= a < rng[1]) or u16(a) >> 12 != 0xA or i + 1 >= len(starts):
                continue
            d = u16(a) & 0xFFF
            d = d - 0x1000 if d & 0x800 else d
            t = a + 4 + 2 * d
            # phase 129 (docs/233): an analysis name (sdk-analysis-names.csv) does not make a false
            # start real (fm_mem_equal 8C3856F0); IMPORTED / USER_DEFINED names are kit symbols
            if starts[i + 1] != t or t - a >= 0x400 or funcs[t][2] not in ("DEFAULT", "ANALYSIS"):
                continue
            if referenced(t, rng):
                continue
            if follows_end(t) and t != a + 4:
                # phase 113 (docs/217): an early `rts` of the loop body may precede the loop test
                # (SHC waveMail_strncmp 8C23984C): still a false start when a conditional branch
                # after t jumps back to the loop body a + 4.
                if not loop_back(t, a + 4):
                    continue
                rows[t] = ("delete", "bounds-fix", "probable",
                           "faux debut: cible du bra d'entree de %08X (rotation de boucle) apres un rts "
                           "du corps; branchement de retour vers %08X; sans autre reference" % (a, a + 4))
                continue
            rows[t] = ("delete", "bounds-fix", "probable",
                       "faux debut: cible du bra d'entree de %08X (rotation de boucle), sans autre "
                       "reference" % a)
    # data buffers that Ghidra takes for a function (phase 23): never a start
    for t, note in DATA_BUFFERS.items():
        rows[t] = ("delete", "bounds-fix", "probable", note)
    # patched prologues (phase 123): the code after the patch is not a start
    for t, note in PATCHED_STARTS.items():
        rows[t] = ("delete", "bounds-fix", "probable", note)
    # early returns (phase 129): the code after an early rts is not a start
    for t, note in EARLY_RETURN_STARTS.items():
        rows[t] = ("delete", "bounds-fix", "probable", note)
    # trimmed bodies (phase 135): the start exists, its body is cut at the next start
    for t, (_end, note) in TRIM_STARTS.items():
        rows[t] = ("trim", "bounds-fix", "certain", note)
    return rows


def trim_problem(a):
    """None if the `trim` row at a holds on the image: [a, end) ends with a conditional branch that
    falls through into end, and every chain target of the conditional branches (bt/bf, then the
    tst ; bf heads they reach) lies after end, right after an end of function."""
    if a not in TRIM_STARTS:
        return "absente de TRIM_STARTS"
    end = TRIM_STARTS[a][0]
    op = u16(end - 2)
    if op >> 8 not in (0x89, 0x8B):
        return "pas de bt/bf juste avant le debut suivant"
    seen, work = set(), [end - 2]
    while work:
        pc = work.pop()
        if pc in seen:
            continue
        seen.add(pc)
        d = u16(pc) & 0xFF
        t = pc + 4 + 2 * (d - 0x100 if d & 0x80 else d)
        if t <= end:
            return "branchement vers %08X avant le debut suivant" % t
        if not follows_end(t):
            return "tete %08X atteignable par continuite" % t
        if u16(t) >> 8 == 0xC8 and u16(t + 2) >> 8 in (0x89, 0x8B):
            work.append(t + 2)      # tst #imm,r0 ; bt/bf: next head of the chain
    return None


_POOL_USES = {}


def pool_uses():
    """{v: [(pc, kind)]} of the 32-bit literals of game_text loaded by `mov.l @(disp,PC),rN` that
    point into game_text (4-aligned, not a literal themselves); kind = `jsr` / `jmp` when rN is
    called or jumped through within 5 instructions, else `argument`."""
    if not _POOL_USES:
        lo, hi = GAME_TEXT
        for pc in range(lo, hi, 2):
            if pc in LITS:
                continue
            op = u16(pc)
            if op >> 12 != 0xD:
                continue
            v = u32((pc & ~3) + 4 + (op & 0xFF) * 4)
            if not (lo <= v < hi) or v % 4 or v in LITS:
                continue
            n = (op >> 8) & 0xF
            kind = "argument"
            for k in range(1, 6):
                o = u16(pc + 2 * k)
                if (o >> 8) & 0xF == n and o & 0xF0FF in (0x400B, 0x402B):
                    kind = "jsr" if o & 0xF0FF == 0x400B else "jmp"
                    break
                if (o >> 8) & 0xF == n and o >> 12 in (0x5, 0x6, 0x7, 0x9, 0xD, 0xE):
                    break
            _POOL_USES.setdefault(v, []).append((pc, kind))
    return _POOL_USES


TAIL_NOTE = "faux debut: queue partagee"
POP_PROBLEMS = ("lds.l @r15+,pr sans sts.l pr", "depilement sans empilement")


def tail_problem(v):
    """None when v is a shared epilogue (phase 114, `tail` rule): only reached by far jumps from
    game_text (`mov.l lit,rN ; jmp @rN`), not a proved start nor a data pointer target, after an
    end of function, and its code pops registers or PR it never pushed ([45] P1.2, P1.24). Else
    the reason."""
    refs = pool_uses().get(v)
    if not refs:
        return "pas un litteral de pool"
    if any(k != "jmp" for _, k in refs):
        return "pas seulement des sauts longs"
    if v in proof_starts():
        return "debut prouve"
    if v in data_pointer_targets() or v in ptmf_targets():
        return "pointeur de donnees"
    if not follows_end(v):
        return "atteignable par continuite"
    p = entry_problem(v)
    if p not in POP_PROBLEMS:
        return "entree plausible (%s)" % (p or "aucun defaut")
    return None


def tail_note(v):
    refs = pool_uses()[v]
    return ("%s atteinte par saut long (jmp x%d p. ex. charge en %08X) ; %s : epilogue de la fonction "
            "qui saute ici" % (TAIL_NOTE, len(refs), refs[0][0], entry_problem(v)))


def loop_back(t, body):
    """A bt/bf/bt.s/bf.s in t .. t + 0x100 whose target is body (loop test jumping back)."""
    for pc in range(t, t + 0x100, 2):
        op = u16(pc)
        if op >> 8 in (0x89, 0x8B, 0x8D, 0x8F):
            d = op & 0xFF
            if pc + 4 + 2 * (d - 0x100 if d & 0x80 else d) == body:
                return True
    return False


def early_return(t):
    """Phase 129: t follows an rts (pool and padding aside) and a forward bt/bf/bt.s/bf.s of the
    0x40 bytes before that rts jumps to t."""
    if not after_rts(t):
        return False
    for pc in range(t - 0x40, t, 2):
        op = u16(pc)
        if pc not in LITS and op >> 8 in (0x89, 0x8B, 0x8D, 0x8F):
            d = op & 0xFF
            if pc + 4 + 2 * (d - 0x100 if d & 0x80 else d) == t:
                return True
    return False


def rotated_after_rts(t, note):
    """Phase 113: delete row of a loop test placed after an rts of the loop body (note names the
    entry e whose `bra` targets t; a branch after t jumps back to e + 4)."""
    import re
    m = re.search(r"bra d'entree de ([0-9A-F]{8}) \(rotation de boucle\) apres un rts", note)
    if not m:
        return False
    e = int(m.group(1), 16)
    op = u16(e)
    if op >> 12 != 0xA:
        return False
    d = op & 0xFFF
    return e + 4 + 2 * (d - 0x1000 if d & 0x800 else d) == t and loop_back(t, e + 4)


_REFS = {}


def referenced(t, rng):
    """t appears as a literal, a bsr target, a vtable slot or an aligned data word."""
    if rng not in _REFS:
        lo, hi = rng
        refs = set()
        for pc in range(lo, hi, 2):
            op = u16(pc)
            if pc in LITS:
                if pc % 4 == 0:
                    refs.add(u32(pc))
                continue
            if op >> 12 == 0xB:
                d = op & 0xFFF
                d = d - 0x1000 if d & 0x800 else d
                refs.add(pc + 4 + 2 * d)
        for o in range(0x26C140, len(rom) - 3, 4):
            v = struct.unpack_from("<I", rom, o)[0]
            if lo <= v < hi:
                refs.add(v)
        _REFS[rng] = refs
    return t in _REFS[rng]


def read_csv():
    if not OUT.exists():
        return {}
    with OUT.open() as f:
        return {int(r["address"], 16): (r["action"], r["provenance"], r["confidence"], r["note"])
                for r in csv.DictReader(f)}


def write_csv(rows):
    with OUT.open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(FIELDS)
        for a in sorted(rows):
            w.writerow(["%08X" % a, *rows[a]])


def check(rows):
    """Every row still holds on the image (independent of Ghidra's current state)."""
    errors = 0
    sinit = {a for a, _ in sinit_entries()}
    tables = {a for a, _ in fn_table_targets()} | {a for a, _ in seq_table_targets()}
    proofs = proof_starts()
    for a, (action, prov, conf, note) in sorted(rows.items()):
        bad = None
        if action not in ("create", "split", "delete", "trim"):
            bad = "action inconnue"
        elif action == "trim" and trim_problem(a):
            bad = "corps borne: %s" % trim_problem(a)
        elif a in TRIM_STARTS and action != "trim":
            bad = "corps borne: ligne trim attendue"
        elif conf not in ("certain", "probable", "speculative"):
            bad = "confiance inconnue"
        elif a % 2 or a in LITS:
            bad = "adresse impaire ou litteral"
        elif note.startswith("point d'entree") and a != ENTRY:
            bad = "pas le point d'entree de 1ST_READ.BIN"
        elif in_payload(a):
            bad = "dans la charge utile %s (memory-map.csv, docs/88)" % in_payload(a)
        elif note.startswith("initialiseur statique") and a not in sinit:
            bad = "absente de __sinit_table"
        elif note.startswith("tampon de donnees") and a not in DATA_BUFFERS:
            bad = "tampon de donnees inconnu"
        elif note.startswith(TAIL_NOTE) and (action != "delete" or tail_problem(a)):
            bad = "queue partagee: %s" % (tail_problem(a) or "action %s" % action)
        elif a in PATCHED_STARTS and (action != "delete" or u16(a - 4) != 0x000B or u16(a - 2) != 0xE000):
            bad = "prologue patche: ligne delete attendue juste apres rts ; mov #0,r0"
        elif a in EARLY_RETURN_STARTS and (action != "delete" or not early_return(a)):
            bad = "retour anticipe: ligne delete attendue, cible d'un branchement conditionnel avant juste apres un rts"
        elif action == "delete" and follows_end(a) and u16(a - 4) >> 12 != 0xA and a not in DATA_BUFFERS \
                and a not in PATCHED_STARTS and a not in EARLY_RETURN_STARTS \
                and not rotated_after_rts(a, note) and not note.startswith(TAIL_NOTE):
            bad = "faux debut precede d'une fin de fonction"
        elif note.startswith("pointeur de pool") and tail_problem(a) is None:
            bad = "queue partagee (regle tail), pas une entree: ligne delete attendue"
        elif note.startswith("prologue") and not (strict_prologue(a) and after_rts(a)):
            bad = "pas de prologue apres rts"
        elif note.startswith("prologue") and not aligned(a):
            bad = "mauvais alignement"
        elif note.startswith("pointeur de membre") and a not in ptmf_targets():
            bad = "plus cible d'un pointeur de membre"
        elif note.startswith("cible de table") and a not in tables:
            bad = "absente de la table de fonctions"
        elif note.startswith("pointeur de donnees") and a not in data_pointer_targets():
            bad = "plus cible d'un mot de donnees"
        elif note.startswith("pointeur de donnees") and data_pointer_problem(a):
            bad = "garde-fou de la regle data: %s" % data_pointer_problem(a)
        elif note.startswith(ISLAND_NOTE) and a not in island_starts():
            bad = "plus dans les lignes sdk-island de sdk-analysis-names.csv"
        elif note.startswith(ISLAND_NOTE) and not follows_end(a):
            bad = "atteignable par continuite"
        elif note.startswith("debut prouve") and a not in proofs:
            bad = "plus etiquete @addr dans tests/mwshc"
        elif note.startswith(("pointeur de pool", "cible d'appel", "cible de table", "pointeur de membre",
                              "pointeur de donnees")) \
                and not follows_end(a):
            bad = "atteignable par continuite"
        if bad:
            errors += 1
            print("ERREUR %08X %s: %s" % (a, action, bad))
    # completeness (phase 12, docs/56-proof-feedback-2.md): every proved start is either a
    # function of the export or a row of the CSV; docs/49 found 7 proved functions missing because
    # the CSV was only checked, never refreshed (fix: run tools/function_bounds.py)
    funcs = load_functions()
    for a, src in sorted(proofs.items()):
        if a not in rows and a not in funcs:
            errors += 1
            print("ERREUR %08X: debut prouve (%s) absent du CSV et de functions.csv "
                  "(lancer tools/function_bounds.py)" % (a, src))
    return errors


def stats(rows, label):
    c = Counter((r[0], r[3].split(":")[0].split(" (")[0].split(" de la ")[0]
                 .replace("cible de vtable", "vtable").split(" p.")[0]) for r in rows.values())
    by_action = Counter(r[0] for r in rows.values())
    print("%s: %d lignes (%s)" % (label, len(rows), ", ".join("%s=%d" % kv for kv in sorted(by_action.items()))))
    cat = Counter()
    for action, prov, conf, note in rows.values():
        key = ("sinit" if note.startswith("initialiseur") else
               "vtable" if note.startswith("cible de vtable") else
               "hierarchy" if "class-hierarchy" in note else
               "pool" if note.startswith("pointeur de pool") else
               "prologue" if note.startswith("prologue") else
               "tail" if note.startswith(TAIL_NOTE) else
               "thunk" if note.startswith("faux debut") else
               "appel" if note.startswith("cible d'appel") else
               "table" if note.startswith("cible de table") else
               "ptmf" if note.startswith("pointeur de membre") else
               "donnees" if note.startswith("pointeur de donnees") else
               "manuel" if note.startswith("entree") else
               "preuve" if note.startswith("debut prouve") else "autre")
        cat[(key, action)] += 1
    for (k, a), n in sorted(cat.items()):
        print("  %-10s %-6s %5d" % (k, a, n))


def compare(path_a, path_b):
    """Effect of the bounds: export A (without) vs export B (with), by rule and zone."""
    a, b = load_functions(path_a), load_functions(path_b)
    rows = read_csv()

    def zone(x):
        return ("game_text" if GAME_TEXT[0] <= x < GAME_TEXT[1] else
                "sinit" if SINIT_CODE[0] <= x < SINIT_CODE[1] else
                "sdk_text" if SDK_TEXT[0] <= x < SDK_TEXT[1] else "autre")

    lost, gained = sorted(set(a) - set(b)), sorted(set(b) - set(a))
    print("A %s: %d fonctions, %d octets" % (path_a, len(a), sum(v[0] for v in a.values())))
    print("B %s: %d fonctions, %d octets" % (path_b, len(b), sum(v[0] for v in b.values())))
    print("gagnees %d: %s" % (len(gained), ", ".join("%s/%s %d" % (k + (n,)) for k, n in sorted(
        Counter((rows[x][0] if x in rows else "analyse", zone(x)) for x in gained).items()))))
    print("perdues %d: %s" % (len(lost), ", ".join("%s/%s %d" % (k + (n,)) for k, n in sorted(
        Counter((rows[x][0] if x in rows else "analyse", zone(x)) for x in lost).items()))))
    for x in lost:
        if x not in rows:
            print("  perdue hors CSV: %08X %s" % (x, a[x][1]))
    miss = [x for x, r in rows.items() if r[0] != "delete" and x not in b]
    kept = [x for x, r in rows.items() if r[0] == "delete" and x in b]
    print("lignes create/split absentes de B: %d ; faux debuts encore dans B: %d" % (len(miss), len(kept)))
    for x in miss + kept:
        print("  %08X %s" % (x, rows[x][0]))
    sdk = Counter(v[2] for x, v in b.items() if SDK_TEXT[0] <= x < SDK_TEXT[1])
    sdk_a = Counter(v[2] for x, v in a.items() if SDK_TEXT[0] <= x < SDK_TEXT[1])
    print("sdk_text: A %s ; B %s" % (dict(sorted(sdk_a.items())), dict(sorted(sdk.items()))))


def explain_lost(path_before, path_after):
    """Functions of the pre-foundation auto-analysis missing after it, by kind of reference."""
    a, b = load_functions(path_before), load_functions(path_after)
    pool = {u32(x) for x in LITS if x % 4 == 0}
    rows = read_csv()
    lost = sorted(set(a) - set(b))
    print("avant %d, apres %d, perdues %d, gagnees %d" % (len(a), len(b), len(lost), len(set(b) - set(a))))
    c = Counter(("litteral de pool" if x in pool else "sans reference", 
                 rows[x][3].split(" (")[0].split(" en ")[0] if x in rows else "hors CSV") for x in lost)
    for k, n in sorted(c.items()):
        print("  %-18s %-28s %d" % (k + (n,)))
    for x in lost:
        if x not in pool:
            print("  sans reference: %08X" % x)
    return lost


def main():
    if "--compare" in sys.argv:
        i = sys.argv.index("--compare")
        compare(sys.argv[i + 1], sys.argv[i + 2])
        return 0
    if "--explain-lost" in sys.argv:
        i = sys.argv.index("--explain-lost")
        explain_lost(sys.argv[i + 1], sys.argv[i + 2])
        return 0
    import proof_sources
    proof_sources.guard("function_bounds", "symbols/function-bounds.csv")
    old = read_csv()
    if "--check" in sys.argv:
        stats(old, "function-bounds.csv")
        e = check(old)
        print("function_bounds --check: %s (%d erreurs)" % ("OK" if e == 0 else "ECHEC", e))
        return 1 if e else 0
    path = sys.argv[sys.argv.index("--functions") + 1] if "--functions" in sys.argv else None
    new = candidates(load_functions(path))
    rows = dict(new)
    rows.update(old)          # sticky: existing rows win
    for a, r in sorted(new.items()):
        # phase 114 (docs/218): except a `tail` delete over the old `create` of a pool target
        if r[3].startswith(TAIL_NOTE) and a in old and old[a][0] != "delete":
            rows[a] = r
            print("  %08X: ligne %s remplacee par la regle tail (queue partagee)" % (a, old[a][0]))
    for a in TRIM_STARTS:
        rows[a] = new[a]        # phase 135: the trim row is not a start, never sticky over another
    for a, note in EARLY_RETURN_STARTS.items():
        # phase 129 (docs/233): the delete row replaces the sticky `split` of the prologue rule
        if a in old and old[a][0] != "delete":
            rows[a] = new[a]
            print("  %08X: ligne %s remplacee (retour anticipe, faux debut)" % (a, old[a][0]))
    dropped = sorted(a for a in rows if in_payload(a))
    for a in dropped:         # except inside a copied payload (docs/88)
        del rows[a]
    if dropped:
        print("  %d ligne(s) retiree(s) dans une charge utile: %s" % (
            len(dropped), " ".join("%08X" % a for a in dropped)))
    write_csv(rows)
    stats(rows, "function-bounds.csv")
    print("  dont %d nouvelles lignes, %d conservees" % (len(set(rows) - set(old)), len(old)))
    if DATA_REJECTS:
        print("  regle data: cibles rejetees par les garde-fous: %s" % ", ".join(
            "%s=%d" % kv for kv in sorted(DATA_REJECTS.items())))
    return 1 if check(rows) else 0


if __name__ == "__main__":
    sys.exit(main())
