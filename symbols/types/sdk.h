/* symbols/types/sdk.h -- structures of the Katana SDK libraries linked into PSO Ver.2 DC USA (2OEF):
 * Ninja, Shinobi, CRI ADX / SJ / Sofdec, Middleware, sound driver, ACCESS TCP, modem.
 * Hand-written, phase 11 / US3 (docs/48-typed-pointers-2.md). Parsed after base.h, objects.h,
 * classes.h, commands.h and globals.h (it uses NjsTexList of globals.h) by
 * tools/ghidra/ApplyTypes.java; sizes and offsets checked with gcc -m32 by tools/check_types.py;
 * read by tools/signatures/pointers.py (rule (c) of docs/34) to type the `void *` parameters of the
 * SDK functions listed in tools/signatures/sdk_api.py.
 * Sources (one per struct, given in its comment, and per field):
 *   API Katana R10.1  name and layout of a public structure of the headers of the Katana SDK R10.1
 *                     (../misc/katana-sdk-r10.1-include/Include, found by US5, docs/50; NOT copied
 *                     here: each struct is rewritten field by field, NJS_* written NjsXxx as in
 *                     globals.h), and checked against the use in the image. The headers date from
 *                     May 2000 and the game links newer libraries: when the use disagrees, the use
 *                     wins and the comment says so.
 *   API Katana R11b   same, from the headers of the Katana SDK R11b (Feb. 2001,
 *                     ../misc/katana-sdk-r11b/x/Include, NOT copied), whose libraries are the
 *                     game's (Ninja 01100114, ADXT 5.88, ADXF 5.77, sd 2.02.08): phase 12, docs/56.
 *                     Every public struct of this file was compared with R11b and SEGA Library 2.20
 *                     (../misc/katana-sdk-2.00j/is3/429c5d0/Group2; its Ninja is Ninja 2, another
 *                     API, not used): identical, except ADX_TALK (two words added, size 0xA4) and
 *                     ADX_FS (fad under #if 0, four fields added, size 0x60), both now taken from
 *                     R11b and matching the use.
 *   usage             offsets and widths read or written by the named SDK functions (internal
 *                     handles of CRI / Middleware / sound driver / TCP, opaque or absent in the
 *                     headers): the name is forged after the prefix of the functions (said so) or
 *                     read in the decorated names of modem.lib (C++ classes).
 * Conventions of objects.h / globals.h: offset of each field, source, confidence in brackets
 * [certain] [probable] [speculative]; unknown bytes are explicit _pad_XXXX; "// size 0xNN" only when
 * the size is established (public layout), otherwise "open-ended: sizeof unknown, fields up to 0xNN".
 * f_XXXX = field known by its offset, width and use only. */
/* Forward declarations. */
typedef struct NjsPoint2 NjsPoint2;
typedef struct NjsPoint3 NjsPoint3;
typedef struct NjsMatrix NjsMatrix;
typedef struct NjsSphere NjsSphere;
typedef struct NjsBox NjsBox;
typedef struct NjsCamera NjsCamera;
typedef struct NjsMotion NjsMotion;
typedef struct NjsCnkModel NjsCnkModel;
typedef struct NjsCnkObject NjsCnkObject;
typedef struct NjsCAction NjsCAction;
typedef struct NjsTexAnim NjsTexAnim;
typedef struct NjsSprite NjsSprite;
typedef struct NjsQuadTexture NjsQuadTexture;
typedef struct NjsQuadTextureEx NjsQuadTextureEx;
typedef struct NjsTextureVtx NjsTextureVtx;
typedef struct NjsPoint2Col NjsPoint2Col;
typedef struct NjsPoint3Col NjsPoint3Col;
typedef struct NjsTexPalette NjsTexPalette;
typedef struct NjsDirectHead NjsDirectHead;
typedef struct SysRtcDate SysRtcDate;
typedef struct BusBackupFileHeader BusBackupFileHeader;
typedef struct SysFbrInfo SysFbrInfo;
typedef struct SdsMemblk SdsMemblk;
typedef struct SjChunk SjChunk;
typedef struct GdfsHandle GdfsHandle;
typedef struct LscObj LscObj;
typedef struct AdxTalk AdxTalk;
typedef struct AdxbObj AdxbObj;
typedef struct AdxsjdObj AdxsjdObj;
typedef struct AdxstmObj AdxstmObj;
typedef struct AdxfObj AdxfObj;
typedef struct AdxpdObj AdxpdObj;
typedef struct SjrbfObj SjrbfObj;
typedef struct SjmemObj SjmemObj;
typedef struct MwRnaObj MwRnaObj;
typedef struct MwRnv2Obj MwRnv2Obj;
typedef struct MwSbObj MwSbObj;
typedef struct MwSndBufObj MwSndBufObj;
typedef struct MwSfdObj MwSfdObj;
typedef struct SfmpvfObj SfmpvfObj;
typedef struct SfhdsObj SfhdsObj;
typedef struct SdShotObj SdShotObj;
typedef struct SdPstmObj SdPstmObj;
typedef struct SdMidiObj SdMidiObj;
typedef struct TcpTcb TcpTcb;
typedef struct SCC_PC SCC_PC;
typedef struct CommonMemoryInformation CommonMemoryInformation;
typedef struct Mcr Mcr;
typedef struct SCC_Status SCC_Status;
typedef struct PacingOutQ PacingOutQ;

/* NJS_POINT2 (Ninja). source: nom et disposition de l API Katana R10.1 (njdef.h), verifies par l usage :
 * pointe par NJS_POINT2COL.p. */
struct NjsPoint2 { // size 0x8
    /* 0x0000 */ f32 x;                          // source: API Katana R10.1 [probable]
    /* 0x0004 */ f32 y;                          // source: API Katana R10.1 [probable]
};

/* NJS_POINT3 / NJS_VECTOR (Ninja). source: nom et disposition de l API Katana R10.1 (njdef.h), verifies par
 * l usage : njDistanceP2L 8C39A620 lit 3 f32. */
struct NjsPoint3 { // size 0xC
    /* 0x0000 */ f32 x;                          // source: API Katana R10.1; usage 8C39A620 [probable]
    /* 0x0004 */ f32 y;                          // source: API Katana R10.1 [probable]
    /* 0x0008 */ f32 z;                          // source: API Katana R10.1 [probable]
};

/* NJS_MATRIX (Float[16]) (Ninja). source: nom et disposition de l API Katana R10.1 (njdef.h), verifies par l
 * usage : njUnitMatrix 8C388504 ecrit 16 f32, njPushMatrix 8C397D24 copie 64 octets. */
struct NjsMatrix { // size 0x40
    /* 0x0000 */ f32 m[16];                      // source: API Katana R10.1; usage 8C388504 [probable]
};

/* NJS_SPHERE (Ninja). source: nom et disposition de l API Katana R10.1 (njdef.h), verifies par l usage :
 * njCollisionCheckSS 8C398F98 lit 4 f32 de chaque sphere. */
struct NjsSphere { // size 0x10
    /* 0x0000 */ NjsPoint3 c;                    // source: API Katana R10.1; usage 8C398F98 [probable]
    /* 0x000C */ f32 r;                          // source: API Katana R10.1; usage 8C398F98 [probable]
};

/* NJS_BOX (Ninja). source: nom et disposition de l API Katana R10.1 (njdef.h), verifies par l usage :
 * njCollisionCheckBS 8C39896C le passe a _njGetBoxMinMax. */
struct NjsBox { // size 0x60
    /* 0x0000 */ NjsPoint3 v[8];                 // source: API Katana R10.1 [probable]
};

/* NJS_CAMERA (Ninja). source: nom et disposition de l API Katana R10.1 (ninjadef.h), verifies par l usage :
 * njSetCamera 8C38B400 lit f32 +0..+0x14, roll +0x18 (nie puis fsca), ang +0x1C, f32 +0x20/+0x24 ;
 * njSetCameraAngle 8C38B6AC ecrit +0x1C. */
struct NjsCamera { // size 0x40
    /* 0x0000 */ f32 px;                         // source: API Katana R10.1; usage 8C38B400 [probable]
    /* 0x0004 */ f32 py;                         // source: API Katana R10.1 [probable]
    /* 0x0008 */ f32 pz;                         // source: API Katana R10.1 [probable]
    /* 0x000C */ f32 vx;                         // source: API Katana R10.1 [probable]
    /* 0x0010 */ f32 vy;                         // source: API Katana R10.1 [probable]
    /* 0x0014 */ f32 vz;                         // source: API Katana R10.1 [probable]
    /* 0x0018 */ s32 roll;                       // source: API Katana R10.1; usage 8C38B416 [probable]
    /* 0x001C */ s32 ang;                        // source: API Katana R10.1; usage 8C38B6AE [probable]
    /* 0x0020 */ f32 n_clip;                     // source: API Katana R10.1 [probable]
    /* 0x0024 */ f32 f_clip;                     // source: API Katana R10.1 [probable]
    /* 0x0028 */ NjsPoint3 lx;                   // source: API Katana R10.1 [probable]
    /* 0x0034 */ NjsPoint3 ly;                   // source: API Katana R10.1 [probable]
};

