"""SH-4 disassembler with literal-pool annotation.
  py -3.11 tools/sh4dis.py ADDR[:END] ...   print (hex addresses)
  py -3.11 tools/sh4dis.py --all OUT        full linear listing
  py -3.11 tools/sh4dis.py --refs ADDR      literal pool words equal to ADDR and the code loading them
"""
import os, re, struct, sys
import capstone as C
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXE = os.environ.get("EXE", os.path.join(ROOT, "work/source/disc/1ST_READ.BIN"))
BASE = 0x8C010000
b = open(EXE, "rb").read()
md = C.Cs(C.CS_ARCH_SH, C.CS_MODE_SH4A | C.CS_MODE_SHFPU | C.CS_MODE_LITTLE_ENDIAN)
md.skipdata = False
def cstr(a):
    o = a - BASE
    if 0 <= o < len(b):
        e = b.find(b"\0", o)
        s = b[o:e]
        if 3 < len(s) < 60 and all(32 <= c < 127 for c in s): return s.decode()
def ins(a):
    o = a - BASE
    w, = struct.unpack_from("<H", b, o)
    if w >> 12 == 0xD:
        t = (a & ~3) + 4 + (w & 255) * 4
        if t - BASE + 4 <= len(b):
            v, = struct.unpack_from("<I", b, t - BASE)
            s = cstr(v)
            return f"mov.l {v:#x},r{w>>8&15}" + (f"  ; {s!r}" if s else "")
    if w >> 12 == 0x9:
        t = a + 4 + (w & 255) * 2
        if t - BASE + 2 <= len(b):
            v, = struct.unpack_from("<h", b, t - BASE)
            return f"mov.w {v:#x},r{w>>8&15}"
    if w >> 8 == 0xC7: return f"mova {(a & ~3) + 4 + (w & 255) * 4:#x},r0"
    for i in md.disasm(b[o:o+2], a): return f"{i.mnemonic} {i.op_str}"
    return f".word {w:#06x}"
def dump(s, e, f=sys.stdout):
    for a in range(s, e, 2):
        print(f"{a:08x} {struct.unpack_from('<H', b, a-BASE)[0]:04x} {ins(a)}", file=f)
if __name__ == "__main__":
    if sys.argv[1] == "--all":
        with open(sys.argv[2], "w") as f: dump(BASE, BASE + len(b) // 2 * 2, f)
    elif sys.argv[1] == "--refs":
        for x in sys.argv[2:]:
            v = int(x, 16); p = -1
            while (p := b.find(struct.pack("<I", v), p + 1)) >= 0:
                if p % 4: continue
                us = [BASE+q for q in range(max(0, p - 1028) & ~1, p, 2)
                      if struct.unpack_from("<H", b, q)[0] >> 12 == 0xD and ((BASE+q) & ~3) + 4 + (b[q]) * 4 == BASE + p]
                print(f"{v:#x} lit@{BASE+p:#x} used by", *[hex(u) for u in us])
    else:
        for x in sys.argv[1:]:
            s, _, e = x.partition(":"); s = int(s, 16); e = int(e, 16) if e else s + 0x100
            dump(s, e); print()
