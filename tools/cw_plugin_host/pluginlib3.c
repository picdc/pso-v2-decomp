/*
 * pluginlib3.c - minimal CodeWarrior plug-in host for the Dreamcast SH compiler plug-in
 * ("MW C-C++ SH.dll", CodeWarrior for Dreamcast R1 ... R3, 1999-2000).
 *
 * pso-v2-decomp, phase 11 (docs/50-toolchain-search.md). Written for this project from the
 * CodeWarrior IDE plug-in API as documented in "CodeWarrior IDE 5.1 SDK API Reference"
 * (NXP SDKAPIRM.pdf, prototypes, request and error codes) and the API names the plug-in
 * imports; the Win32 structure layouts (CWFileSpec = char[MAX_PATH], 2-byte packing,
 * Mac-style handles for the COS_* routines) follow the public mwccwrap project
 * (github.com/jype0/mwccwrap, MIT), which was used as a reference only.
 *
 * The plug-in imports 59 routines from "PluginLib3.dll": this DLL provides them, plus
 * host_compile(), called by cwhost.exe. Only what a single-file compilation needs is
 * implemented: one source file, includes searched next to the source (and next to the
 * including file), five preference panels given as raw blobs (file named by the
 * environment variable CWHOST_PANELS, lines "panel name=hex bytes"), object written by
 * CWStoreObjectData. Build: see Makefile (llvm-mingw, i686). Run under wibo.
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <ctype.h>
#include <windows.h>

typedef int CWResult;
typedef unsigned char Boolean;
typedef struct CWHost *CWPluginContext;
#define CB __declspec(dllexport) CWResult __stdcall

enum { cwNoErr = 0, cwErrRequestFailed = 2, cwErrInvalidParameter = 3, cwErrOutOfMemory = 7,
       cwErrFileNotFound = 8 };
enum { reqInitialize = -2, reqTerminate = -1, reqCompile = 0 };

#pragma pack(push, 2)
typedef struct { char path[MAX_PATH]; } CWFileSpec;
typedef struct { CWFileSpec sourcefile; int linenumber; short tokenoffset, tokenlength;
                 int selectionoffset, selectionlength; } CWMessageRef;
typedef struct {
    Boolean fullsearch; char dependencyType; int isdependentoffile; Boolean suppressload;
    Boolean padding; const char *filedata; int filedatalength; short filedatatype; short fileID;
    CWFileSpec filespec; Boolean alreadyincluded; Boolean recordbrowseinfo;
} CWFileInfo;
typedef struct { Boolean b[7]; int r1, r2; } CWBrowseOptions;
typedef struct MemHandle { void *data; int size; } MemHandle, *CWMemHandle;
typedef struct {
    CWMemHandle objectdata, browsedata; int reserved1, codesize, udatasize, idatasize,
    compiledlines; Boolean interfaceChanged; int reserved2; void *compilecontext;
    void *dependencies; short dependencyCount; CWFileSpec *objectfile;
} CWObjectData;
typedef struct {
    short outputType; CWFileSpec outfile, symfile, runfile; short linkType; Boolean canRun,
    canDebug; unsigned targetCPU, targetOS;
} CWTargetInfo;
#pragma pack(pop)

/* Mac-style handle: first field is the master pointer (the plug-in dereferences it). */
typedef struct { char *addr; struct { void *addr; unsigned used, size; } hand; } Handle;

struct CWHost {
    int request;
    char source[MAX_PATH];
    char *text; int textlen;
    char output[MAX_PATH];
    void *obj; int objlen;
    char included[256][MAX_PATH]; int nincluded;
    char fileids[256][MAX_PATH]; int nfileids;
    int errors, verbose;
};
static struct CWHost H;

#define LOG(...) do { if (H.verbose) { fprintf(stderr, "[cwhost] " __VA_ARGS__); fputc('\n', stderr); } } while (0)

/* Text as the IDE gives it: Mac line ends (\n -> \r, \r\n kept). */
static char *load_text(const char *path, int *len)
{
    FILE *f = fopen(path, "rb");
    if (!f) return NULL;
    fseek(f, 0, SEEK_END); long n = ftell(f); fseek(f, 0, SEEK_SET);
    char *b = malloc(n + 1);
    if (!b) { fclose(f); return NULL; }
    n = (long)fread(b, 1, n, f); fclose(f);
    int o = 0;
    for (long i = 0; i < n; i++) {
        if (b[i] == '\r') { b[o++] = '\r'; if (i + 1 < n && b[i + 1] == '\n') b[o++] = b[++i]; }
        else if (b[i] == '\n') b[o++] = '\r';
        else b[o++] = b[i];
    }
    b[o] = 0; *len = o;
    return b;
}

