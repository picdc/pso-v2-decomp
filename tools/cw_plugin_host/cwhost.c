/* cwhost.exe - command line of the plug-in host (pso-v2-decomp, docs/50-toolchain-search.md).
 * usage: cwhost.exe [-v] -dll "MW C-C++ SH.dll" -o out.o source.c|.cpp
 * Preference panels: file named by CWHOST_PANELS (written by cwplug.py). */
#include <stdio.h>
#include <string.h>
__declspec(dllimport) int __cdecl host_compile(const char *dll, const char *src, const char *out, int verbose);
int main(int argc, char **argv)
{
    const char *dll = 0, *out = 0, *src = 0;
    int v = 0;
    for (int i = 1; i < argc; i++) {
        if (!strcmp(argv[i], "-v")) v = 1;
        else if (!strcmp(argv[i], "-dll") && i + 1 < argc) dll = argv[++i];
        else if (!strcmp(argv[i], "-o") && i + 1 < argc) out = argv[++i];
        else src = argv[i];
    }
    if (!dll || !out || !src) { fprintf(stderr, "usage: cwhost [-v] -dll PLUGIN.dll -o OUT.o SOURCE\n"); return 2; }
    return host_compile(dll, src, out, v);
}