/* NJS_MOTION (Ninja). source: nom et disposition de l API Katana R10.1 (ninjadef.h), verifies par l usage :
 * njCnkEasyDrawMotion 8C3B947A et 9 variantes lisent +0, +4, u16 +8 et +0xA. */
struct NjsMotion { // size 0xC
    /* 0x0000 */ void *mdata;                    // source: API Katana R10.1; usage 8C3B947A [probable]
    /* 0x0004 */ u32 nb_frame;                   // source: API Katana R10.1 [probable]
    /* 0x0008 */ u16 type;                       // source: API Katana R10.1; usage 8C3B947A [probable]
    /* 0x000A */ u16 inp_fn;                     // source: API Katana R10.1; usage 8C3B947A [probable]
};

/* NJS_CNK_MODEL (Ninja). source: nom et disposition de l API Katana R10.1 (ninjacnk.h), verifies par l usage
 * : _njCnkModDrawModel 8C3B846C lit vlist +0 et plist +4. */
struct NjsCnkModel { // size 0x18
    /* 0x0000 */ s32 *vlist;                     // source: API Katana R10.1; usage 8C3B846C [probable]
    /* 0x0004 */ s16 *plist;                     // source: API Katana R10.1; usage 8C3B846C [probable]
    /* 0x0008 */ NjsPoint3 center;               // source: API Katana R10.1 [probable]
    /* 0x0014 */ f32 r;                          // source: API Katana R10.1 [probable]
};

/* NJS_CNK_OBJECT (Ninja). source: nom et disposition de l API Katana R10.1 (ninjacnk.h), verifies par l
 * usage : _njCnkSimpleDrawObject 8C3B7566 et 5 variantes lisent evalflags +0 et sibling +0x30. */
struct NjsCnkObject { // size 0x34
    /* 0x0000 */ u32 evalflags;                  // source: API Katana R10.1; usage 8C3B7566 [probable]
    /* 0x0004 */ NjsCnkModel *model;             // source: API Katana R10.1 [probable]
    /* 0x0008 */ f32 pos[3];                     // source: API Katana R10.1 [probable]
    /* 0x0014 */ s32 ang[3];                     // source: API Katana R10.1 [probable]
    /* 0x0020 */ f32 scl[3];                     // source: API Katana R10.1 [probable]
    /* 0x002C */ NjsCnkObject *child;            // source: API Katana R10.1 [probable]
    /* 0x0030 */ NjsCnkObject *sibling;          // source: API Katana R10.1; usage 8C3B7566 [probable]
};

/* NJS_CACTION (Ninja). source: nom et disposition de l API Katana R10.1 (ninjadef.h), verifies par l usage :
 * njCameraAction 8C3CB9AE lit +0 et +4. */
struct NjsCAction { // size 0x8
    /* 0x0000 */ NjsCamera *camera;              // source: API Katana R10.1; usage 8C3CB9AE [probable]
    /* 0x0004 */ NjsMotion *motion;              // source: API Katana R10.1; usage 8C3CB9AE [probable]
};

/* NJS_TEXANIM (Ninja). source: nom et disposition de l API Katana R10.1 (ninjadef.h), verifies par l usage :
 * pointe par NJS_SPRITE.tanim. */
struct NjsTexAnim { // size 0x14
    /* 0x0000 */ s16 sx;                         // source: API Katana R10.1 [probable]
    /* 0x0002 */ s16 sy;                         // source: API Katana R10.1 [probable]
    /* 0x0004 */ s16 cx;                         // source: API Katana R10.1 [probable]
    /* 0x0006 */ s16 cy;                         // source: API Katana R10.1 [probable]
    /* 0x0008 */ s16 u1;                         // source: API Katana R10.1 [probable]
    /* 0x000A */ s16 v1;                         // source: API Katana R10.1 [probable]
    /* 0x000C */ s16 u2;                         // source: API Katana R10.1 [probable]
    /* 0x000E */ s16 v2;                         // source: API Katana R10.1 [probable]
    /* 0x0010 */ s16 texid;                      // source: API Katana R10.1 [probable]
    /* 0x0012 */ s16 attr;                       // source: API Katana R10.1 [probable]
};

/* NJS_SPRITE (Ninja). source: nom et disposition de l API Katana R10.1 (ninjadef.h), verifies par l usage :
 * njDrawSprite2D 8C38BA5C et njDrawSprite3D 8C38BB1C lisent tlist +0x18 et tanim +0x1C. */
struct NjsSprite { // size 0x20
    /* 0x0000 */ NjsPoint3 p;                    // source: API Katana R10.1 [probable]
    /* 0x000C */ f32 sx;                         // source: API Katana R10.1 [probable]
    /* 0x0010 */ f32 sy;                         // source: API Katana R10.1 [probable]
    /* 0x0014 */ s32 ang;                        // source: API Katana R10.1 [probable]
    /* 0x0018 */ NjsTexList *tlist;              // source: API Katana R10.1; usage 8C38BA5C [probable]
    /* 0x001C */ NjsTexAnim *tanim;              // source: API Katana R10.1; usage 8C38BA5C [probable]
};

/* NJS_QUAD_TEXTURE (Ninja). source: nom et disposition de l API Katana R10.1 (ninjadef.h), verifies par l
 * usage : njDrawQuadTexture 8C397FDE lit 4 f32 puis 4 mots dont il empaquette les 16 bits hauts (u, v). */
struct NjsQuadTexture { // size 0x20
    /* 0x0000 */ f32 x1;                         // source: API Katana R10.1; usage 8C397FDE [probable]
    /* 0x0004 */ f32 y1;                         // source: API Katana R10.1 [probable]
    /* 0x0008 */ f32 x2;                         // source: API Katana R10.1 [probable]
    /* 0x000C */ f32 y2;                         // source: API Katana R10.1 [probable]
    /* 0x0010 */ f32 u1;                         // source: API Katana R10.1; usage 8C398000 [probable]
    /* 0x0014 */ f32 v1;                         // source: API Katana R10.1 [probable]
    /* 0x0018 */ f32 u2;                         // source: API Katana R10.1 [probable]
    /* 0x001C */ f32 v2;                         // source: API Katana R10.1 [probable]
};

/* NJS_QUAD_TEXTURE_EX (Ninja). source: nom et disposition de l API Katana R10.1 (ninjadef.h), verifies par l
 * usage : njDrawQuadTextureEx 8C398090 lit les f32 +0..+0x34, jamais dmy +0x1C. */
struct NjsQuadTextureEx { // size 0x40
    /* 0x0000 */ f32 x;                          // source: API Katana R10.1 [probable]
    /* 0x0004 */ f32 y;                          // source: API Katana R10.1 [probable]
    /* 0x0008 */ f32 z;                          // source: API Katana R10.1 [probable]
    /* 0x000C */ f32 vx1;                        // source: API Katana R10.1 [probable]
    /* 0x0010 */ f32 vy1;                        // source: API Katana R10.1 [probable]
    /* 0x0014 */ f32 vx2;                        // source: API Katana R10.1 [probable]
    /* 0x0018 */ f32 vy2;                        // source: API Katana R10.1 [probable]
    /* 0x001C */ u32 dmy;                        // source: API Katana R10.1 [probable]
    /* 0x0020 */ f32 u;                          // source: API Katana R10.1 [probable]
    /* 0x0024 */ f32 v;                          // source: API Katana R10.1 [probable]
    /* 0x0028 */ f32 vu1;                        // source: API Katana R10.1 [probable]
    /* 0x002C */ f32 vv1;                        // source: API Katana R10.1 [probable]
    /* 0x0030 */ f32 vu2;                        // source: API Katana R10.1 [probable]
    /* 0x0034 */ f32 vv2;                        // source: API Katana R10.1 [probable]
    /* 0x0038 */ u32 dmy2[2];                    // source: API Katana R10.1 [probable]
};

/* NJS_TEXTURE_VTX (Ninja). source: nom et disposition de l API Katana R10.1 (ninjadef.h), verifies par l
 * usage : njDrawTexture3DEx 8C39C9D8 le passe a njCalcPointT3DP. */
struct NjsTextureVtx { // size 0x18
    /* 0x0000 */ f32 x;                          // source: API Katana R10.1 [probable]
    /* 0x0004 */ f32 y;                          // source: API Katana R10.1 [probable]
    /* 0x0008 */ f32 z;                          // source: API Katana R10.1 [probable]
    /* 0x000C */ f32 u;                          // source: API Katana R10.1 [probable]
    /* 0x0010 */ f32 v;                          // source: API Katana R10.1 [probable]
    /* 0x0014 */ u32 col;                        // source: API Katana R10.1 [probable]
};

/* NJS_POINT2COL (Ninja). source: nom et disposition de l API Katana R10.1 (njdef.h), verifies par l usage :
 * njDrawLine2D, njDrawPolygon2D, njDrawTriangle2D. */
struct NjsPoint2Col { // size 0x10
    /* 0x0000 */ NjsPoint2 *p;                   // source: API Katana R10.1 [probable]
    /* 0x0004 */ u32 *col;                       // source: API Katana R10.1 (NJS_COLOR *, union de 32 bits) [probable]
    /* 0x0008 */ u32 *tex;                       // source: API Katana R10.1 (NJS_COLOR *) [probable]
    /* 0x000C */ u32 num;                        // source: API Katana R10.1 [probable]
};

