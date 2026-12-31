"""Dreamcast PVR textures: decode to RGBA and encode back in the same format.

Handles twiddled, VQ, rectangle and paletted data in ARGB1555 / RGB565 / ARGB4444.
usage: pvr.py sheet <out.png> <cell> <file> [<file> ...]
"""
import struct, sys
import numpy as np


def twiddle(w, h):
    """Index array: twiddled position of each (y, x) for a w*h texture."""
    n = min(w, h)
    def part(v):
        r = np.zeros_like(v)
        for b in range(11): r |= (v >> b & 1) << (2 * b)
        return r
    y, x = np.mgrid[0:h, 0:w]
    sq = part(y % n) | part(x % n) << 1
    return sq + (np.maximum(x // n, y // n) * n * n)


def unpack16(v, fmt):
    v = v.astype(np.uint32)
    if fmt == 0: a, r, g, b = (v >> 15) * 255, (v >> 10 & 31) * 255 // 31, (v >> 5 & 31) * 255 // 31, (v & 31) * 255 // 31
    elif fmt == 1: a, r, g, b = np.full_like(v, 255), (v >> 11) * 255 // 31, (v >> 5 & 63) * 255 // 63, (v & 31) * 255 // 31
    else: a, r, g, b = (v >> 12) * 17, (v >> 8 & 15) * 17, (v >> 4 & 15) * 17, (v & 15) * 17
    return np.stack([r, g, b, a], -1).astype(np.uint8)


def pack16(px, fmt):
    r, g, b, a = [px[..., i].astype(np.uint32) for i in range(4)]
    q = lambda v, m: (v * m + 127) // 255
    if fmt == 0: v = (a >= 128) << 15 | q(r, 31) << 10 | q(g, 31) << 5 | q(b, 31)
    elif fmt == 1: v = q(r, 31) << 11 | q(g, 63) << 5 | q(b, 31)
    else: v = q(a, 15) << 12 | q(r, 15) << 8 | q(g, 15) << 4 | q(b, 15)
    return v.astype('<u2')


def header(d):
    p = d.index(b'PVRT')
    size, fmt, typ, w, h = struct.unpack_from('<IBBxxHH', d, p + 4)
    return p + 16, fmt, typ, w, h


def decode(d, palette=None):
    p, fmt, typ, w, h = header(d)
    if typ in (9, 0x0B): return unpack16(np.frombuffer(d, '<u2', w * h, p).reshape(h, w), fmt)
    mip = {2: 2, 4: 1, 6: 1, 8: 1}.get(typ, 0)
    if typ in (1, 2, 0x0D):
        if typ == 2: p += 6 + sum(2 * (1 << k) ** 2 for k in range(1, w.bit_length() - 1))
        return unpack16(np.frombuffer(d, '<u2', w * h, p)[twiddle(w, h)], fmt)
    if typ in (3, 4, 0x10, 0x11):
        n = {3: 256, 4: 256}.get(typ) or (16 if w <= 16 else 32 if w == 32 else 128 if w == 64 else 256)
        cb = np.frombuffer(d, '<u2', n * 4, p).reshape(n, 4); p += n * 8
        if typ in (4, 0x11): p += 1 + sum((1 << k) ** 2 for k in range(0, w.bit_length() - 2))
        ix = np.frombuffer(d, np.uint8, w * h // 4, p)[twiddle(w // 2, h // 2)]
        out = np.empty((h, w), '<u2')
        for k, (y, x) in enumerate(((0, 0), (1, 0), (0, 1), (1, 1))): out[y::2, x::2] = cb[ix, k]
        return unpack16(out, fmt)
    if typ in (5, 6, 7, 8):
        bits = 4 if typ < 7 else 8
        if mip: p = len(d) - w * h * bits // 8
        raw = np.frombuffer(d, np.uint8, w * h * bits // 8, p)
        if bits == 4: raw = np.stack([raw & 15, raw >> 4], -1).reshape(-1)
        ix = raw[twiddle(w, h)]
        if palette is None: g = ix * (17 if bits == 4 else 1); return np.stack([g, g, g, np.full_like(g, 255)], -1).astype(np.uint8)
        return palette[ix]
    raise ValueError(f'texture type {typ:#x}')


def encode(d, px):
    """Return d with its pixels replaced (rectangle and square twiddled without mipmaps)."""
    p, fmt, typ, w, h = header(d)
    v = pack16(px, fmt); out = bytearray(d)
    if typ in (9, 0x0B): body = v.tobytes()
    elif typ in (1, 0x0D):
        flat = np.empty(w * h, '<u2'); flat[twiddle(w, h)] = v; body = flat.tobytes()
    else: raise ValueError(f'no encoder for type {typ:#x}')
    out[p:p + len(body)] = body
    return bytes(out)


def sheet(out, cell, files):
    from PIL import Image, ImageDraw
    import os
    cols = max(1, 1920 // cell); rows = (len(files) + cols - 1) // cols
    im = Image.new('RGB', (cols * cell, rows * (cell + 12)), (60, 60, 90)); dr = ImageDraw.Draw(im)
    for i, f in enumerate(files):
        x, y = i % cols * cell, i // cols * (cell + 12)
        try:
            t = Image.fromarray(decode(open(f, 'rb').read()), 'RGBA'); t.thumbnail((cell - 2, cell))
            im.paste(t, (x, y + 12), t)
        except Exception as e: dr.text((x, y + 30), str(e)[:24], fill='red')
        dr.text((x, y), os.path.basename(f), fill='white')
    im.save(out)


if __name__ == '__main__': sheet(sys.argv[2], int(sys.argv[3]), sys.argv[4:])
