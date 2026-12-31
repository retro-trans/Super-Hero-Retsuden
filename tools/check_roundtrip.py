"""Byte-identity baseline for every container: FAR rebuild, scenario rebuild, LZ pack/unpack.
  python tools/check_roundtrip.py"""
import glob, os, sys
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, os.path.dirname(__file__))
import far, lz, scn
def lzchk(p):
    b = open(p, "rb").read()
    try: d, n = lz.unpack(b)
    except Exception: return p, None, 0, 0
    if len(d) != int.from_bytes(b[:3], "big") or not d: return p, None, 0, 0
    q = lz.pack(d)
    return p, lz.unpack(q)[0] == d, len(b), len(q)
if __name__ == "__main__":
    S = "work/source/"
    for p in sorted(glob.glob(S + "disc/**/*.FAR", recursive=True)):
        b = open(p, "rb").read(); it = far.read(b)
        full = far.rebuild(b, {i: x for i, x in enumerate(it) if x})
        print(os.path.basename(p), "identity", far.rebuild(b, {}) == b, "| all members replaced, re-read equal", far.read(full) == it)
    bad = [p for p in sorted(glob.glob(S + "far/SCENARIO/*.bin")) if os.path.getsize(p) and scn.build(open(p, "rb").read(), {}) != open(p, "rb").read()]
    print("scenario identity failures:", bad)
    fs = sorted(glob.glob(S + "far/GRAPH/*.bin"))[::int(sys.argv[1]) if len(sys.argv) > 1 else 12]
    with ProcessPoolExecutor(8) as ex: r = list(ex.map(lzchk, fs))
    ok = [x for x in r if x[1]]
    print("lz: checked", len(r), "ok", len(ok), "failed", [x[0] for x in r if x[1] is False], "not lz", [x[0] for x in r if x[1] is None])
    print("size original", sum(x[2] for x in ok), "repacked", sum(x[3] for x in ok))