/* NJS_POINT3COL (Ninja). source: nom et disposition de l API Katana R10.1 (njdef.h), verifies par l usage :
 * njDrawLine3D 8C39B294 le passe a njDCalcPoint3DP2 8C3993C0 qui lit p +0 et col +4. */
struct NjsPoint3Col { // size 0x10
    /* 0x0000 */ NjsPoint3 *p;                   // source: API Katana R10.1; usage 8C3993C0 [probable]
    /* 0x0004 */ u32 *col;                       // source: API Katana R10.1 (NJS_COLOR *); usage 8C3993C0 [probable]
    /* 0x0008 */ u32 *tex;                       // source: API Katana R10.1 (NJS_COLOR *) [probable]
    /* 0x000C */ u32 num;                        // source: API Katana R10.1 [probable]
};

/* NJS_TEXPALETTE (Ninja). source: nom et disposition de l API Katana R10.1 (ninjadef.h), verifies par l
 * usage : njLoadPaletteFile 8C397A4C ecrit u16 +4..+0xA et lit +0. */
struct NjsTexPalette { // size 0xC
    /* 0x0000 */ void *palette;                  // source: API Katana R10.1; usage 8C397A4C [probable]
    /* 0x0004 */ u16 mode;                       // source: API Katana R10.1 [probable]
    /* 0x0006 */ s16 bank;                       // source: API Katana R10.1 [probable]
    /* 0x0008 */ s16 offset;                     // source: API Katana R10.1 [probable]
    /* 0x000A */ s16 count;                      // source: API Katana R10.1 [probable]
};

/* NJS_DIRECT_HEAD (Ninja). source: nom et disposition de l API Katana R10.1 (ninjadir.h), verifies par l
 * usage : njDirectDrawObject 8C3CEEC2 lit next +0x10, nOP +0x14, nTR +0x18. */
struct NjsDirectHead { // size 0x20
    /* 0x0000 */ f32 x;                          // source: API Katana R10.1 [probable]
    /* 0x0004 */ f32 y;                          // source: API Katana R10.1 [probable]
    /* 0x0008 */ f32 z;                          // source: API Katana R10.1 [probable]
    /* 0x000C */ f32 r;                          // source: API Katana R10.1 [probable]
    /* 0x0010 */ void *next;                     // source: API Katana R10.1; usage 8C3CEEC2 [probable]
    /* 0x0014 */ u32 nOP;                        // source: API Katana R10.1 [probable]
    /* 0x0018 */ u32 nTR;                        // source: API Katana R10.1 [probable]
    /* 0x001C */ u32 mode;                       // source: API Katana R10.1 [probable]
};

/* SYS_RTC_DATE (Shinobi, horloge). source: nom et disposition de l API Katana R10.1 (sg_syrtc.h), verifies
 * par l usage : syRtcGetDate 8C37A30A lit u16 +0, u8 +2, +3 ; syRtcCountToDate 8C37A494 ecrit +0..+8 */
struct SysRtcDate { // size 0xA
    /* 0x0000 */ u16 year;                       // source: API Katana R10.1; usage 8C37A494 [probable]
    /* 0x0002 */ u8 month;                       // source: API Katana R10.1 [probable]
    /* 0x0003 */ u8 day;                         // source: API Katana R10.1 [probable]
    /* 0x0004 */ u8 hour;                        // source: API Katana R10.1 [probable]
    /* 0x0005 */ u8 minute;                      // source: API Katana R10.1 [probable]
    /* 0x0006 */ u8 second;                      // source: API Katana R10.1 [probable]
    /* 0x0007 */ u8 dayofweek;                   // source: API Katana R10.1 [probable]
    /* 0x0008 */ u8 ageofmoon;                   // source: API Katana R10.1; usage 8C37A494 [probable]
    /* 0x0009 */ u8 _pad_0009[0x1];
};

/* BUS_BACKUPFILEHEADER (Shinobi, sauvegarde VMS). source: nom et disposition de l API Katana R10.1
 * (sg_bup.h), verifies par l usage : buMakeBackupFileImage 8C384CC4 lit +0, +0x12, +0x34, +0x44..+0x5C ;
 * buAnalyzeBackupFileImage 8C384F10 les ecrit */
struct BusBackupFileHeader { // size 0x60
    /* 0x0000 */ char vms_comment[18];           // source: API Katana R10.1; usage 8C384CC4 [probable]
    /* 0x0012 */ char btr_comment[34];           // source: API Katana R10.1; usage 8C384CC4 [probable]
    /* 0x0034 */ u8 game_name[16];               // source: API Katana R10.1; usage 8C384CC4 [probable]
    /* 0x0044 */ void *icon_palette;             // source: API Katana R10.1; usage 8C384CC4 [probable]
    /* 0x0048 */ void *icon_data;                // source: API Katana R10.1 [probable]
    /* 0x004C */ u16 icon_num;                   // source: API Katana R10.1 [probable]
    /* 0x004E */ u16 icon_speed;                 // source: API Katana R10.1 [probable]
    /* 0x0050 */ void *visual_data;              // source: API Katana R10.1 [probable]
    /* 0x0054 */ u16 visual_type;                // source: API Katana R10.1 [probable]
    /* 0x0056 */ u16 reserved;                   // source: API Katana R10.1 [probable]
    /* 0x0058 */ void *save_data;                // source: API Katana R10.1 [probable]
    /* 0x005C */ u32 save_size;                  // source: API Katana R10.1 [probable]
};

/* SYS_FBR_INFO (Shinobi, fibres ; poignee SYFBR). source: nom et disposition de l API Katana R10.1
 * (sg_syfbr.h), verifies par l usage : syFbrSetSp 8C386708 ecrit sp +0 */
struct SysFbrInfo { // size 0x8
    /* 0x0000 */ void *sp;                       // source: API Katana R10.1; usage 8C386708 [probable]
    /* 0x0004 */ void *data;                     // source: API Katana R10.1 [probable]
};

/* SDS_MEMBLK (pilote son, poignee SDMEMBLK). source: nom et taille de l API Katana R10.1 (sg_sd.h : Uint32
 * m_Member[16], disposition interne masquee) ; usage sdMemBlkDestroy 8C354570 (+0), sdMemBlkGetStat 8C35490C
 * (+4), sdMultiUnitDownload 8C355D3C (+0xC) */
struct SdsMemblk { // size 0x40
    /* 0x0000 */ u32 m_member[16];               // source: API Katana R10.1 [probable]
};

/* SJCK (CRI SJ : morceau de flux). source: nom et disposition de l API Katana R10.1 (sj.h), verifies par l
 * usage : SJRBF_PutChunk 8C365F24, SJRBF_UngetChunk 8C365FF8, SJMEM_PutChunk 8C365BA4 (troisieme parametre)
 * lisent et ecrivent +0 et +4 */
struct SjChunk { // size 0x8
    /* 0x0000 */ char *data;                     // source: API Katana R10.1; usage 8C365F24 [probable]
    /* 0x0004 */ s32 len;                        // source: API Katana R10.1; usage 8C365F24 [probable]
};

/* GDFS_HANDLE (Shinobi, fichier GD-ROM ; poignee GDFS). source: nom et disposition de l API Katana R10.1
 * (sg_gd.h, 84 octets), verifies par l usage : gdFsGetFileFad 8C376E7C lit fad +8, gdFsGetFileSize 8C376E48
 * fsize +0xC, gdFsGetFileSctSize 8C376E62 fsctsize +0x10, les cinq fonctions lisent used +0x4C (s16),
 * gdFsGetStat 8C3773C0 stat +0x50, gdFsGetErrStat 8C37751C err +0x52 */
struct GdfsHandle { // size 0x54
    /* 0x0000 */ void *wk;                       // source: API Katana R10.1 (GDFS_WORK *) [probable]
    /* 0x0004 */ s32 fid;                        // source: API Katana R10.1 [probable]
    /* 0x0008 */ s32 fad;                        // source: API Katana R10.1; usage 8C376E7C [probable]
    /* 0x000C */ s32 fsize;                      // source: API Katana R10.1; usage 8C376E48 [probable]
    /* 0x0010 */ s32 fsctsize;                   // source: API Katana R10.1; usage 8C376E62 [probable]
    /* 0x0014 */ s32 ofs;                        // source: API Katana R10.1 [probable]
    /* 0x0018 */ s32 trnsed;                     // source: API Katana R10.1 [probable]
    /* 0x001C */ s32 rsize;                      // source: API Katana R10.1 [probable]
    /* 0x0020 */ s32 trsize;                     // source: API Katana R10.1 [probable]
    /* 0x0024 */ void *rdendcb;                  // source: API Katana R10.1 (void (*)(void *)) [probable]
    /* 0x0028 */ void *rdcb_1st;                 // source: API Katana R10.1 [probable]
    /* 0x002C */ void *trendcb;                  // source: API Katana R10.1 (void (*)(void *)) [probable]
    /* 0x0030 */ void *trcb_1st;                 // source: API Katana R10.1 [probable]
    /* 0x0034 */ void *errcb;                    // source: API Katana R10.1 (void (*)(void *, Sint32)) [probable]
    /* 0x0038 */ void *errcb_1st;                // source: API Katana R10.1 [probable]
    /* 0x003C */ s32 gdchn;                      // source: API Katana R10.1 [probable]
    /* 0x0040 */ s32 gdchn_wait;                 // source: API Katana R10.1 [probable]
    /* 0x0044 */ s32 ex_errcode;                 // source: API Katana R10.1 [probable]
    /* 0x0048 */ s16 act;                        // source: API Katana R10.1 [probable]
    /* 0x004A */ s16 trflag;                     // source: API Katana R10.1 [probable]
    /* 0x004C */ s16 used;                       // source: API Katana R10.1; usage 8C376E48 (mov.w) [probable]
    /* 0x004E */ s16 tmode;                      // source: API Katana R10.1 [probable]
    /* 0x0050 */ s16 stat;                       // source: API Katana R10.1; usage 8C3773C0 [probable]
    /* 0x0052 */ s16 err;                        // source: API Katana R10.1; usage 8C37751C [probable]
};

