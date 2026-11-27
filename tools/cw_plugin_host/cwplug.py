#!/usr/bin/env python3
"""mwshc-compatible front end for the CodeWarrior for Dreamcast IDE compiler plug-ins.

The IDE plug-in `MW C-C++ SH.dll` (R1 1999-04, R1-FC4 1999-06, R2_FC4 2000-03, R3 2000-06-02,
docs/50-toolchain-search.md) is a complete compiler, but it only runs inside a CodeWarrior
plug-in host. This script accepts the subset of mwshc options used by tools/mw_compare.py,
turns them into the five preference panels the plug-in asks for (raw blobs, see PANELS), and
runs the host (cwhost.exe + PluginLib3.dll, built from tools/cw_plugin_host/, under wibo).

The panel blobs are the bytes mwshc.exe 2.4 itself hands to its built-in compiler: they were
read from the driver's panel table ("C/C++ Compiler" at 0x4E4B28 in the build of March 21,
0x4E5B28 in the build of May 12; same layout and versions in both) while mwshc waited on its
input, for each option below. Check: the R2_FC4 plug-in (PE date 2000-03-28) driven with these
panels gives the same code as mwshc of March 21 (same disassembly; same result for every function
of the proof suite and of the experimental sources, docs/50 section 6.4).

Environment:
  MWSHC_PLUGIN   path of the plug-in DLL ("MW C-C++ SH.dll"), required
  CW_HOST_DIR    directory of cwhost.exe and PluginLib3.dll (default build/cw_plugin_host)
  WIBO           wibo binary (default tools/external/wibo/wibo)
  CWPLUG_SET     experiments: "panel:offset=value;..." patches panel bytes after the options
                 (e.g. "SH CodeGen:6=0"; offsets and values in hex or decimal)
Usage: cwplug.py [mwshc options] -o out.o source.c|.cpp   (also: -version)
"""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

# Defaults read from mwshc 2.4 with "-proc SH4 -endian little -mw_fp hardware -Cpp_exceptions off"
PANELS = {
    "C/C++ Compiler": "0c00000000000000000000000000000000000000000000000000000000000000"
                      "000000000000000000000001000000000100000100000000010000000000",
    "C/C++ Warnings": "0400000000000000000000000000",
    "SH Global Optimizer": "010002010000000000000000",
    "SH CodeGen": "02000401000001000000000000000000000000000000000000000000",
    "SH Project": "0100010000000000000000000000000000000000000000000000000000000000000000000100",
}
# byte offsets (layout of the "C/C++ Compiler" panel, version 12)
CPLUSPLUS, EXCEPTIONS, RTTI, AUTOINLINE = 0x02, 0x2C, 0x30, 0x33
OPTLEVEL = 0x02  # "SH Global Optimizer"


def main(argv):
    panels = {k: bytearray.fromhex(v) for k, v in PANELS.items()}
    out = src = None
    i = 0
    known_fixed = {("-proc", "SH4"), ("-endian", "little"), ("-mw_fp", "hardware"),
                   ("-Cpp_exceptions", "off")}
    while i < len(argv):
        a = argv[i]
        nxt = argv[i + 1] if i + 1 < len(argv) else None
        if a == "-version":
            print("cwplug: CodeWarrior IDE compiler plug-in", os.environ.get("MWSHC_PLUGIN"))
            return 0
        if (a, nxt) in known_fixed:
            i += 2; continue
        if a == "-o":
            out = nxt; i += 2; continue
        if a == "-lang":
            panels["C/C++ Compiler"][CPLUSPLUS] = 1 if nxt in ("c++", "cplus", "cplusplus") else 0
            i += 2; continue
        if a == "-cw_inline" and nxt == "noauto":
            panels["C/C++ Compiler"][AUTOINLINE] = 0; i += 2; continue
        if a == "-RTTI":
            panels["C/C++ Compiler"][RTTI] = 1 if nxt == "on" else 0; i += 2; continue
        if a.startswith("-O") and a[2:].isdigit():
            panels["SH Global Optimizer"][OPTLEVEL] = int(a[2:]); i += 1; continue
        if a.startswith("-"):
            print(f"cwplug: unsupported option {a}", file=sys.stderr)
            return 2
        src = a; i += 1
    if not (out and src):
        print(__doc__, file=sys.stderr)
        return 2
    if src.endswith((".cpp", ".cc")):
        panels["C/C++ Compiler"][CPLUSPLUS] = 1
    for item in filter(None, os.environ.get("CWPLUG_SET", "").split(";")):
        name, _, rest = item.rpartition(":")
        off, _, val = rest.partition("=")
        panels[name][int(off, 0)] = int(val, 0)
    dll = os.environ.get("MWSHC_PLUGIN")
    if not dll or not Path(dll).is_file():
        print(f"cwplug: MWSHC_PLUGIN not set or missing: {dll}", file=sys.stderr)
        return 2
    host = Path(os.environ.get("CW_HOST_DIR", ROOT / "build" / "cw_plugin_host")).resolve()
    wibo = Path(os.environ.get("WIBO", ROOT / "tools" / "external" / "wibo" / "wibo")).resolve()
    exe = host / "cwhost.exe"
    if not exe.is_file():
        print(f"cwplug: host not built: {exe} (make -C tools/cw_plugin_host)", file=sys.stderr)
        return 2
    with tempfile.NamedTemporaryFile("w", suffix=".panels", delete=False) as f:
        for k, v in panels.items():
            f.write(f"{k}={v.hex()}\n")
        pf = f.name
    try:
        env = dict(os.environ, CWHOST_PANELS=pf)
        r = subprocess.run(["timeout", "120", str(wibo), str(exe), "-dll", str(Path(dll).resolve()),
                            "-o", out, src], env=env, capture_output=True, text=True)
    finally:
        os.unlink(pf)
    sys.stdout.write(r.stdout)
    sys.stderr.write(r.stderr)
    if r.returncode == 0 and not Path(out).is_file():
        return 1
    return r.returncode


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
