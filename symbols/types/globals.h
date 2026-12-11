/* symbols/types/globals.h -- types of the typed global variables (symbols/globals.csv) of PSO Ver.2
 * DC USA (2OEF). Hand-written, phase 3 / US2 (docs/13-globals.md).
 * Parsed after base.h, objects.h and classes.h (it uses u8..u32, TObject and the classes) by tools/ghidra/ApplyGlobals.java;
 * sizes and offsets checked with gcc -m32 by tools/check_globals.py.
 * Same conventions as objects.h: every field carries its offset and its source, "// size 0xNN" is
 * the total size, unknown bytes are explicit _pad_XXXX. Abbreviations of sources:
 *   pso-gc   ../misc/pso-gc/include/pso/<file>.h (GameCube decompilation, same framework)
 *   doc06    docs/06-semantic-names.md ; doc07 docs/07-compiler.md
 *   code     DC v2 machine code, address given
 *   alloc    size passed to THeap_heap_alloc(obj_heap, size) just before the constructor call, equal
 *            to the u16 the constructor writes at +0x1E, and consistent with the heap block size
 *            align16(size + 8) found at object-4 in the dumps (tools/check_globals.py)
 * Confidence in brackets: [certain] [probable] [speculative]. */

/* ------------------------------------------------------------------------------------------ */
/* Runtime of the compiler (doc07). */

/* A static initializer of the table __sinit_table 8C28FB30 (zero-terminated). */
typedef void (*StaticInitFn)(void);

/* Node of __global_destructor_chain 8C4EC920. source: pso-gc src/Runtime/global_destructor_chain.c;
 * code __register_global_object 8C18E880 writes next/destructor/object at +0/+4/+8 [certain] */
typedef struct GlobalDestructorChain GlobalDestructorChain;
struct GlobalDestructorChain { // size 0xC
    /* 0x0000 */ GlobalDestructorChain *next; // source: code 8C18E880 [certain]
    /* 0x0004 */ void *destructor;            // source: code 8C18E880; called as dtor(object, -1) by 8C18E4A4 [certain]
    /* 0x0008 */ void *object;                // source: code 8C18E880 [certain]
};

/* ------------------------------------------------------------------------------------------ */
/* Allocators. */

/* THeap (obj_heap 8C4EA2E0, alt_heap 8C4EA2E4). source: pso-gc THeap.h; doc06 (THeap is almost
 * identical to GC). Dumps: heap_nodes points into the heap, align = 0x10. */
typedef struct THeapNode THeapNode;
struct THeapNode { // size 0x8
    /* 0x0000 */ THeapNode *next;      // source: pso-gc heap_node::next [probable]
    /* 0x0004 */ u32 remaining_size;   // source: pso-gc heap_node::remaining_size [probable]
};

typedef struct THeap { // size 0x14
    /* 0x0000 */ THeapNode *heap_nodes; // source: pso-gc [probable]
    /* 0x0004 */ u32 mbr_0x04;          // source: pso-gc (unnamed member) [speculative]
    /* 0x0008 */ u32 align;             // source: pso-gc; dumps: 0x10 for both heaps [probable]
    /* 0x000C */ u32 mbr_0x0C;          // source: pso-gc (unnamed member) [speculative]
    /* 0x0010 */ u32 mbr_0x10;          // source: pso-gc (unnamed member) [speculative]
} THeap;

/* Block header of the SDK allocator malloc9/free9 (8C379C6A/8C379D38): a K&R-style circular free
 * list; sizes are counted in 32-byte units and the header takes one unit. source: code malloc9
 * ((size + 0x1F) >> 5) + 1 units, returns header + 0x20) and its init 8C379B88 [certain] */
typedef struct Malloc9Header Malloc9Header;
struct Malloc9Header { // size 0x20
    /* 0x0000 */ Malloc9Header *next;  // source: code 8C379C6A (*freep) [certain]
    /* 0x0004 */ u32 units;            // source: code 8C379C6A (compared with the request) [certain]
    /* 0x0008 */ u8 _pad_0008[0x18];
};

/* ------------------------------------------------------------------------------------------ */
/* Subcommand (6x/60/62/6C/6D) dispatch table, subcommand_handlers 8C2F8E2C. source: code 8C037048
 * and 8C036E90 (loop until subcommand == 0, test flags against a per-location mask, call handler);
 * newserv notes/handler-tables.txt (flags: 1 lobby, 2 game on Pioneer 2, 4 game elsewhere) [certain] */
typedef struct SubcommandHandlerEntry { // size 0x8
    /* 0x0000 */ u16 subcommand;       // source: code 8C037048 [certain]
    /* 0x0002 */ u16 flags;            // source: code 8C037048; newserv handler-tables.txt [certain]
    /* 0x0004 */ void *handler;        // source: code 8C037048; newserv labels sub6xNN_handler [certain]
} SubcommandHandlerEntry;

/* ------------------------------------------------------------------------------------------ */
/* Game object classes known only by their vtable and their allocation size. The body after the
 * TObject header is not described: only the size is (see "alloc" above). */


/* ------------------------------------------------------------------------------------------ */
/* Phase 6 / US4 (docs/27-globals.md). */

/* SDK Ninja: NJS_ARGB and NJS_SCREEN (Ninja library reference; njSetConstantMaterial 8C399030 copies
 * 4 floats a, r, g, b; njSetScreen is called with &camera_screen) [probable] */
typedef struct NjsArgb { // size 0x10
    /* 0x0000 */ f32 a;                // source: Ninja NJS_ARGB; code 8C399030 [probable]
    /* 0x0004 */ f32 r;                // source: Ninja NJS_ARGB [probable]
    /* 0x0008 */ f32 g;                // source: Ninja NJS_ARGB [probable]
    /* 0x000C */ f32 b;                // source: Ninja NJS_ARGB [probable]
} NjsArgb;