/* LSC_OBJ (CRI, lecteur continu ; poignee LSC). source: noms et disposition de l API Katana R10.1
 * (cri_lsc.h) jusqu a reqsct +0x30, verifies par l usage : LSC_Destroy 8C35EDF6 ecrit used +0, LSC_Stop
 * 8C35EF68 ecrit stat +1, rdflg +2 et wpos..reqsct, LSC_SetFlowLimit 8C35F234 ecrit bufmin +0x14 et lit
 * bsize +0x18. Le tableau sinfo[] qui suit n est pas repris (LSC_STM_MAX non verifie). Taille non etablie */
struct LscObj { // open-ended: sizeof unknown, fields up to 0x34
    /* 0x0000 */ u8 used;                        // source: API Katana R10.1; usage 8C35EDF6 [probable]
    /* 0x0001 */ u8 stat;                        // source: API Katana R10.1; usage 8C35EF68 [probable]
    /* 0x0002 */ u8 rdflg;                       // source: API Katana R10.1; usage 8C35EF68 [probable]
    /* 0x0003 */ u8 lpflg;                       // source: API Katana R10.1 [probable]
    /* 0x0004 */ u8 pause;                       // source: API Katana R10.1 [probable]
    /* 0x0005 */ u8 rsv1;                        // source: API Katana R10.1 [probable]
    /* 0x0006 */ s16 rsv2;                       // source: API Katana R10.1 [probable]
    /* 0x0008 */ void *sj;                       // source: API Katana R10.1 (SJ) [probable]
    /* 0x000C */ SjChunk ck;                     // source: API Katana R10.1 [probable]
    /* 0x0014 */ s32 bufmin;                     // source: API Katana R10.1; usage 8C35F234 [probable]
    /* 0x0018 */ s32 bsize;                      // source: API Katana R10.1; usage 8C35F234 [probable]
    /* 0x001C */ s32 wpos;                       // source: API Katana R10.1; usage 8C35EF68 [probable]
    /* 0x0020 */ s32 rpos;                       // source: API Katana R10.1 [probable]
    /* 0x0024 */ s32 nstm;                       // source: API Katana R10.1 [probable]
    /* 0x0028 */ void *fp;                       // source: API Katana R10.1 (LSC_FP) [probable]
    /* 0x002C */ s32 fsct;                       // source: API Katana R10.1 [probable]
    /* 0x0030 */ s32 reqsct;                     // source: API Katana R10.1 [probable]
};

/* ADX_TALK (CRI ADX, poignee ADXT). source: noms et disposition de l API Katana R10.1 (cri_adxt.h,
 * ADXT_MAX_NCH = 2) jusqu a rsv2 +0x9A, verifies par l usage : ADXT_SetOutVol 8C35D73E ecrit outvol +0x40,
 * ADXT_GetErrCode 8C35D984 lit ercode +0x60, ADXT_SetAutoRcvr 8C35D8AA ecrit autorcvr +0x6D, ADXT_GetTime
 * 8C35D4A0 lit pause_flag +0x72 et time_ofst +0x88, ADXT_Destroy 8C35D092 lit amp +0x74 et lsc +0x94.
 * Phase 12 (docs/56) : l en-tete de Katana R11b (cri_adxt.h, ADXT_VER "5.88" = ADXT Ver.5.88 du
 * 23 juin 2000 lie par le jeu ; SEGA Library 2.20, ADXT 5.93, a la meme fin) ajoute tvofst +0x9C et
 * svcnt +0xA0 (unsigned long), les deux mots lus et ecrits par ADXT_GetTime (mode de temps par
 * vsync, ADXT_SetTimeMode 8C35D412). Taille 0xA4 etablie par R11b. */
struct AdxTalk { // size 0xA4
    /* 0x0000 */ u8 used;                        // source: API Katana R10.1; usage 8C35D092 [probable]
    /* 0x0001 */ u8 stat;                        // source: API Katana R10.1; usage 8C35D40E [probable]
    /* 0x0002 */ u8 pmode;                       // source: API Katana R10.1; usage 8C35D3DC [probable]
    /* 0x0003 */ u8 maxnch;                      // source: API Katana R10.1; usage 8C35E840 [probable]
    /* 0x0004 */ void *sjd;                      // source: API Katana R10.1 (ADXSJD); usage 8C35D676 [probable]
    /* 0x0008 */ void *stm;                      // source: API Katana R10.1 (ADXSTM) [probable]
    /* 0x000C */ void *rna;                      // source: API Katana R10.1 (ADXRNA); usage 8C35D73E [probable]
    /* 0x0010 */ void *sjf;                      // source: API Katana R10.1 (SJ) [probable]
    /* 0x0014 */ void *sji;                      // source: API Katana R10.1 (SJ); usage 8C35D3DC [probable]
    /* 0x0018 */ void *sjo[2];                   // source: API Katana R10.1 (SJ) [probable]
    /* 0x0020 */ char *ibuf;                     // source: API Katana R10.1 [probable]
    /* 0x0024 */ s32 ibuflen;                    // source: API Katana R10.1 [probable]
    /* 0x0028 */ s32 ibufxlen;                   // source: API Katana R10.1 [probable]
    /* 0x002C */ s16 *obuf;                      // source: API Katana R10.1 [probable]
    /* 0x0030 */ s32 obufsize;                   // source: API Katana R10.1 [probable]
    /* 0x0034 */ s32 obufdist;                   // source: API Katana R10.1 [probable]
    /* 0x0038 */ s32 svrfreq;                    // source: API Katana R10.1 [probable]
    /* 0x003C */ s16 maxsct;                     // source: API Katana R10.1 [probable]
    /* 0x003E */ s16 minsct;                     // source: API Katana R10.1 [probable]
    /* 0x0040 */ s16 outvol;                     // source: API Katana R10.1; usage 8C35D73E [probable]
    /* 0x0042 */ s16 outpan[2];                  // source: API Katana R10.1 [probable]
    /* 0x0046 */ u8 _pad_0046[0x2];
    /* 0x0048 */ s32 maxdecsmpl;                 // source: API Katana R10.1 [probable]
    /* 0x004C */ s32 lpcnt;                      // source: API Katana R10.1 [probable]
    /* 0x0050 */ s32 lp_skiplen;                 // source: API Katana R10.1 [probable]
    /* 0x0054 */ s32 trp;                        // source: API Katana R10.1 [probable]
    /* 0x0058 */ s32 wpos;                       // source: API Katana R10.1 [probable]
    /* 0x005C */ s32 mofst;                      // source: API Katana R10.1 [probable]
    /* 0x0060 */ s16 ercode;                     // source: API Katana R10.1; usage 8C35D984 [probable]
    /* 0x0062 */ u8 _pad_0062[0x2];
    /* 0x0064 */ s32 edecpos;                    // source: API Katana R10.1 [probable]
    /* 0x0068 */ s16 edeccnt;                    // source: API Katana R10.1 [probable]
    /* 0x006A */ s16 eshrtcnt;                   // source: API Katana R10.1 [probable]
    /* 0x006C */ u8 lpflg;                       // source: API Katana R10.1 [probable]
    /* 0x006D */ u8 autorcvr;                    // source: API Katana R10.1; usage 8C35D8AA [probable]
    /* 0x006E */ u8 fltmode;                     // source: API Katana R10.1 [probable]
    /* 0x006F */ u8 execflag;                    // source: API Katana R10.1 [probable]
    /* 0x0070 */ u8 pstwait_flag;                // source: API Katana R10.1 [probable]
    /* 0x0071 */ u8 pstready_flag;               // source: API Katana R10.1 [probable]
    /* 0x0072 */ u8 pause_flag;                  // source: API Katana R10.1; usage 8C35D4A0 [probable]
    /* 0x0073 */ u8 _pad_0073[0x1];
    /* 0x0074 */ void *amp;                      // source: API Katana R10.1; usage 8C35D092 [probable]
    /* 0x0078 */ void *ampsji[2];                // source: API Katana R10.1 (SJ) [probable]
    /* 0x0080 */ void *ampsjo[2];                // source: API Katana R10.1 (SJ) [probable]
    /* 0x0088 */ s32 time_ofst;                  // source: API Katana R10.1; usage 8C35D4A0 [probable]
    /* 0x008C */ s32 lesct;                      // source: API Katana R10.1 [probable]
    /* 0x0090 */ s32 trpnsmpl;                   // source: API Katana R10.1 [probable]
    /* 0x0094 */ void *lsc;                      // source: API Katana R10.1; usage 8C35D092 [probable]
    /* 0x0098 */ u8 lnkflg;                      // source: API Katana R10.1 [probable]
    /* 0x0099 */ u8 rsv;                         // source: API Katana R10.1 [probable]
    /* 0x009A */ s16 rsv2;                       // source: API Katana R10.1 [probable]
    /* 0x009C */ u32 tvofst;                     // source: API Katana R11b (absent de R10.1); usage 8C35D4A0 [probable]
    /* 0x00A0 */ u32 svcnt;                      // source: API Katana R11b (absent de R10.1); usage 8C35D4A0 [probable]
};

