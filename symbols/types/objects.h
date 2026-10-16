/* symbols/types/objects.h -- game object classes of PSO Ver.2 DC USA (2OEF). Hand-written.
 * Partial layouts: only fields with a cited source are named; the rest is explicit _pad_XXXX.
 * Every field carries its offset (leading 0xNNNN comment) and its source; "// size 0xNN" on a struct line
 * is the total size, checked by tools/check_types.py (gcc -m32) together with every offset.
 * A struct without "// size" is open-ended (its real size is unknown).
 * Abbreviations of sources:
 *   pso-gc      ../misc/pso-gc/include/pso/<file>.h (GameCube decompilation, same framework)
 *   doc03       docs/03-classes-rtti.md (TObject layout verified on DC dumps)
 *   research    ../pso-solo-enhancement/docs/pso-decompilation-research.md
 *   revive      ../pso-solo-enhancement/docs/npc-revive-re.md
 *   noweapon    ../pso-solo-enhancement/docs/no-weapon-drop-patch-writeup.md
 *   newserv     ../pso-solo-enhancement/newserv/src/<file>
 *   code        DC v2 machine code, address given (see docs/08-types.md)
 * The classes TItem, TItemList, TLockOnCursor, TObjPlayer, TPlyItem, TProtocol are generated in classes.h (symbols/class-fields.csv,
 * tools/class_layouts.py, docs/17-class-layouts.md); only their forward declarations stay here.
 * Confidence in brackets: [certain] [probable] [speculative]. */

/* Forward declarations (defined below). */
typedef struct TObject TObject;
typedef struct TObjPlayer TObjPlayer;
typedef struct TPlyItem TPlyItem;
typedef struct TItemList TItemList;
typedef struct TItem TItem;
typedef struct TItemObj TItemObj;
typedef struct TLockOnCursor TLockOnCursor;
typedef struct TProtocol TProtocol;

/* ------------------------------------------------------------------------------------------ */
/* TObject: base of every game object. source: pso-gc TObject.h + doc03 (vtable at +0x18 on DC); 0x20 bytes on DC (docs/17) */
struct TObject { // size 0x20
    /* 0x0000 */ const char *name;     // source: pso-gc m_name; doc03 "TObjPlayer"... [certain]
    /* 0x0004 */ u16 flags;            // source: pso-gc m_flags (object_flags enum) [probable]
    /* 0x0006 */ u16 id;               // source: pso-gc m_id [probable]
    /* 0x0008 */ TObject *prev;        // source: pso-gc m_prev; research 3.1 [certain]
    /* 0x000C */ TObject *next;        // source: pso-gc m_next; research 3.1 (item iteration) [certain]
    /* 0x0010 */ TObject *up;          // source: pso-gc m_up (parent); research 3.1 [certain]
    /* 0x0014 */ TObject *down;        // source: pso-gc m_down (first child); research 3.1 [certain]
    /* 0x0018 */ void **vtable;        // source: doc03 (two null words, then methods) [certain]
    /* 0x001C */ u16 exec_time;  // source: mwshc-proof tests/mwshc/tobject_size.cpp (TMainTask::run_task 8C03373C: syTmrCountToMicro de la duree de run_tasks); affiche "Exec Time" pour main_task (8C011F00) et par l'arbre de debug 8C033330 pour chaque objet [certain]
    /* 0x001E */ u16 size;       // source: mwshc-proof tests/mwshc/tobject_size.cpp (TMainTask ctor: sizeof = 0x20); 713 constructeurs ecrivent sizeof(classe), egal a l'allocation pour 569 classes; main_task y met "Disp Time" (8C0337CC); affiche par l'arbre de debug 8C033330 [certain]
};

/* TItemObj: consumable items (TItemObjHpRecover, TItemObjTpRecover, TItemObjRecovery,
 * TItemObjMoonAtomizer...). Laid out flat because the size of TItem is not known. */
struct TItemObj {
    /* 0x0000 */ TObject obj;          // source: research 4.3 [certain]
    /* 0x0020 */ u8 _pad_0020[0xC8];
    /* 0x00E8 */ u32 item_id;          // source: research 4.1 (same field as TItem) [certain]
    /* 0x00EC */ u8 _pad_00EC[0x50];
    /* 0x013C */ TObjPlayer *owner;    // source: revive (TItemObjMoonAtomizer_effect reads owner at +0x13C) [speculative]
    /* 0x0140 */ u8 _pad_0140[0x4];
    /* 0x0144 */ u32 count_xor;        // source: research 4.3 (stack count XOR its own address; get_count 8C0E7640) [certain]
};

