"""Types of the pointer parameters of the SDK functions (phase 11, US3, docs/48-typed-pointers-2.md).

Two sources, both independent of the Ghidra export (names of symbols/functions.csv, which come from
symbols/sdk-matches.csv for the SDK):

1. API: the pointer parameters of public Katana SDK functions whose pointee is a struct of
   symbols/types/sdk.h (or globals.h: NjsScreen, NjsTexName, NjsArgb, NjsTexList). Ninja, Shinobi,
   sound driver: the prototypes of the headers of the Katana SDK R10.1 (docs/50; out of the
   repository), e.g. njUnitMatrix(NJS_MATRIX *m). CRI ADX / SJ / Sofdec, Middleware, sound
   driver, GD-ROM file system, TCP: the handle passed first to every function of a family
   (ADXB_GetStat(ADXB adxb)...), whose struct is rebuilt in sdk.h from the accesses of the same
   functions. Only functions of the SDK address range (Hitachi SHC code, docs/45 P1.1).
2. Decorated names: a C++ function whose name keeps its mangling (modem.lib of the SDK, runtime of
   Metrowerks) declares the type of each parameter (docs/45 P4.20): `_SetMCR__6SCC_PCFP3Mcr` is
   SCC_PC::SetMCR(Mcr *), this in r4, Mcr * in r5.

pointers.py uses each entry as the type that flows into the parameter (like `this` of a vtable
method), checks it against the accesses of the function (rule (c) of docs/34) and propagates it to
the callers and callees by rules (a) and (b). An entry is a pointee: 'NjsMatrix' means
`NjsMatrix *`; 'u8 *' means `u8 **`.
"""
import re

SDK_LO, SDK_HI = 0x8C34D000, 0x8C420000

# ------------------------------------------------------------------------------- 1. API
# name -> {register: pointee}
NINJA = {
    'njUnitMatrix': {4: 'NjsMatrix'},
    'njPushMatrix': {4: 'NjsMatrix'},
    'njProjectScreen': {4: 'NjsMatrix'},
    'njCalcVector': {4: 'NjsMatrix'},
    'njCalcVectors': {4: 'NjsMatrix'},
    'njSetCamera': {4: 'NjsCamera'},
    'njSetCameraAngle': {4: 'NjsCamera'},
    'njSetScreen': {4: 'NjsScreen'},
    'njSetTextureName': {4: 'NjsTexName'},
    'njSetTexture': {4: 'NjsTexList'},
    'njDrawSprite2D': {4: 'NjsSprite'},
    'njDrawSprite3D': {4: 'NjsSprite'},
    'njSetConstantMaterial': {4: 'NjsArgb'},
    'njCollisionCheckSS': {4: 'NjsSphere', 5: 'NjsSphere'},
    'njDistanceP2L': {4: 'NjsPoint3'},
    'njDrawQuadTexture': {4: 'NjsQuadTexture'},
    'njCnkEasyDrawObject': {4: 'NjsCnkObject'},
    '_njCnkEasyMultiDrawObject': {4: 'NjsCnkObject'},
    '_njCnkSimpleDrawObject': {4: 'NjsCnkObject'},
    'njCnkSimpleDrawObject': {4: 'NjsCnkObject'},
    '_njCnkSimpleMultiDrawObject': {4: 'NjsCnkObject'},
    '_njCnkModDrawObject': {4: 'NjsCnkObject'},
    'njCnkModDrawObject': {4: 'NjsCnkObject'},
    '_njCnkModDrawModel': {4: 'NjsCnkModel'},
    'njCnkEasyDrawMotion': {4: 'NjsCnkObject', 5: 'NjsMotion'},
    'njCnkEasyDrawMotionOld': {4: 'NjsCnkObject', 5: 'NjsMotion'},
    'njCnkSimpleDrawMotion': {4: 'NjsCnkObject', 5: 'NjsMotion'},
    'njCnkSimpleDrawMotionOld': {4: 'NjsCnkObject', 5: 'NjsMotion'},
    'njCnkEasyDrawShapeMotion': {4: 'NjsCnkObject', 5: 'NjsMotion', 6: 'NjsMotion'},
    'njCnkEasyDrawShapeMotionOld': {4: 'NjsCnkObject', 5: 'NjsMotion', 6: 'NjsMotion'},
    'njCnkSimpleDrawShapeMotion': {4: 'NjsCnkObject', 5: 'NjsMotion', 6: 'NjsMotion'},
    'njCnkSimpleDrawShapeMotionOld': {4: 'NjsCnkObject', 5: 'NjsMotion', 6: 'NjsMotion'},
    'njCameraAction': {4: 'NjsCAction'},
    'njCameraActionOld': {4: 'NjsCAction'},
    # added with the headers of the Katana SDK R10.1 (ninjaapi.h), checked by rule (c)
    'njCollisionCheckBS': {4: 'NjsBox', 5: 'NjsSphere'},
    'njDrawQuadTextureEx': {4: 'NjsQuadTextureEx'},
    'njDrawLine2D': {4: 'NjsPoint2Col'},
    'njDrawPolygon2D': {4: 'NjsPoint2Col'},
    'njDrawTriangle2D': {4: 'NjsPoint2Col'},
    'njDrawLine3D': {4: 'NjsPoint3Col'},
    'njDrawPolygon3D': {4: 'NjsPoint3Col'},
    'njDrawTexture3DEx': {4: 'NjsTextureVtx'},
    'njLoadPaletteFile': {5: 'NjsTexPalette'},
    'njDirectDrawObject': {4: 'NjsDirectHead'},
}

