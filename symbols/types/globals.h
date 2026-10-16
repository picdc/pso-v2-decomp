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