/* ------------------------------------------------------------------------------------------ */
/* TLockOnCursor (vtable 8C272C14, ctor 8C0D8FA4): 0x470 bytes, 4 target entries of 0xFC at +0x40.
 * source: revive ("Le reticule : TLockOnCursor"). */
typedef struct TLockOnEntry { // size 0xFC
    /* 0x0000 */ u32 flags;            // source: revive [speculative]
    /* 0x0004 */ u16 type;             // source: revive (1 attack, 3 technique, 4 item) [probable]
    /* 0x0006 */ u16 subtype;          // source: revive (technique id, item kind: Moon Atomizer = 9) [probable]
    /* 0x0008 */ u8 _pad_0008[0x4];
    /* 0x000C */ u32 hitbox_required;  // source: revive (masks written by FUN_8c0d9ed0) [probable]
    /* 0x0010 */ u32 hitbox_excluded;  // source: revive [probable]
    /* 0x0014 */ u32 object_required;  // source: revive [probable]
    /* 0x0018 */ u32 object_excluded;  // source: revive [probable]
    /* 0x001C */ u8 _pad_001C[0x88];
    /* 0x00A4 */ u16 target_id;        // source: revive (locked target id, 0xFFFF = none) [probable]
    /* 0x00A6 */ u8 _pad_00A6[0x56];
} TLockOnEntry;

/* ------------------------------------------------------------------------------------------ */
/* TProtocol: game server connection (root_protocol 8C429500). Only the receive-callback table
 * is typed. Order and names: pso-gc TProtocol.h RECV_PACKET_HANDLERS; on DC v2 the GC slot
 * handle_D8_infoboard_packet does not exist. Base 0xB120 and every slot marked [certain] were
 * checked in code: cmd_XX_handler calls *(this + offset) (39 handlers, docs/08-types.md). */