# handle families: struct of sdk.h -> functions whose r4 is that handle
HANDLES = {
    'AdxbObj': 'ADXB_Destroy ADXB_GetFormat ADXB_GetNumChan ADXB_GetStat ADXB_Start ADXB_GetDecDtLen '
               'ADXB_GetDecNumSmpl',
    'AdxsjdObj': 'ADXSJD_GetStat ADXSJD_Start ADXSJD_Stop ADXSJD_ExecHndl ADXSJD_GetDecNumSmpl '
                 'ADXSJD_SetTrapNumSmpl ADXSJD_GetFormat ADXSJD_GetNumChan ADXSJD_GetTotalNumSmpl',
    'AdxTalk': 'ADXT_Destroy ADXT_Stop ADXT_GetStat ADXT_GetTime ADXT_GetNumSmpl ADXT_GetSfreq ADXT_GetNumChan '
               'ADXT_SetOutVol ADXT_SetAutoRcvr ADXT_GetErrCode adxt_RcvrReplay',
    'AdxstmObj': 'ADXSTM_GetStat ADXSTM_SetBufSize ADXSTM_GetFileLen',
    'AdxfObj': 'ADXF_GetFsizeSct ADXF_GetFsizeByte ADXF_GetStat',
    'AdxpdObj': 'ADXPD_GetStat ADXPD_Start ADXPD_Reset ADXPD_GetNumBlk',
    'LscObj': 'LSC_Destroy LSC_Stop LSC_SetFlowLimit',
    'SjrbfObj': 'SJRBF_Destroy SJRBF_PutChunk SJRBF_UngetChunk SJRBF_GetBufPtr SJRBF_GetBufSize SJRBF_GetXtrSize',
    'SjmemObj': 'SJMEM_Destroy SJMEM_PutChunk',
    'MwRnaObj': 'mwlRnaAddFlshPos mwRnaSetTransSw mwlRnaStartTrans mwRnaAdjustBuf mwRnaGetSfreq',
    'MwRnv2Obj': 'mwRnv2Start mwRnv2GetStat mwRnv2SetCompoMode mwRnv2SetWndPos mwRnv2SetWndZ mwRnv2SetWndBright '
                 'mwRnv2SetWndBrightOfst mwRnv2SetWndImgSize mwRnv2GetCurSrf mwRnv2SetImgSize mwRnv2GetImgSize '
                 'mwRnv2SetWndDefConf',
    'MwSbObj': 'mwSbClosePort mwSbGetVol mwlSbCopySndToWrk mwlSbReplaceDat',
    'MwSndBufObj': 'mwSndBufDestroy mwSndBufGetNo',
    'MwSfdObj': 'mwSfdDestroy mwSfdStopDec mwSfdExecDecSvrHndl mwPlySfdStart mwPlySfdSjCopyToSfd',
    'SfmpvfObj': 'SFMPVF_TermDec SFMPVF_IsTermDec SFMPVF_SetGopStat SFMPVF_HoldFrm',
    'SfhdsObj': 'sfhds_SetHdrRaw SFHDS_GetMuxVerNum SFHDS_GetColType',
    'SdShotObj': 'sdShotGetTotalSmpFrame sdShotGetVol sdShotPlay sdShotResetPrm sdShotSetPan sdShotSetPitch '
                 'sdShotSetVol sdShotStop sdDrvShotSetPan sdDrvShotSetPitch sdDrvShotSetVol',
    'SdPstmObj': 'sdPstmResetPrm sdPstmResetPrmWrk sdPstmStop sdDrvPstmSetPan sdDrvPstmSetPitch sdDrvPstmSetVol',
    'SdMidiObj': 'sdMidiResetPrm sdDrvMidiSetVol',
    'GdfsHandle': 'gdFsGetFileSize gdFsGetFileSctSize gdFsGetFileFad gdFsGetStat gdFsGetErrStat',
    'TcpTcb': 'TCP_TcbDelete TCP_Drop TCP_SendWindowSpace TCP_SendWindowCc TCP_RecvWindowCc TCP_RecvWindowAlloc '
              'TCP_RecvWindowFree TCP_Dooptions',
}