static void dirname_of(const char *p, char *out)
{
    strcpy(out, p);
    char *s = strrchr(out, '/'), *t = strrchr(out, '\\');
    if (t > s) s = t;
    if (s) s[1] = 0; else out[0] = 0;
}

static short file_id(const char *path)
{
    for (int i = 0; i < H.nfileids; i++) if (!strcmp(H.fileids[i], path)) return (short)(i + 1);
    if (H.nfileids < 256) strcpy(H.fileids[H.nfileids++], path);
    return (short)H.nfileids;
}

/* ---- requests, versions, project ---- */
CB CWGetPluginRequest(CWPluginContext c, int *r) { *r = H.request; return cwNoErr; }
CB CWDonePluginRequest(CWPluginContext c, CWResult r) { LOG("done request %d -> %d", H.request, r); return cwNoErr; }
CB CWGetAPIVersion(CWPluginContext c, int *v) { *v = 12; return cwNoErr; }
CB CWGetProjectFile(CWPluginContext c, CWFileSpec *s) { memset(s, 0, sizeof *s); return cwNoErr; }
CB CWGetProjectFileCount(CWPluginContext c, int *n) { *n = 1; return cwNoErr; }
CB CWGetMainFileNumber(CWPluginContext c, int *n) { *n = 0; return cwNoErr; }
CB CWGetMainFileID(CWPluginContext c, short *id) { *id = file_id(H.source); return cwNoErr; }
CB CWGetMainFileSpec(CWPluginContext c, CWFileSpec *s)
{
    /* The SH plug-ins choose C or C++ from the extension of the main file, but read the
     * name as a Mac FSSpec (Pascal string at offset 6), not as the Win32 path: ".c" (and
     * two other extensions) honour the "C/C++ Compiler" panel, anything else is C++. In the
     * IDE an absolute path makes byte 6 a large "length" that covers the extension. Here the
     * relative name is prefixed with "./" and five more slashes: byte 6 is '/' (47), the
     * name starts at byte 7, so names up to 40 characters are seen with their extension. */
    if (H.source[0] != '/' && strlen(H.source) < MAX_PATH - 8)
        snprintf(s->path, MAX_PATH, ".//////%s", H.source);
    else
        strcpy(s->path, H.source);
    return cwNoErr;
}
CB CWGetMainFileText(CWPluginContext c, const char **t, int *n)
{
    if (!H.text) return cwErrFileNotFound;
    *t = H.text; *n = H.textlen; return cwNoErr;
}
CB CWIsPrecompiling(CWPluginContext c, Boolean *b) { *b = 0; return cwNoErr; }
CB CWIsAutoPrecompiling(CWPluginContext c, Boolean *b) { *b = 0; return cwNoErr; }
CB CWIsPreprocessing(CWPluginContext c, Boolean *b) { *b = 0; return cwNoErr; }
CB CWIsGeneratingDebugInfo(CWPluginContext c, Boolean *b) { *b = 0; return cwNoErr; }
CB CWIsCachingPrecompiledHeaders(CWPluginContext c, Boolean *b) { *b = 0; return cwNoErr; }
CB CWGetBrowseOptions(CWPluginContext c, CWBrowseOptions *o) { memset(o, 0, sizeof *o); return cwNoErr; }
CB CWGetTargetInfo(CWPluginContext c, CWTargetInfo *t)
{
    memset(t, 0, sizeof *t); t->outputType = 1; strcpy(t->outfile.path, H.output);
    return cwNoErr;
}
CB CWCheckoutLicense(CWPluginContext c, const char *f, const char *v, int fl, void *r, int *cookie)
{
    LOG("license %s %s (not checked)", f ? f : "", v ? v : ""); if (cookie) *cookie = 1; return cwNoErr;
}
CB CWCheckinLicense(CWPluginContext c, int cookie) { return cwNoErr; }
CB CWUserBreak(CWPluginContext c) { return cwNoErr; }
CB CWShowStatus(CWPluginContext c, const char *a, const char *b) { return cwNoErr; }
CB CWDisplayLines(CWPluginContext c, int n) { return cwNoErr; }
CB CWSetModDate(CWPluginContext c, const CWFileSpec *s, void *t, Boolean g) { return cwNoErr; }
CB CWCachePrecompiledHeader(CWPluginContext c, const CWFileSpec *s, CWMemHandle h) { return cwNoErr; }
CB CWGetPrecompiledHeaderSpec(CWPluginContext c, CWFileSpec *s, const char *t) { return cwErrRequestFailed; }
CB CWCreateNewTextDocument(CWPluginContext c, const void *d) { return cwErrRequestFailed; }