/* AdxbObj : poignee du decodeur ADX de base (bibliotheque CRI ADX, cri_adxs). Nom forge d apres le prefixe
 * ADXB_ ; champs = mots lus ou ecrits par les fonctions de la famille, via le parametre indique :
 * ADXB_Destroy (r4), ADXB_GetDecDtLen (r4), ADXB_GetDecNumSmpl (r4), ADXB_GetFormat (r4), ADXB_GetNumChan
 * (r4), ADXB_GetStat (r4), ADXB_Start (r4). Taille non etablie [probable] */
struct AdxbObj { // open-ended: sizeof unknown, fields up to 0xAA
    /* 0x0000 */ u16 f_0000;                     // source: usage 8C357AF8 [probable]
    /* 0x0002 */ u8 _pad_0002[0x2];
    /* 0x0004 */ u32 f_0004;                     // source: usage 8C357DD4 8C357E2A [probable]
    /* 0x0008 */ u32 f_0008;                     // source: usage 8C357AF8 [probable]
    /* 0x000C */ u8 _pad_000C[0x2];
    /* 0x000E */ u8 f_000E;                      // source: usage 8C357D66 [probable]
    /* 0x000F */ u8 _pad_000F[0x91];
    /* 0x00A0 */ u32 f_00A0;                     // source: usage 8C357E92 [probable]
    /* 0x00A4 */ u32 f_00A4;                     // source: usage 8C357E8C [probable]
    /* 0x00A8 */ u16 f_00A8;                     // source: usage 8C357D5C [probable]
};

/* AdxsjdObj : poignee du decodeur ADX par flux SJ (CRI ADX). Nom forge d apres le prefixe ADXSJD_ ; champs =
 * mots lus ou ecrits par les fonctions de la famille, via le parametre indique : ADXSJD_ExecHndl (r4),
 * ADXSJD_GetDecNumSmpl (r4), ADXSJD_GetFormat (r4), ADXSJD_GetNumChan (r4), ADXSJD_GetStat (r4),
 * ADXSJD_GetTotalNumSmpl (r4), ADXSJD_SetTrapNumSmpl (r4), ADXSJD_Start (r4), ADXSJD_Stop (r4). Taille non
 * etablie [probable] */
struct AdxsjdObj { // open-ended: sizeof unknown, fields up to 0x40
    /* 0x0000 */ u8 _pad_0000[0x1];
    /* 0x0001 */ u8 f_0001;                      // source: usage 8C35B2A8 8C35B2C0 8C35B2D6 [probable]
    /* 0x0002 */ u8 _pad_0002[0x2];
    /* 0x0004 */ u32 f_0004;                     // source: usage 8C35B2D6 8C35B6EE 8C35B7AE [probable]
    /* 0x0008 */ u8 _pad_0008[0x24];
    /* 0x002C */ u32 f_002C;                     // source: usage 8C35B76E [probable]
    /* 0x0030 */ u8 _pad_0030[0xC];
    /* 0x003C */ u32 f_003C;                     // source: usage 8C35B78E [probable]
};

/* AdxstmObj : poignee de flux de fichier ADX (CRI ADX). Nom forge d apres le prefixe ADXSTM_ ; champs = mots
 * lus ou ecrits par les fonctions de la famille, via le parametre indique : ADXSTM_GetFileLen (r4),
 * ADXSTM_GetStat (r4), ADXSTM_SetBufSize (r4). Taille non etablie [probable] */
struct AdxstmObj { // open-ended: sizeof unknown, fields up to 0x20
    /* 0x0000 */ u8 _pad_0000[0x1];
    /* 0x0001 */ u8 f_0001;                      // source: usage 8C356834 [probable]
    /* 0x0002 */ u8 _pad_0002[0x12];
    /* 0x0014 */ u32 f_0014;                     // source: usage 8C356B56 [probable]
    /* 0x0018 */ u32 f_0018;                     // source: usage 8C356B44 [probable]
    /* 0x001C */ u32 f_001C;                     // source: usage 8C356B44 [probable]
};

/* AdxfObj : poignee de fichier ADXF (ADX_FS, CRI ADX). Phase 12 (docs/56) : noms et disposition de l API
 * Katana R11b (cri_adxf.h, ADXF_VER "5.77" = ADXF Ver.5.77 du 20 juin 2000 lie par le jeu ; SEGA Library
 * 2.20 identique), ADXF_FNAME_MAX = 40. R11b met le champ fad de R10.1 sous #if 0 : fnsct passe en +0xC,
 * fsize en +0x10, ce que lit l image (le decalage de 4 octets note en phase 11 venait de R10.1).
 * Verifie par l usage : ADXF_GetStat 8C35A97C lit stat +1, ADXF_GetFsizeSct 8C35A8F8 fnsct +0xC,
 * ADXF_GetFsizeByte 8C35A914 fsize +0x10, ADXF_Tell 8C35A8B8 skpos +0x14, ADXF_GetNumReqSct 8C35A930
 * rdstpos +0x18 et rqsct +0x1C, ADXF_GetNumReadSct 8C35A960 rdsct +0x20 ; adxf_CreateAdxFs 8C35A104
 * initialise +1, +2, +4, +8, +0x18, +0x1C, +0x20, +0x2C ; adxf_SetFileInfo 8C35A150 copie le nom en
 * +0x34 ; la table des poignees avance de 0x60 (add #96, 8C35A0DE) : taille 0x60. Le nom AdxfObj (pointee
 * des graines de sdk_api.py) est garde. */
struct AdxfObj { // size 0x60
    /* 0x0000 */ u8 used;                        // source: API Katana R11b [probable]
    /* 0x0001 */ u8 stat;                        // source: API Katana R11b; usage 8C35A97C [probable]
    /* 0x0002 */ u8 sjflag;                      // source: API Katana R11b; usage 8C35A104 [probable]
    /* 0x0003 */ u8 rev;                         // source: API Katana R11b [probable]
    /* 0x0004 */ void *stm;                      // source: API Katana R11b (ADXSTM); usage 8C35A104 [probable]
    /* 0x0008 */ void *sj;                       // source: API Katana R11b (SJ); usage 8C35A104 [probable]
    /* 0x000C */ s32 fnsct;                      // source: API Katana R11b; usage 8C35A8F8 [probable]
    /* 0x0010 */ s32 fsize;                      // source: API Katana R11b; usage 8C35A914 [probable]
    /* 0x0014 */ s32 skpos;                      // source: API Katana R11b; usage 8C35A8B8 [probable]
    /* 0x0018 */ s32 rdstpos;                    // source: API Katana R11b; usage 8C35A930 [probable]
    /* 0x001C */ s32 rqsct;                      // source: API Katana R11b; usage 8C35A930 [probable]
    /* 0x0020 */ s32 rdsct;                      // source: API Katana R11b; usage 8C35A960 [probable]
    /* 0x0024 */ char *buf;                      // source: API Katana R11b [probable]
    /* 0x0028 */ s32 bsize;                      // source: API Katana R11b [probable]
    /* 0x002C */ s32 rqrdsct;                    // source: API Katana R11b; usage 8C35A104 [probable]
    /* 0x0030 */ s32 ofst;                       // source: API Katana R11b [probable]
    /* 0x0034 */ char fname[40];                 // source: API Katana R11b (ADXF_FNAME_MAX); usage 8C35A150 [probable]
    /* 0x005C */ void *dir;                      // source: API Katana R11b [probable]
};

/* AdxpdObj : poignee du decodeur de paquets ADXPD (CRI ADX). Nom forge d apres le prefixe ADXPD_ ; champs =
 * mots lus ou ecrits par les fonctions de la famille, via le parametre indique : ADXPD_GetNumBlk (r4),
 * ADXPD_GetStat (r4), ADXPD_Reset (r4), ADXPD_Start (r4). Taille non etablie [probable] */
struct AdxpdObj { // open-ended: sizeof unknown, fields up to 0x14
    /* 0x0000 */ u8 _pad_0000[0xC];
    /* 0x000C */ u32 f_000C;                     // source: usage 8C35EBDA 8C35EC1A 8C35EC42 [probable]
    /* 0x0010 */ u32 f_0010;                     // source: usage 8C35EC1A 8C35EC50 [probable]
};

/* SjrbfObj : poignee de flux SJ en tampon circulaire (CRI SJ). Nom forge d apres le prefixe SJRBF_ ; champs
 * = mots lus ou ecrits par les fonctions de la famille, via le parametre indique : SJRBF_Destroy (r4),
 * SJRBF_GetBufPtr (r4), SJRBF_GetBufSize (r4), SJRBF_GetXtrSize (r4), SJRBF_PutChunk (r4), SJRBF_UngetChunk
 * (r4). Taille non etablie [probable] */