typedef struct NjsScreen { // size 0x14
    /* 0x0000 */ f32 dist;             // source: Ninja NJS_SCREEN [probable]
    /* 0x0004 */ f32 w;                // source: Ninja NJS_SCREEN; dumps 640.0 [probable]
    /* 0x0008 */ f32 h;                // source: Ninja NJS_SCREEN; dumps 480.0 [probable]
    /* 0x000C */ f32 cx;               // source: Ninja NJS_SCREEN [probable]
    /* 0x0010 */ f32 cy;               // source: Ninja NJS_SCREEN [probable]
} NjsScreen;

/* SDK Shinobi: PDS_PERIPHERAL, returned by pdGetPeripheral (sg_pad.h of the Katana SDK). Dumps: id =
 * support = 0x000F06FE for the standard controller, name and info point into the SDK .bss [probable] */
typedef struct PdsPeripheral { // size 0x34
    /* 0x0000 */ u32 id;               // source: Shinobi PDS_PERIPHERAL [probable]
    /* 0x0004 */ u32 support;          // source: Shinobi PDS_PERIPHERAL [probable]
    /* 0x0008 */ u32 on;               // source: Shinobi PDS_PERIPHERAL; buttons held, code 8C09A818 [probable]
    /* 0x000C */ u32 off;              // source: Shinobi PDS_PERIPHERAL [probable]
    /* 0x0010 */ u32 press;            // source: Shinobi PDS_PERIPHERAL; code 8C015CC0 tests press & 0x400 [probable]
    /* 0x0014 */ u32 release;          // source: Shinobi PDS_PERIPHERAL [probable]
    /* 0x0018 */ u16 r;                // source: Shinobi PDS_PERIPHERAL (right trigger) [probable]
    /* 0x001A */ u16 l;                // source: Shinobi PDS_PERIPHERAL (left trigger) [probable]
    /* 0x001C */ s16 x1;               // source: Shinobi PDS_PERIPHERAL [probable]
    /* 0x001E */ s16 y1;               // source: Shinobi PDS_PERIPHERAL [probable]
    /* 0x0020 */ s16 x2;               // source: Shinobi PDS_PERIPHERAL [probable]
    /* 0x0022 */ s16 y2;               // source: Shinobi PDS_PERIPHERAL [probable]
    /* 0x0024 */ char *name;           // source: Shinobi PDS_PERIPHERAL [probable]
    /* 0x0028 */ void *extend;         // source: Shinobi PDS_PERIPHERAL [probable]
    /* 0x002C */ u32 old;              // source: Shinobi PDS_PERIPHERAL [probable]
    /* 0x0030 */ void *info;           // source: Shinobi PDS_PERIPHERAL [probable]
} PdsPeripheral;

/* Phase 10 (docs/43-proof-feedback.md): the pad state of the game at 8C42D6A0 is one structure of 0x14C
 * bytes, not an array of 4 pointers: the window units (byte-identical recompilations including
 * tests/mwshc/include/game.h, TWindowSubAreaMap, TShopWindowBase, TWindowMessagePage) read the pressed
 * buttons at +0x28 and pass +0x110 to pad_pressed_dir 8C01D8A8, through the single base 8C42D6A0. Layout
 * from pad_states_clear 8C01D9DC (4 states of 0x3C from +0x20, then 15 words copied to +0x110),
 * pad_assign_connected_peripherals 8C01DA7C (+0x00 pointers, +0x10 flags) and pad_update_states 8C01DAF0. */
typedef struct PadButtons { // size 0x3C
    /* 0x0000 */ u32 on;               // source: code 8C01D9DC (default from 8C2EEEC8+8 = PDS on), 8C01DAF0 [probable]
    /* 0x0004 */ u32 off;              // source: code 8C01D9DC (PDS off) [probable]
    /* 0x0008 */ u32 press;            // source: code 8C01D9DC (PDS press); read at 8C42D6C8 by the menus [probable]
    /* 0x000C */ u32 release;          // source: code 8C01D9DC (PDS release) [probable]
    /* 0x0010 */ u16 r;                // source: code 8C01D9DC (PDS r, +0x18 of the peripheral) [probable]
    /* 0x0012 */ u16 l;                // source: code 8C01D9DC (PDS l, +0x1A) [probable]
    /* 0x0014 */ s16 x1;               // source: code 8C01D9DC (PDS x1, +0x1C) [probable]
    /* 0x0016 */ s16 y1;               // source: code 8C01D9DC (PDS y1, +0x1E) [probable]
    /* 0x0018 */ u32 f_0018;           // source: code 8C01D9DC (cleared) [speculative]
    /* 0x001C */ f32 f_001C;           // source: code 8C01D9DC (fmov fr0 = 0.0) [speculative]
    /* 0x0020 */ u16 hold_counters[10]; // source: code 8C01D9DC (10 u16 cleared); pad_check_repeat 8C01D7BC [probable]
    /* 0x0034 */ u32 held_mask;        // source: code pad_held_dir 8C01D88C (& +0x34) [probable]
    /* 0x0038 */ u32 pressed_mask;     // source: code pad_pressed_dir 8C01D8A8, pad_check_repeat 8C01D7BC (& +0x38) [probable]
} PadButtons;

typedef struct PadSystem { // size 0x14C
    /* 0x0000 */ PdsPeripheral *peripherals[4]; // source: code pad_init 8C01D988 (pdGetPeripheral), 8C01DA7C (connected first, else the idle record 8C2EEEC8) [probable]
    /* 0x0010 */ u32 connected[4];     // source: code 8C01DA7C (1 when info bit 0 is set, else 0) [probable]
    /* 0x0020 */ PadButtons pads[4];   // source: code 8C01D9DC (4 x 0x3C), 8C01DAF0 [probable]
    /* 0x0110 */ PadButtons keyboard;  // source: code 8C01D9DC (copy of 15 words), keyboard_update_state 8C01DEA8; passed to pad_pressed_dir (TMovie_run_task) [probable]
} PadSystem;

/* Parameter files of the disc loaded in the heap (docs/21-data-tables.md, --heap). */

/* A REL file loaded by 8C193BC0(RelFile *, name, max_size): data = decompressed file (operator new[]),
 * root = data + root offset of the REL footer. Allocated by malloc9(8) (8C1583D4, 8C07D290) [certain] */
