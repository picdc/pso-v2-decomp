#!/usr/bin/env python3
"""Test character for the Flycast sessions (docs/51 block B, docs/66-flycast-setup.md).

Reads a VMU image, decrypts the PSO Ver.2 DC character file (PSO______SYS, VMS "PSOV2/MAIN_DATA",
PSODCV2CharacterFile of newserv SaveFileFormats.hh), applies a test profile, re-encrypts it and
writes a NEW VMU image. The input image is never modified.

  # 1. round trip only (decrypt -> re-encrypt with the same round-2 seed -> identical bytes)
  make_test_character.py --flash ~/.local/share/flycast/dc_nvmem.bin --roundtrip vmu_save_A1.bin
  # 2. show the character
  make_test_character.py --serial 1A2B3C4D --show vmu_save_A1.bin
  # 3. test profile -> new image
  make_test_character.py --serial 1A2B3C4D --profile ruins vmu_save_A1.bin -o /tmp/vmu_test_A1.bin

The encryption key (round-1 seed) is the serial number registered in the console's flash memory:
the game keeps a registration record (tags MT/S1/S2/N1/N2) in logical block 7 of the flash user
partition and encrypts the character with N2 (Ver.2 serial), or N1 when N2 is empty
(char_file_encrypt / char_file_decode_loaded_image in the decompilation). Give it as
`--serial HEX` (as typed in the registration screen), `--flash dc_nvmem.bin` (Flycast's flash: N2
then N1 are tried) or `--account-json newserv/system/licenses/<id>.json` (every "SerialNumber"
found there is tried). Without the right key the file cannot be decoded (CRC32 mismatch); the
key value itself is never printed.

Encryption (newserv decrypt_fixed_size_data_section_t / encrypt_fixed_size_data_section_t, little
endian): plaintext = { u32 checksum; Character (0x16F4 bytes); u32 round2_seed }, 0x16FC bytes.
checksum = CRC32 of the struct with checksum = 0 (round2_seed included); round 2 = XOR with
PSOV2Encryption(round2_seed) over the first 0x16F8 bytes; round 1 = "minus" cipher (k - w) with
PSOV2Encryption(serial), then a byte shuffle per 256-byte block (table from another
PSOV2Encryption(serial)). The VMS header CRC (CRC-16 over header, icon and data) is recomputed.

Profiles (see --help): `keep` changes nothing (useful with --level etc.), `ruins` = level 200,
natural level-200 stats, max techniques, meseta 999999, 10 of each recovery item and story flags
up to the Ruins door (Normal); `falz` = `ruins` + Dark Falz defeated in Normal (unlocks Hard).
"""
import argparse
import binascii
import json
import os
import re
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from vmu_convert import VmuImage, VmuError, fix_vms_crc, vms_crc_ok, vms_header  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent.parent
CHAR_FILE_NAME = "PSO______SYS"
STRUCT_SIZE = 0x16FC                  # sizeof(PSODCV2CharacterFile)
ROUND2_OFF = 0x16F8                   # offsetof(PSODCV2CharacterFile, round2_seed)
M32 = 0xFFFFFFFF

# Offsets in the decrypted file (= 4 + offset inside PSODCV2CharacterFile::Character)
C = 4
INV = C + 0x000                       # PlayerInventory: u8 num_items, hp_mat, tp_mat, language; 30 items
INV_ITEMS = INV + 4
ITEM_SIZE = 0x1C                      # state, unknown_a1, ext1, ext2, u32 flags, ItemData (data1[12], u32 id, data2[4])
DISP = C + 0x34C                      # PlayerDispDataV123
STATS = DISP                          # 7 x u16 (ATP MST EVP HP DFP ATA LCK), esp, ranges, u32 level, exp, meseta
LEVEL, EXP, MESETA = DISP + 0x18, DISP + 0x1C, DISP + 0x20
NAME = DISP + 0x24                    # 16 bytes
SECTION_ID, CHAR_CLASS, CLASS_FLAGS = DISP + 0x54, DISP + 0x55, DISP + 0x58
TECHS = DISP + 0xBC                   # technique_levels_v1[0x14], 0xFF = not learnt
QUEST_FLAGS = C + 0x460               # 4 difficulties x 0x80 bytes, flag n = bit (0x80 >> (n & 7)) of byte n >> 3
BANK = C + 0x660
PLAY_TIME = C + 0x428
V2_SERIAL, V2_ACCESS_KEY = C + 0x16D4, C + 0x16E4

