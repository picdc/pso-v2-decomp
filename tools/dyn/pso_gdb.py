"""GDB commands for dynamic analysis of PSO Ver.2 under Flycast (docs/51-flycast-scenarios.md).

Load inside gdb (SH-4 architecture, Flycast GDB server on port 3263):

    gdb -q -x tools/dyn/flycast.gdb

Commands (outputs in build/dyn/, never versioned):

    pso-snapshot NAME          RAM dump (8C000000-8D000000) + live object tree + key globals
    pso-objects                print the live object tree (no file written)
    pso-trace FILE SECONDS [MAXHITS]
                               breakpoints on the addresses of FILE (one hex address per line,
                               '#' comments allowed); each hit logs pc, pr, r4-r7 and the class
                               of r4 when it points to a TObject, then the target continues.
                               A breakpoint is removed after MAXHITS hits (default 20) so that
                               hot functions do not slow the game down. Log: build/dyn/trace-*.csv
    pso-watch ADDR [LEN]       hardware watchpoint (writes) on ADDR, logs pc/pr of each writer
                               (if the Flycast GDB server supports Z2; see docs/51)

Class names come from symbols/class-hierarchy.csv (vtable -> class); function names from
symbols/functions.csv. Nothing here writes to symbols/: facts are reviewed, then versioned with
provenance `dynamic` by the main agent.
"""
import csv
import datetime
import os
import signal
import struct
import threading
import time

import gdb

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "build", "dyn")
RAM_BASE, RAM_END = 0x8C000000, 0x8D000000
MAIN_TASK = 0x8C45C9C8          # static TMainTask (symbols/globals.csv), root of the object tree
TOBJ_PREV, TOBJ_NEXT, TOBJ_UP, TOBJ_DOWN, TOBJ_VT = 0x08, 0x0C, 0x10, 0x14, 0x18
GLOBALS = [                      # (address, name, size) printed with each snapshot
    (0x8C42D600, "game_mode", 4), (0x8C45C904, "current_floor", 4),
    (0x8C45C908, "current_map_variation", 4), (0x8C478374, "num_players", 4),
    (0x8C428D48, "local_slot", 4), (0x8C42C7E4, "lobby_state", 4),
    (0x8C42D820, "battle_mode", 4), (0x8C4E5C90, "bgm_playing", 4),
]


def _csv(name):
    p = os.path.join(ROOT, "symbols", name)
    with open(p) as f:
        return list(csv.DictReader(f))


def _classes():
    out = {}
    for r in _csv("class-hierarchy.csv"):
        vt = r.get("vtable") or r.get("address")
        if vt:
            out[int(vt, 16)] = r.get("class") or ""
    return out


def _functions():
    return {int(r["address"], 16): r["name"] for r in _csv("functions.csv")}


def _mem():
    return gdb.selected_inferior()


def rd(addr, n):
    return bytes(_mem().read_memory(addr, n))


def u32(addr):
    return struct.unpack("<I", rd(addr, 4))[0]


def cstr(addr, n=48):
    if not RAM_BASE <= addr < RAM_END:
        return ""
    try:
        b = rd(addr, n)
    except gdb.MemoryError:
        return ""
    b = b.split(b"\0")[0]
    return b.decode("ascii", "replace") if all(32 <= c < 127 for c in b) else ""


def is_obj(addr, classes):
    """True when addr looks like a TObject: in RAM, aligned, known vtable or printable m_name."""
    if not (RAM_BASE <= addr < RAM_END and addr % 4 == 0):
        return False
    try:
        vt = u32(addr + TOBJ_VT)
    except gdb.MemoryError:
        return False
    return vt in classes or bool(cstr(u32(addr)))


def walk(root, classes, limit=20000):
    """Depth-first walk of the down/next links from root -> [(addr, depth, vtable, class, m_name)]."""
    out, seen, stack = [], set(), [(root, 0)]
    while stack and len(out) < limit:
        a, d = stack.pop()
        while a and a not in seen and RAM_BASE <= a < RAM_END:
            seen.add(a)
            vt = u32(a + TOBJ_VT)
            out.append((a, d, vt, classes.get(vt, ""), cstr(u32(a))))
            down = u32(a + TOBJ_DOWN)
            if down:
                stack.append((down, d + 1))
            a = u32(a + TOBJ_NEXT)
    return out


def _stamp():
    return datetime.datetime.now().strftime("%Y%m%d-%H%M%S")