typedef struct RelFile { // size 0x8
    /* 0x0000 */ u8 *data;             // source: code 8C193BC0 (*this = new[max_size]) [certain]
    /* 0x0004 */ void *root;           // source: code 8C193BC0 (this[1] = root); dumps: ItemPMT.prs data + 0x5F6C [certain]
} RelFile;

/* Root of ItemPMT.prs (DC v2). source: newserv src/ItemParameterTable.cc RootV2 (offsets 0x5AFC...
 * of the DC v2 column); every pointer is relocated (data + newserv offset in the 23 dumps,
 * tools/check_globals.py) [certain] */
typedef struct ItemPMTRoot { // size 0x44
    /* 0x0000 */ u32 entry_count;                  // source: newserv RootV2 (0x13 in the dumps) [certain]
    /* 0x0004 */ void *weapon_table;               // source: newserv RootV2 (+0x5AFC) [certain]
    /* 0x0008 */ void *armor_table;                // source: newserv RootV2 (+0x5A5C) [certain]
    /* 0x000C */ void *unit_table;                 // source: newserv RootV2 (+0x5A6C) [certain]
    /* 0x0010 */ void *tool_table;                 // source: newserv RootV2 (+0x5A7C) [certain]
    /* 0x0014 */ void *mag_table;                  // source: newserv RootV2 (+0x5A74) [certain]
    /* 0x0018 */ u8 *weapon_kind_table;            // source: newserv RootV2 (+0x3DF8); code 8C158810 reads bytes [certain]
    /* 0x001C */ void *photon_color_table;         // source: newserv RootV2 (+0x2E4C); code 8C158494 (entries of 0x24) [certain]
    /* 0x0020 */ void *weapon_range_table;         // source: newserv RootV2 (+0x32CC); code 8C1585BC (entries of 0x14) [certain]
    /* 0x0024 */ void *weapon_sale_divisor_table;  // source: newserv RootV2 (+0x3E84) [certain]
    /* 0x0028 */ void *non_weapon_sale_divisor_table; // source: newserv RootV2 (+0x40A8) [certain]
    /* 0x002C */ void *mag_feed_table;             // source: newserv RootV2 (+0x5F4C) [certain]
    /* 0x0030 */ u8 *star_value_table;             // source: newserv RootV2 (+0x4378) [certain]
    /* 0x0034 */ void *special_table;              // source: newserv RootV2 (+0x4540) [certain]
    /* 0x0038 */ void *weapon_effect_table;        // source: newserv RootV2 (+0x45E4) [certain]
    /* 0x003C */ void *stat_boost_table;           // source: newserv RootV2 (+0x58DC) [certain]
    /* 0x0040 */ void *shield_effect_table;        // source: newserv RootV2 (+0x5704) [certain]
} ItemPMTRoot;

/* Entries of the flat parameter files; only the size is known (file size / entry count, stride used by
 * the code) [certain for the size] */
typedef struct ItemMagMotionEntry { // size 0x64
    /* 0x0000 */ u8 _pad_0000[0x64];   // source: ItemMagMotion.dat (9000 = 90 x 100); code 8C1F2D9C (index * 100)
} ItemMagMotionEntry;

typedef struct ItemShieldEntry { // size 0x2C
    /* 0x0000 */ u8 _pad_0000[0x2C];   // source: ItemShieldEntry.dat (2200 = 50 x 0x2C); code TItemProShield_ctor 8C0E86C4 (index * 0x2C)
} ItemShieldEntry;

typedef struct FogEntry { // size 0x40
    /* 0x0000 */ u8 _pad_0000[0x40];   // source: FogEntry.dat (0x1000 = 64 x 0x40); code 8C122848 (index * 0x40)
} FogEntry;

typedef struct ParticleEntry { // size 0x98
    /* 0x0000 */ u8 _pad_0000[0x98];   // source: ParticleEntry.dat (77824 = 512 x 0x98); code 8C0A79C4 (index * 0x98)
} ParticleEntry;

typedef struct LightEntry { // size 0x44
    /* 0x0000 */ u8 _pad_0000[0x44];   // source: code 8C014028 (0x36 entries of 0x44 = 0xE58 bytes, lightentry.bin)
} LightEntry;

/* BattleParamEntry*.dat: the game loads the whole file (0xF600) in a temporary buffer and copies the
 * slice of one difficulty in a 0x3D80-byte buffer (8C179A10). source: newserv src/BattleParamsIndex.hh
 * (Table: stats [4][0x60] at 0, attack_data at 0x3600, resist_data at 0x7E00, movement_data at 0xAE00);
 * dumps: the slice is identical to BattleParamEntry_on.dat (online) or BattleParamEntry.dat
 * (pso-ram.bin, offline) [certain] */
typedef struct BattleParamStats { // size 0x24
    /* 0x0000 */ u16 atp;              // source: newserv PlayerStats.char_stats [certain]
    /* 0x0002 */ u16 mst;              // source: newserv [certain]
    /* 0x0004 */ u16 evp;              // source: newserv [certain]
    /* 0x0006 */ u16 hp;               // source: newserv [certain]
    /* 0x0008 */ u16 dfp;              // source: newserv [certain]
    /* 0x000A */ u16 ata;              // source: newserv [certain]
    /* 0x000C */ u16 lck;              // source: newserv [certain]
    /* 0x000E */ u16 esp;              // source: newserv [certain]
    /* 0x0010 */ f32 attack_range;     // source: newserv [probable]
    /* 0x0014 */ f32 knockback_range;  // source: newserv [probable]
    /* 0x0018 */ u32 level;            // source: newserv (tech level for enemies) [probable]
    /* 0x001C */ u32 exp;              // source: newserv [certain]
    /* 0x0020 */ u32 meseta;           // source: newserv (TP for enemies) [probable]
} BattleParamStats;

typedef struct BattleParamAttack { // size 0x30
    /* 0x0000 */ s16 min_atp;          // source: newserv BattleParamsIndex::AttackData [certain]
    /* 0x0002 */ s16 max_atp;          // source: newserv [certain]
    /* 0x0004 */ s16 min_ata;          // source: newserv [certain]
    /* 0x0006 */ s16 max_ata;          // source: newserv [certain]
    /* 0x0008 */ f32 distance_x;       // source: newserv [probable]
    /* 0x000C */ u32 angle;            // source: newserv (out of 0x10000) [probable]
    /* 0x0010 */ f32 distance_y;       // source: newserv [probable]
    /* 0x0014 */ u8 _pad_0014[0x1C];   // source: newserv unknown_a8..a16
} BattleParamAttack;

