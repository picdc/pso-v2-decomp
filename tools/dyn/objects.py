#!/usr/bin/env python3
"""Live object tree of a RAM dump (offline twin of `pso-objects`, docs/51-flycast-scenarios.md).

  python3 tools/dyn/objects.py DUMP.bin              # tree, then vtables without class name
  python3 tools/dyn/objects.py --anon DUMP.bin ...   # only the anonymous vtables, over many dumps
"""
import sys
import types
from collections import Counter
from pathlib import Path

sys.modules.setdefault("gdb", types.SimpleNamespace(Command=object, Breakpoint=object,
                                                     MemoryError=Exception, COMMAND_USER=0))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pso_gdb  # noqa: E402


def load(path):
    data = Path(path).read_bytes()
    pso_gdb.rd = lambda a, n: data[a - pso_gdb.RAM_BASE:a - pso_gdb.RAM_BASE + n]


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    classes = pso_gdb._classes()
    anon = Counter()
    for p in args:
        load(p)
        objs = pso_gdb.walk(pso_gdb.MAIN_TASK, classes)
        if "--anon" not in sys.argv:
            for a, d, vt, c, n in objs:
                print(f"{'  ' * d}{a:08X} vt{vt:08X} {c or '?'} {n!r}")
        for _a, _d, vt, c, n in objs:
            if not c:
                anon[(vt, n)] += 1
        print(f"# {p}: {len(objs)} objects", file=sys.stderr)
    print("\n# vtables without class name (count, m_name):")
    for (vt, n), k in sorted(anon.items()):
        print(f"vt{vt:08X}\t{k}\t{n}")


if __name__ == "__main__":
    main()
