#!/usr/bin/env python3
"""Dreamcast VMU images and save files: list, check, convert (docs/66-flycast-setup.md).

A VMU image is the raw 128 KiB flash: 256 blocks of 512 bytes, root block 255, FAT in block 254,
directory in blocks 253..241, user blocks 0..199. Flycast (`vmu_save_A1.bin`) and the VMU Pro
(`Dreamcast/<NAME>/<NAME>-<channel>.vmu`) both store this same raw image; only the name changes.

  vmu_convert.py --list IMAGE [IMAGE...]           files, VMS headers, CRCs
  vmu_convert.py --check IMAGE [IMAGE...]          root/FAT/directory/chains/VMS CRC (exit 1 on error)
  vmu_convert.py --extract IMAGE NAME OUT.dci      one file -> .dci (Nexus/DCI: entry + byte-swapped data)
  vmu_convert.py --extract IMAGE NAME OUT.vms      one file -> .vms + .vmi (same basename)
  vmu_convert.py --insert IMAGE FILE.dci|FILE.vms OUT_IMAGE [--replace]
                                                   copy of IMAGE with FILE added (never in place)
  vmu_convert.py --copy SRC_IMAGE NAME DST_IMAGE OUT_IMAGE [--replace]
                                                   copy one save between two images (VMU Pro <-> Flycast)
  vmu_convert.py --format OUT_IMAGE                blank formatted image
  vmu_convert.py --unswap IMAGE OUT_IMAGE          undo a 32-bit byte swap of a whole image (rare dumps)

Output files are never written over an input; an existing output needs --force.
"""
import argparse
import datetime
import struct
import sys
from pathlib import Path

BLOCK = 512
NBLOCKS = 256
IMAGE_SIZE = BLOCK * NBLOCKS          # 131072
ROOT_BLOCK = 255
FAT_FREE, FAT_END = 0xFFFC, 0xFFFA
TYPE_NAMES = {0x33: "DATA", 0xCC: "GAME"}


class VmuError(Exception):
    pass