typedef struct TProtocolRecvHandlers { // size 0xB8
    /* 0x0000 */ void *handle_unused_login;         // source: pso-gc [speculative]
    /* 0x0004 */ void *handle_03_recv_regist;       // source: pso-gc; code cmd_03_handler +0xB124 [certain]
    /* 0x0008 */ void *handle_04_recv_login;        // source: pso-gc; code cmd_04_handler +0xB128 [certain]
    /* 0x000C */ void *handle_05_recv_logout;       // source: pso-gc; code cmd_05_handler +0xB12C [certain]
    /* 0x0010 */ void *handle_07_A0_A1_recv_dir_list; // source: pso-gc; code cmd_07_handler +0xB130 [certain]
    /* 0x0014 */ void *handle_08_recv_game_list;    // source: pso-gc; code cmd_08_handler +0xB134 [certain]
    /* 0x0018 */ void *handle_01_recv_error;        // source: pso-gc; code cmd_01_handler +0xB138 [certain]
    /* 0x001C */ void *handle_06_recv_chat;         // source: pso-gc; code cmd_06_handler +0xB13C [certain]
    /* 0x0020 */ void *handle_11_recv_message;      // source: pso-gc; code cmd_11_handler +0xB140 [certain]
    /* 0x0024 */ void *handle_1A_D5_recv_text;      // source: pso-gc; code cmd_1A_handler +0xB144 [certain]
    /* 0x0028 */ void *handle_0E_recv_start_game;   // source: pso-gc; code cmd_0E_handler +0xB148 [certain]
    /* 0x002C */ void *unused7;                     // source: pso-gc [speculative]
    /* 0x0030 */ void *handle_64_recv_start_game3;  // source: pso-gc; code cmd_64_handler +0xB150 [certain]
    /* 0x0034 */ void *unused8;                     // source: pso-gc [speculative]
    /* 0x0038 */ void *handle_67_recv_start_lobby2; // source: pso-gc; code cmd_67_handler +0xB158 [certain]
    /* 0x003C */ void *handle_80_recv_generate_id;  // source: pso-gc; code cmd_80_handler +0xB15C [certain]
    /* 0x0040 */ void *unused9;                     // source: pso-gc [speculative]
    /* 0x0044 */ void *handle_65_recv_burst_game;   // source: pso-gc; code cmd_65_handler +0xB164 [certain]
    /* 0x0048 */ void *handle_66_recv_exit_game;    // source: pso-gc; code cmd_66_handler +0xB168 [certain]
    /* 0x004C */ void *handle_68_recv_burst_lobby;  // source: pso-gc; code cmd_68_handler +0xB16C [certain]
    /* 0x0050 */ void *handle_69_recv_exit_lobby;   // source: pso-gc; code cmd_69_handler +0xB170 [certain]
    /* 0x0054 */ void *handle_18_90_9A_recv_pso_regist_check; // source: pso-gc; code cmd_18_handler +0xB174 [certain]
    /* 0x0058 */ void *handle_92_9C_register_response_packet; // source: pso-gc; code cmd_92_handler +0xB178 [certain]
    /* 0x005C */ void *unused10;                    // source: pso-gc [speculative]
    /* 0x0060 */ void *handle_95_request_character_data_packet; // source: pso-gc; code cmd_95_handler +0xB180 [certain]
    /* 0x0064 */ void *handle_81_recv_chat_message; // source: pso-gc; code cmd_81_handler +0xB184 [certain]
    /* 0x0068 */ void *handle_41_recv_user_ans;     // source: pso-gc; code cmd_41_handler +0xB188 [certain]
    /* 0x006C */ void *send_96_unused;              // source: pso-gc [speculative]
    /* 0x0070 */ void *handle_97_checksum_reply_packet; // source: pso-gc; code cmd_97_handler +0xB190 [certain]
    /* 0x0074 */ void *handle_B1_current_time_packet; // source: pso-gc; code cmd_B1_handler +0xB194 [certain]
    /* 0x0078 */ void *handle_C0_choice_search_option_packet; // source: pso-gc; code cmd_C0_handler +0xB198 [certain]
    /* 0x007C */ void *handle_C4_choice_search_reply_packet; // source: pso-gc; code cmd_C4_handler +0xB19C [certain]
    /* 0x0080 */ void *handle_A2_recv_quest_menu_list; // source: pso-gc; code cmd_A2_handler +0xB1A0 [certain]
    /* 0x0084 */ void *handle_A3_recv_quest_menu_info; // source: pso-gc; code cmd_A3_handler +0xB1A4 [certain]
    /* 0x0088 */ void *handle_44_recv_download_head; // source: pso-gc; code cmd_44_handler +0xB1A8 [certain]
    /* 0x008C */ void *handle_13_recv_download;     // source: pso-gc; code cmd_13_handler +0xB1AC [certain]
    /* 0x0090 */ void *handle_A4_recv_quest_list;   // source: pso-gc; code cmd_A4_handler +0xB1B0 [certain]
    /* 0x0094 */ void *handle_A5_recv_quest_info;   // source: pso-gc; code cmd_A5_handler +0xB1B4 [certain]
    /* 0x0098 */ void *handle_A6_recv_vm_download_head; // source: pso-gc; code cmd_A6_handler +0xB1B8 [certain]
    /* 0x009C */ void *handle_A7_recv_vm_download;  // source: pso-gc; code cmd_A7_handler +0xB1BC [certain]
    /* 0x00A0 */ void *unused11;                    // source: pso-gc [speculative]
    /* 0x00A4 */ void *handle_1F_recv_text_list;    // source: pso-gc; code cmd_1F_handler +0xB1C4 [certain]
    /* 0x00A8 */ void *handle_B0_recv_emergency_call; // source: pso-gc; code cmd_B0_handler +0xB1C8 [certain]
    /* 0x00AC */ void *handle_88_player_arrow_color_list_packet; // source: pso-gc; code cmd_88_handler +0xB1CC [certain]
    /* 0x00B0 */ void *handle_8A_lobby_name_packet; // source: pso-gc; code cmd_8A_handler +0xB1D0 [certain]
    /* 0x00B4 */ void *handle_C5_player_challenge_data_packet; // source: pso-gc; code cmd_C5_handler +0xB1D4 [certain]
} TProtocolRecvHandlers;

