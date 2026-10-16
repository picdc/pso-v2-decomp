#!/usr/bin/env python3
"""Read u32 values from a PSO DC RAM dump (base 0x8C000000).
Usage: peek.py [--dump FILE] ADDR [ADDR...]   (ADDR may be ADDR:N for N words)"""
import struct, sys
args = sys.argv[1:]
dump = "dumps/pso-ram.bin"
if args[:1] == ["--dump"]:
    dump, args = args[1], args[2:]
d = open(dump, "rb").read()
for a in args:
    a, _, n = a.partition(":")
    addr = int(a, 16)
    vals = struct.unpack_from(f"<{int(n or 1)}I", d, addr - 0x8C000000)
    print(f"{addr:08X}: " + " ".join(f"{v:08X}" for v in vals))
