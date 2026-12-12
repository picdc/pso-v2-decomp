#!/usr/bin/env python3
"""Read and rewrite the ISO9660 files of the Enhancement Pack CDI (phase 142, docs/247-extension-1.md).

The CDI (DiscJuggler 3.5, version word 0x80000006) has two sessions with one Mode 2 data track
each; the game is on the last track (session 2). Sectors are raw 2336-byte Mode 2 form 1 blocks
(subheader 8, data 2048, EDC 4, ECC 276; docs/244-image-1.md). The ISO9660 extents are absolute
LBAs; the track starts at its `start_lba` (105000 here), read in the track descriptor at the end of
the CDI.

What the tool knows how to do:
  --list                  tracks, free tail of the last track, files (LBA, sectors, size)
  --extract NAME OUT      copy a file out of the CDI
  --replace NAME=PATH     replace a file. Same sector count or fewer: in place. More: the files
                          that lie in the way (right after the file) move just after its new end,
                          into the free tail of the track. The track itself does not grow (its
                          length and the CDI tail stay identical).
  --add /DIR/NAME=PATH    add a new file (phase 144). Its directory record goes at the end of the
                          directory, in the free bytes of its existing sectors (the directory does
                          not grow, so the name must sort after every name already there); its
                          data goes into the free tail of the track, after the replaced and moved
                          files.
  --out OUT.cdi           output (a copy of the input with the changed sectors)

Every written sector gets the form 1 subheader (00000800 00000800) and its EDC/ECC
(tools/cdi_patch.py). The directory records (extent, size, both byte orders) and, if a file now
ends beyond it, the volume space size of the PVD are updated. The output is read back: the ISO
is walked again from the output CDI and every file is compared with what was expected.

Free tail: sectors after the last sector used by the volume (system area, descriptors, path
tables, directories, files) whose subheader is form 1 and whose data is zero. The two run-out
sectors at the end of the track (form 2 subheader 00002000) are not used.

The output image contains the game: keep it out of the repository.

Usage:
  python3 -I tools/cdi_iso.py --cdi IN.cdi --list
  python3 -I tools/cdi_iso.py --cdi IN.cdi --extract DP_ADDRESS.JPN out.bin
  python3 -I tools/cdi_iso.py --cdi IN.cdi --replace DP_ADDRESS.JPN=new.jpn --out OUT.cdi
  python3 -I tools/cdi_iso.py --cdi IN.cdi --add /PSO/QUEST/ZONE144_E.BIN=q.bin --out OUT.cdi
"""
import argparse
import hashlib
import importlib.util
import os
import shutil
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SECTOR = 2336
DATA = 2048
SUB = 8
FORM1 = bytes.fromhex("0000080000000800")
MARK = bytes([0, 0, 1, 0, 0, 0, 0xFF, 0xFF, 0xFF, 0xFF])