def bcd(v):
    return ((v // 10) << 4) | (v % 10)


def unbcd(b):
    return (b >> 4) * 10 + (b & 0xF)


def bcd_timestamp(dt=None):
    dt = dt or datetime.datetime.now()
    return bytes([bcd(dt.year // 100), bcd(dt.year % 100), bcd(dt.month), bcd(dt.day),
                  bcd(dt.hour), bcd(dt.minute), bcd(dt.second), dt.weekday()])


def timestamp_str(ts):
    try:
        return "%02d%02d-%02d-%02d %02d:%02d:%02d" % tuple(unbcd(b) for b in ts[:7])
    except Exception:
        return ts.hex()


def vms_crc(data):
    """CRC of a VMS file (CRC-16/XMODEM with the header crc field read as 0), as the DC BIOS
    and newserv PSOVMSFileHeader::checksum_correct compute it."""
    crc = 0
    for i, byte in enumerate(data):
        if 0x46 <= i < 0x48:
            byte = 0
        crc ^= byte << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021) if crc & 0x8000 else (crc << 1)
            crc &= 0xFFFF
    return crc


def vms_header(data):
    """Parsed VMS header of a DATA file (header at offset 0), or None if too short."""
    if len(data) < 0x80:
        return None
    num_icons, anim, eyecatch, crc = struct.unpack_from("<4H", data, 0x40)
    data_size = struct.unpack_from("<I", data, 0x48)[0]
    eyecatch_size = {0: 0, 1: 0x1F80, 2: 0x11C0, 3: 0x800}.get(eyecatch, 0)
    total = 0x80 + num_icons * 0x200 + eyecatch_size + data_size
    return {
        "short_desc": data[0:0x10].decode("latin1").rstrip("\0 "),
        "long_desc": data[0x10:0x30].decode("latin1").rstrip("\0 "),
        "creator": data[0x30:0x40].decode("latin1").rstrip("\0 "),
        "num_icons": num_icons, "eyecatch": eyecatch, "crc": crc, "data_size": data_size,
        "data_offset": 0x80 + num_icons * 0x200 + eyecatch_size, "total": total,
    }


def vms_crc_ok(data):
    h = vms_header(data)
    if h is None or h["total"] > len(data) or h["num_icons"] > 3 or h["num_icons"] == 0:
        return None
    return vms_crc(data[:h["total"]]) == h["crc"]


def fix_vms_crc(data):
    h = vms_header(data)
    crc = vms_crc(data[:h["total"]])
    out = bytearray(data)
    struct.pack_into("<H", out, 0x46, crc)
    return bytes(out)


class DirEntry:
    SIZE = 32

    def __init__(self, raw, block, index):
        self.raw = bytes(raw)
        self.block, self.index = block, index
        self.type, self.copy_protect, self.first = raw[0], raw[1], struct.unpack_from("<H", raw, 2)[0]
        self.name = raw[4:16].decode("latin1")
        self.timestamp = raw[0x10:0x18]
        self.size, self.header_offset = struct.unpack_from("<HH", raw, 0x18)

    @staticmethod
    def build(type_, copy_protect, first, name, timestamp, size, header_offset):
        name_b = name.encode("latin1")[:12].ljust(12, b" ")
        return (bytes([type_, copy_protect]) + struct.pack("<H", first) + name_b + bytes(timestamp)
                + struct.pack("<HH", size, header_offset) + bytes(4))


class VmuImage:
    def __init__(self, data):
        if len(data) != IMAGE_SIZE:
            raise VmuError(f"image size {len(data)} != {IMAGE_SIZE} (128 KiB)")
        self.d = bytearray(data)
        root = self.root()
        if root[:16] != b"\x55" * 16:
            raise VmuError("root block 255 does not start with 16 x 0x55: not a formatted VMU image")
        self.fat_block, self.fat_size, self.dir_block, self.dir_size, _icon, self.user_blocks = \
            struct.unpack_from("<6H", root, 0x46)
        if self.fat_block != 254 and struct.unpack_from(">H", root, 0x44)[0] == 254:
            raise VmuError("image looks byte-swapped in 32-bit words: run --unswap first")
        if not (self.fat_block < NBLOCKS and self.dir_block < NBLOCKS and 0 < self.user_blocks <= 241):
            raise VmuError(f"implausible root block (FAT {self.fat_block}, directory {self.dir_block}, "
                           f"user blocks {self.user_blocks})")

    @classmethod
    def load(cls, path):
        return cls(Path(path).read_bytes())

    @classmethod
    def blank(cls):
        d = bytearray(IMAGE_SIZE)
        root = bytearray(BLOCK)
        root[0:16] = b"\x55" * 16
        root[0x10:0x15] = bytes([1, 0xFF, 0xFF, 0xFF, 0x64])      # custom colour, as Flycast's blank card
        root[0x30:0x38] = bcd_timestamp()
        root[0x40:0x46] = bytes([0xFF, 0, 0, 0, 0xFF, 0])
        struct.pack_into("<8H", root, 0x46, 254, 1, 253, 13, 5, 200, 31, 0)
        root[0x56] = 0x80
        d[ROOT_BLOCK * BLOCK:] = root
        fat = [FAT_FREE] * NBLOCKS
        fat[255] = fat[254] = FAT_END
        for b in range(253, 241, -1):
            fat[b] = b - 1
        fat[241] = FAT_END
        struct.pack_into("<256H", d, 254 * BLOCK, *fat)
        return cls(bytes(d))

    def block(self, n):
        return self.d[n * BLOCK:(n + 1) * BLOCK]

    def root(self):
        return self.block(ROOT_BLOCK)

    def fat(self):
        return list(struct.unpack_from("<256H", self.d, self.fat_block * BLOCK))

    def set_fat(self, fat):
        struct.pack_into("<256H", self.d, self.fat_block * BLOCK, *fat)

    def dir_slots(self):
        for blk in range(self.dir_block, self.dir_block - self.dir_size, -1):
            for e in range(BLOCK // DirEntry.SIZE):
                off = blk * BLOCK + e * DirEntry.SIZE
                yield off, DirEntry(self.d[off:off + DirEntry.SIZE], blk, e)

    def entries(self):
        return [e for _off, e in self.dir_slots() if e.type != 0]

    def find(self, name):
        name = name.ljust(12)[:12]
        for e in self.entries():
            if e.name == name:
                return e
        raise VmuError(f"no file named {name.strip()!r}")

    def chain(self, first, limit=NBLOCKS):
        fat, out, b = self.fat(), [], first
        while b != FAT_END:
            if b >= NBLOCKS or b in out or len(out) > limit:
                raise VmuError(f"broken FAT chain from block {first} (at {b})")
            out.append(b)
            b = fat[b]
        return out

    def read_file(self, e):
        return b"".join(bytes(self.block(b)) for b in self.chain(e.first))

    def free_blocks(self):
        fat = self.fat()
        return [b for b in range(self.user_blocks) if fat[b] == FAT_FREE]

    def delete(self, e):
        fat = self.fat()
        for b in self.chain(e.first):
            fat[b] = FAT_FREE
        self.set_fat(fat)
        off = e.block * BLOCK + e.index * DirEntry.SIZE
        self.d[off:off + DirEntry.SIZE] = bytes(DirEntry.SIZE)

    def add(self, entry_raw, data, replace=False):
        """Add a file; entry_raw is a 32-byte directory entry (first block is recomputed)."""
        e = DirEntry(entry_raw, 0, 0)
        nblk = (len(data) + BLOCK - 1) // BLOCK
        if e.size != nblk:
            entry_raw = entry_raw[:0x18] + struct.pack("<H", nblk) + entry_raw[0x1A:]
        try:
            old = self.find(e.name)
        except VmuError:
            old = None
        if old is not None:
            if not replace:
                raise VmuError(f"{e.name.strip()!r} already exists (use --replace)")
            self.delete(old)
        fat = self.fat()
        if e.type == 0xCC:                   # GAME files: contiguous from block 0
            blocks = list(range(nblk))
            if any(fat[b] != FAT_FREE for b in blocks):
                raise VmuError("GAME file needs blocks 0..N-1 free")
        else:                                # DATA files: highest free blocks first, like the BIOS
            free = sorted(self.free_blocks(), reverse=True)
            if len(free) < nblk:
                raise VmuError(f"not enough free blocks ({len(free)} < {nblk})")
            blocks = free[:nblk]
        for i, b in enumerate(blocks):
            fat[b] = blocks[i + 1] if i + 1 < len(blocks) else FAT_END
            chunk = data[i * BLOCK:(i + 1) * BLOCK]
            self.d[b * BLOCK:(b + 1) * BLOCK] = chunk.ljust(BLOCK, b"\0")
        self.set_fat(fat)
        entry_raw = entry_raw[:2] + struct.pack("<H", blocks[0]) + entry_raw[4:]
        for off, slot in self.dir_slots():
            if slot.type == 0:
                self.d[off:off + DirEntry.SIZE] = entry_raw
                return
        raise VmuError("directory full")

    def replace_data(self, e, data):
        """Rewrite the content of an existing file in its own blocks (same block count)."""
        blocks = self.chain(e.first)
        if (len(data) + BLOCK - 1) // BLOCK != len(blocks):
            raise VmuError("replace_data: block count differs")
        for i, b in enumerate(blocks):
            self.d[b * BLOCK:(b + 1) * BLOCK] = data[i * BLOCK:(i + 1) * BLOCK].ljust(BLOCK, b"\0")

    def check(self):
        """List of problems (empty when the image is consistent)."""
        errs = []
        fat = self.fat()
        if fat[ROOT_BLOCK] != FAT_END or fat[self.fat_block] != FAT_END:
            errs.append("FAT: root or FAT block not marked as end of chain")
        try:
            dir_chain = self.chain(self.dir_block)
            if len(dir_chain) != self.dir_size:
                errs.append(f"FAT: directory chain has {len(dir_chain)} blocks, root says {self.dir_size}")
        except VmuError as ex:
            errs.append(f"directory chain: {ex}")
        owner = {}
        for e in self.entries():
            label = e.name.strip()
            if e.type not in TYPE_NAMES:
                errs.append(f"{label}: unknown type 0x{e.type:02X}")
            try:
                ch = self.chain(e.first)
            except VmuError as ex:
                errs.append(f"{label}: {ex}")
                continue
            if len(ch) != e.size:
                errs.append(f"{label}: chain has {len(ch)} blocks, entry says {e.size}")
            for b in ch:
                if b >= self.user_blocks:
                    errs.append(f"{label}: block {b} outside the user area")
                if b in owner:
                    errs.append(f"{label}: block {b} shared with {owner[b]}")
                owner[b] = label
            if e.type == 0x33 and e.header_offset == 0:
                ok = vms_crc_ok(self.read_file(e))
                if ok is False:
                    errs.append(f"{label}: VMS header CRC mismatch")
        for b in range(self.user_blocks):
            if fat[b] != FAT_FREE and b not in owner:
                errs.append(f"FAT: block {b} allocated but owned by no file (lost chain)")
        return errs


# --- .dci and .vms/.vmi -------------------------------------------------------------------------

def swap32(data):
    data = bytes(data) + bytes(-len(data) % 4)
    return b"".join(data[i:i + 4][::-1] for i in range(0, len(data), 4))


def to_dci(e, data):
    return e.raw + swap32(data)


def from_dci(raw):
    if len(raw) < 32 or (len(raw) - 32) % BLOCK:
        raise VmuError(f".dci size {len(raw)} is not 32 + n*512")
    return raw[:32], swap32(raw[32:])


def to_vmi(e, data, resource):
    ts = [unbcd(b) for b in e.timestamp[:7]]
    year = ts[0] * 100 + ts[1]
    resource_b = resource.encode("latin1")[:8].ljust(8, b"\0")
    check = bytes(resource_b[i] & b"SEGA"[i] for i in range(4))
    desc = e.name.strip().encode("latin1")[:32].ljust(32, b"\0")
    mode = (2 if e.type == 0xCC else 0) | (1 if e.copy_protect == 0xFF else 0)
    return (check + desc + b"converted by vmu_convert.py".ljust(32, b"\0")
            + struct.pack("<H6B", year, *ts[2:7], e.timestamp[7]) + struct.pack("<HH", 0, 1)
            + resource_b + e.name.encode("latin1")[:12].ljust(12, b" ")
            + struct.pack("<HHI", mode, 0, len(data)))


def from_vms(vms_path):
    vms_path = Path(vms_path)
    data = vms_path.read_bytes()
    vmi_path = vms_path.with_suffix(".vmi")
    if not vmi_path.exists():
        vmi_path = vms_path.with_suffix(".VMI")
    if not vmi_path.exists():
        raise VmuError(f"{vms_path.name}: matching .vmi not found (it gives the VMU file name)")
    vmi = vmi_path.read_bytes()
    if len(vmi) < 108:
        raise VmuError(f"{vmi_path.name}: .vmi shorter than 108 bytes")
    year = struct.unpack_from("<H", vmi, 0x44)[0]
    mo, dd, hh, mi, ss, wd = vmi[0x46:0x4C]
    ts = bytes([bcd(year // 100), bcd(year % 100), bcd(mo), bcd(dd), bcd(hh), bcd(mi), bcd(ss), wd])
    name = vmi[0x58:0x64].decode("latin1")
    mode = struct.unpack_from("<H", vmi, 0x64)[0]
    size = struct.unpack_from("<I", vmi, 0x68)[0]
    if size != len(data):
        print(f"warning: .vmi says {size} bytes, .vms has {len(data)}", file=sys.stderr)
    type_ = 0xCC if mode & 2 else 0x33
    nblk = (len(data) + BLOCK - 1) // BLOCK
    entry = DirEntry.build(type_, 0xFF if mode & 1 else 0, 0, name, ts, nblk, 1 if type_ == 0xCC else 0)
    return entry, data


# --- command line -------------------------------------------------------------------------------

def out_path(path, force, inputs=()):
    p = Path(path)
    if any(p.resolve() == Path(i).resolve() for i in inputs):
        raise VmuError(f"refusing to overwrite an input file: {p}")
    if p.exists() and not force:
        raise VmuError(f"{p} exists (use --force)")
    return p


def cmd_list(paths):
    for path in paths:
        img = VmuImage.load(path)
        print(f"### {path}  ({len(img.free_blocks())} free blocks / {img.user_blocks})")
        for e in img.entries():
            kind = TYPE_NAMES.get(e.type, hex(e.type))
            line = (f"  {kind} {e.name!r:16} blocks={e.size:3} first={e.first:3} "
                    f"hdr={e.header_offset} {timestamp_str(e.timestamp)}")
            if e.type == 0x33 and e.header_offset == 0:
                try:
                    data = img.read_file(e)
                    h = vms_header(data)
                    ok = vms_crc_ok(data)
                    line += (f"  [{h['short_desc']!r} data=0x{h['data_size']:X} icons={h['num_icons']} "
                             f"crc={'ok' if ok else 'BAD' if ok is False else '?'}]")
                except VmuError as ex:
                    line += f"  [{ex}]"
            print(line)


def cmd_check(paths):
    bad = 0
    for path in paths:
        try:
            errs = VmuImage.load(path).check()
        except VmuError as ex:
            errs = [str(ex)]
        print(f"{path}: {'OK' if not errs else str(len(errs)) + ' problem(s)'}")
        for x in errs:
            print(f"  - {x}")
        bad += bool(errs)
    return 1 if bad else 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--list", nargs="+", metavar="IMAGE")
    g.add_argument("--check", nargs="+", metavar="IMAGE")
    g.add_argument("--extract", nargs=3, metavar=("IMAGE", "NAME", "OUT"))
    g.add_argument("--insert", nargs=3, metavar=("IMAGE", "FILE", "OUT_IMAGE"))
    g.add_argument("--copy", nargs=4, metavar=("SRC_IMAGE", "NAME", "DST_IMAGE", "OUT_IMAGE"))
    g.add_argument("--format", metavar="OUT_IMAGE")
    g.add_argument("--unswap", nargs=2, metavar=("IMAGE", "OUT_IMAGE"))
    ap.add_argument("--replace", action="store_true", help="replace a file of the same name")
    ap.add_argument("--force", action="store_true", help="overwrite an existing output file")
    a = ap.parse_args(argv)
    try:
        if a.list:
            cmd_list(a.list)
        elif a.check:
            return cmd_check(a.check)
        elif a.extract:
            src, name, out = a.extract
            img = VmuImage.load(src)
            e = img.find(name)
            data = img.read_file(e)
            out = out_path(out, a.force, [src])
            if out.suffix.lower() == ".dci":
                out.write_bytes(to_dci(e, data))
            elif out.suffix.lower() == ".vms":
                vmi = out_path(out.with_suffix(".vmi"), a.force, [src])
                out.write_bytes(data)
                vmi.write_bytes(to_vmi(e, data, out.stem))
            else:
                raise VmuError("output must end in .dci or .vms")
            print(f"{e.name.strip()} ({e.size} blocks) -> {out}")
        elif a.insert:
            src, f, out = a.insert
            img = VmuImage.load(src)
            entry, data = (from_dci(Path(f).read_bytes()) if f.lower().endswith(".dci") else from_vms(f))
            img.add(entry, data, a.replace)
            out_path(out, a.force, [src, f]).write_bytes(img.d)
            print(f"{DirEntry(entry, 0, 0).name.strip()} -> {out}")
        elif a.copy:
            src, name, dst, out = a.copy
            s = VmuImage.load(src)
            e = s.find(name)
            d = VmuImage.load(dst)
            d.add(e.raw, s.read_file(e), a.replace)
            out_path(out, a.force, [src, dst]).write_bytes(d.d)
            print(f"{e.name.strip()}: {src} -> {out}")
        elif a.format:
            out_path(a.format, a.force).write_bytes(VmuImage.blank().d)
            print(f"blank image -> {a.format}")
        elif a.unswap:
            src, out = a.unswap
            data = swap32(Path(src).read_bytes())
            VmuImage(data)   # validates
            out_path(out, a.force, [src]).write_bytes(data)
            print(f"unswapped -> {out}")
    except (VmuError, OSError) as ex:
        print(f"error: {ex}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