class Snapshot(gdb.Command):
    """pso-snapshot NAME: RAM dump + object tree + globals in build/dyn/NAME-<time>.*"""

    def __init__(self):
        super().__init__("pso-snapshot", gdb.COMMAND_USER)

    def invoke(self, arg, from_tty):
        name = (arg.strip() or "snap") + "-" + _stamp()
        os.makedirs(OUT, exist_ok=True)
        gdb.execute(f"dump binary memory {OUT}/{name}.bin {RAM_BASE:#x} {RAM_END:#x}")
        classes = _classes()
        objs = walk(MAIN_TASK, classes)
        with open(f"{OUT}/{name}.objects.csv", "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["address", "depth", "vtable", "class", "m_name"])
            for a, d, vt, c, n in objs:
                w.writerow([f"{a:08X}", d, f"{vt:08X}", c, n])
        with open(f"{OUT}/{name}.globals.txt", "w") as f:
            for a, g, n in GLOBALS:
                f.write(f"{g:24} {a:08X} = {rd(a, n).hex()}\n")
        anon = sorted({(vt, n) for _a, _d, vt, c, n in objs if not c})
        print(f"{name}: {len(objs)} objects, {len(anon)} vtables without class name -> {OUT}/")
        for vt, n in anon[:40]:
            print(f"  vt{vt:08X}  m_name={n!r}")


class Objects(gdb.Command):
    """pso-objects: print the live object tree."""

    def __init__(self):
        super().__init__("pso-objects", gdb.COMMAND_USER)

    def invoke(self, arg, from_tty):
        for a, d, vt, c, n in walk(MAIN_TASK, _classes()):
            print(f"{'  ' * d}{a:08X} vt{vt:08X} {c or '?'} {n!r}")


class TraceBreakpoint(gdb.Breakpoint):
    def __init__(self, addr, tracer):
        super().__init__(f"*{addr:#x}", internal=True)
        self.addr, self.tracer, self.hits = addr, tracer, 0

    def stop(self):
        t = self.tracer
        self.hits += 1
        regs = [int(gdb.parse_and_eval(f"$r{i}")) & 0xFFFFFFFF for i in range(4, 8)]
        pr = int(gdb.parse_and_eval("$pr")) & 0xFFFFFFFF
        cls = ""
        if is_obj(regs[0], t.classes):
            vt = u32(regs[0] + TOBJ_VT)
            cls = t.classes.get(vt) or f"vt{vt:08X}"
        t.w.writerow([f"{time.time() - t.t0:.3f}", f"{self.addr:08X}", t.names.get(self.addr, ""),
                      f"{pr:08X}", t.caller(pr)] + [f"{r:08X}" for r in regs] + [cls])
        if self.hits >= t.maxhits:
            t.done.append(self)
            return True                   # stop once: the command deletes it, then continues
        return False                      # log and continue


class Tracer:
    def __init__(self, addrs, maxhits, label):
        self.classes, self.names, self.maxhits = _classes(), _functions(), maxhits
        self.starts = sorted(self.names)
        os.makedirs(OUT, exist_ok=True)
        self.path = f"{OUT}/trace-{label}-{_stamp()}.csv"
        self.f = open(self.path, "w", newline="")
        self.w = csv.writer(self.f)
        self.w.writerow(["t", "function", "name", "pr", "caller", "r4", "r5", "r6", "r7", "r4_class"])
        self.t0, self.done = time.time(), []
        self.bps = [TraceBreakpoint(a, self) for a in addrs]

    def caller(self, pr):
        import bisect
        i = bisect.bisect_right(self.starts, pr) - 1
        return self.names.get(self.starts[i], "") if i >= 0 else ""

    def close(self):
        for b in self.bps:
            if b.is_valid():
                b.delete()
        self.f.close()


class Trace(gdb.Command):
    """pso-trace FILE SECONDS [MAXHITS]: log calls of the listed functions while the game runs."""

    def __init__(self):
        super().__init__("pso-trace", gdb.COMMAND_USER)

    def invoke(self, arg, from_tty):
        a = arg.split()
        path, secs = a[0], float(a[1])
        maxhits = int(a[2]) if len(a) > 2 else 20
        addrs = []
        for line in open(path):
            line = line.split("#")[0].strip()
            if line:
                addrs.append(int(line.split(",")[0], 16))
        t = Tracer(addrs, maxhits, os.path.splitext(os.path.basename(path))[0])
        print(f"{len(addrs)} breakpoints; tracing {secs:.0f} s -> {t.path}")
        end = time.time() + secs
        # SIGINT after SECONDS, like Ctrl-C: gdb interrupts the remote target and 'continue' returns.
        timer = threading.Timer(secs, lambda: os.kill(os.getpid(), signal.SIGINT))
        timer.start()
        try:
            while time.time() < end and any(b.is_valid() for b in t.bps):
                gdb.execute("continue", to_string=True)   # returns when the target stops
                for b in t.done:
                    if b.is_valid():
                        b.delete()
                t.done.clear()
        except KeyboardInterrupt:
            pass
        finally:
            timer.cancel()
            t.close()
            print(f"done: {t.path}")


class Watch(gdb.Command):
    """pso-watch ADDR [LEN]: log the writers of a field (hardware watchpoint)."""

    def __init__(self):
        super().__init__("pso-watch", gdb.COMMAND_USER)

    def invoke(self, arg, from_tty):
        a = arg.split()
        addr, n = int(a[0], 16), int(a[1]) if len(a) > 1 else 4
        typ = {1: "char", 2: "short"}.get(n, "int")
        gdb.execute(f"watch *({typ} *){addr:#x}")
        print("watchpoint set; each stop prints pc/pr (continue with 'c')")


if hasattr(gdb, "execute"):    # inside gdb (tools/dyn/objects.py imports this offline)
    Snapshot()
    Objects()
    Trace()
    Watch()