typedef struct BattleParamResist { // size 0x20
    /* 0x0000 */ s16 evp_bonus;        // source: newserv BattleParamsIndex::ResistData [certain]
    /* 0x0002 */ u16 efr;              // source: newserv [certain]
    /* 0x0004 */ u16 eic;              // source: newserv [certain]
    /* 0x0006 */ u16 eth;              // source: newserv [certain]
    /* 0x0008 */ u16 elt;              // source: newserv [certain]
    /* 0x000A */ u16 edk;              // source: newserv [certain]
    /* 0x000C */ u8 _pad_000C[0x10];   // source: newserv unknown_a6..a9
    /* 0x001C */ s32 dfp_bonus;        // source: newserv [certain]
} BattleParamResist;

typedef struct BattleParamMovement { // size 0x30
    /* 0x0000 */ f32 fparam[6];        // source: newserv BattleParamsIndex::MovementData fparam1..6 [certain]
    /* 0x0018 */ s32 iparam[6];        // source: newserv iparam1..6; code TObjEneDarkGunner_run_task reads +0x20 as int [certain]
} BattleParamMovement;

typedef struct BattleParamTable { // size 0x3D80
    /* 0x0000 */ BattleParamStats stats[0x60];       // source: code 8C179728 (base) [certain]
    /* 0x0D80 */ BattleParamAttack attack[0x60];     // source: code 8C179728 (base + 0xD80) [certain]
    /* 0x1F80 */ BattleParamResist resist[0x60];     // source: code 8C179728 (base + 0x1F80) [certain]
    /* 0x2B80 */ BattleParamMovement movement[0x60]; // source: code 8C179728 (base + 0x2B80) [certain]
} BattleParamTable;

/* Map entities of the current game (all floors), DAT format of newserv src/Map.hh (ObjectSetEntry
 * 0x44 bytes, EnemySetEntry 0x48 bytes). Dumps: entity_id = index + 0x4000 (objects), index + 0x1000
 * (enemies; their index also counts the child slots) [certain for the fields given] */
typedef struct MapObjectSetEntry { // size 0x44
    /* 0x0000 */ u16 base_type;        // source: newserv ObjectSetEntry [certain]
    /* 0x0002 */ u16 set_flags;        // source: newserv [probable]
    /* 0x0004 */ u16 index;            // source: newserv; dumps 0, 1, 2... [certain]
    /* 0x0006 */ u16 floor;            // source: newserv [probable]
    /* 0x0008 */ u16 entity_id;        // source: newserv; dumps index + 0x4000 [certain]
    /* 0x000A */ u16 group;            // source: newserv [probable]
    /* 0x000C */ u16 room;             // source: newserv [probable]
    /* 0x000E */ u16 unknown_a3;       // source: newserv
    /* 0x0010 */ u8 _pad_0010[0x34];   // source: newserv pos, angle, param1..6, object pointer
} MapObjectSetEntry;

typedef struct MapEnemySetEntry { // size 0x48
    /* 0x0000 */ u16 base_type;        // source: newserv EnemySetEntry [certain]
    /* 0x0002 */ u16 set_flags;        // source: newserv [probable]
    /* 0x0004 */ u16 index;            // source: newserv; dumps: increasing, counts the child slots too [certain]
    /* 0x0006 */ u16 num_children;     // source: newserv [probable]
    /* 0x0008 */ u16 floor;            // source: newserv [probable]
    /* 0x000A */ u16 entity_id;        // source: newserv; dumps index + 0x1000 [certain]
    /* 0x000C */ u16 room;             // source: newserv [probable]
    /* 0x000E */ u16 wave_number;      // source: newserv [probable]
    /* 0x0010 */ u8 _pad_0010[0x38];   // source: newserv wave_number2, pos, angle, param1..7, object pointer
} MapEnemySetEntry;

/* State of an enemy, synchronized by 6x6B (sub6x6B_handler 8C01AE48: size / 0xC entries) [probable] */
typedef struct MapEnemyState { // size 0xC
    /* 0x0000 */ u8 _pad_0000[0xC];    // source: code 8C012EFC sub6x0A_handler (index * 0xC)
} MapEnemyState;

/* Main loop (8C01BBEC): one entry per game mode, indexed by game_mode. source: code 8C01BBEC calls init
 * (+0), then run (+4) until game_mode_exit_request, then release (+8) [probable] */
typedef void (*GameModeFn)(void);
typedef struct GameModeEntry { // size 0xC
    /* 0x0000 */ GameModeFn init;      // source: code 8C01BBEC (8C2EECB0 + mode * 0xC) [probable]
    /* 0x0004 */ GameModeFn run;       // source: code 8C01BBEC (8C2EECB4 + mode * 0xC, called once per frame) [probable]
    /* 0x0008 */ GameModeFn release;   // source: code 8C01BBEC (8C2EECB8 + mode * 0xC) [probable]
} GameModeEntry;

/* State of the main loop at 8C42D600 (game_mode). Phase 10 (docs/43-proof-feedback.md): every access
 * in the image goes through the base 8C42D600 with a displacement (mov.l @(4|8|12|16,Rn)), never
 * through a literal of the field (literal pool scan of game_text: 0 load of 8C42D604..8C42D610), and the
 * byte-identical recompilation tests/mwshc/units/unit_8C17BE60.cpp writes +8 and +0xC through a
 * struct: one structure, not five globals. Field names: the former globals of symbols/globals.csv. */