struct SjrbfObj { // open-ended: sizeof unknown, fields up to 0x30
    /* 0x0000 */ u8 _pad_0000[0x4];
    /* 0x0004 */ u32 f_0004;                     // source: usage 8C365DCA [probable]
    /* 0x0008 */ u8 _pad_0008[0x4];
    /* 0x000C */ u32 f_000C;                     // source: usage 8C365F24 8C365FF8 [probable]
    /* 0x0010 */ u32 f_0010;                     // source: usage 8C365F24 8C365FF8 [probable]
    /* 0x0014 */ u32 f_0014;                     // source: usage 8C365FF8 [probable]
    /* 0x0018 */ u32 f_0018;                     // source: usage 8C365FF8 [probable]
    /* 0x001C */ u32 f_001C;                     // source: usage 8C365F24 8C365FF8 8C366152 [probable]
    /* 0x0020 */ u32 f_0020;                     // source: usage 8C365F24 8C365FF8 8C366156 [probable]
    /* 0x0024 */ u32 f_0024;                     // source: usage 8C365F24 8C36615A [probable]
    /* 0x0028 */ u32 f_0028;                     // source: usage 8C365F24 8C365FF8 [probable]
    /* 0x002C */ u32 f_002C;                     // source: usage 8C365F24 8C365FF8 [probable]
};

/* SjmemObj : poignee de flux SJ en memoire (CRI SJ). Nom forge d apres le prefixe SJMEM_ ; champs = mots lus
 * ou ecrits par les fonctions de la famille, via le parametre indique : SJMEM_Destroy (r4), SJMEM_PutChunk
 * (r4). Taille non etablie [probable] */
struct SjmemObj { // open-ended: sizeof unknown, fields up to 0x24
    /* 0x0000 */ u8 _pad_0000[0x4];
    /* 0x0004 */ u32 f_0004;                     // source: usage 8C365AB6 [probable]
    /* 0x0008 */ u8 _pad_0008[0x14];
    /* 0x001C */ u32 f_001C;                     // source: usage 8C365BA4 [probable]
    /* 0x0020 */ u32 f_0020;                     // source: usage 8C365BA4 [probable]
};

/* MwRnaObj : poignee du rendu audio RNA de Middleware (sg_mw). Nom forge d apres le prefixe mwRna / mwlRna ;
 * champs = mots lus ou ecrits par les fonctions de la famille, via le parametre indique : mwRnaAdjustBuf
 * (r4), mwRnaGetSfreq (r4), mwRnaSetTransSw (r4), mwlRnaAddFlshPos (r4), mwlRnaStartTrans (r4). Taille non
 * etablie [probable] */
struct MwRnaObj { // open-ended: sizeof unknown, fields up to 0x90
    /* 0x0000 */ u8 _pad_0000[0x1];
    /* 0x0001 */ u8 f_0001;                      // source: usage 8C3604BA [probable]
    /* 0x0002 */ u8 _pad_0002[0x1];
    /* 0x0003 */ u8 f_0003;                      // source: usage 8C36060C [probable]
    /* 0x0004 */ u8 f_0004;                      // source: usage 8C3604BA [probable]
    /* 0x0005 */ u8 f_0005;                      // source: usage 8C3604BA 8C360B08 [probable]
    /* 0x0006 */ u8 f_0006;                      // source: usage 8C3604BA [probable]
    /* 0x0007 */ u8 _pad_0007[0x1];
    /* 0x0008 */ u32 f_0008;                     // source: usage 8C36060C [probable]
    /* 0x000C */ u32 f_000C;                     // source: usage 8C361202 [probable]
    /* 0x0010 */ u8 _pad_0010[0xC];
    /* 0x001C */ u32 f_001C;                     // source: usage 8C36060C [probable]
    /* 0x0020 */ u8 _pad_0020[0x4];
    /* 0x0024 */ u32 f_0024;                     // source: usage 8C36060C [probable]
    /* 0x0028 */ u32 f_0028;                     // source: usage 8C360428 8C36060C 8C360B08 [probable]
    /* 0x002C */ u32 f_002C;                     // source: usage 8C3604BA 8C36060C 8C360B08 [probable]
    /* 0x0030 */ u32 f_0030;                     // source: usage 8C3604BA 8C360B08 [probable]
    /* 0x0034 */ u32 f_0034;                     // source: usage 8C3604BA 8C36060C 8C360B08 [probable]
    /* 0x0038 */ u32 f_0038;                     // source: usage 8C360B08 [probable]
    /* 0x003C */ u32 f_003C;                     // source: usage 8C3604BA 8C36060C [probable]
    /* 0x0040 */ u8 _pad_0040[0x8];
    /* 0x0048 */ u32 f_0048;                     // source: usage 8C3604BA [probable]
    /* 0x004C */ u32 f_004C;                     // source: usage 8C3604BA [probable]
    /* 0x0050 */ u32 f_0050;                     // source: usage 8C360428 8C3604BA 8C360B08 [probable]
    /* 0x0054 */ u32 f_0054;                     // source: usage 8C3604BA [probable]
    /* 0x0058 */ u32 f_0058;                     // source: usage 8C360428 8C3604BA [probable]
    /* 0x005C */ u32 f_005C;                     // source: usage 8C3604BA [probable]
    /* 0x0060 */ u8 _pad_0060[0x28];
    /* 0x0088 */ u32 f_0088;                     // source: usage 8C360B08 [probable]
    /* 0x008C */ u32 f_008C;                     // source: usage 8C3604BA [probable]
};

/* MwRnv2Obj : poignee du rendu video RNV2 de Middleware (sg_mw). Nom forge d apres le prefixe mwRnv2 ;
 * champs = mots lus ou ecrits par les fonctions de la famille, via le parametre indique : mwRnv2GetCurSrf
 * (r4), mwRnv2GetImgSize (r4), mwRnv2GetStat (r4), mwRnv2SetCompoMode (r4), mwRnv2SetImgSize (r4),
 * mwRnv2SetWndBright (r4), mwRnv2SetWndBrightOfst (r4), mwRnv2SetWndDefConf (r4), mwRnv2SetWndImgSize (r4),
 * mwRnv2SetWndPos (r4), mwRnv2SetWndZ (r4), mwRnv2Start (r4). Taille non etablie [probable] */
struct MwRnv2Obj { // open-ended: sizeof unknown, fields up to 0xA4
    /* 0x0000 */ u8 _pad_0000[0x4];
    /* 0x0004 */ u32 f_0004;                     // source: usage 8C362FFA 8C3630A4 [probable]
    /* 0x0008 */ u8 _pad_0008[0x10];
    /* 0x0018 */ u32 f_0018;                     // source: usage 8C363132 [probable]
    /* 0x001C */ u32 f_001C;                     // source: usage 8C363616 [probable]
    /* 0x0020 */ u8 _pad_0020[0xC];
    /* 0x002C */ u32 f_002C;                     // source: usage 8C363616 8C3636BC 8C364280 [probable]
    /* 0x0030 */ u32 f_0030;                     // source: usage 8C363616 8C3636BC 8C364280 [probable]
    /* 0x0034 */ u32 f_0034;                     // source: usage 8C363290 8C364280 [probable]
    /* 0x0038 */ u32 f_0038;                     // source: usage 8C363290 8C364280 [probable]
    /* 0x003C */ f32 f_003C;                     // source: usage 8C364280 [probable]
    /* 0x0040 */ f32 f_0040;                     // source: usage 8C364280 [probable]
    /* 0x0044 */ f32 f_0044;                     // source: usage 8C363150 8C364280 [probable]
    /* 0x0048 */ f32 f_0048;                     // source: usage 8C363150 8C364280 [probable]
    /* 0x004C */ f32 f_004C;                     // source: usage 8C3631BC 8C364280 [probable]
    /* 0x0050 */ f32 f_0050;                     // source: usage 8C364280 [probable]
    /* 0x0054 */ f32 f_0054;                     // source: usage 8C364280 [probable]
    /* 0x0058 */ f32 f_0058;                     // source: usage 8C364280 [probable]
    /* 0x005C */ f32 f_005C;                     // source: usage 8C364280 [probable]
    /* 0x0060 */ f32 f_0060;                     // source: usage 8C363290 8C364280 [probable]
    /* 0x0064 */ f32 f_0064;                     // source: usage 8C363290 8C364280 [probable]
    /* 0x0068 */ u32 f_0068;                     // source: usage 8C3631E4 [probable]
    /* 0x006C */ u32 f_006C;                     // source: usage 8C363224 [probable]
    /* 0x0070 */ u8 _pad_0070[0x14];
    /* 0x0084 */ u32 f_0084;                     // source: usage 8C362FFA 8C3632E0 [probable]
    /* 0x0088 */ u8 _pad_0088[0xC];
    /* 0x0094 */ u32 f_0094;                     // source: usage 8C363150 8C3631BC 8C3631E4 [probable]
    /* 0x0098 */ u32 f_0098;                     // source: usage 8C363150 8C3631BC 8C3631E4 [probable]
    /* 0x009C */ u32 f_009C;                     // source: usage 8C363150 8C3631BC 8C3631E4 [probable]
    /* 0x00A0 */ u32 f_00A0;                     // source: usage 8C363150 8C3631BC 8C3631E4 [probable]
};