CLASSES = ["HUmar", "HUnewearl", "HUcast", "RAmar", "RAcast", "RAcaseal", "FOmarl", "FOnewm", "FOnewearl"]
SECTIONS = ["Viridia", "Greenill", "Skyly", "Bluefull", "Purplenum", "Pinkal", "Redria", "Oran",
            "Yellowboze", "Whitill"]
TECH_NAMES = ["Foie", "Gifoie", "Rafoie", "Barta", "Gibarta", "Rabarta", "Zonde", "Gizonde", "Razonde",
              "Grants", "Deband", "Jellen", "Zalure", "Shifta", "Ryuker", "Resta", "Anti", "Reverser", "Megid"]
STAT_NAMES = ["ATP", "MST", "EVP", "HP", "DFP", "ATA", "LCK"]

# Quest flags (newserv notes/quest-flags.txt, "*" = verified there): Episode 1 story, offline.
STORY_FLAGS_RUINS = [
    0x14, 0x15, 0x16, 0x17, 0x18,         # Forest visited, Dragon met/defeated, Tyrell talk (Caves offline)
    0x1E, 0x1F, 0x20, 0x21,               # Caves, De Rol Le met/defeated, Tyrell talk (Mines offline)
    0x28, 0x29, 0x2A, 0x2B,               # Mines, Vol Opt met/defeated, capsule about the 3 seals
    0x2C, 0x2D, 0x2E, 0x2F,               # Forest/Caves/Mines monuments, all monuments
    0x30,                                 # been to Ruins 1 (Ruins unlocked offline)
]
FLAGS_FALZ = [0x32, 0x33, 0x34, 0x35, 0x36, 0x37]   # Dark Falz forms met/defeated (0x35: Hard unlocked)

# Tools added by the profiles: data1 = 03 TT SS 00 00 COUNT ... (names-v2.json of newserv)
TEST_TOOLS = [
    ("Trimate", "030002"), ("Trifluid", "030102"), ("Sol Atomizer", "030300"),
    ("Moon Atomizer", "030400"), ("Star Atomizer", "030500"), ("Telepipe", "030700"),
]
TOOL_STACK = 10                       # v1/v2 tool stack limit


# --- PSO V2 cipher (newserv PSOEncryption.cc) -------------------------------------------------------

class PSOV2:
    def __init__(self, seed):
        s = [0] * 0x39
        a, b = 1, seed & M32
        s[0x37] = b
        for vi in range(0x15, 0x36 * 0x15 + 1, 0x15):
            s[vi % 0x37] = a
            a, b = (b - a) & M32, a
        self.s, self.offset = s, 0
        for _ in range(5):
            self._update()

    def _update(self):
        s = self.s
        for z in range(1, 0x19):
            s[z] = (s[z] - s[z + 0x1F]) & M32
        for z in range(0x19, 0x38):
            s[z] = (s[z] - s[z - 0x18]) & M32
        self.offset = 1

    def next(self):
        if self.offset == 0x38:
            self._update()
        v = self.s[self.offset]
        self.offset += 1
        return v


def shuffle_tables(seed):
    crypt = PSOV2(seed)
    fwd, rev = list(range(256)), [0] * 256
    for r28 in range(0xFF, -1, -1):
        r3 = (((r28 + 1) & 0xFFFF) * ((crypt.next() >> 16) & 0xFFFF)) >> 16 & 0xFFFF
        t = fwd[r3]
        fwd[r3] = fwd[r28]
        fwd[r28] = t
        rev[t] = r28
    return fwd, rev


def shuffle(data, table):
    out = bytearray(data)
    full = len(data) & ~0xFF
    for blk in range(0, full, 0x100):
        for z in range(0x100):
            out[blk + table[z]] = data[blk + z]
    return out


