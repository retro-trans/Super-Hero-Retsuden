"""Write changed files into a copy of track 3.

A file that still fits in front of the next one stays where it was; otherwise it moves to the empty sectors in front of
the first file and only its directory record changes. 1ST_READ.BIN is the last file and grows in place (the boot file has
to stay in the outer area; its slot reaches the end of the track, 549150).
"""
import os, shutil, struct, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gdrom, mode1_sector
BASE = gdrom.T3_LBA
FREE, FREE_END = 45600, 145200      # all zero on the retail disc (checked in write)

def records(disc):
    """{file path: (sector, offset) of its directory record}"""
    out = {}
    def walk(lba, size, prefix):
        d = disc.read(lba, size); p = 0
        while p < size:
            n = d[p]
            if not n: p = (p // 2048 + 1) * 2048; continue
            flba, fsize = struct.unpack_from("<I4xI", d, p + 2)
            name = d[p + 33:p + 33 + d[p + 32]]
            if name not in (b"\0", b"\1"):
                full = prefix + name.decode("ascii").split(";")[0]
                if d[p + 25] & 2: walk(flba, fsize, full + "/")
                else: out[full] = (lba + p // 2048, p % 2048)
            p += n
    walk(*struct.unpack_from("<I4xI", disc.read(BASE + 16, 2048), 158), "")
    return out

def sectors(lba, data):
    n = (len(data) + 2047) // 2048
    raw = np.zeros((n, 2352), np.uint8)
    raw[:, 0:12] = np.frombuffer(mode1_sector.SYNC, np.uint8)
    a = np.arange(n) + lba + 150
    for k, v in enumerate((a // 4500, a // 75 % 60, a % 75)): raw[:, 12 + k] = (v // 10 << 4) | v % 10
    raw[:, 15] = 1
    raw[:, 16:2064] = np.frombuffer(data.ljust(n * 2048, b"\0"), np.uint8).reshape(n, 2048)
    return mode1_sector.regenerate(raw.tobytes())

def write(src, dst, changed, alias={}):
    """changed: {disc path: bytes}. alias: {disc path: other path whose data it shows instead} (tests only). dst is created from src if needed and then updated."""
    if not os.path.exists(dst) or os.path.getsize(dst) != os.path.getsize(src): shutil.copyfile(src, dst)
    orig = gdrom.Disc(src); rec = records(orig); at = FREE; dirs = {}; log = []
    end = BASE + orig.nsec
    starts = sorted({struct.unpack_from("<I", orig.read(s, 2048), o + 2)[0] for s, o in rec.values()} | {end})
    with open(dst, "r+b") as f:
        def put(lba, data): f.seek((lba - BASE) * 2352); f.write(sectors(lba, data))
        for name, data in sorted(changed.items()):
            sec, off = rec[name]
            d = dirs.setdefault(sec, bytearray(orig.read(sec, 2048)))
            lba = struct.unpack_from("<I", d, off + 2)[0]; n = (len(data) + 2047) // 2048
            if lba + n > next(s for s in starts if s > lba):
                assert name != "1ST_READ.BIN", "boot file outgrew the disc"
                lba = at; at += n
                assert at <= FREE_END and not any(orig.read(lba, n * 2048)), "padding is not empty"
            struct.pack_into("<I", d, off + 2, lba); struct.pack_into(">I", d, off + 6, lba)
            struct.pack_into("<I", d, off + 10, len(data)); struct.pack_into(">I", d, off + 14, len(data))
            put(lba, data); log.append((name, lba, len(data)))
        for a, b in alias.items():
            (sa, oa), (sb, ob) = rec[a], rec[b]; d = dirs.setdefault(sb, bytearray(orig.read(sb, 2048))); e = dirs.setdefault(sa, bytearray(orig.read(sa, 2048)))
            e[oa + 2:oa + 18] = d[ob + 2:ob + 18]
        for sec in {s for s, _ in rec.values()} | set(dirs): put(sec, bytes(dirs.get(sec, orig.read(sec, 2048))))
    return log
