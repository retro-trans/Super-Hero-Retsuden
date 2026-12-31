"""Replace the video of a Sofdec movie (MPEG-1 system stream, 2048-byte packs) and keep everything else.

Audio packs, headers, pack times and the file size stay as they are; only the payload of the video packs is new. Each
picture gets the decoding time it had by order; packets carry the time stamps of the first picture that begins in them."""
import re

PACK = 2048


def ts(b): return (b[0] >> 1 & 7) << 30 | b[1] << 22 | b[2] >> 1 << 15 | b[3] << 7 | b[4] >> 1
def put(v, tag): return bytes([tag << 4 | v >> 29 & 14 | 1, v >> 22 & 255, v >> 14 & 254 | 1, v >> 7 & 255, v << 1 & 254 | 1])


def packs(d):
    """[(pack offset, pack time, buffer field, payload offset, pts, dts)] of the video packs"""
    out = []
    for p in range(0, len(d) - PACK + 1, PACK):
        if d[p + 12:p + 16] != b'\0\0\1\xe0': continue
        q = p + 18; std = b''; pts = dts = None
        while d[q] == 255: q += 1
        if d[q] >> 6 == 1: std = d[q:q + 2]; q += 2
        n = {2: 5, 3: 10}.get(d[q] >> 4, 1)
        if n > 1: pts = ts(d[q:q + 5]); dts = ts(d[q + 5:q + 10]) if n == 10 else pts
        out.append((p, ts(d[p + 4:p + 9]), std, q + n, pts, dts))
    return out


def pictures(v):
    """[(start of the picture with its GOP/sequence headers, start code position, type 1 I 2 P 3 B, display number)]"""
    out = []; head = None; base = n = 0
    for m in re.finditer(b'\0\0\1([\0\xb3\xb8])', v):
        c = m.group(1)[0]
        if c: head = m.start() if head is None else head
        if c == 0xb8: base = n
        if c == 0: w = v[m.start() + 4] << 8 | v[m.start() + 5]; out.append((m.start() if head is None else head, m.start(), w >> 3 & 7, base + (w >> 6))); head = None; n += 1
    return out


def video(d): return b''.join(d[x[3]:x[0] + PACK] for x in packs(d))


def late(a, b):
    """how many bytes later than in movie a the end of a picture comes in movie b, at worst"""
    e = [[p[0] for p in pictures(video(d))[1:]] for d in (a, b)]; return max(y - x for x, y in zip(*e))


def replace(d, v):
    """the movie d with the video stream v"""
    P = packs(d); old = pictures(video(d)); new = pictures(v); assert len(old) == len(new), (len(old), len(new))
    # The last video pack holds nothing but the end code. It stays as it is: without it the player waits for ever after the last picture.
    end = P.pop(); assert d[end[3]:end[0] + PACK].strip(b'\0') == b'\1\xb7' or b'\0\0\1\xb7' in d[end[3]:end[0] + PACK]
    v = v.rstrip(b'\0'); v = v[:-4] if v.endswith(b'\0\0\1\xb7') else v
    # Keep every picture near its original place, so that sound and picture data still arrive together. Every pack also keeps the size of its
    # header (stuffing bytes): the last picture then ends just before the end code. A long empty stretch there fills the player's buffer, and
    # it never gets to the end code.
    ends = [p[0] for p in new[1:]] + [len(v)]; total = sum(e - s[0] for s, e in zip(new, ends)); src = bytearray(d); spare = 14 * len(new)
    for _ in range(6):
        room = sum(x[0] + PACK - x[3] for x in P) - spare; assert total <= room, (total, room)
        out = bytearray(); mark = []; left = total; d = bytearray(src); i = pos = 0
        for k, (s, e) in enumerate(zip(new, ends)):
            want = old[k][0]
            if len(out) < want: out += bytes(min(want - len(out), max(0, room - left - len(out))))
            mark.append((len(out) + s[1] - s[0], k, s[2], s[3])); out += v[s[0]:e]; left -= e - s[0]
        for p, _, std, q, _, _ in P:
            while i < len(mark) and mark[i][0] < pos: i += 1
            h = b'\x0f'; was = q - p - 18 - len(std)
            if i < len(mark) and mark[i][0] < pos + PACK - 18 - len(std) - max(was, 10):
                _, k, typ, disp = mark[i]; pts = disp * 3000; dts = (k + 1) * 3000
                h = put(pts, 2) if typ == 3 else put(pts, 3) + put(dts, 1)
            h = b'\xff' * max(0, was - len(h)) + std + h; body = PACK - 18 - len(h); d[p + 18:p + PACK] = h + bytes(out[pos:pos + body]).ljust(body, b'\0'); pos += body
        tail = pos - len(out)
        if 0 <= tail < 4000: break
        spare -= tail - 1500
    assert 0 <= tail < 20000, ('movie does not fit', tail)
    return bytes(d)