def xor_words(data, seed, length):
    c = PSOV2(seed)
    n = length // 4
    words = struct.unpack_from(f"<{n}I", data, 0)
    struct.pack_into(f"<{n}I", data, 0, *[w ^ c.next() for w in words])


def minus_words(data, seed):
    c = PSOV2(seed)
    n = len(data) // 4
    words = struct.unpack_from(f"<{n}I", data, 0)
    struct.pack_into(f"<{n}I", data, 0, *[(c.next() - w) & M32 for w in words])


def decrypt(enc, serial, check=True):
    _fwd, rev = shuffle_tables(serial)
    d = shuffle(enc, rev)
    minus_words(d, serial)
    round2 = struct.unpack_from("<I", d, ROUND2_OFF)[0]
    xor_words(d, round2, ROUND2_OFF)
    if check:
        expected = struct.unpack_from("<I", d, 0)[0]
        if checksum(d) != expected:
            raise ValueError("CRC32 mismatch (wrong serial number, or not a DC v2 character file)")
    return d


def checksum(plain):
    tmp = bytearray(plain)
    tmp[0:4] = bytes(4)
    return binascii.crc32(tmp) & M32


def encrypt(plain, serial, round2_seed=None):
    d = bytearray(plain)
    if round2_seed is not None:
        struct.pack_into("<I", d, ROUND2_OFF, round2_seed)
    round2 = struct.unpack_from("<I", d, ROUND2_OFF)[0]
    struct.pack_into("<I", d, 0, checksum(d))
    xor_words(d, round2, ROUND2_OFF)
    minus_words(d, serial)
    fwd, _rev = shuffle_tables(serial)
    return bytes(shuffle(d, fwd))


# --- VMU <-> character file ----------------------------------------------------------------------

def load_char(image_path, name=CHAR_FILE_NAME):
    img = VmuImage.load(image_path)
    e = img.find(name)
    raw = img.read_file(e)
    h = vms_header(raw)
    if h["short_desc"] != "PSOV2/MAIN_DATA" or h["data_size"] != STRUCT_SIZE:
        raise VmuError(f"{name}: not a PSO Ver.2 character file ({h['short_desc']!r}, 0x{h['data_size']:X})")
    if vms_crc_ok(raw) is False:
        print("warning: VMS header CRC of the input file is wrong", file=sys.stderr)
    return img, e, raw, h


def flash_crc(block62):
    n = 0xFFFF
    for b in block62:
        n ^= b << 8
        for _ in range(8):
            n = ((n << 1) ^ 0x1021) if n & 0x8000 else (n << 1)
            n &= 0xFFFF
    return ~n & 0xFFFF