typedef struct GameModeState { // size 0x14
    /* 0x0000 */ u32 mode;            // source: code 8C01BBEC (index of game_mode_table) [probable]
    /* 0x0004 */ u32 next_mode;       // source: code 8C01C1A4/8C01C1B4/8C01C234, copied into mode by 8C01BBEC [probable]
    /* 0x0008 */ u32 return_sequence; // source: code set_return_sequence 8C01C244 (mov.l r4,@(8,r0)) [probable]
    /* 0x000C */ u32 next_sequence;   // source: code set_next_sequence 8C01C250 (mov.l r4,@(12,r0)) [probable]
    /* 0x0010 */ u32 exit_request;    // source: code 8C01C234 (mov.l r0,@(16,r3)), 1/2/3 ends the mode loop [probable]
} GameModeState;

/* ------------------------------------------------------------------------------------------ */
/* Phase 8 (docs/35-globals-2.md). */

/* One player of the lobby_data array of the start-game command 64 (game_lobby_players 8C42D240).
 * source: newserv PlayerSubordinates.hh PlayerLobbyDataDCGC; code TLobby_on_recv_start_game 8C019888
 * copies the 0x80 bytes at +0x84 of the command. Dumps: player_tag = 0x00010000 [probable] */
typedef struct LobbyPlayerData { // size 0x20
    /* 0x0000 */ u32 player_tag;          // source: newserv; dumps 0x00010000 or 0 [probable]
    /* 0x0004 */ u32 guild_card_number;   // source: newserv [probable]
    /* 0x0008 */ u32 ip_address;          // source: newserv (big-endian) [probable]
    /* 0x000C */ u32 client_id;           // source: newserv [probable]
    /* 0x0010 */ char name[16];           // source: newserv [probable]
} LobbyPlayerData;

/* Active battle rules (battle_rules 8C42D95C). Same fields as newserv BattleRules, shifted by one byte
 * and with narrower integers. source: the accessors battle_rules_get_* / battle_rules_set_*
 * 8C2444F8..8C24490C (offset, width and bounds of each field) and battle_rules_apply_quest_rules 8C24E8E0
 * which copies QuestBattleRules field by field [probable] */
typedef struct BattleRules { // size 0x24
    /* 0x0000 */ u8 enabled;               // source: code battle_rules_get_enabled 8C244718 (0..1); is_battle_mode [probable]
    /* 0x0001 */ u8 tech_disk_mode;        // source: code 8C24472C (0..2); newserv F812 [probable]
    /* 0x0002 */ u8 weapon_and_armor_mode; // source: code 8C24473C (0..3); newserv F813 [probable]
    /* 0x0003 */ u8 mag_mode;              // source: code 8C24474C (0..1); newserv F814 [probable]
    /* 0x0004 */ u8 tool_mode;             // source: code 8C24475C (0..2); newserv F815 [probable]
    /* 0x0005 */ u8 trap_mode;             // source: code 8C24476C (0..1); newserv F816 [probable]
    /* 0x0006 */ u8 unused_F817;           // source: code 8C244664 (0..1); newserv F817 [probable]
    /* 0x0007 */ u8 respawn_mode;          // source: code 8C24477C (0..2); newserv F818 [probable]
    /* 0x0008 */ u8 replace_char;          // source: code 8C24478C (0..1); newserv F819 [probable]
    /* 0x0009 */ u8 drop_weapon;           // source: code 8C24479C (0..1); newserv F81A [probable]
    /* 0x000A */ u8 is_teams;              // source: code 8C2447AC (0..1); newserv F81B [probable]
    /* 0x000B */ u8 hide_target_reticle;   // source: code 8C2447BC (0..1); newserv F852 [probable]
    /* 0x000C */ u8 meseta_mode;           // source: code 8C2447CC (0..2); newserv F81E [probable]
    /* 0x000D */ u8 enable_sonar;          // source: code 8C2447DC (0..1); newserv F85E [probable]
    /* 0x000E */ u8 forbid_scape_dolls;    // source: code 8C2447EC (0..1); newserv F89E [probable]
    /* 0x000F */ u8 _pad_000F[0x1];
    /* 0x0010 */ u8 lives;                 // source: code 8C2448A4 (0..99); newserv F86F [probable]
    /* 0x0011 */ s8 max_tech_level;        // source: code 8C24487C (-1..0x1D); newserv F870 [probable]
    /* 0x0012 */ u8 _pad_0012[0x1];
    /* 0x0013 */ u8 sonar_count;           // source: code 8C24490C (0..99); newserv F85F [probable]
    /* 0x0014 */ s16 char_level;           // source: code 8C24484C (0..199); newserv F871 [probable]
    /* 0x0016 */ s16 death_level_up;       // source: code 8C2447FC (0..199); newserv F81D [probable]
    /* 0x0018 */ s16 death_tech_level_up;  // source: code 8C244810 (0..0x1D); newserv F8A8 [probable]
    /* 0x001A */ u8 _pad_001A[0x2];
    /* 0x001C */ s32 time_limit;           // source: code 8C244820 (0..0x278D0); newserv F872 [probable]
    /* 0x0020 */ u8 trap_counts[4];        // source: code 8C2448B8/8C2448D0 (+0x20 + index; 0..20); newserv F851 [probable]
} BattleRules;

/* Battle rules written by the quest script (quest_battle_rules 8C4EBF94). source: newserv
 * PlayerSubordinates.hh BattleRules (same offsets up to 0x2C; DC v2 has no box_drop_area); code: memset
 * 0x2C by qop_F811_set_ba_rules 8C17029C, each field written by its qop_F8xx (8C1702B0..8C17251C) [probable] */
