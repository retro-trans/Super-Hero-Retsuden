"""GRAPH.FAR textures as RGBA images, and back into the same pixel format.

  py -3.11 tools/gfx.py show OUT.png N [N ...]     full-size sheet of textures (transparent = checker)
  py -3.11 tools/gfx.py check                      decode/encode every texture and compare pixels
Paletted textures keep their palettes: 61-71 use 60, 324-498 use 323, 500-737 use 499; 57-59 use the text ramp.
"""
import os, struct, sys
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lz, pvr
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FAR = ROOT + "/work/source/far/GRAPH/"

def raw(i):
    b = open(f"{FAR}{i:03d}.bin", "rb").read()
    return b if b[:4] in (b"PVPL", b"PVRT", b"GBIX") or not b else lz.unpack(b)[0]

def palette(i):
    k = 60 if 61 <= i <= 71 else 323 if 324 <= i <= 498 else 499 if 500 <= i <= 737 else None
    if k is None: return None
    d = raw(k); q = d.index(b"PVPL"); f = d[q + 8]; n, = struct.unpack_from("<H", d, q + 14)
    p = pvr.unpack16(np.frombuffer(d, "<u2", n, q + 16), f)
    return np.vstack([p, np.zeros((max(0, 256 - n), 4), np.uint8)])

def bpp(d): return {5: 4, 7: 8}.get(d[d.index(b"PVRT") + 9])

def load(i):
    """RGBA numpy array (h, w, 4). 57-59: white with the index as alpha."""
    d = raw(i); a = pvr.decode(d, palette(i))
    if bpp(d) and palette(i) is None: a = small_alpha(a[..., 0] // 17)
    return a

def small_alpha(ix):
    """57-59: index 0 = letter, 1 = clear, 2-15 = edges added for the English font."""
    al = np.array([15, 0] + list(range(14, 0, -1)))[ix] * 17
    return np.dstack([np.full(ix.shape + (3,), 255, np.uint8), al.astype(np.uint8)])

def save(i, px):
    """New member bytes for GRAPH entry i (compressed like the original)."""
    d = raw(i); p, fmt, typ, w, h = pvr.header(d); px = np.asarray(px, np.uint8)
    assert px.shape == (h, w, 4), (i, px.shape, (h, w))
    b = bpp(d)
    if b:
        pal = palette(i)
        if pal is None: ix = np.array([1] + list(range(15, 1, -1)) + [0])[(px[..., 3].astype(int) * 15 + 127) // 255]
        else:
            pal = pal[:16 if b == 4 else 256].astype(int); q = px.astype(int)
            c = np.concatenate([pal[:, :3] * (pal[:, 3:] > 0), pal[:, 3:]], 1); q = np.concatenate([q[..., :3] * (q[..., 3:] > 0), q[..., 3:]], 2)
            u, inv = np.unique(q.reshape(-1, 4), axis=0, return_inverse=True)
            ix = ((u[:, None] - c[None]) ** 2 @ np.array([1, 1, 1, 2])).argmin(1)[inv].reshape(h, w)
        flat = np.empty(w * h, np.uint8); flat[pvr.twiddle(w, h)] = ix
        body = (flat[0::2] | flat[1::2] << 4).tobytes() if b == 4 else flat.tobytes()
        d = d[:p] + body + d[p + len(body):]
    else: d = pvr.encode(d, px)
    return lz.pack(d)

def small_font():
    """Texture 57 with the English letters in its first cells (20x20, 12 per row; the game draws 19x19 of each)."""
    import vwf
    a = load(57)
    for i, (_, g) in enumerate(vwf.font("small")):
        y, x = i // 12 * 20, i % 12 * 20; a[y:y + 20, x:x + 20, 3] = np.asarray(g)
    return save(57, a)

def show(out, ids, scale=1):
    ims = [Image.fromarray(load(i), "RGBA") for i in ids]; x = 0
    W = sum(m.width + 8 for m in ims); H = max(m.height for m in ims) + 14
    o = Image.new("RGB", (W, H), (90, 90, 130)); d = ImageDraw.Draw(o)
    for i, m in zip(ids, ims): d.text((x, 0), str(i), fill="yellow"); o.paste(m, (x, 14), m); x += m.width + 8
    o.resize((int(W * scale), int(H * scale))).save(out)

if __name__ == "__main__":
    if sys.argv[1] == "show": show(sys.argv[2], [int(x) for x in sys.argv[3:]])
    else:
        bad = []
        for i in range(0, 738, 7):
            d = raw(i)
            if not d or b"PVRT" not in d or d[d.index(b"PVRT") + 9] == 3: continue
            a = load(i); e = lz.unpack(save(i, a))[0]
            p = palette(i); b = pvr.decode(e, p)
            if p is None and bpp(d): b = small_alpha(b[..., 0] // 17)
            vis = (a[..., 3:] > 0) | (b[..., 3:] > 0)
            if not np.array_equal(a * vis, b * vis): bad.append(i)
        print("mismatch:", bad)