CB CWReportMessage(CWPluginContext c, const CWMessageRef *m, const char *l1, const char *l2,
                   short level, int number)
{
    const char *k = level == 2 ? "error" : level == 1 ? "warning" : "info";
    if (level == 2) H.errors++;
    if (m) {
        unsigned ln = (unsigned)m->linenumber;
        if (!(ln & 0xFFFF) && (ln >> 16)) ln >>= 16;  /* line numbers arrive as 16.16 */
        fprintf(stderr, "%s:%u: %s: %s\n", m->sourcefile.path, ln, k, l1 ? l1 : "");
    } else fprintf(stderr, "%s: %s\n", k, l1 ? l1 : "");
    if (l2 && *l2) fprintf(stderr, "  %s\n", l2);
    return cwNoErr;
}

/* ---- memory handles ---- */
CB CWAllocMemHandle(CWPluginContext c, int size, Boolean temp, CWMemHandle *h)
{
    MemHandle *m = calloc(1, sizeof *m);
    if (!m) return cwErrOutOfMemory;
    m->data = calloc(1, size > 0 ? size : 1); m->size = size; *h = m; return cwNoErr;
}
CB CWFreeMemHandle(CWPluginContext c, CWMemHandle h) { if (h) { free(h->data); free(h); } return cwNoErr; }
CB CWLockMemHandle(CWPluginContext c, CWMemHandle h, Boolean hi, void **p) { *p = h->data; return cwNoErr; }
CB CWUnlockMemHandle(CWPluginContext c, CWMemHandle h) { return cwNoErr; }
CB CWSecretAttachHandle(CWPluginContext c, Handle *hd, CWMemHandle *h)
{
    MemHandle *m = calloc(1, sizeof *m);
    if (!m) return cwErrOutOfMemory;
    if (hd) { m->data = hd->addr; m->size = (int)hd->hand.used; }
    *h = m; return cwNoErr;
}

/* ---- preferences: raw panel blobs ---- */
CB CWSecretGetNamedPreferences(CWPluginContext c, const char *name, CWMemHandle *h)
{
    static unsigned char blob[4096];
    int n = 0;
    const char *pf = getenv("CWHOST_PANELS");
    FILE *f = pf ? fopen(pf, "r") : NULL;
    char line[9000];
    while (f && fgets(line, sizeof line, f)) {
        char *eq = strchr(line, '=');
        if (!eq) continue;
        *eq = 0;
        if (strcmp(line, name)) continue;
        for (char *p = eq + 1; isxdigit((unsigned char)p[0]) && isxdigit((unsigned char)p[1]) && n < 4096; p += 2) {
            unsigned v; sscanf(p, "%2x", &v); blob[n++] = (unsigned char)v;
        }
        break;
    }
    if (f) fclose(f);
    if (!n) { fprintf(stderr, "cwhost: no panel \"%s\" in CWHOST_PANELS, zeroed\n", name); n = 256; memset(blob, 0, n); }
    LOG("panel %s: %d bytes", name, n);
    CWResult r = CWAllocMemHandle(c, n, 0, h);
    if (r == cwNoErr) memcpy((*h)->data, blob, n);
    return r;
}

/* ---- files ---- */
static int try_include(const char *dir, const char *name, CWFileInfo *fi, Boolean suppress)
{
    char path[MAX_PATH];
    snprintf(path, sizeof path, "%s%s", dir, name);
    for (char *p = path; *p; p++) if (*p == '\\') *p = '/';
    FILE *f = fopen(path, "rb");
    if (!f) return 0;
    fclose(f);
    Boolean already = 0;
    for (int i = 0; i < H.nincluded; i++) if (!strcmp(H.included[i], path)) already = 1;
    if (!suppress) {
        int n; char *t = load_text(path, &n);
        if (!t) return 0;
        fi->filedata = t; fi->filedatalength = n;
        if (!already && H.nincluded < 256) strcpy(H.included[H.nincluded++], path);
    }
    fi->filedatatype = 1; fi->fileID = file_id(path);
    strcpy(fi->filespec.path, path);
    fi->alreadyincluded = already;
    LOG("include %s%s", path, already ? " (again)" : "");
    return 1;
}