typedef struct QuestBattleRules { // size 0x2C
    /* 0x0000 */ u8 tech_disk_mode;        // source: newserv; qop_F812 8C1702B0 [probable]
    /* 0x0001 */ u8 weapon_and_armor_mode; // source: newserv; qop_F813 [probable]
    /* 0x0002 */ u8 mag_mode;              // source: newserv; qop_F814 [probable]
    /* 0x0003 */ u8 tool_mode;             // source: newserv; qop_F815 [probable]
    /* 0x0004 */ u8 trap_mode;             // source: newserv; qop_F816 [probable]
    /* 0x0005 */ u8 unused_F817;           // source: newserv; qop_F817 [probable]
    /* 0x0006 */ u8 respawn_mode;          // source: newserv; qop_F818 [probable]
    /* 0x0007 */ u8 replace_char;          // source: newserv; qop_F819 [probable]
    /* 0x0008 */ u8 drop_weapon;           // source: newserv; qop_F81A [probable]
    /* 0x0009 */ u8 is_teams;              // source: newserv; qop_F81B [probable]
    /* 0x000A */ u8 hide_target_reticle;   // source: newserv; qop_F852 [probable]
    /* 0x000B */ u8 meseta_mode;           // source: newserv; qop_F81E [probable]
    /* 0x000C */ u8 death_level_up;        // source: newserv; qop_F81D [probable]
    /* 0x000D */ u8 trap_counts[4];        // source: newserv; qop_F851 [probable]
    /* 0x0011 */ u8 enable_sonar;          // source: newserv; qop_F85E [probable]
    /* 0x0012 */ u8 sonar_count;           // source: newserv; qop_F85F [probable]
    /* 0x0013 */ u8 forbid_scape_dolls;    // source: newserv; qop_F89E [probable]
    /* 0x0014 */ u32 unknown_a1;           // source: newserv (not written by any qop) [speculative]
    /* 0x0018 */ u32 lives;                // source: newserv; qop_F86F [probable]
    /* 0x001C */ u32 max_tech_level;       // source: newserv; qop_F870 [probable]
    /* 0x0020 */ u32 char_level;           // source: newserv; qop_F871 [probable]
    /* 0x0024 */ u32 time_limit;           // source: newserv; qop_F872 [probable]
    /* 0x0028 */ u16 death_tech_level_up;  // source: newserv; qop_F8A8 [probable]
    /* 0x002A */ u8 _pad_002A[0x2];
} QuestBattleRules;

/* Ninja texture list returned by LoadPvmFileTls 8C1188F0 (NJS_TEXLIST / NJS_TEXNAME of the Ninja SDK).
 * source: Ninja ninja.h; code LoadPvmFileTls: calloc(1; n * 0x2C + 8), textures = list + 8, nbTexture = n,
 * then n entries of 0xC followed by the names [probable] */
typedef struct NjsTexName { // size 0xC
    /* 0x0000 */ void *filename;   // source: Ninja NJS_TEXNAME.filename; code 8C1188F0 [probable]
    /* 0x0004 */ u32 attr;         // source: Ninja NJS_TEXNAME.attr [probable]
    /* 0x0008 */ u32 texaddr;      // source: Ninja NJS_TEXNAME.texaddr [probable]
} NjsTexName;

typedef struct NjsTexList { // size 0x8
    /* 0x0000 */ NjsTexName *textures; // source: Ninja NJS_TEXLIST.textures; code 8C1188F0 (= list + 8) [probable]
    /* 0x0004 */ u32 nb_texture;       // source: Ninja NJS_TEXLIST.nbTexture; code 8C1188F0 [probable]
} NjsTexList;

/* Model file loaded from a .bml archive (strings "TBinModel: %s not found"...). Not a TObject: no vtable.
 * source: code TBinModel_load_bml 8C03D954 and TBinModel_load_file_list 8C03D6A4 (offsets below),
 * TBinModel_reset 8C03DF38, load_bml_model 8C05A260 (malloc9(0x440)); readers take models[i].object
 * (+8) and models[i].texlist (+0xC) [probable] */
typedef struct TBinModelEntry { // size 0x10
    /* 0x0000 */ u32 flags;            // source: code 8C03D954 (|1 texture loaded; |2 no texture) [probable]
    /* 0x0004 */ u32 _pad_0004;
    /* 0x0008 */ void *object;         // source: code (readers: njCnkEasyDrawObject(models[i].object)) [probable]
    /* 0x000C */ NjsTexList *texlist;  // source: code 8C03D954 (njLoadTexturePvmMemory(buffer; entry->texlist)) [probable]
} TBinModelEntry;

typedef struct TBinMotionEntry { // size 0x8
    /* 0x0000 */ u32 _pad_0000;
    /* 0x0004 */ void *motion;         // source: code 8C03D6A4 (cleared); readers (motion_list = model->motions) [probable]
} TBinMotionEntry;

typedef struct TBinModel { // size 0x440
    /* 0x0000 */ u32 flags;              // source: code 8C03D954 (= mode | 0x100); dumps 0x501/0x505/0xD01/0xD05 [probable]
    /* 0x0004 */ u8 _pad_0004[0x14];
    /* 0x0018 */ u32 requests[256];      // source: code 8C03D6A4 (256 words cleared; handles of the asynchronous reads returned by 8C0418DC; stale values in the dumps) [probable]
    /* 0x0418 */ u32 request_count;      // source: code 8C03D6A4 [probable]
    /* 0x041C */ u32 param_41C;          // source: code 8C03D954 (4th argument) [speculative]
    /* 0x0420 */ u32 param_420;          // source: code 8C03D954 (5th argument) [speculative]
    /* 0x0424 */ u32 param_424;          // source: code 8C03D954 (6th argument) [speculative]
    /* 0x0428 */ u8 _pad_0428[0x4];
    /* 0x042C */ TBinModelEntry *models; // source: code 8C03D954 (new[model_count * 0x10]) [probable]
    /* 0x0430 */ TBinMotionEntry *motions; // source: code 8C03D954 (new[motion_count * 8]) [probable]
    /* 0x0434 */ u32 model_count;        // source: code 8C03D954 (s16 +0xC of the .bml header) [probable]
    /* 0x0438 */ u32 motion_count;       // source: code 8C03D954 (s16 +0xE of the .bml header) [probable]
    /* 0x043C */ u8 _pad_043C[0x4];
} TBinModel;

/* ------------------------------------------------------------------------------------------ */
/* Phase 31 / US2 (docs/123-globals-6.md): tables of pointers to member functions. */

/* CodeWarrior pointer to member function: the 12-byte triplet read by __ptmf_scall 8C18EC4C and
 * __ptmf_test 8C18EC64 (docs/45 P4.15). Constants {0, -1, f} are emitted in .data and copied into the
 * tables by the __sinit_* or at the first call of the owner (P4.18) [probable] */