def _cdi_patch():
    spec = importlib.util.spec_from_file_location("cdi_patch", os.path.join(HERE, "cdi_patch.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


seal = _cdi_patch().seal


def read_tracks(f):
    """Track descriptors of a DiscJuggler CDI (v2, v3, v3.5), as cdirip reads them."""
    f.seek(0, 2)
    size = f.tell()
    f.seek(size - 8)
    ver, hdr = struct.unpack("<II", f.read(8))
    if ver not in (0x80000004, 0x80000005, 0x80000006):
        raise SystemExit(f"CDI : version {ver:08X} inconnue")
    f.seek(size - hdr if ver == 0x80000006 else hdr)

    def rd(n):
        return f.read(n)

    def u32():
        return struct.unpack("<I", rd(4))[0]

    tracks, pos = [], 0
    nsess = struct.unpack("<H", rd(2))[0]
    for s in range(nsess):
        nt = struct.unpack("<H", rd(2))[0]
        for _ in range(nt):
            if u32():
                rd(8)
            if rd(10) != MARK or rd(10) != MARK:
                raise SystemExit("CDI : marque de piste absente")
            rd(4)
            rd(rd(1)[0])
            rd(11 + 4 + 4)
            if u32() == 0x80000000:
                rd(8)
            rd(2)
            pregap, length = u32(), u32()
            rd(6)
            mode = u32()
            rd(12)
            start, total = u32(), u32()
            rd(16)
            ssize = {0: 2048, 1: 2336, 2: 2352, 4: 2448}[u32()]
            rd(29)
            if ver != 0x80000004:
                rd(5)
                if u32() == 0xFFFFFFFF:
                    rd(78)
            tracks.append(dict(session=s + 1, mode=mode, sector=ssize, pregap=pregap, length=length,
                               start=start, total=total, data=pos + pregap * ssize))
            pos += total * ssize
        rd(4 + 8 + (0 if ver == 0x80000004 else 1))
    return dict(version=ver, size=size, tracks=tracks, data_end=pos)


class CdiIso:
    """ISO9660 volume of the last data track of a CDI."""

    def __init__(self, path):
        self.path = path
        self.f = open(path, "rb")
        self.cdi = read_tracks(self.f)
        t = self.cdi["tracks"][-1]
        if t["mode"] != 2 or t["sector"] != SECTOR:
            raise SystemExit(f"dernière piste : mode {t['mode']}, secteurs de {t['sector']} (attendu Mode 2, 2336)")
        self.track = t
        self.base = t["start"]
        self.end = t["start"] + t["length"]          # first LBA after the track
        pvd = self.data(self.base + 16)
        if pvd[:6] != b"\x01CD001":
            raise SystemExit("PVD absent au secteur 16 de la piste")
        self.pvd_lba = self.base + 16
        self.volume_space = struct.unpack_from("<I", pvd, 80)[0]
        self.pt_size = struct.unpack_from("<I", pvd, 132)[0]
        self.pt_l = struct.unpack_from("<I", pvd, 140)[0]
        self.pt_m = struct.unpack_from(">I", pvd, 148)[0]
        root = pvd[156:190]
        self.root = (struct.unpack_from("<I", root, 2)[0], struct.unpack_from("<I", root, 10)[0])
        self.files = {}      # path -> dict(lba, size, rec_lba, rec_off)
        self.dirs = []       # (lba, size)
        self.dir_paths = {}  # "/PSO/" -> (lba, size)
        self._walk(*self.root, "/")

    def offset(self, lba):
        if not self.base <= lba < self.end:
            raise SystemExit(f"LBA {lba} hors de la piste {self.base}..{self.end - 1}")
        return self.track["data"] + (lba - self.base) * SECTOR

    def raw(self, lba, n=1):
        self.f.seek(self.offset(lba))
        return self.f.read(n * SECTOR)

    def data(self, lba, n=1):
        r = self.raw(lba, n)
        return b"".join(r[i * SECTOR + SUB:i * SECTOR + SUB + DATA] for i in range(n))

    def _walk(self, lba, size, path):
        self.dirs.append((lba, size))
        self.dir_paths[path] = (lba, size)
        nsec = (size + DATA - 1) // DATA
        for k in range(nsec):
            sec = self.data(lba + k)
            i = 0
            while i < DATA:
                n = sec[i]
                if n == 0:
                    break
                e = sec[i:i + n]
                x, s, flags = struct.unpack_from("<I", e, 2)[0], struct.unpack_from("<I", e, 10)[0], e[25]
                name = e[33:33 + e[32]]
                if name not in (b"\0", b"\1"):
                    name = name.decode("ascii").split(";")[0]
                    if flags & 2:
                        self._walk(x, s, path + name + "/")
                    else:
                        self.files[path + name] = dict(lba=x, size=s, rec_lba=lba + k, rec_off=i)
                i += n

    def find(self, name):
        key = name if name.startswith("/") else "/" + name
        hit = [p for p in self.files if p.upper() == key.upper()]
        if len(hit) != 1:
            raise SystemExit(f"fichier {name} introuvable dans l'ISO")
        return hit[0]

    def read_file(self, name):
        e = self.files[self.find(name)]
        return self.data(e["lba"], (e["size"] + DATA - 1) // DATA)[:e["size"]]

    def used(self):
        """LBA -> owner of every sector used by the volume."""
        own = {}
        for k in range(17):
            own[self.base + k] = "system/PVD"
        k = self.base + 17
        while True:                                   # descriptor set (terminator 0xFF)
            own[k] = "descripteur"
            if self.data(k)[0] == 0xFF:
                break
            k += 1
        for start in (self.pt_l, self.pt_m):
            for j in range((self.pt_size + DATA - 1) // DATA):
                own[start + j] = "table des chemins"
        for lba, size in self.dirs:
            for j in range((size + DATA - 1) // DATA):
                own[lba + j] = "répertoire"
        for p, e in self.files.items():
            for j in range(max(1, (e["size"] + DATA - 1) // DATA)):
                own[e["lba"] + j] = p
        return own

    def free_tail(self):
        """(first, last) LBAs of the free sectors after the last used one (form 1, zero data)."""
        last = max(self.used())
        first, k = last + 1, last + 1
        while k < self.end:
            r = self.raw(k)
            if r[:SUB] != FORM1 or any(r[SUB:SUB + DATA]):
                break
            k += 1
        return first, k - 1


def plan_replace(iso, name, size):
    """Return ([(path, old lba, new lba)], new lba of NAME) or raise."""
    path = iso.find(name)
    e = iso.files[path]
    need = (size + DATA - 1) // DATA
    have = (e["size"] + DATA - 1) // DATA
    if need <= have:
        return [], e["lba"]
    tail0, tail1 = iso.free_tail()
    used = iso.used()
    want = range(e["lba"] + have, e["lba"] + need)
    movers = []
    for lba in want:
        o = used.get(lba)
        if o is None:
            continue
        if o not in iso.files or o == path:
            raise SystemExit(f"{name} : le secteur {lba} appartient à {o} (non déplaçable)")
        if o not in movers:
            movers.append(o)
    # movers go right after the grown file, in their order (the volume space of the PVD changes
    # only if they end beyond it)
    moved, nxt = [], e["lba"] + need
    for p in movers:
        n = max(1, (iso.files[p]["size"] + DATA - 1) // DATA)
        moved.append((p, iso.files[p]["lba"], nxt))
        nxt += n
    old_of_movers = {iso.files[p]["lba"] + j for p in movers
                     for j in range(max(1, (iso.files[p]["size"] + DATA - 1) // DATA))}
    if nxt - 1 > tail1:
        room = (tail1 + 1 - e["lba"] - (nxt - e["lba"] - need)) * DATA
        raise SystemExit(f"{name} : {size} octets, place {room} octets au plus (marge de la piste : "
                         f"{tail1 - tail0 + 1} secteurs libres, {tail0}..{tail1})")
    for lba in range(e["lba"] + have, nxt):
        o = used.get(lba)
        if not (tail0 <= lba <= tail1 or lba in old_of_movers):
            raise SystemExit(f"{name} : secteur {lba} non libre ({o})")
    return moved, e["lba"]


def _dir_records(sec):
    """[(offset, length, name)] of the records of one directory sector."""
    out, i = [], 0
    while i < DATA and sec[i]:
        n = sec[i]
        out.append((i, n, sec[i + 33:i + 33 + sec[i + 32]]))
        i += n
    return out


def write(iso, out, replace, add=None):
    """replace: {name: bytes}; add: {"/DIR/NAME": bytes} (new files). Writes OUT, returns a
    summary."""
    add = add or {}
    sectors = {}               # lba -> 2048 bytes of data (form 1)
    recs = {}                  # rec_lba -> bytearray(2048)
    summary = []
    keep = {}                  # moved files: path -> content (read back after the write)

    def rec_sector(lba):
        if lba not in recs:
            recs[lba] = bytearray(iso.data(lba))
        return recs[lba]

    def set_record(path, lba, size):
        e = iso.files[path]
        s = rec_sector(e["rec_lba"])
        o = e["rec_off"]
        struct.pack_into("<I", s, o + 2, lba)
        struct.pack_into(">I", s, o + 6, lba)
        struct.pack_into("<I", s, o + 10, size)
        struct.pack_into(">I", s, o + 14, size)

    new_end = max(iso.used()) + 1
    for name, blob in replace.items():
        moved, lba = plan_replace(iso, name, len(blob))
        for p, old, new in moved:
            n = max(1, (iso.files[p]["size"] + DATA - 1) // DATA)
            content = iso.data(old, n)
            keep[p] = content[:iso.files[p]["size"]]
            for j in range(n):
                sectors[new + j] = content[j * DATA:(j + 1) * DATA]
            set_record(p, new, iso.files[p]["size"])
            summary.append(f"{p} : déplacé de {old}..{old + n - 1} à {new}..{new + n - 1}")
            new_end = max(new_end, new + n)
            iso.files[p] = dict(iso.files[p], lba=new)
        path = iso.find(name)
        n = (len(blob) + DATA - 1) // DATA
        pad = blob + bytes(n * DATA - len(blob))
        for j in range(n):
            sectors[lba + j] = pad[j * DATA:(j + 1) * DATA]
        set_record(path, lba, len(blob))
        old_n = (iso.files[path]["size"] + DATA - 1) // DATA
        summary.append(f"{path} : {iso.files[path]['size']} -> {len(blob)} octets, "
                       f"secteurs {lba}..{lba + n - 1} ({old_n} -> {n})")
        new_end = max(new_end, lba + n)
        iso.files[path] = dict(iso.files[path], size=len(blob))
    tail0, tail1 = iso.free_tail()
    nxt = max(new_end, tail0)
    for full in sorted(add, key=str.upper):
        blob = add[full]
        d, _, name = full.upper().rpartition("/")
        d += "/"
        if d not in iso.dir_paths:
            raise SystemExit(f"{full} : répertoire {d} absent")
        if any(p.upper() == full.upper() for p in iso.files):
            raise SystemExit(f"{full} : existe déjà (utiliser --replace)")
        ident = (name + ";1").encode("ascii")
        if not (1 <= len(name) <= 30) or not all(c.isalnum() or c in "_." for c in name):
            raise SystemExit(f"{full} : nom ISO9660 invalide")
        dlba, dsize = iso.dir_paths[d]
        nsec = (dsize + DATA - 1) // DATA
        last, tmpl = None, None
        for k in range(nsec):
            for off, n, nm in _dir_records(rec_sector(dlba + k)):
                if nm not in (b"\0", b"\1"):
                    if nm.upper() >= ident:
                        raise SystemExit(f"{full} : {nm.decode()} se range après {name} "
                                         f"(seule une insertion en fin de répertoire est prévue)")
                    if not rec_sector(dlba + k)[off + 25] & 2:
                        tmpl = bytes(rec_sector(dlba + k)[off:off + n])
                last = (k, off + n)
        if tmpl is None:
            raise SystemExit(f"{full} : aucun fichier modèle dans {d}")
        reclen = 33 + len(ident) + (1 - len(ident) % 2)
        k, end = last
        if end + reclen > DATA:
            k, end = k + 1, 0
            if k >= nsec:
                raise SystemExit(f"{full} : répertoire {d} plein ({nsec} secteurs)")
        n = max(1, (len(blob) + DATA - 1) // DATA)
        if nxt + n - 1 > tail1:
            raise SystemExit(f"{full} : {len(blob)} octets, marge de la piste épuisée ({tail0}..{tail1})")
        rec = bytearray(reclen)
        rec[0] = reclen
        struct.pack_into("<I", rec, 2, nxt)
        struct.pack_into(">I", rec, 6, nxt)
        struct.pack_into("<I", rec, 10, len(blob))
        struct.pack_into(">I", rec, 14, len(blob))
        rec[18:25] = tmpl[18:25]                      # date of a sibling file
        rec[25] = 0
        rec[28:32] = tmpl[28:32]                      # volume sequence number
        rec[32] = len(ident)
        rec[33:33 + len(ident)] = ident
        s = rec_sector(dlba + k)
        s[end:end + reclen] = rec
        pad = blob + bytes(n * DATA - len(blob))
        for j in range(n):
            sectors[nxt + j] = pad[j * DATA:(j + 1) * DATA]
        key = d + name
        iso.files[key] = dict(lba=nxt, size=len(blob), rec_lba=dlba + k, rec_off=end)
        summary.append(f"{key} : ajouté, {len(blob)} octets, secteurs {nxt}..{nxt + n - 1}, "
                       f"enregistrement en {dlba + k}+{end}")
        nxt += n
        new_end = max(new_end, nxt)
    vs_end = iso.base + iso.volume_space
    if new_end > vs_end:
        pvd = rec_sector(iso.pvd_lba)
        vs = new_end - iso.base
        struct.pack_into("<I", pvd, 80, vs)
        struct.pack_into(">I", pvd, 84, vs)
        summary.append(f"PVD : taille du volume {iso.volume_space} -> {vs} secteurs")
    for lba, s in recs.items():
        if lba in sectors:
            raise SystemExit(f"secteur {lba} écrit deux fois")
        sectors[lba] = bytes(s)
    tmp = out + ".tmp"
    shutil.copyfile(iso.path, tmp)
    with open(tmp, "r+b") as fo:
        for lba in sorted(sectors):
            fo.seek(iso.offset(lba))
            fo.write(seal(FORM1 + sectors[lba]))
    os.replace(tmp, out)
    summary.append(f"secteurs réécrits : {len(sectors)}")
    return summary, sorted(sectors), keep


def verify(out, expected, written):
    """Walk the ISO of OUT again; every file in `expected` ({name: bytes}) must read back equal;
    every written sector must have a correct EDC/ECC; the CDI tail must be unchanged in size."""
    iso = CdiIso(out)
    ok = True
    for name, blob in expected.items():
        got = iso.read_file(name)
        same = got == blob
        ok &= same
        print(f"relecture {name} : {len(got)} octets, {'identique' if same else 'DIFFÉRENT'}")
    bad = [lba for lba in written if seal(iso.raw(lba)[:SUB + DATA]) != iso.raw(lba)]
    print(f"EDC/ECC des {len(written)} secteurs écrits : {'OK' if not bad else f'{len(bad)} faux'}")
    used = iso.used()
    over = [lba for lba in used if lba >= iso.end - 2]
    if over:
        print(f"secteurs utilisés dans la fin de piste : {over[:4]}")
    return ok and not bad and not over


def sha1(path):
    h = hashlib.sha1()
    with open(path, "rb") as f:
        for blk in iter(lambda: f.read(1 << 20), b""):
            h.update(blk)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cdi", required=True)
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--extract", nargs=2, metavar=("NAME", "OUT"))
    ap.add_argument("--replace", action="append", default=[], metavar="NAME=PATH")
    ap.add_argument("--add", action="append", default=[], metavar="/DIR/NAME=PATH")
    ap.add_argument("--out")
    a = ap.parse_args()
    iso = CdiIso(os.path.expanduser(a.cdi))
    if a.list:
        for t in iso.cdi["tracks"]:
            print(f"session {t['session']} : mode {t['mode']}, secteurs de {t['sector']}, prégap {t['pregap']}, "
                  f"longueur {t['length']}, LBA {t['start']}..{t['start'] + t['length'] - 1}, CDI +0x{t['data']:X}")
        t0, t1 = iso.free_tail()
        print(f"volume : base {iso.base}, taille déclarée {iso.volume_space} secteurs (fin {iso.base + iso.volume_space}), "
              f"dernier secteur utilisé {t0 - 1}")
        print(f"marge : {t1 - t0 + 1} secteurs libres {t0}..{t1} ({(t1 - t0 + 1) * DATA} octets) ; "
              f"fin de piste {t1 + 1}..{iso.end - 1} ({iso.end - 1 - t1} secteurs non libres)")
        for p, e in sorted(iso.files.items(), key=lambda kv: kv[1]["lba"])[-6:]:
            print(f"  {e['lba']:7d} {(e['size'] + DATA - 1) // DATA:6d} {e['size']:10d} {p}")
    if a.extract:
        open(a.extract[1], "wb").write(iso.read_file(a.extract[0]))
        print(f"{a.extract[0]} -> {a.extract[1]}")
    if a.replace or a.add:
        if not a.out:
            raise SystemExit("--replace/--add demande --out")
        rep, new = {}, {}
        for r in a.replace:
            n, p = r.split("=", 1)
            rep[n] = open(p, "rb").read()
        for r in a.add:
            n, p = r.split("=", 1)
            new[n] = open(p, "rb").read()
        summary, written, moved = write(iso, a.out, rep, new)
        print("\n".join(summary))
        ok = verify(a.out, dict(rep, **moved, **new), written)
        print(f"{a.out} : sha1 {sha1(a.out)}")
        return 0 if ok else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
