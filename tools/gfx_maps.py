"""Repaint the few signs in the 3D maps that carry Japanese text (MTEX.FAR).      py -3.11 tools/gfx_maps.py
Writes work/source/maps/<member>_<index>.bin (packed) and the sheet work/ui/map_signs.png. tools/build.py puts them in place.
A member is an archive of its own: (offset, size) pairs, then packed textures. Every new texture has to fit the room of the old one."""
import os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
import far, gdrom, lz, pvr
ROOT = gdrom.ROOT; OUT = ROOT + "/work/source/maps/"; S = 8
FONT = "C:/Windows/Fonts/NotoSansJP-VF.ttf"
SAME = {(125, 5): (5, 5), (126, 5): (5, 5), (127, 5): (5, 5)}

def slot(x, k):
    """(offset, size, room) of texture k of member x."""
    n = struct.unpack_from("<I", x, 0)[0] // 8; T = [struct.unpack_from("<2I", x, 8 * j) for j in range(n)]
    o, s = T[k]; after = [a for a, _ in T if a > o]; return o, s, (min(after) if after else len(x)) - o

def font(size, w):
    f = ImageFont.truetype(FONT, size); f.set_variation_by_axes([w]); return f

def text(a, t, box, col, w=900, outline=None, ow=1.):
    """Letters stretched to box (x0, y0, x1, y1); col may be a list with one colour per letter."""
    f = font(200, w); x, L = 0, []
    for c in t:
        b = f.getbbox(c, anchor="ls"); L.append((c, x - b[0] if c != " " else x)); x += (b[2] - b[0] + 14) if c != " " else 60
    b = f.getbbox(t.replace(" ", ""), anchor="ls"); W, H = x - 14, b[3] - b[1]; x0, y0, x1, y1 = box; h, w_ = a.shape[:2]
    M = np.float32([[(x1 - x0) * S / W, 0, x0 * S], [0, (y1 - y0) * S / H, y0 * S]]); full = np.zeros((h * S, w_ * S), np.float32); layers = []
    for i, (c, px) in enumerate(L):
        im = Image.new("L", (W, H)); ImageDraw.Draw(im).text((px, -b[1]), c, font=f, fill=255, anchor="ls")
        m = cv2.warpAffine(np.asarray(im), M, (w_ * S, h * S), flags=cv2.INTER_AREA).astype(np.float32) / 255; full = np.maximum(full, m); layers.append(m)
    down = lambda m: cv2.resize(m, (w_, h), interpolation=cv2.INTER_AREA)[..., None]; put = lambda m, c: a.__setitem__((..., slice(0, 3)), a[..., :3] * (1 - down(m)) + np.float32(c) * down(m))
    if outline: r = int(ow * S); put(cv2.dilate(full, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1,) * 2)), outline)
    for i, m in enumerate(layers): put(m, col[i % len(col)] if isinstance(col, list) else col)

def clean(a, mask, r=3):
    a[..., :3] = cv2.inpaint(a[..., :3].astype(np.uint8), cv2.dilate(mask.astype(np.uint8), np.ones((3, 3), np.uint8)), r, cv2.INPAINT_TELEA)

def danger(a):
    c = a[:106, :, :3].astype(int); k = np.zeros(a.shape[:2], bool); bg = cv2.medianBlur(a[..., :3].astype(np.uint8), 41).astype(int)
    k[:98] = (np.abs(a[:98, :, :3].astype(int) - bg[:98]).max(2) > 22); clean(a, cv2.dilate(k.astype(np.uint8), np.ones((3, 3), np.uint8)))
    text(a, "DANGER!", (4, 14, 60, 30), (132, 34, 28)); text(a, "KEEP", (10, 44, 54, 62), (40, 28, 32)); text(a, "OUT", (12, 68, 52, 86), (40, 28, 32))

def stop(a):
    k = np.zeros(a.shape[:2], np.uint8); k[25:37, 14:49] = a[25:37, 14:49, 1] > 95; clean(a, k); text(a, "STOP", (18, 26, 46, 35), (236, 222, 196), 800)

def show(a):
    c = a[..., :3].astype(int); k = np.zeros(a.shape[:2], np.uint8); k[30:64] = (c[30:64].max(2) - c[30:64].min(2)) > 48; clean(a, cv2.dilate(k, np.ones((3, 3), np.uint8)), 5)
    text(a, "TOKYO GAME SHOW", (8, 36, 248, 57), [(232, 84, 84), (96, 110, 232), (240, 150, 60), (60, 190, 90), (70, 190, 226), (226, 60, 50)], 900, (52, 60, 150), 1.2)