typedef struct MemberFnPtr { // size 0xC
    /* 0x0000 */ s32 this_delta;       // source: code __ptmf_scall 8C18EC4C (added to this) [probable]
    /* 0x0004 */ s32 vtbl_offset;      // source: code __ptmf_scall (-1: not virtual) [probable]
    /* 0x0008 */ void *func;           // source: code __ptmf_scall (called with r4 = this) [probable]
} MemberFnPtr;

/* State entry of P4.16 (enter then update), indexed by state * 24 [probable] */
typedef struct PtmfStatePair { // size 0x18
    /* 0x0000 */ MemberFnPtr enter;    // source: code (state * 24 + 0; tests/mwshc/sinit_TObjEnePanBARA.cpp) [probable]
    /* 0x000C */ MemberFnPtr update;   // source: code (state * 24 + 0xC) [probable]
} PtmfStatePair;

/* Named state of TBoss4DarkFalz (docs/45 P4.23, tests/mwshc/sinit_TBoss4DarkFalz.cpp): state * 52 [probable] */
typedef struct PtmfNamedState4 { // size 0x34
    /* 0x0000 */ char *name;           // source: dumps and baserom ("EDITOR", "WAIT_CASKET"...) [probable]
    /* 0x0004 */ MemberFnPtr enter;    // source: P4.23 [probable]
    /* 0x0010 */ MemberFnPtr exit_;    // source: P4.23 [probable]
    /* 0x001C */ MemberFnPtr host;     // source: code 8C1AE66C (add #28; called for the floor leader) [probable]
    /* 0x0028 */ MemberFnPtr update;   // source: P4.23 [probable]
} PtmfNamedState4;

/* Named state of TBoss4Type1/2/3 (P4.23, tests/mwshc/sinit_TBoss4Type1.cpp): state * 44 [probable] */
typedef struct PtmfNamedState3 { // size 0x2C
    /* 0x0000 */ char *name;           // source: dumps and baserom ("APPEAR", "WAITNEXT"...) [probable]
    /* 0x0004 */ s32 next_action;      // source: P4.23 [speculative]
    /* 0x0008 */ MemberFnPtr enter;    // source: P4.23 [probable]
    /* 0x0014 */ MemberFnPtr host;     // source: P4.23 (called for the floor leader) [probable]
    /* 0x0020 */ MemberFnPtr update;   // source: P4.23 [probable]
} PtmfNamedState3;

/* Entry of the chara-making main menu table 8C30C830 (tests/mwshc/sinit_CMMainMenu.cpp): state * 20 [probable] */
typedef struct PtmfMenuEntry { // size 0x14
    /* 0x0000 */ s32 id;               // source: dumps (3, 2...) [speculative]
    /* 0x0004 */ f32 value;            // source: dumps (206.0...) [speculative]
    /* 0x0008 */ MemberFnPtr handler;  // source: tests/mwshc/sinit_CMMainMenu.cpp [probable]
} PtmfMenuEntry;

/* Entry of the command table of TProtocol_handle_command 8C02D368 (initialized at the first call;
 * search loop until command == 0, compared with the first byte of the packet) [probable] */
typedef struct ProtocolCommandEntry { // size 0x10
    /* 0x0000 */ u32 command;          // source: code 8C02D368 ((&table)[i * 4] == *cmd) [probable]
    /* 0x0004 */ MemberFnPtr handler;  // source: code 8C02D368 (cmd_01_handler...) [probable]
} ProtocolCommandEntry;

/* Kamui 2: TA global parameter built by kmiCreateGlobalParameter 8C3C8B0C from the vertex render
 * state (kmi_vertex_* 8C5B92E8..) and patched by the kmChangeContext* functions; layout of the TA
 * polygon header (PCW, ISP/TSP, TSP, texture control) then data words. Extent 0x140: DSG of
 * kmvertex_kamui_lib (_kmiGlobalWork +0x8 .. end of the section +0x148) [probable] */
typedef struct KmiGlobalWork { // size 0x140
    /* 0x0000 */ u32 pcw;              // source: code kmChangeContext* (word +0) [probable]
    /* 0x0004 */ u32 isp_tsp;          // source: code kmiCreateGlobalParameter (= kmi_vertex_isp_param) [probable]
    /* 0x0008 */ u32 tsp;              // source: code kmiCreateGlobalParameter (= kmi_vertex_tsp_param) [probable]
    /* 0x000C */ u32 texture;          // source: code kmChangeContextPaletteBank (palette bank in bits 21..26) [probable]
    /* 0x0010 */ u32 data[76];         // source: code kmiCreateGlobalParameter (colors; format table at +0x40) [probable]
} KmiGlobalWork;

/* View parameters of the Dark Falz ending hex lines (tests/mwshc/sinit_player_sonar.cpp: struct
 * HexLineView { long a, b, c, d; }): defaults {0.25, 1.0, 0, 10.0} copied by hex_line_view_reset
 * 8C2622xx into two working copies [probable] */
typedef struct HexLineView { // size 0x10
    /* 0x0000 */ f32 f_00;             // source: baserom 0.25; compared with the other copy by FUN_8c2622f0 [probable]
    /* 0x0004 */ f32 f_04;             // source: baserom 1.0; hex_line_view_reset [probable]
    /* 0x0008 */ f32 f_08;             // source: baserom 0.0; hex_line_view_reset [probable]
    /* 0x000C */ f32 f_0C;             // source: baserom 10.0; compared by FUN_8c2622f0 [probable]
} HexLineView;

/* ASK (NETSDK104 ASK.LIB, module dic_page): header of the dictionary file, symbol _header B+0 (base B
 * 8C4FC900 by 21 relocations of the byte-identical functions of the module; next symbol _mainupper at
 * B+0x400). read_head 8C1F70AC reads 0x400 bytes of the file into it, compares the start with the
 * string 8C2961A8 and reads the 16-bit words +0x2E, +0x30 and +0x34 (tests/mwshc/shc/ask_dicfile.c);
 * flush_head 8C1F716C writes the 6 bytes from +0x30 back; api_khlong 8C1F6338 (module api68k) points
 * entry2code at +0x4E. The four fields page, lo, hi and buffer were the globals ask_dic_header_page,
 * ask_dic_header_lo, ask_dic_header_hi and ask_dic_header_buffer (phase 132, docs/236-near-13-lot4.md). */
