/* symbols/types/base.h -- base types for PSO Ver.2 DC USA (2OEF), SH-4 little-endian, 32-bit.
 * Parsed by tools/ghidra/ApplyTypes.java (Ghidra C parser) and checked by tools/check_types.py
 * (host gcc -m32). Hand-written. No system #include, no C++.
 * Order of parsing: base.h, objects.h, commands.h. */

typedef unsigned char u8;          // size 0x1
typedef signed char s8;            // size 0x1
typedef unsigned short u16;        // size 0x2
typedef signed short s16;          // size 0x2
typedef unsigned int u32;          // size 0x4
typedef signed int s32;            // size 0x4
typedef unsigned long long u64;    // size 0x8
typedef signed long long s64;      // size 0x8
typedef float f32;                 // size 0x4
typedef double f64;                // size 0x8

/* Phase 41 (docs/143-signatures-13.md AB1): small structures passed by value (8 bytes, docs/45
 * P2.13). The caller reserves an 8-byte argument area (`add #-8,r15`), stores both words and
 * releases it after the call; the callee reads its incoming stack. */
typedef struct Attack Attack;
typedef struct ChatOptions ChatOptions;
typedef struct PlayerTag PlayerTag;

/* Attack / status effect descriptor. source: tests/mwshc/units/TItemEffHeaven.cpp and TTec*.cpp
 * (`struct Attack { long type; float power; }`, slot 25 receive_attack, byte-identical), newserv
 * G_AddOrRemoveStatusEffect_6x0C_6x0D {effect_type; amount}: sub6x0C_handler 8C029C3C copies the
 * two words from the command (+4) to player_add_status_effect 8C029CF0. */
struct Attack { // size 0x8
    /* 0x0000 */ s32 type;                       // source: proofs TItemEffHeaven.cpp; usage 8C029CF2 (switch 2..18), 8C047EF4 cmp/eq #8 [probable]
    /* 0x0004 */ f32 power;                      // source: proofs TItemEffHeaven.cpp; usage 8C047EA8 fmov + fcmp/gt (clamped to 0) [probable]
};

/* Options of TProtocol_send_chat 8C02E95C. source: tests/mwshc/units/gap_8C21C85C.cpp (decl, call
 * 8C21CD02: mov.b 0,@r15 ; mov.b 0,@(1,r15) ; mov.w 0,@(2,r15) ; mov.l 0,@(4,r15)); the callee copies
 * both words to the command +4 (newserv SC_TextHeader_01_06_11_B0_EE {unused; guild_card_number}). */
struct ChatOptions { // size 0x8
    /* 0x0000 */ s8 a;                           // source: gap_8C21C85C.cpp; usage 8C21CCE8 mov.b [probable]
    /* 0x0001 */ s8 b;                           // source: gap_8C21C85C.cpp; usage 8C21CCEC mov.b [probable]
    /* 0x0002 */ s16 c;                          // source: gap_8C21C85C.cpp; usage 8C21CCEE mov.w [probable]
    /* 0x0004 */ s32 d;                          // source: gap_8C21C85C.cpp; usage 8C21CCF0 mov.l [probable]
};

/* Player tag and guild card number of TProtocol (+0xA6C). source: tests/mwshc/units/unit_8C217FD0.cpp
 * (decl, call 8C21838A copies TProtocol +0xA6C / +0xA70); TProtocol_send_find_user 8C02F304 copies
 * both words to the command 40 +4 (newserv C_GuildCardSearch_40 {player_tag;
 * searcher_guild_card_number}). */
struct PlayerTag { // size 0x8
    /* 0x0000 */ s32 tag;                        // source: unit_8C217FD0.cpp; newserv player_tag; usage 8C02F33A [probable]
    /* 0x0004 */ s32 number;                     // source: unit_8C217FD0.cpp; newserv searcher_guild_card_number; usage 8C02F33E [probable]
};
