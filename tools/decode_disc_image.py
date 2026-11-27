#!/usr/bin/env python3
"""Build a pristine image of PSO Ver.2 DC USA (2OEF) from the disc, and compare it
with the RAM-dump baserom (docs/15-disc-image.md, symbols/image-sources.md).

Disc layout (data track of the Enhancement Pack CDI, ISO9660 with LBA offset):
  IP.BIN           sectors 0..15 of the track, loaded at 0x8C008000
  1ST_READ.BIN     loader (run at 0x8C010000), reads the three files below
  DP_ADDRESS.JPN   the game executable, encrypted
  KATSUO.SEA       fixup index table   (pointers based at 0x8C008400)
  IWASHI.SEA       fixup value table   (pointers based at 0x8C004000)
  2_DP.BIN         Dream Passport 2 (web browser), not part of the game

Encryption (newserv, src/DCSerialNumbers.cc):
  * original Sega scheme: PR2 stream cipher + PRS compression, with fixups from
    KATSUO/IWASHI applied to the compressed stream (decrypt_dp_address_jpn).
    Not reimplemented here: delegated to newserv (--newserv) when needed.
  * Ives' Enhancement Pack scheme ("simple"): the uncompressed executable is
    XORed with a 32-bit key; the key is the most frequent little-endian word
    (crypt_dp_address_jpn_simple). Reimplemented below (a few lines).

The decoded executable is placed at 0x8C010000. The output image has the same
extent as build/baserom.bin (0x8C000000..0x8C5DDC20): IP.BIN at 0x8C008000,
KATSUO.SEA at 0x8C008400 (where the loader leaves it, checked against the dumps),
the executable at 0x8C010000, zeros elsewhere (.bss is zero at boot).

Every differing byte is then classified:
  system         below 0x8C010000: not part of the executable (BIOS, stack...)
  ep-patch       differs from an original (non-EP) executable; needs
                 --original-exe, otherwise not measurable (EP changes are baked
                 into DP_ADDRESS.JPN, so they are in both images)
  runtime-state  inside the executable, written at run time
                   /variable : the byte differs between the RAM dumps
                   /init     : same value in every dump (static constructors,
                               SDK initialisation)
  bss            past the end of the executable (zero on disc)
  relocation     disc and RAM agree once shifted (checked: the image is not
                 shifted, the code matches at 0x8C010000)
  unexplained    a difference inside code (r-x range of memory-map.csv that is
                 not a known data island): none expected

Outputs (build/disc/, gitignored, never committed):
  files/            extracted disc files (1ST_READ.BIN, DP_ADDRESS.JPN, ...)
  dp_address.dec    decoded executable, raw (load address 0x8C010000)
  disc-image.bin    image 0x8C000000..0x8C5DDC20, and disc-image.sha1
  iso-listing.txt   all files of the data track (LBA, size, path)
  diff-words.csv    every differing 32-bit word with its class
  summary.txt       counts per class (bytes and words) and per region

Usage:
  python3 -I tools/decode_disc_image.py [--iso TDATA02.ISO] [--dumps DIR]
         [--newserv PATH] [--original-exe DEC] [--out build/disc]
Requires numpy.
"""

import argparse
import collections
import csv
import hashlib
import struct
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
PSE = ROOT / "tools" / "external" / "pso-solo-enhancement"
RAM_BASE = 0x8C000000
EXE_BASE = 0x8C010000
IMAGE_END = 0x8C5DDC20  # same extent as build/baserom.bin
IP_BIN_ADDR = 0x8C008000
KATSUO_ADDR = 0x8C008400
SECTOR = 2048
STUB = bytes.fromhex("0900090009000900090009000" "5d00261")  # 8C010000: nop x6; mov.l ...
WANTED = ["1ST_READ.BIN", "DP_ADDRESS.JPN", "KATSUO.SEA", "IWASHI.SEA", "2_DP.BIN", "DP2.INI", "MAIGO.BIN"]


# --- ISO9660 with an LBA offset (session 2 of a CDI / track 3 of a GD-ROM) ---

