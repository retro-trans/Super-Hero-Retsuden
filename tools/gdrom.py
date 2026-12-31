"""Read-only access to the GD-ROM image (track 3, MODE1/2352, LBA 45000).

  py -3.11 tools/gdrom.py list            list every file (LBA, size, path)
  py -3.11 tools/gdrom.py extract OUTDIR  extract every file
"""
import os, struct, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NAME = "Tokusatsu Bouken Katsugeki Super Hero Retsuden (Japan)"
T3_LBA = 45000

class Disc:
    def __init__(self, path=None):
        self.path = path or os.path.join(ROOT, NAME + " (Track 3).bin")
        self.f = open(self.path, "rb")
        self.nsec = os.path.getsize(self.path) // 2352

    def read(self, lba, size):
        n = (size + 2047) // 2048
        self.f.seek((lba - T3_LBA) * 2352)
        raw = self.f.read(n * 2352)
        return b"".join(raw[i * 2352 + 16:i * 2352 + 2064] for i in range(n))[:size]

    def files(self):
        pvd = self.read(T3_LBA + 16, 2048)
        assert pvd[:6] == b"\x01CD001"
        lba, = struct.unpack_from("<I", pvd, 156 + 2)
        size, = struct.unpack_from("<I", pvd, 156 + 10)
        yield from self._walk(lba, size, "")

    def _walk(self, lba, size, prefix):
        d = self.read(lba, size)
        p = 0
        while p < size:
            n = d[p]
            if not n:
                p = (p // 2048 + 1) * 2048
                continue
            flba, = struct.unpack_from("<I", d, p + 2)
            fsz, = struct.unpack_from("<I", d, p + 10)
            nm = d[p + 33:p + 33 + d[p + 32]]
            if nm not in (b"\0", b"\1"):
                s = nm.decode("cp932", "replace").split(";")[0]
                if d[p + 25] & 2:
                    yield from self._walk(flba, fsz, prefix + s + "/")
                else:
                    yield prefix + s, flba, fsz
            p += n

if __name__ == "__main__":
    disc = Disc()
    for name, lba, size in sorted(disc.files(), key=lambda x: x[1]):
        if sys.argv[1] == "list":
            print(f"{lba:7d} {size:10d} {name}")
        else:
            out = os.path.join(sys.argv[2], *name.split("/"))
            os.makedirs(os.path.dirname(out), exist_ok=True)
            disc.f.seek(0)
            with open(out, "wb") as o:
                o.write(disc.read(lba, size))
