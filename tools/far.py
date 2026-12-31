"""FAR archive: table of (sector, size) u32 pairs, zero-terminated, 2048-byte sectors.

  py -3.11 tools/far.py unpack IN.FAR OUTDIR
"""
import os, struct, sys
SEC = 2048

def read(b):
    first = struct.unpack_from("<I", b, 0)[0] * SEC
    out = []
    for p in range(0, first, 8):
        o, s = struct.unpack_from("<II", b, p)
        if not o and not s:
            break
        out.append(b[o * SEC:o * SEC + s])
        assert len(out[-1]) == s
    return out

def rebuild(b, new):
    """Copy archive b with members {index: bytes} replaced. Unchanged members keep their original padding
    (the retail packer left stale buffer bytes there), so rebuild(b, {}) == b."""
    first = struct.unpack_from("<I", b, 0)[0]
    n = len(read(b))
    ent = [struct.unpack_from("<II", b, i * 8) for i in range(n)]
    assert all(0 <= i < n for i in new)
    tab, body, sec = bytearray(b[:first * SEC]), [], first
    for i, (o, s) in enumerate(ent):
        k = (s + SEC - 1) // SEC
        if i in new:
            it = new[i]; s = len(it); k = (s + SEC - 1) // SEC
            raw = it + b"\0" * (-s % SEC)
        else:
            raw = b[o * SEC:(o + k) * SEC]
            if i < n - 1 and any(q[1] for q in ent[i + 1:]): raw = raw.ljust(k * SEC, b"\0")
        struct.pack_into("<II", tab, i * 8, sec, s)
        body.append(raw); sec += k
    return bytes(tab) + b"".join(body)

if __name__ == "__main__":
    b = open(sys.argv[2], "rb").read()
    items = read(b)
    print(sys.argv[2], len(items), "items; rebuild identical:", rebuild(b, {}) == b)
    os.makedirs(sys.argv[3], exist_ok=True)
    for i, it in enumerate(items):
        open(os.path.join(sys.argv[3], f"{i:03d}.bin"), "wb").write(it)
