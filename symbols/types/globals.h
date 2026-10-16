/* symbols/types/globals.h -- types of the typed global variables (symbols/globals.csv) of PSO Ver.2
 * DC USA (2OEF). Hand-written, phase 3 / US2 (docs/13-globals.md).
 * Parsed after base.h and objects.h (it uses u8..u32 and TObject) by tools/ghidra/ApplyGlobals.java;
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

/* TMainTask (vtable 8C26CA88): the static root of the task tree, main_task 8C45C9C8.
 * pso-gc TMainTask.h has 3 members after TObject (0x28 bytes), but on DC the destructor-chain node
 * of the next static object (registered by __register_global_object, dumps: node 8C45C9E8 ->
 * object 8C45C9F4) starts at main_task + 0x20: the DC TMainTask has at most 0x20 bytes. */
typedef struct TMainTask { // size 0x20
    /* 0x0000 */ TObject obj;          // source: dumps (name "TMainTask", vtable 8C26CA88, down = TL_SU) [certain]
    /* 0x001C */ u32 task_flags;       // source: pso-gc (first member) [speculative]
} TMainTask;

typedef struct TWindowCtrl { // size 0xB8
    /* 0x0000 */ TObject obj;          // source: code TWindowCtrl_ctor 8C0DCD10 (vtable 8C272C50) [certain]
    /* 0x001C */ u8 _pad_001C[0x9C];   // size: alloc 0xB8 [certain]
} TWindowCtrl;

typedef struct TWindowMainMenu { // size 0x9C
    /* 0x0000 */ TObject obj;          // source: code TWindowMainMenu_ctor 8C18C064 (vtable 8C27DB54) [certain]
    /* 0x001C */ u8 _pad_001C[0x80];   // size: alloc 0x9C in TWindowCtrl_ctor 8C0DCD10 [certain]
} TWindowMainMenu;

typedef struct TCameraCtrl { // size 0xF8
    /* 0x0000 */ TObject obj;          // source: code TCameraCtrl_ctor 8C0A17AC (vtable 8C270FF8) [certain]
    /* 0x001C */ u8 _pad_001C[0xDC];   // size: alloc 0xF8 [certain]
} TCameraCtrl;

typedef struct TRaderMapCore { // size 0x1C4
    /* 0x0000 */ TObject obj;          // source: code ctor 8C1014F4 (vtable 8C274A9C) [certain]
    /* 0x001C */ u8 _pad_001C[0x1A8];  // size: alloc 0x1C4 [certain]
} TRaderMapCore;

typedef struct TMapCsnCtrl { // size 0x820
    /* 0x0000 */ TObject obj;          // source: code TMapCsnCtrl_ctor (vtable 8C27E430) [certain]
    /* 0x001C */ u8 _pad_001C[0x804];  // size: alloc 0x820 in 8C1A1E20 [certain]
} TMapCsnCtrl;

typedef struct TItemDrop { // size 0x28
    /* 0x0000 */ TObject obj;          // source: code TItemDrop_ctor (vtable 8C283874) [certain]
    /* 0x001C */ u8 _pad_001C[0xC];    // size: alloc 0x28 [certain]
} TItemDrop;