# other parameters of the families: (function, register) -> pointee
OTHERS = {
    ('SJRBF_PutChunk', 6): 'SjChunk',      # SJRBF_PutChunk(SJ sj, Sint32 id, SJCK *ck)
    ('SJRBF_UngetChunk', 6): 'SjChunk',
    ('SJMEM_PutChunk', 6): 'SjChunk',
    ('ADXT_GetTime', 5): 's32',            # ADXT_GetTime(ADXT adxt, Sint32 *ncount, Sint32 *tscale)
    ('ADXT_GetTime', 6): 's32',
    ('gdFsGetFileSize', 5): 's32',         # gdFsGetFileSize(GDFS gdfs, Sint32 *fsize)
    ('gdFsGetFileSctSize', 5): 's32',
    ('gdFsGetFileFad', 5): 's32',
    # headers of the Katana SDK R10.1 (sg_sd.h, sg_syrtc.h, sg_bup.h, sg_syfbr.h, sg_syg2.h)
    ('sdShotGetTotalSmpFrame', 5): 'u32',  # sdShotGetTotalSmpFrame(SDSHOT, ..., Uint32 *)
    ('sdSndMemGetBankStat', 6): 's32',     # (..., Sint32 *, Sint32 *)
    ('sdSndMemGetBankStat', 7): 's32',
    ('sdDrvGetExecuteCounter', 4): 'u32',  # (Uint32 *)
    ('sdMemBlkGetStat', 4): 'SdsMemblk',   # sdMemBlkGetStat(SDMEMBLK, SDE_MEMBLK_STAT *) (enum: 4 bytes)
    ('sdMemBlkGetStat', 5): 's32',
    ('sdMemBlkDestroy', 4): 'SdsMemblk',
    ('sdMultiUnitDownload', 4): 'SdsMemblk',
    ('sdMemBlkCreate', 4): 'SdsMemblk *',  # sdMemBlkCreate(SDMEMBLK *handle)
    ('syRtcGetDate', 4): 'SysRtcDate',
    ('syRtcCountToDate', 5): 'SysRtcDate',
    ('buMakeBackupFileImage', 5): 'BusBackupFileHeader',
    ('buAnalyzeBackupFileImage', 4): 'BusBackupFileHeader',
    ('syFbrSetSp', 4): 'SysFbrInfo',
    ('syG2DmaIsBusy', 5): 's32',           # (SYG2DMA, Bool *); Bool = Sint32 (sg_xpt.h)
}


def api_table():
    """name -> {register: (pointee, note)}"""
    out = {}
    for name, regs in NINJA.items():
        for r, t in regs.items():
            out.setdefault(name, {})[r] = (t, 'API Ninja: %s(%s *) en r%d' % (name, t, r))
    for t, names in HANDLES.items():
        for name in names.split():
            out.setdefault(name, {})[4] = (t, 'poignee %s de la famille de %s (r4; sdk.h)' % (t, name))
    for (name, r), t in OTHERS.items():
        out.setdefault(name, {})[r] = (t, 'API: %s, parametre r%d %s *' % (name, r, t))
    return out


# ------------------------------------------------------------------------------- 2. decorated names
_SCAL = {'v': 'void', 'c': 'char', 'Uc': 'u8', 'Sc': 's8', 's': 's16', 'Us': 'u16', 'i': 'int', 'Ui': 'u32',
         'l': 'int', 'Ul': 'u32', 'f': 'f32', 'd': 'f64', 'b': 'u8', 'Si': 'int', 'Sl': 'int', 'Ss': 's16'}


