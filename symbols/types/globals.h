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