CB CWFindAndLoadFile(CWPluginContext c, const char *filename, CWFileInfo *fi)
{
    char name[MAX_PATH], dir[MAX_PATH];
    snprintf(name, sizeof name, "%s", filename);   /* may alias fi */
    Boolean suppress = fi->suppressload;
    int dep = fi->isdependentoffile;
    memset(fi, 0, sizeof *fi);
    if (name[0] == '/' || (name[0] && name[1] == ':')) {
        if (try_include("", name, fi, suppress)) return cwNoErr;
    }
    if (dep > 0 && dep <= H.nfileids) {  /* next to the including file */
        dirname_of(H.fileids[dep - 1], dir);
        if (try_include(dir, name, fi, suppress)) return cwNoErr;
    }
    dirname_of(H.source, dir);
    if (try_include(dir, name, fi, suppress)) return cwNoErr;
    if (try_include("", name, fi, suppress)) return cwNoErr;
    fprintf(stderr, "cwhost: include not found: %s\n", name);
    return cwErrFileNotFound;
}

CB CWGetFileText(CWPluginContext c, const CWFileSpec *s, const char **t, int *n, short *type)
{
    char *b = load_text(s->path, n);
    if (!b) return cwErrFileNotFound;
    *t = b; if (type) *type = 1; return cwNoErr;
}
CB CWReleaseFileText(CWPluginContext c, const char *t)
{
    if (t && t != H.text) free((void *)t);
    return cwNoErr;
}

CB CWStoreObjectData(CWPluginContext c, int which, CWObjectData *o)
{
    if (!o || !o->objectdata) return cwErrInvalidParameter;
    int n = o->objectdata->size;
    if (n <= 0) n = o->codesize + o->udatasize + o->idatasize;
    free(H.obj);
    H.obj = malloc(n); H.objlen = n;
    memcpy(H.obj, o->objectdata->data, n);
    LOG("object stored: %d bytes", n);
    return cwNoErr;
}

/* ---- COS_* (cdecl): Mac Toolbox style handles, files, strings ---- */
__declspec(dllexport) void *__cdecl COS_NewHandle(int n)
{
    Handle *h = calloc(1, sizeof *h);
    unsigned cap = ((n > 0 ? n : 1) + 255) & ~255u;
    h->hand.addr = calloc(1, cap); h->hand.used = n; h->hand.size = cap; h->addr = h->hand.addr;
    return h;
}
__declspec(dllexport) void *__cdecl COS_NewOSHandle(int n) { return COS_NewHandle(n); }
__declspec(dllexport) void __cdecl COS_FreeHandle(Handle *h) { if (h) { free(h->hand.addr); free(h); } }
__declspec(dllexport) int __cdecl COS_ResizeHandle(Handle *h, int n)
{
    unsigned cap = ((n > 0 ? n : 1) + 255) & ~255u;
    void *p = realloc(h->hand.addr, cap);
    if (!p) return 0;
    if (cap > h->hand.size) memset((char *)p + h->hand.size, 0, cap - h->hand.size);
    h->hand.addr = p; h->hand.used = n; h->hand.size = cap; h->addr = p;
    return 1;
}
__declspec(dllexport) void *__cdecl COS_LockHandle(Handle *h) { h->addr = h->hand.addr; return h->addr; }
__declspec(dllexport) void *__cdecl COS_LockHandleHi(Handle *h) { h->addr = h->hand.addr; return h->addr; }
__declspec(dllexport) void __cdecl COS_UnlockHandle(Handle *h) {}
__declspec(dllexport) unsigned __cdecl COS_GetTicks(void) { return GetTickCount() * 60 / 1000; }
__declspec(dllexport) Boolean __cdecl COS_IsMultiByte(const char *t, const char *p) { return 0; }
__declspec(dllexport) void __cdecl COS_GetString(char *buf, short list, short index)
{
    /* message strings live in the plug-in's Mac resources: not decoded here */
    snprintf(buf, 256, "[message %d:%d]", list, index);
}