typedef struct AskDicHeader { // size 0x400
    /* 0x0000 */ u8 magic[0x2E];       // source: code 8C1F70AC (strncmp with the string 8C2961A8) [certain]
    /* 0x002E */ u8 main_upper[2];     // source: code 8C1F70AC (low byte + high byte * 0x100 -> mainupper) [certain]
    /* 0x0030 */ u8 page[2];           // source: code 8C1F70AC (-> temp_page) and 8C1F716C (pool word B+0x30) [certain]
    /* 0x0032 */ u8 gaku[2];           // source: code 8C1F716C (gaku_mode % 256, / 256) [certain]
    /* 0x0034 */ u8 lo;                // source: code 8C1F70AC (low byte of suji_mode) [certain]
    /* 0x0035 */ u8 hi;                // source: code 8C1F70AC (high byte of suji_mode) [certain]
    /* 0x0036 */ u8 _pad_0036[0x18];
    /* 0x004E */ u8 buffer[256];       // source: code 8C1F6338 (pool word B+0x4E -> entry2code); extent [probable]
    /* 0x014E */ u8 _pad_014E[0x2B2];
} AskDicHeader;

/* TCP (Katana R10.1 Hitachi/tcp.lib, module pd_ftp): table of the packet driver, symbol _pd_disp
 * BSG+0x20 (base B 8C5BA3D8, lines pf_ifnum to pf_hndl_ip of globals.csv). pd_ftp_init 8C3D5930
 * fills it with the dl_* functions (AT_CardType 2: offsets 0x00 to 0x18) or the DPD_* functions
 * (AT_CardType 1: 0x00 = 0, offsets 0x04 to 0x28), calls init if not null, then driver_info. The
 * image has one field more than R10.1, at the head: the ten fields of R10.1 (DLD_/DPD_ externals of
 * pd_ftp_init) are 4 bytes further (pd_ftp_close reads _pd_disp+8 at +0xC, pd_ftp_send _pd_disp+0xC
 * at +0x10, pd_ftp_getaddr _pd_disp+0x14 at +0x18, pd_ftp_open @(4,Rm) at @(8,Rm)). R10.1 reserves
 * 3 more words (_pd_disp is 0x34 bytes); the next symbol of the image is pktdrv_send_buffer
 * 8C5BA430 (B+0x58). Phase 133, docs/237-near-14-lot3.md. */
typedef struct PdDisp { // size 0x2C
    /* 0x0000 */ void *init;            // source: code 8C3D5930 (dl_init 8C3DBA74 or 0; called if not null) [certain]
    /* 0x0004 */ void *driver_info;     // source: code 8C3D5930 (dl_driver_info / Pd_driver_info; called with &pf_inf) [certain]
    /* 0x0008 */ void *access_type;     // source: code 8C3D5930 (dl_access_type / DPD_access_type) and 8C3D59E8 (@(8)) [certain]
    /* 0x000C */ void *release_type;    // source: code 8C3D5930 (dl_release_type / DPD_release_type) and 8C3D5A54 (pool word +0xC) [certain]
    /* 0x0010 */ void *send_pkt;        // source: code 8C3D5930 (dl_send_pkt / DPD_send_pkt) and 8C3D59C2 (pool word +0x10) [certain]
    /* 0x0014 */ void *terminate;       // source: code 8C3D5930 (dl_terminate / DPD_terminate) [certain]
    /* 0x0018 */ void *get_address;     // source: code 8C3D5930 (dl_get_address / DPD_get_address) and 8C3D5A70 (pool word +0x18) [certain]
    /* 0x001C */ void *reset_interface; // source: code 8C3D5930 (DPD_reset_interface) [certain]
    /* 0x0020 */ void *as_send_pkt;     // source: code 8C3D5930 (DPD_as_send_pkt) [certain]
    /* 0x0024 */ void *set_rcv_mode;    // source: code 8C3D5930 (DPD_set_rcv_mode) [certain]
    /* 0x0028 */ void *get_rcv_mode;    // source: code 8C3D5930 (DPD_get_rcv_mode) [certain]
} PdDisp;

/* ------------------------------------------------------------------------------------------ */
/* Phase 136 (docs/240-sdksrc-2-lot4.md): handler of the API table of tcp_disp (sdk_text, libtcp of another
 * version). source: tests/mwshc/sdksrc/tcp_disp.c, AT_apiCall 8C3D7474 calls tcp_disp_api_table[id](p1, p2)
 * and returns its short result [certain] */
typedef short (*TcpDispApiFn)(void *, void *);

/* ------------------------------------------------------------------------------------------ */
/* Phase 137 (docs/241-sdksrc-3-lot4.md): copy of the DDS application directory kept by gdfs (static of
 * the gdfs object, BSG+0x20 of the libshinobi r11b member gdfs_; image 8C576790, pointed by gdfs_dds_ptr).
 * gdfs_mount_disc 8C3757CE copies the byte 0x8C0080FC into flag; when flag == 1 it copies 0x8C0080FD into tno,
 * clears fad and copies up to 12 bytes of 0x8C0080F0 (stopping at a space) then a NUL; gdFsDaPlayG adds tno - 4 to the tracks when flag == 1;
 * gdFsLoadDirG compares fad. source: code and tests/mwshc/sdksrc/gdfs.c [certain] */
typedef struct GdfsDds { // size 0x18
    /* 0x0000 */ s16 flag;              // source: code 8C3757CE (byte 0x8C0080FC; 1 = directory set) [certain]
    /* 0x0002 */ s16 tno;               // source: code 8C3757CE (byte 0x8C0080FD) and 8C37625C (tno - 4) [certain]
    /* 0x0004 */ s32 fad;               // source: code 8C3757CE (0 then gdFsGetDirInfoG fad) [certain]
    /* 0x0008 */ u8 name[16];           // source: code 8C3757CE (up to 12 bytes of 0x8C0080F0 then a NUL) [certain]
} GdfsDds;