/* MwSbObj : poignee de port de son SB de Middleware (sg_mw). Nom forge d apres le prefixe mwSb / mwlSb ;
 * champs = mots lus ou ecrits par les fonctions de la famille, via le parametre indique : mwSbClosePort
 * (r4), mwSbGetVol (r4), mwlSbCopySndToWrk (r4), mwlSbReplaceDat (r4). Taille non etablie [probable] */
struct MwSbObj { // open-ended: sizeof unknown, fields up to 0x4C
    /* 0x0000 */ u8 _pad_0000[0x4];
    /* 0x0004 */ u32 f_0004;                     // source: usage 8C3619D6 [probable]
    /* 0x0008 */ u32 f_0008;                     // source: usage 8C3619D6 [probable]
    /* 0x000C */ u32 f_000C;                     // source: usage 8C3619D6 [probable]
    /* 0x0010 */ u32 f_0010;                     // source: usage 8C362210 8C3623A4 [probable]
    /* 0x0014 */ u8 _pad_0014[0x1C];
    /* 0x0030 */ u32 f_0030;                     // source: usage 8C3619D6 [probable]
    /* 0x0034 */ u8 _pad_0034[0x14];
    /* 0x0048 */ u32 f_0048;                     // source: usage 8C361D8C [probable]
};

/* MwSndBufObj : poignee de tampon de son de Middleware (sg_mw). Nom forge d apres le prefixe mwSndBuf ;
 * champs = mots lus ou ecrits par les fonctions de la famille, via le parametre indique : mwSndBufDestroy
 * (r4), mwSndBufGetNo (r4). Taille non etablie [probable] */
struct MwSndBufObj { // open-ended: sizeof unknown, fields up to 0x8
    /* 0x0000 */ u32 f_0000;                     // source: usage 8C3615CE [probable]
    /* 0x0004 */ u32 f_0004;                     // source: usage 8C3615D4 [probable]
};

/* MwSfdObj : poignee du lecteur Sofdec (MWPLY, sg_mw / sofdec). Nom forge d apres les prefixes mwSfd /
 * mwPlySfd ; champs = mots lus ou ecrits par les fonctions de la famille, via le parametre indique :
 * mwPlySfdSjCopyToSfd (r4), mwPlySfdStart (r4), mwSfdDestroy (r4), mwSfdExecDecSvrHndl (r4), mwSfdStopDec
 * (r4). Taille non etablie [probable] */
struct MwSfdObj { // open-ended: sizeof unknown, fields up to 0x1B4
    /* 0x0000 */ u8 _pad_0000[0x4];
    /* 0x0004 */ u32 f_0004;                     // source: usage 8C34DF98 [probable]
    /* 0x0008 */ u32 f_0008;                     // source: usage 8C34E290 8C34EB30 [probable]
    /* 0x000C */ u8 _pad_000C[0x28];
    /* 0x0034 */ u32 f_0034;                     // source: usage 8C34DF98 8C34E290 8C34FB3C [probable]
    /* 0x0038 */ u32 f_0038;                     // source: usage 8C34DF98 8C34E290 8C34EB30 [probable]
    /* 0x003C */ u32 f_003C;                     // source: usage 8C34E290 8C34FC32 [probable]
    /* 0x0040 */ u32 f_0040;                     // source: usage 8C34DF98 [probable]
    /* 0x0044 */ u32 f_0044;                     // source: usage 8C34DF98 [probable]
    /* 0x0048 */ u8 _pad_0048[0x4];
    /* 0x004C */ u32 f_004C;                     // source: usage 8C34DF98 [probable]
    /* 0x0050 */ u32 f_0050;                     // source: usage 8C34DF98 [probable]
    /* 0x0054 */ u8 _pad_0054[0x15C];
    /* 0x01B0 */ u32 f_01B0;                     // source: usage 8C34DF98 [probable]
};

/* SfmpvfObj : objet passe aux fonctions SFMPVF_ du decodeur video de Sofdec (au moins 0x3238 octets,
 * probablement la poignee Sofdec elle-meme ; non tranche). Nom forge d apres le prefixe SFMPVF_ ; champs =
 * mots lus ou ecrits par les fonctions de la famille, via le parametre indique : SFMPVF_HoldFrm (r4),
 * SFMPVF_IsTermDec (r4), SFMPVF_SetGopStat (r4), SFMPVF_TermDec (r4). Taille non etablie [probable] */
struct SfmpvfObj { // open-ended: sizeof unknown, fields up to 0x3238
    /* 0x0000 */ u8 _pad_0000[0x321C];
    /* 0x321C */ u32 f_321C;                     // source: usage 8C370574 [probable]
    /* 0x3220 */ u8 _pad_3220[0x10];
    /* 0x3230 */ u32 f_3230;                     // source: usage 8C37046C 8C37047C 8C370574 [probable]
    /* 0x3234 */ u32 f_3234;                     // source: usage 8C37048A 8C370574 [probable]
};

/* SfhdsObj : objet passe aux fonctions SFHDS_ de Sofdec (poignee de flux ou son en-tete : non tranche ;
 * SFSEE_ExecServer 8C3715B2 le passe tel quel a SFHDS_GetMuxVerNum). Nom forge d apres le prefixe SFHDS_ /
 * sfhds_ ; champs = mots lus ou ecrits par les fonctions de la famille, via le parametre indique :
 * SFHDS_GetColType (r4), SFHDS_GetMuxVerNum (r4), sfhds_SetHdrRaw (r4). Taille non etablie [probable] */
struct SfhdsObj { // open-ended: sizeof unknown, fields up to 0xE0
    /* 0x0000 */ u8 _pad_0000[0x4C];
    /* 0x004C */ u32 f_004C;                     // source: usage 8C36D51A 8C36D960 8C36D97C [probable]
    /* 0x0050 */ u32 f_0050;                     // source: usage 8C36D960 [probable]
    /* 0x0054 */ u32 f_0054;                     // source: usage 8C36D960 [probable]
    /* 0x0058 */ u8 _pad_0058[0x64];
    /* 0x00BC */ u32 f_00BC;                     // source: usage 8C36D97C [probable]
    /* 0x00C0 */ u32 f_00C0;                     // source: usage 8C36D97C [probable]
    /* 0x00C4 */ u8 _pad_00C4[0x18];
    /* 0x00DC */ u32 f_00DC;                     // source: usage 8C36D51A [probable]
};

/* SdShotObj : poignee de son ponctuel du pilote son Katana (SDSHOT, sg_sd). Nom forge d apres le prefixe
 * sdShot / sdDrvShot ; champs = mots lus ou ecrits par les fonctions de la famille, via le parametre indique
 * : sdDrvShotSetPan (r4), sdDrvShotSetPitch (r4), sdDrvShotSetVol (r4), sdShotGetTotalSmpFrame (r4),
 * sdShotGetVol (r4), sdShotPlay (r4), sdShotResetPrm (r4), sdShotSetPan (r4), sdShotSetPitch (r4),
 * sdShotSetVol (r4), sdShotStop (r4). sdShotSetVol 8C3527A4 passe sa poignee a sdDrvShotSetVol 8C353D5C
 * (meme registre r4). L en-tete sg_sd.h de R10.1 declare la poignee opaque (SDHANDLE *, SDS_PORT_REF = {Void
 * *m_Ref}) ; l usage montre un octet en +0 : la disposition interne n est pas celle de la facade. Taille non
 * etablie [probable] */
struct SdShotObj { // open-ended: sizeof unknown, fields up to 0x6C
    /* 0x0000 */ u8 f_0000;                      // source: usage 8C3520B4 8C35212C 8C352220 [probable]
    /* 0x0001 */ u8 _pad_0001[0x3];
    /* 0x0004 */ u32 f_0004;                     // source: usage 8C3527A4 [probable]
    /* 0x0008 */ u32 f_0008;                     // source: usage 8C35263C [probable]
    /* 0x000C */ u8 _pad_000C[0x10];
    /* 0x001C */ u32 f_001C;                     // source: usage 8C3526F0 [probable]
    /* 0x0020 */ u8 _pad_0020[0x4];
    /* 0x0024 */ u32 f_0024;                     // source: usage 8C3527A4 [probable]
    /* 0x0028 */ u32 f_0028;                     // source: usage 8C35263C [probable]
    /* 0x002C */ u8 _pad_002C[0x10];
    /* 0x003C */ u32 f_003C;                     // source: usage 8C3526F0 [probable]
    /* 0x0040 */ u8 _pad_0040[0x4];
    /* 0x0044 */ u32 f_0044;                     // source: usage 8C3527A4 [probable]
    /* 0x0048 */ u32 f_0048;                     // source: usage 8C35263C [probable]
    /* 0x004C */ u8 _pad_004C[0x10];
    /* 0x005C */ u32 f_005C;                     // source: usage 8C3526F0 [probable]
    /* 0x0060 */ u8 _pad_0060[0x8];
    /* 0x0068 */ u32 f_0068;                     // source: usage 8C352858 [probable]
};