static FILE *files[64];
__declspec(dllexport) short __cdecl COS_FileNew(const CWFileSpec *s, short *ref, int creator, int type)
{
    for (int i = 1; i < 64; i++) if (!files[i]) {
        files[i] = fopen(s->path, "w+b"); if (!files[i]) return -43; *ref = (short)i; return 0;
    }
    return -42;
}
__declspec(dllexport) short __cdecl COS_FileOpen(const CWFileSpec *s, short *ref)
{
    for (int i = 1; i < 64; i++) if (!files[i]) {
        files[i] = fopen(s->path, "r+b"); if (!files[i]) files[i] = fopen(s->path, "rb");
        if (!files[i]) return -43; *ref = (short)i; return 0;
    }
    return -42;
}
__declspec(dllexport) short __cdecl COS_FileGetType(const CWFileSpec *s, int *type) { *type = 0x54455854; return 0; }
__declspec(dllexport) short __cdecl COS_FileGetSize(short r, int *n)
{
    long p = ftell(files[r]); fseek(files[r], 0, SEEK_END); *n = (int)ftell(files[r]); fseek(files[r], p, SEEK_SET); return 0;
}
__declspec(dllexport) short __cdecl COS_FileRead(short r, void *b, int n) { return fread(b, 1, n, files[r]) == (size_t)n ? 0 : -39; }
__declspec(dllexport) short __cdecl COS_FileWrite(short r, const void *b, int n) { return fwrite(b, 1, n, files[r]) == (size_t)n ? 0 : -36; }
__declspec(dllexport) short __cdecl COS_FileGetPos(short r, int *p) { *p = (int)ftell(files[r]); return 0; }
__declspec(dllexport) short __cdecl COS_FileSetPos(short r, int p) { return fseek(files[r], p, SEEK_SET) ? -40 : 0; }
__declspec(dllexport) short __cdecl COS_FileClose(short r) { if (files[r]) fclose(files[r]); files[r] = NULL; return 0; }
__declspec(dllexport) void __cdecl COS_FileSetFSSpec(CWFileSpec *s, const unsigned char *pstr)
{
    int n = pstr ? pstr[0] : 0; memcpy(s->path, pstr + 1, n); s->path[n] = 0;
}
__declspec(dllexport) void __cdecl COS_FileGetFSSpecInfo(const CWFileSpec *s, short *vol, int *dir, unsigned char *name)
{
    const char *b = strrchr(s->path, '/'); b = b ? b + 1 : s->path;
    if (vol) *vol = 0;
    if (dir) *dir = 0;
    if (name) { int n = (int)strlen(b); if (n > 255) n = 255; name[0] = (unsigned char)n; memcpy(name + 1, b, n); }
}
__declspec(dllexport) void __cdecl COS_FileGetPathName(char *buf, const CWFileSpec *s, int *mod)
{
    strcpy(buf, s->path); if (mod) *mod = 0;
}

/* ---- driver ---- */
typedef short(__stdcall *PluginMain)(CWPluginContext);

__declspec(dllexport) int __cdecl host_compile(const char *dll, const char *src, const char *out, int verbose)
{
    H.verbose = verbose;
    HMODULE m = LoadLibraryA(dll);
    if (!m) { fprintf(stderr, "cwhost: cannot load %s\n", dll); return 2; }
    PluginMain pmain = (PluginMain)GetProcAddress(m, "main");
    if (!pmain) { fprintf(stderr, "cwhost: no 'main' in %s\n", dll); return 2; }
    snprintf(H.source, MAX_PATH, "%s", src);
    snprintf(H.output, MAX_PATH, "%s", out);
    H.text = load_text(src, &H.textlen);
    if (!H.text) { fprintf(stderr, "cwhost: cannot read %s\n", src); return 2; }
    file_id(H.source);
    H.request = reqInitialize; short r0 = pmain(&H);
    H.request = reqCompile; short r1 = pmain(&H);
    H.request = reqTerminate; pmain(&H);
    LOG("initialize %d, compile %d, errors %d", r0, r1, H.errors);
    if (r1 || H.errors || !H.obj) { fprintf(stderr, "cwhost: compilation failed (%d, %d errors)\n", r1, H.errors); return 1; }
    FILE *f = fopen(out, "wb");
    if (!f || fwrite(H.obj, 1, H.objlen, f) != (size_t)H.objlen) { fprintf(stderr, "cwhost: cannot write %s\n", out); return 2; }
    fclose(f);
    return 0;
}