def flash_registration(path):
    """PSO registration record of a Dreamcast flash image (Flycast dc_nvmem.bin): logical block 7 of
    the user partition (2, offset 0x1C000, 16 KiB), read by flash_reg_load (fmMngRead(7)). Layout of
    the first 0x20 bytes (8C345F78): u16 tags 'MT' 'S1' 'S2' at +0/+2/+4, values MT +8, S1 +0xC,
    S2 +0x10; tags 'N1' 'N2' at +0x14/+0x16, values N1 +0x18, N2 +0x1C. The character file key is N2,
    or N1 when N2 is empty (char_file_decode_loaded_image tries N2, then N1)."""
    d = Path(path).read_bytes()
    if len(d) != 0x20000:
        raise SystemExit(f"error: {path}: flash image must be 128 KiB")
    off, nblocks = 0x1C000, 0x4000 // 0x40
    bitmap = d[off + (nblocks - 1) * 0x40:off + nblocks * 0x40]
    found = None
    for phys in range(1, nblocks - 1):
        i = phys - 1
        if bitmap[i // 8] & (0x80 >> (i % 8)):
            break                                  # first unallocated block: end of the log
        blk = d[off + phys * 0x40:off + (phys + 1) * 0x40]
        if struct.unpack_from("<H", blk, 0)[0] == 7 and flash_crc(blk[:62]) == struct.unpack_from("<H", blk, 62)[0]:
            found = blk[2:62]                      # latest valid copy wins
    if found is None:
        return {}
    tags = {"MT": (0, 8), "S1": (2, 0xC), "S2": (4, 0x10), "N1": (0x14, 0x18), "N2": (0x16, 0x1C)}
    out = {}
    for name, (toff, voff) in tags.items():
        if found[toff:toff + 2] == name[::-1].encode():  # u16 LE 0x4E32 = bytes "2N"
            out[name] = struct.unpack_from("<I", found, voff)[0]
    return out


def candidate_serials(a):
    """[(label, key)]: labels only are printed, keys stay out of the terminal output."""
    out = []
    if a.serial:
        out.append(("--serial", int(a.serial, 16)))
    if os.environ.get("PSO_DC_SERIAL"):
        out.append(("PSO_DC_SERIAL", int(os.environ["PSO_DC_SERIAL"], 16)))
    if a.flash:
        reg = flash_registration(a.flash)
        for name in ("N2", "N1"):
            if reg.get(name):
                out.append((f"flash {name}", reg[name]))
        if not reg:
            print(f"warning: {a.flash}: no PSO registration block (game never registered on it)", file=sys.stderr)
    if a.account_json:
        text = Path(a.account_json).read_text()

        def walk(o):
            if isinstance(o, dict):
                for k, v in o.items():
                    if k == "SerialNumber" and isinstance(v, int):
                        out.append(("account SerialNumber", v))
                    walk(v)
            elif isinstance(o, list):
                for v in o:
                    walk(v)
        walk(json.loads(text))
    # a console never registered has no N1/N2: flash_reg_get_n2/n1 return 0, the key is then 0
    out.append(("0 (console never registered)", 0))
    return out


def target_key(a, current):
    """Key used to re-encrypt: --rekey-serial / --rekey-flash, else the key that decrypted the file."""
    if a.rekey_serial:
        return "--rekey-serial", int(a.rekey_serial, 16)
    if a.rekey_flash:
        reg = flash_registration(a.rekey_flash)
        for name in ("N2", "N1"):
            if reg.get(name):
                return f"{a.rekey_flash} {name}", reg[name]
        return f"{a.rekey_flash}: never registered -> 0", 0
    return None, current


def open_char(a):
    img, e, raw, h = load_char(a.image, a.file_name)
    off = h["data_offset"]
    enc = raw[off:off + STRUCT_SIZE]
    for label, serial in candidate_serials(a):
        try:
            return img, e, raw, h, enc, serial, label, decrypt(enc, serial)
        except ValueError:
            continue
    raise SystemExit("error: none of the keys decrypts the file (CRC32 mismatch)")


# --- level table -----------------------------------------------------------------------------------

class LevelTable:
    """base stats, level deltas (ATP MST EVP HP DFP ATA LCK TP, cumulative EXP) and max stats by class."""

    def __init__(self, path=None):
        cands = [Path(path)] if path else [ROOT / "build/baserom.bin",
                                           ROOT / "tools" / "external" / "pso-solo-enhancement/newserv/system/tables/level-table-v1-v2.json"]
        for p in cands:
            if p.exists():
                (self._from_baserom if p.suffix == ".bin" else self._from_json)(p)
                self.source = str(p)
                return
        raise SystemExit("error: no level table (build/baserom.bin or newserv level-table-v1-v2.json; --level-table)")

    def _from_baserom(self, p):
        d = p.read_bytes()
        at = lambda addr: addr - 0x8C000000                        # noqa: E731
        self.base = [list(struct.unpack_from("<7H", d, at(0x8C293650) + c * 0xE)) for c in range(9)]
        self.max = [list(struct.unpack_from("<7H", d, at(0x8C2933C8) + c * 0x24)) for c in range(9)]
        self.deltas = [[struct.unpack_from("<8BI", d, at(0x8C32A148) + (c * 200 + lv) * 0xC) for lv in range(200)]
                       for c in range(9)]

    def _from_json(self, p):
        j = json.loads(re.sub(r"^\s*//.*$", "", p.read_text(), flags=re.M))
        self.base = [[b[k] for k in STAT_NAMES] for b in j["BaseStats"]]
        self.max = [[m[k] for k in STAT_NAMES] for m in j["MaxStats"]]
        self.deltas = [[tuple(e[k] for k in STAT_NAMES + ["TP", "EXP"]) for e in cls] for cls in j["LevelDeltas"]]

    def natural(self, cls, stored_level):
        s = list(self.base[cls])
        for lv in range(1, stored_level + 1):
            for i in range(7):
                s[i] += self.deltas[cls][lv][i]
        return s

    def exp(self, cls, stored_level):
        return self.deltas[cls][stored_level][8]


# --- profile ---------------------------------------------------------------------------------------

def u16s(d, off, n):
    return list(struct.unpack_from(f"<{n}H", d, off))


def show(d):
    cls = d[CHAR_CLASS]
    name = d[NAME:NAME + 16].split(b"\0")[0].decode("latin1", "replace")
    print(f"name {name!r}  class {CLASSES[cls] if cls < 9 else cls}  section "
          f"{SECTIONS[d[SECTION_ID]] if d[SECTION_ID] < 10 else d[SECTION_ID]}  class_flags 0x{struct.unpack_from('<I', d, CLASS_FLAGS)[0]:X}")
    lv, ex, me = struct.unpack_from("<3I", d, LEVEL)
    print(f"level {lv + 1} (stored {lv})  exp {ex}  meseta {me}  play time {struct.unpack_from('<I', d, PLAY_TIME)[0]} s")
    print("stats " + " ".join(f"{n}={v}" for n, v in zip(STAT_NAMES, u16s(d, STATS, 7))))
    print(f"materials: hp {d[INV + 1]} tp {d[INV + 2]}  language {d[INV + 3]}")
    techs = [(TECH_NAMES[i], d[TECHS + i] + d[INV_ITEMS + i * ITEM_SIZE + 2] + 1)
             for i in range(19) if d[TECHS + i] != 0xFF]
    print("techniques " + (", ".join(f"{n} {lv}" for n, lv in techs) or "none"))
    n = d[INV]
    print(f"inventory ({n} items)")
    for i in range(n):
        o = INV_ITEMS + i * ITEM_SIZE
        state, flags, data1, item_id = d[o], struct.unpack_from("<I", d, o + 4)[0], d[o + 8:o + 20], \
            struct.unpack_from("<I", d, o + 20)[0]
        print(f"  {i:2} state={state} flags=0x{flags:04X} data1={data1.hex()} id={item_id:08X} data2={d[o + 24:o + 28].hex()}")
    for diff, dn in enumerate(["Normal", "Hard", "Very Hard", "Ultimate"]):
        base = QUEST_FLAGS + diff * 0x80
        flags = [f for f in range(0x400) if d[base + (f >> 3)] & (0x80 >> (f & 7))]
        if flags:
            print(f"quest flags {dn}: " + " ".join(f"{f:03X}" for f in flags))


def set_flag(d, diff, flag):
    d[QUEST_FLAGS + diff * 0x80 + (flag >> 3)] |= 0x80 >> (flag & 7)


def set_tech(d, i, level0):
    """level0 = level - 1 (0xFF: not learnt); levels above 15 spill into the item's extension_data1."""
    ext = INV_ITEMS + i * ITEM_SIZE + 2
    if level0 <= 0x0E:
        d[TECHS + i], d[ext] = level0, 0
    else:
        d[TECHS + i], d[ext] = 0x0E, level0 - 0x0E


def add_item(d, data1, data2=b"\0\0\0\0"):
    n = d[INV]
    if n >= 30:
        raise SystemExit("error: inventory full (30 items)")
    o = INV_ITEMS + n * ITEM_SIZE
    used = {struct.unpack_from("<I", d, INV_ITEMS + i * ITEM_SIZE + 20)[0] for i in range(n)}
    new_id = max(used | {0x00010000}) + 1
    d[o] = 1                                       # state: in inventory, not equipped
    d[o + 1] = 0                                   # o+2 / o+3 (extension_data1/2) kept: tech levels, save flags
    struct.pack_into("<I", d, o + 4, 0)
    d[o + 8:o + 20] = data1.ljust(12, b"\0")[:12]
    struct.pack_into("<I", d, o + 20, new_id)
    d[o + 24:o + 28] = data2.ljust(4, b"\0")[:4]
    d[INV] = n + 1


def apply_profile(d, a, table):
    changes = []
    cls = d[CHAR_CLASS]
    if cls >= 9:
        raise SystemExit(f"error: unexpected class {cls}")
    android = bool(struct.unpack_from("<I", d, CLASS_FLAGS)[0] & 0x10) or cls in (2, 4, 5)
    force = cls in (6, 7, 8)
    level = a.level or (200 if a.profile in ("ruins", "falz") else None)
    if level:
        stored = max(1, min(200, level)) - 1
        old = struct.unpack_from("<I", d, LEVEL)[0]
        struct.pack_into("<I", d, LEVEL, stored)
        struct.pack_into("<I", d, EXP, table.exp(cls, stored))
        changes.append(f"level {old + 1} -> {stored + 1}, exp {table.exp(cls, stored)}")
        mode = a.stats or "natural"
        if mode != "keep":
            cur = u16s(d, STATS, 7)
            if mode == "natural":
                # keep what materials added on top of the natural stats of the old level
                bonus = [max(0, c - n) for c, n in zip(cur, table.natural(cls, old))]
                new = [n + b for n, b in zip(table.natural(cls, stored), bonus)]
            else:
                new = list(table.max[cls])
            new = [min(v, m) for v, m in zip(new, table.max[cls])]
            struct.pack_into("<7H", d, STATS, *new)
            changes.append("stats " + " ".join(f"{n} {o}->{v}" for n, o, v in zip(STAT_NAMES, cur, new)))
    meseta = a.meseta if a.meseta is not None else (999999 if a.profile in ("ruins", "falz") else None)
    if meseta is not None:
        struct.pack_into("<I", d, MESETA, meseta)
        changes.append(f"meseta {meseta}")
    if a.techs == "max" or (a.techs is None and a.profile in ("ruins", "falz")):
        if android:
            changes.append("techniques: android, none")
        else:
            cap = 0x1D if force else 0x0E          # MaxTechLevels of item-parameter-table-dc-v2 (level 30 / 15)
            for i in range(19):
                set_tech(d, i, 0 if i in (14, 17) else cap)   # Ryuker, Reverser: level 1 only
            changes.append(f"techniques: all, level {cap + 1} (Ryuker/Reverser 1)")
    if a.profile in ("ruins", "falz") and not a.no_items:
        for tname, code in TEST_TOOLS:
            data1 = bytes.fromhex(code) + bytes([0, 0, TOOL_STACK])
            n = d[INV]
            existing = [i for i in range(n) if d[INV_ITEMS + i * ITEM_SIZE + 8:INV_ITEMS + i * ITEM_SIZE + 11] == data1[:3]]
            if existing:
                d[INV_ITEMS + existing[0] * ITEM_SIZE + 8 + 5] = TOOL_STACK
            else:
                add_item(d, data1)
        changes.append("tools: " + ", ".join(f"{n} x{TOOL_STACK}" for n, _ in TEST_TOOLS))
    for spec in a.add_item or []:
        raw = bytes.fromhex(spec.replace(" ", ""))
        add_item(d, raw[:12], raw[12:16])
        changes.append(f"item {raw.hex()}")
    flags = []
    if a.profile in ("ruins", "falz"):
        flags += STORY_FLAGS_RUINS
    if a.profile == "falz":
        flags += FLAGS_FALZ
    flags += [int(f, 16) for f in (a.flag or [])]
    if flags:
        diffs = range(4) if a.all_difficulties else range(1)
        for diff in diffs:
            for f in flags:
                set_flag(d, diff, f)
        changes.append(f"quest flags {' '.join(f'{f:03X}' for f in flags)} in "
                       f"{'all difficulties' if a.all_difficulties else 'Normal'}")
    return changes


def write_image(img, e, raw, h, enc_new, out, inputs):
    out = Path(out)
    if any(out.resolve() == Path(i).resolve() for i in inputs):
        raise SystemExit("error: refusing to write over the input image")
    off = h["data_offset"]
    new_raw = fix_vms_crc(raw[:off] + enc_new + raw[off + STRUCT_SIZE:])
    img.replace_data(e, new_raw)
    errs = img.check()
    if errs:
        raise SystemExit("error: output image fails --check: " + "; ".join(errs))
    out.write_bytes(img.d)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("image", help="input VMU image (Flycast vmu_save_A1.bin or VMU Pro .vmu): read only")
    ap.add_argument("-o", "--output", help="new VMU image to write")
    ap.add_argument("--serial", help="DC serial number (hex), the round-1 key")
    ap.add_argument("--flash", help="Dreamcast flash image (Flycast dc_nvmem.bin): keys N2 then N1")
    ap.add_argument("--account-json", help="newserv account/license JSON: try every SerialNumber in it")
    ap.add_argument("--file-name", default=CHAR_FILE_NAME)
    ap.add_argument("--show", action="store_true", help="print the decoded character and exit")
    ap.add_argument("--roundtrip", action="store_true", help="decrypt + re-encrypt unchanged, compare bytes")
    ap.add_argument("--dump-plain", help="write the decrypted file (keep it out of the repository)")
    ap.add_argument("--profile", choices=["keep", "ruins", "falz"], default="keep")
    ap.add_argument("--level", type=int, help="1..200")
    ap.add_argument("--stats", choices=["natural", "max", "keep"],
                    help="natural (default): level table + material bonus; max: class maximum")
    ap.add_argument("--meseta", type=int)
    ap.add_argument("--techs", choices=["max", "keep"])
    ap.add_argument("--no-items", action="store_true", help="profile without added tools")
    ap.add_argument("--add-item", action="append", help="12-byte data1 (+ 4-byte data2) in hex")
    ap.add_argument("--flag", action="append", help="extra quest flag (hex), e.g. 0035")
    ap.add_argument("--all-difficulties", action="store_true", help="set the quest flags in the 4 difficulties")
    ap.add_argument("--level-table", help="build/baserom.bin or newserv level-table-v1-v2.json")
    ap.add_argument("--rekey-serial", help="re-encrypt for a console registered with this serial (hex)")
    ap.add_argument("--rekey-flash", help="re-encrypt for the console of this flash image (dc_nvmem.bin)")
    ap.add_argument("--new-round2-seed", action="store_true",
                    help="draw a new round-2 seed, as the game does (default: keep the old one)")
    a = ap.parse_args()
    if a.output and Path(a.output).resolve() == Path(a.image).resolve():
        raise SystemExit("error: the output must be a new image, not the input")
    if a.output and Path(a.output).exists():
        raise SystemExit(f"error: {a.output} exists; choose a new name")

    img, e, raw, h, enc, serial, label, plain = open_char(a)
    print(f"{a.image}: {e.name.strip()} decrypted (key: {label})", file=sys.stderr)
    round2 = struct.unpack_from("<I", plain, ROUND2_OFF)[0]
    if a.dump_plain:
        Path(a.dump_plain).write_bytes(plain)
    if a.roundtrip:
        again = encrypt(plain, serial, round2)
        ok = again == enc
        print(f"round trip (decrypt -> encrypt, round-2 seed {round2:08X}): {'identical' if ok else 'DIFFERENT'}")
        return 0 if ok else 1
    if a.show or not a.output:
        show(plain)
        if not a.output:
            return 0
    if a.output and not any([a.profile != "keep", a.level, a.stats, a.meseta is not None, a.techs,
                             a.add_item, a.flag, a.rekey_serial, a.rekey_flash, a.new_round2_seed]):
        print("note: no change requested; the output is a byte copy of the input", file=sys.stderr)
    table = LevelTable(a.level_table)
    print(f"level table: {table.source}", file=sys.stderr)
    d = bytearray(plain)
    for c in apply_profile(d, a, table):
        print("  " + c)
    seed = int.from_bytes(os.urandom(4), "little") if a.new_round2_seed else round2
    rk_label, key = target_key(a, serial)
    if rk_label:
        print(f"  re-encrypted for another console (key: {rk_label})")
    enc_new = encrypt(d, key, seed)
    decrypt(enc_new, key)                          # self-check: CRC verifies
    write_image(img, e, raw, h, enc_new, a.output, [a.image])
    print(f"-> {a.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