/* SdPstmObj : poignee de flux PCM du pilote son Katana (SDPSTM, sg_sd). Nom forge d apres le prefixe sdPstm
 * / sdDrvPstm ; champs = mots lus ou ecrits par les fonctions de la famille, via le parametre indique :
 * sdDrvPstmSetPan (r4), sdDrvPstmSetPitch (r4), sdDrvPstmSetVol (r4), sdPstmResetPrm (r4), sdPstmResetPrmWrk
 * (r4), sdPstmStop (r4). L en-tete sg_sd.h de R10.1 declare la poignee opaque (SDHANDLE *, SDS_PORT_REF =
 * {Void *m_Ref}) ; l usage montre un octet en +0 : la disposition interne n est pas celle de la facade.
 * Taille non etablie [probable] */
struct SdPstmObj { // open-ended: sizeof unknown, fields up to 0x1
    /* 0x0000 */ u8 f_0000;                      // source: usage 8C350B10 8C350BF0 8C3517D0 [probable]
};

/* SdMidiObj : poignee MIDI du pilote son Katana (SDMIDI, sg_sd). Nom forge d apres le prefixe sdMidi /
 * sdDrvMidi ; champs = mots lus ou ecrits par les fonctions de la famille, via le parametre indique :
 * sdDrvMidiSetVol (r4), sdMidiResetPrm (r4). L en-tete sg_sd.h de R10.1 declare la poignee opaque (SDHANDLE
 * *, SDS_PORT_REF = {Void *m_Ref}) ; l usage montre un octet en +0 : la disposition interne n est pas celle
 * de la facade. Taille non etablie [probable] */
struct SdMidiObj { // open-ended: sizeof unknown, fields up to 0x1
    /* 0x0000 */ u8 f_0000;                      // source: usage 8C353994 8C35547C [probable]
};

/* TcpTcb : bloc de controle de connexion TCP (pile TCP d ACCESS, tcp.lib). Nom forge d apres le prefixe TCP_
 * ; champs = mots lus ou ecrits par les fonctions de la famille, via le parametre indique : TCP_Dooptions
 * (r4), TCP_Drop (r4), TCP_RecvWindowAlloc (r4), TCP_RecvWindowCc (r4), TCP_RecvWindowFree (r4),
 * TCP_SendWindowCc (r4), TCP_SendWindowSpace (r4), TCP_TcbDelete (r4). Taille non etablie [probable] */
struct TcpTcb { // open-ended: sizeof unknown, fields up to 0x16C
    /* 0x0000 */ u8 _pad_0000[0x8];
    /* 0x0008 */ u32 f_0008;                     // source: usage 8C3DA9E0 8C3DAA0A [probable]
    /* 0x000C */ u8 _pad_000C[0xC];
    /* 0x0018 */ u32 f_0018;                     // source: usage 8C3DAA0A [probable]
    /* 0x001C */ u8 _pad_001C[0x94];
    /* 0x00B0 */ u8 f_00B0;                      // source: usage 8C3DAA64 8C3DAAEE [probable]
    /* 0x00B1 */ u8 _pad_00B1[0x3];
    /* 0x00B4 */ u32 f_00B4;                     // source: usage 8C3DAA20 8C3DAA64 [probable]
    /* 0x00B8 */ u32 f_00B8;                     // source: usage 8C3DAA64 [probable]
    /* 0x00BC */ u32 f_00BC;                     // source: usage 8C3DAA64 [probable]
    /* 0x00C0 */ u8 _pad_00C0[0xC];
    /* 0x00CC */ u32 f_00CC;                     // source: usage 8C3D6E28 [probable]
    /* 0x00D0 */ u32 f_00D0;                     // source: usage 8C3D6E28 [probable]
    /* 0x00D4 */ u32 f_00D4;                     // source: usage 8C3D6E28 [probable]
    /* 0x00D8 */ u8 _pad_00D8[0x3];
    /* 0x00DB */ u8 f_00DB;                      // source: usage 8C3DA9E0 8C3DAA0A [probable]
    /* 0x00DC */ u8 _pad_00DC[0x1C];
    /* 0x00F8 */ u32 f_00F8;                     // source: usage 8C3D6E28 [probable]
    /* 0x00FC */ u32 f_00FC;                     // source: usage 8C3D6E28 [probable]
    /* 0x0100 */ u8 _pad_0100[0x2C];
    /* 0x012C */ u16 f_012C;                     // source: usage 8C3D5E24 [probable]
    /* 0x012E */ u8 _pad_012E[0xA];
    /* 0x0138 */ u16 f_0138;                     // source: usage 8C3D6004 [probable]
    /* 0x013A */ u16 f_013A;                     // source: usage 8C3D6004 8C3D6E28 [probable]
    /* 0x013C */ u8 _pad_013C[0x3];
    /* 0x013F */ u8 f_013F;                      // source: usage 8C3D6004 8C3D6E28 [probable]
    /* 0x0140 */ u8 _pad_0140[0x2];
    /* 0x0142 */ u8 f_0142;                      // source: usage 8C3D6E28 [probable]
    /* 0x0143 */ u8 _pad_0143[0x25];
    /* 0x0168 */ u32 f_0168;                     // source: usage 8C3D6004 8C3D6E28 [probable]
};

/* SCC_PC : classe C++ de la bibliotheque modem du SDK (modem.lib). Nom de la source, lu dans le nom de
 * classe des noms decores (SCC_PC) ; champs = mots lus ou ecrits par les fonctions de la famille, via le
 * parametre indique : _Close_RxBuffer__6SCC_PCFUc (r4), _InitCom_Memory__6SCC_PCFv (r4),
 * _SetCmi__6SCC_PCFP23CommonMemoryInformation (r4), _SetMCR__6SCC_PCFP3Mcr (r4),
 * _SetSCCStatus__6SCC_PCFP10SCC_Status (r4), __ct__6SCC_PCFP23CommonMemoryInformation (r4), __ct__6SCC_PCFv
 * (r4). Taille non etablie [probable] */
struct SCC_PC { // open-ended: sizeof unknown, fields up to 0x10
    /* 0x0000 */ u8 f_0000;                      // source: usage 8C3E1CA0 8C3E1CB2 [probable]
    /* 0x0001 */ u8 _pad_0001[0x3];
    /* 0x0004 */ u32 f_0004;                     // source: usage 8C3E1CA0 8C3E1CB2 [probable]
    /* 0x0008 */ u32 f_0008;                     // source: usage 8C3E1CA0 8C3E1CB2 8C3E1CC0 [probable]
    /* 0x000C */ u32 f_000C;                     // source: usage 8C3E1CA0 8C3E1CC0 8C3E1CC8 [probable]
};

/* CommonMemoryInformation : classe C++ de la bibliotheque modem du SDK (modem.lib). Nom de la source, lu
 * dans le nom de classe des noms decores (CommonMemoryInformation) ; champs = mots lus ou ecrits par les
 * fonctions de la famille, via le parametre indique : _SetCmi__6SCC_PCFP23CommonMemoryInformation (r5),
 * __ct__6SCC_PCFP23CommonMemoryInformation (r5). Taille non etablie [probable] */
struct CommonMemoryInformation { // open-ended: sizeof unknown, fields up to 0x8
    /* 0x0000 */ u8 _pad_0000[0x4];
    /* 0x0004 */ u32 f_0004;                     // source: usage 8C3E1CA0 8C3E1CC0 [probable]
};

/* Mcr : classe C++ de la bibliotheque modem du SDK (modem.lib). Nom de la source, lu dans le nom de classe
 * des noms decores (Mcr) ; champs = mots lus ou ecrits par les fonctions de la famille, via le parametre
 * indique : _SetMCR__6SCC_PCFP3Mcr (r5). Taille non etablie [probable] */
struct Mcr { // open-ended: sizeof unknown, fields up to 0x8
    /* 0x0000 */ u8 _pad_0000[0x4];
    /* 0x0004 */ u32 f_0004;                     // source: usage 8C3E24BA [probable]
};

/* SCC_Status : classe C++ de la bibliotheque modem du SDK (modem.lib). Nom de la source, lu dans le nom de
 * classe des noms decores (SCC_Status) ; champs = mots lus ou ecrits par les fonctions de la famille, via le
 * parametre indique : _SetSCCStatus__6SCC_PCFP10SCC_Status (r5). Taille non etablie [probable] */
struct SCC_Status { // open-ended: sizeof unknown, fields up to 0x8
    /* 0x0000 */ u8 _pad_0000[0x4];
    /* 0x0004 */ u32 f_0004;                     // source: usage 8C3E25F4 [probable]
};

/* PacingOutQ : classe C++ de la bibliotheque modem du SDK (modem.lib). Nom de la source, lu dans le nom de
 * classe des noms decores (PacingOutQ) ; champs = mots lus ou ecrits par les fonctions de la famille, via le
 * parametre indique : __ct__10PacingOutQFv (r4). Taille non etablie [probable] */
struct PacingOutQ { // open-ended: sizeof unknown, fields up to 0x40C
    /* 0x0000 */ u8 _pad_0000[0x400];
    /* 0x0400 */ u32 f_0400;                     // source: usage 8C3EE0DC [probable]
    /* 0x0404 */ u32 f_0404;                     // source: usage 8C3EE0DC [probable]
    /* 0x0408 */ u32 f_0408;                     // source: usage 8C3EE0DC [probable]
};