class Iso:
    def __init__(self, path):
        self.f = open(path, "rb")
        pvd = self.read(16, 1)
        if pvd[1:6] != b"CD001":
            sys.exit(f"{path}: no ISO9660 primary volume descriptor")
        root = pvd[156:190]
        self.root_ext, self.root_size = struct.unpack_from("<I", root, 2)[0], struct.unpack_from("<I", root, 10)[0]
        # The '.' entry of the root directory points to itself: find the base
        # LBA b such that sector (root_ext - b) of the file is that directory.
        self.base = None
        for k in range(0, self.root_ext + 1):
            cand = self.root_ext - k
            sec = self.read(self.root_ext - cand, 1)
            if len(sec) == SECTOR and sec[0] >= 34 and struct.unpack_from("<I", sec, 2)[0] == self.root_ext:
                self.base = cand
                break
        if self.base is None:
            sys.exit(f"{path}: cannot locate the root directory")

    def read(self, sector, count):
        self.f.seek(sector * SECTOR)
        return self.f.read(count * SECTOR)

    def walk(self, ext=None, size=None, path="/"):
        ext, size = (self.root_ext, self.root_size) if ext is None else (ext, size)
        data = self.read(ext - self.base, (size + SECTOR - 1) // SECTOR)
        i = 0
        while i < len(data):
            n = data[i]
            if n == 0:
                i = (i // SECTOR + 1) * SECTOR
                continue
            e = data[i:i + n]
            i += n
            x, s, flags, name = struct.unpack_from("<I", e, 2)[0], struct.unpack_from("<I", e, 10)[0], e[25], e[33:33 + e[32]]
            if name in (b"\0", b"\1"):
                continue
            name = name.decode("ascii").split(";")[0]
            if flags & 2:
                yield from self.walk(x, s, path + name + "/")
            else:
                yield path + name, x, s

    def extract(self, lba, size):
        return self.read(lba - self.base, (size + SECTOR - 1) // SECTOR)[:size]


# --- Decoding ---

def decode_simple(data):
    """Ives' EP scheme: XOR every LE word with the most frequent word."""
    if len(data) % 4:
        raise ValueError("size is not a multiple of 4")
    w = np.frombuffer(data, dtype="<u4")
    vals, counts = np.unique(w, return_counts=True)
    key = int(vals[np.argmax(counts)])
    return (w ^ np.uint32(key)).astype("<u4").tobytes(), key


def decode_original(newserv, files):
    """Original Sega scheme (PR2 + PRS + fixups), delegated to newserv."""
    exe = files / "DP_ADDRESS.JPN"
    tmp = files.parent / "dp_address.newserv.jpn"
    tmp.write_bytes(exe.read_bytes())
    subprocess.run([str(newserv), "decrypt-dcv2-executable", f"--executable={tmp}",
                    f"--indexes={files / 'KATSUO.SEA'}", f"--values={files / 'IWASHI.SEA'}"], check=True)
    return Path(str(tmp) + ".dec").read_bytes()


def looks_decoded(exe):
    return exe.startswith(STUB) and EXE_BASE <= struct.unpack_from("<I", exe, 0x2C)[0] < EXE_BASE + len(exe)


# --- Classification ---

def load_rx_ranges():
    """Read-only/executable ranges of symbols/memory-map.csv (code: no diff expected)."""
    rx = []
    p = ROOT / "symbols" / "memory-map.csv"
    if p.exists():
        for row in csv.DictReader(p.open()):
            rx.append((int(row["start"], 16), int(row["end"], 16), row["name"], row["perms"]))
    return rx


def region_of(addr, regions):
    for lo, hi, name, perms in regions:
        if lo <= addr < hi:
            return name, perms
    return "?", "?"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--iso", default=str(PSE / "cdi-work" / "stage1-extract" / "tdata02.iso"))
    ap.add_argument("--dumps", default=str(PSE / "dumps"))
    ap.add_argument("--baserom", default=str(ROOT / "build" / "baserom.bin"))
    ap.add_argument("--newserv", default=str(PSE / "newserv" / "build" / "local" / "newserv"),
                    help="newserv binary: cross-check of the simple scheme, and decoder for the original scheme")
    ap.add_argument("--original-exe", help="decoded executable of an original (non-EP) disc, to measure ep-patch")
    ap.add_argument("--out", default=str(ROOT / "build" / "disc"))
    a = ap.parse_args()

    out = Path(a.out)
    files = out / "files"
    files.mkdir(parents=True, exist_ok=True)

    # 1. ISO listing and extraction
    iso = Iso(a.iso)
    listing = sorted(iso.walk(), key=lambda t: t[0])
    with (out / "iso-listing.txt").open("w") as f:
        f.write(f"# {a.iso}: LBA base {iso.base}, {len(listing)} files\n")
        for path, lba, size in listing:
            f.write(f"{lba:8d} {size:10d} {path}\n")
    by_name = {p.lstrip("/"): (lba, size) for p, lba, size in listing}
    print(f"ISO: LBA base {iso.base}, {len(listing)} files")
    sha = {}
    for name in WANTED:
        if name not in by_name:
            print(f"  {name}: absent")
            continue
        data = iso.extract(*by_name[name])
        (files / name).write_bytes(data)
        sha[name] = hashlib.sha1(data).hexdigest()
        print(f"  {name:15s} LBA {by_name[name][0]:7d} {len(data):9d} bytes sha1 {sha[name]}")
    ip_bin = iso.read(0, 16)
    (files / "IP.BIN").write_bytes(ip_bin)
    sha["IP.BIN"] = hashlib.sha1(ip_bin).hexdigest()

    # 2. Decode DP_ADDRESS.JPN
    enc = (files / "DP_ADDRESS.JPN").read_bytes()
    exe, key = decode_simple(enc)
    scheme = f"simple XOR (Ives EP), key {key:08X}"
    if not looks_decoded(exe):
        if not Path(a.newserv).exists():
            sys.exit("simple XOR does not yield the 8C010000 stub and newserv is not available for the original scheme")
        exe, scheme = decode_original(a.newserv, files), "original Sega scheme (PR2 + PRS + KATSUO/IWASHI fixups), via newserv"
        if not looks_decoded(exe):
            sys.exit("neither scheme yields the 8C010000 stub")
    print(f"decoded: {scheme}; {len(exe)} bytes, 0x{EXE_BASE:08X}..0x{EXE_BASE + len(exe):08X}, "
          f"entry 0x{struct.unpack_from('<I', exe, 0x2C)[0]:08X}")
    if scheme.startswith("simple") and Path(a.newserv).exists():
        tmp = out / "dp_address.simple.jpn"
        tmp.write_bytes(enc)
        subprocess.run([a.newserv, "decrypt-dcv2-executable", f"--executable={tmp}", "--simple"],
                       check=True, capture_output=True)
        same = Path(str(tmp) + ".dec").read_bytes() == exe
        print(f"newserv --simple cross-check: {'identical' if same else 'DIFFERENT'}")
        if not same:
            sys.exit(1)
    (out / "dp_address.dec").write_bytes(exe)

    # 3. Image at the baserom extent
    img = bytearray(IMAGE_END - RAM_BASE)
    img[IP_BIN_ADDR - RAM_BASE: IP_BIN_ADDR - RAM_BASE + len(ip_bin)] = ip_bin
    katsuo = (files / "KATSUO.SEA").read_bytes()
    img[KATSUO_ADDR - RAM_BASE: KATSUO_ADDR - RAM_BASE + len(katsuo)] = katsuo
    img[EXE_BASE - RAM_BASE: EXE_BASE - RAM_BASE + len(exe)] = exe
    exe_end = EXE_BASE + len(exe)
    (out / "disc-image.bin").write_bytes(img)
    img_sha = hashlib.sha1(img).hexdigest()
    exe_sha = hashlib.sha1(exe).hexdigest()
    (out / "disc-image.sha1").write_text(f"{img_sha}  disc-image.bin\n{exe_sha}  dp_address.dec\n")
    print(f"disc-image.bin sha1 {img_sha}; dp_address.dec sha1 {exe_sha}")

    # 4. Compare with the baserom and the dumps
    base = np.fromfile(a.baserom, dtype=np.uint8)
    disc = np.frombuffer(bytes(img), dtype=np.uint8)
    dumps = sorted(p for p in Path(a.dumps).glob("*.bin") if p.stat().st_size == 0x1000000)
    S = np.stack([np.fromfile(p, dtype=np.uint8)[: len(base)] for p in dumps])
    varies = ~(S == S[0]).all(axis=0)
    orig = None
    if a.original_exe:
        o = Path(a.original_exe).read_bytes()
        orig = np.zeros(len(base), dtype=np.uint8)
        orig[EXE_BASE - RAM_BASE: EXE_BASE - RAM_BASE + len(o)] = np.frombuffer(o, dtype=np.uint8)
    regions = load_rx_ranges()

    diff = np.nonzero(disc != base)[0]
    counts = collections.Counter()
    word_rows = {}
    for i in diff:
        addr = RAM_BASE + int(i)
        rname, perms = region_of(addr, regions)
        var = "variable" if varies[i] else "init"
        if addr < EXE_BASE:
            cls = "system"
        elif addr >= exe_end:
            cls = "bss"
        elif perms in ("r-x", "r--") and rname in ("game_text",):
            cls = "unexplained"  # game code never differs (newserv patch sites are absent from pso-ram.bin)
        else:
            cls = "runtime-state"
        counts[(cls, var)] += 1
        if orig is not None and EXE_BASE <= addr < exe_end and orig[i] != disc[i]:
            counts[("ep-patch", "in-diff")] += 1
        w = int(i) & ~3
        word_rows.setdefault(w, (cls, var, rname, perms))
        if var == "variable":
            word_rows[w] = (cls, var, rname, perms)
    ep_total = None
    if orig is not None:
        lo, hi = EXE_BASE - RAM_BASE, exe_end - RAM_BASE
        ep_total = int((orig[lo:hi] != disc[lo:hi]).sum())

    with (out / "diff-words.csv").open("w", newline="") as f:
        wr = csv.writer(f, lineterminator="\n")
        wr.writerow(["address", "disc", "ram", "class", "dumps", "region", "perms"])
        for w, (cls, var, rname, perms) in sorted(word_rows.items()):
            dv = int.from_bytes(disc[w:w + 4].tobytes(), "little")
            bv = int.from_bytes(base[w:w + 4].tobytes(), "little")
            wr.writerow([f"{RAM_BASE + w:08X}", f"{dv:08X}", f"{bv:08X}", cls, var, rname, perms])

    lines = [f"disc image  sha1 {img_sha}  ({len(img):#x} bytes, 0x{RAM_BASE:08X}..0x{IMAGE_END:08X})",
             f"executable  sha1 {exe_sha}  ({len(exe)} bytes at 0x{EXE_BASE:08X}..0x{exe_end:08X}), {scheme}",
             f"baserom     sha1 {hashlib.sha1(base.tobytes()).hexdigest()}",
             f"dumps: {len(dumps)}",
             f"differing bytes: {len(diff)}",
             "", "class           dumps     bytes   words"]
    wcount = collections.Counter((c, v) for c, v, _, _ in word_rows.values())
    for cls in ("system", "ep-patch", "runtime-state", "bss", "relocation", "unexplained"):
        for var in ("init", "variable"):
            if cls in ("ep-patch", "relocation"):
                if var == "init":
                    v = "not measured (no --original-exe)" if cls == "ep-patch" and ep_total is None else \
                        (ep_total if cls == "ep-patch" else 0)
                    lines.append(f"{cls:15s} {'-':9s} {v}")
                continue
            lines.append(f"{cls:15s} {var:9s} {counts[(cls, var)]:7d} {wcount[(cls, var)]:7d}")
    lines.append("")
    lines.append("runtime-state words per memory-map region (perms):")
    per_region = collections.Counter((r, p, v) for c, v, r, p in word_rows.values() if c == "runtime-state")
    for (r, p, v), n in sorted(per_region.items()):
        lines.append(f"  {r:16s} {p}  {v:9s} {n}")
    exe_lo, exe_hi = EXE_BASE - RAM_BASE, exe_end - RAM_BASE
    first = diff[(diff >= exe_lo) & (diff < exe_hi)]
    if len(first):
        lines.append(f"first difference inside the executable: 0x{RAM_BASE + int(first[0]):08X}")
    text = "\n".join(lines) + "\n"
    (out / "summary.txt").write_text(text)
    print(text, end="")


if __name__ == "__main__":
    main()