class _Bad(Exception):
    pass


def _parse_type(s, i, prev):
    """Parse one cfront type at s[i:]; return (type, next index). type: ('scalar', name) /
    ('class', name) / ('ptr', type) / ('fn',) ; prev: list of the parameters already parsed."""
    ptr = 0
    uns = ''
    while i < len(s):
        ch = s[i]
        if ch in 'PR':
            ptr += 1
            i += 1
        elif ch in 'CV':
            i += 1
        elif ch in 'US':
            uns = ch
            i += 1
        else:
            break
    if i >= len(s):
        raise _Bad()
    ch = s[i]
    if ch.isdigit():
        m = re.match(r'\d+', s[i:])
        n = int(m.group(0))
        j = i + len(m.group(0))
        name = s[j:j + n]
        if len(name) != n or not re.fullmatch(r'[A-Za-z_]\w*', name):
            raise _Bad()
        t = ('class', name)
        i = j + n
    elif ch == 'F':
        # function type: F<params>_<ret>
        i += 1
        sub = []
        while i < len(s) and s[i] != '_':
            t1, i = _parse_type(s, i, sub)
            sub.append(t1)
        if i >= len(s):
            raise _Bad()
        _r, i = _parse_type(s, i + 1, sub)
        t = ('fn',)
    elif ch == 'T' and not uns:
        m = re.match(r'T(\d)', s[i:])
        if not m:
            raise _Bad()
        k = int(m.group(1))
        if not 1 <= k <= len(prev):
            raise _Bad()
        t = prev[k - 1]
        i += 2
    elif ch == 'A':
        raise _Bad()
    else:
        key = uns + ch
        if key not in _SCAL:
            raise _Bad()
        t = ('scalar', _SCAL[key])
        i += 1
    for _ in range(ptr):
        t = ('ptr', t)
    return t, i


def demangle(name):
    """Decorated name -> (class or None, [parameter types]) or None. Parameter types as parsed by
    _parse_type (the leading `_` of the SHC external names is ignored)."""
    for m in re.finditer(r'__', name):
        k = m.start()
        if k == 0 or (k == 1 and name[0] == '_'):
            continue
        rest = name[k + 2:]
        cls = None
        i = 0
        mm = re.match(r'(\d+)', rest)
        if mm:
            n = int(mm.group(1))
            j = len(mm.group(1))
            cls = rest[j:j + n]
            if len(cls) != n or not re.fullmatch(r'[A-Za-z_]\w*', cls):
                continue
            i = j + n
        if i < len(rest) and rest[i] == 'C':
            i += 1
        if i >= len(rest) or rest[i] != 'F':
            continue
        i += 1
        params = []
        try:
            while i < len(rest):
                if rest[i] == 'e':
                    raise _Bad()           # variadic: out of scope (docs/45 P2.2)
                t, i = _parse_type(rest, i, params)
                params.append(t)
        except _Bad:
            continue
        if params == [('scalar', 'void')]:
            params = []
        return cls, params
    return None


def _ctype(t):
    """Parsed type -> C type of the vocabulary of symbols/types (or None if not expressible)."""
    if t[0] == 'scalar':
        return t[1]
    if t[0] == 'class':
        return t[1]
    if t[0] == 'ptr':
        inner = _ctype(t[1])
        if inner is None:
            return None
        return inner + (' *' if not inner.endswith('*') else '*')
    return None


def mangled_seeds(name):
    """{register: (pointee, note)} of the pointer parameters (r4..r7) declared by a decorated name.
    A method of a class gets `this` (Class *) in r4 (static member functions cannot be told apart
    by the name: rule (c) checks the accesses through r4)."""
    d = demangle(name)
    if d is None:
        return {}
    cls, params = d
    ints = []
    if cls is not None:
        ints.append(('ptr', ('class', cls)))
    for t in params:
        if t == ('scalar', 'f32') or t == ('scalar', 'f64'):
            continue
        ints.append(t)
    out = {}
    for j, t in enumerate(ints[:4]):
        if t[0] != 'ptr':
            continue
        inner = t[1]
        if inner[0] == 'fn' or inner == ('scalar', 'void'):
            continue
        ct = _ctype(inner)
        if ct is None:
            continue
        if ct == 'char':
            ct = 'char'
        out[4 + j] = (ct, 'nom decore %s: parametre r%d %s *' % (name, 4 + j, ct))
    return out