def logo(a):
    import gfx_ui as u
    x0, y0, x1, y1 = 27, 63, 229, 166; sx, sy = (x1 - x0) / (u.SIL[2] - u.SIL[0]), (y1 - y0) / (u.SIL[3] - u.SIL[1]); k = 4
    M = np.float32([[sx * k / u.S, 0, (x0 - u.SIL[0] * sx) * k], [0, sy * k / u.S, (y0 - u.SIL[1] * sy) * k]])
    l = cv2.GaussianBlur(u.logo((232, 84, 118), (240, 214, 96)), (0, 0), 1.5); h, w = a.shape[:2]
    l = cv2.resize(cv2.warpAffine(l, M, (w * k, h * k), flags=cv2.INTER_LINEAR), (w, h), interpolation=cv2.INTER_AREA)
    a[..., :3] = a[..., :3] * (1 - l[..., 3:]) + l[..., :3] * (255 if l[..., :3].max() <= 1.01 else 1)

def vq(d, px, n=256):
    """Encode into the 256-entry vector-quantised layout (type 3) of d."""
    p, fmt, typ, w, h = pvr.header(d); assert typ == 3
    B = np.stack([px[y::2, x::2, :3] for y, x in ((0, 0), (1, 0), (0, 1), (1, 1))], 2).reshape(-1, 12).astype(np.float32)
    cv2.setRNGSeed(1); _, lab, cen = cv2.kmeans(B, n, None, (3, 60, .1), 4, cv2.KMEANS_PP_CENTERS)
    cen = np.vstack([cen, np.repeat(cen[-1:], 256 - n, 0)])
    cb = np.dstack([cen.reshape(256, 4, 3).clip(0, 255), np.full((256, 4, 1), 255.)]).astype(np.uint8); out = bytearray(d); out[p:p + 2048] = pvr.pack16(cb, fmt).tobytes()
    ix = np.empty(w * h // 4, np.uint8); ix[pvr.twiddle(w // 2, h // 2)] = lab.reshape(h // 2, w // 2); out[p + 2048:p + 2048 + len(ix)] = ix.tobytes(); return bytes(out)

def patched(b):
    """MTEX.FAR with the painted signs."""
    it = far.read(b); new = {}
    for n in sorted(os.listdir(OUT)):
        i, k = map(int, n[:-4].split("_")); t = open(OUT + n, "rb").read()
        for i, k in [(i, k)] + [q for q, r in SAME.items() if r == (i, k)]:
            x = bytearray(new.get(i, it[i])); o, s, room = slot(x, k); assert len(t) <= room; x[o:o + room] = t.ljust(room, b"\0"); struct.pack_into("<I", x, 8 * k + 4, len(t)); new[i] = bytes(x)
    return far.rebuild(b, new)

if __name__ == "__main__":
    it = far.read(open(ROOT + "/work/source/disc/MTEX.FAR", "rb").read()); os.makedirs(OUT, exist_ok=True); shots = []
    for ids, fn in (([(5, 5)], danger), ([(43, 4)], stop), ([(277, 8)], stop), ([(284, 4)], show), ([(284, 21), (284, 22)], logo)):
        raw = []
        for i, k in ids: o, s, room = slot(it[i], k); raw.append((i, k, lz.unpack(it[i][o:o + s])[0], room))
        old = np.hstack([pvr.decode(r[2]) for r in raw]); a = old.astype(np.float32).copy(); fn(a); a = a.round().clip(0, 255).astype(np.uint8); x = 0; back = []
        for i, k, d, room in raw:
            w = pvr.header(d)[3]; px = a[:, x:x + w]; x += w; e = vq(d, px) if pvr.header(d)[2] == 3 else pvr.encode(d, px); assert len(e) == len(d)
            t = lz.pack(e); n = 256
            while len(t) > room and n > 128: n -= 16; e = vq(d, px, n); t = lz.pack(e)          # fewer codebook entries pack smaller
            assert lz.unpack(t)[0] == e; print(f"{i}/{k}: {len(t)} of {room} bytes"); assert len(t) <= room, "too big"; open(f"{OUT}{i}_{k}.bin", "wb").write(t); back.append(pvr.decode(e))
        for q in (old, np.hstack(back)): shots.append(Image.fromarray(q).convert("RGB").resize((q.shape[1] * 480 // max(q.shape[:2]), q.shape[0] * 480 // max(q.shape[:2])), Image.LANCZOS))
    o = Image.new("RGB", (5 * 484, 964)); [o.paste(m, (i // 2 * 484, i % 2 * 482)) for i, m in enumerate(shots)]; o.save(ROOT + "/work/ui/map_signs.png")
