"""Take the console's main memory (16 MB from 8C000000) out of a saved state.

  py -3.11 tools/ramdump.py FILE.state OUT.bin      also usable as a module: ram(path) -> bytes
The state is found in SESSION's profile folder (tools/play.py prints the folder; command `save N` writes NAME_N.state).
A state is a FLYSAVE header, then RZIP: chunk size, total size, then (length, zlib data) for each chunk."""
import re, struct, sys, zlib
def unpack(p):
    b = open(p, "rb").read(); i = b.index(b"#RZIPv"); size, total = struct.unpack_from("<IQ", b, i + 8); i += 20; out = bytearray()
    while len(out) < total: n, = struct.unpack_from("<I", b, i); out += zlib.decompress(b[i + 4:i + 4 + n]); i += 4 + n
    return bytes(out)
def ram(p):
    s = unpack(p); k = s.index(b"GRAPH.FAR\0\0\0CHARA.FAR"); base = k - 0x4BB3C - 0x0                     # these names sit at 8C04BB3C
    return s[base:base + 0x1000000]
if __name__ == "__main__": open(sys.argv[2], "wb").write(ram(sys.argv[1]))
