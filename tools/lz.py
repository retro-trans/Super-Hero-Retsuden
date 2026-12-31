"""LZSS used by FAR members: u24be unpacked size, u24be packed size, then flag bytes (LSB first; 1 = match).
Match: 4 bits length (15 = extra byte follows), 12 bits distance-1; length + 3."""
def unpack(b):
    n = int.from_bytes(b[:3], "big"); p, out, mask, fl = 6, bytearray(), 0x100, 0
    while len(out) < n:
        if mask == 0x100: fl = b[p]; p += 1; mask = 1
        if fl & mask:
            w = b[p] << 8 | b[p + 1]; p += 2
            l, d = w >> 12, (w & 0xFFF) + 1
            if l == 15: l = b[p] + 15; p += 1
            l += 3; s = len(out) - d
            if d >= l: out += out[s:s + l]
            else:
                for i in range(l): out.append(out[s + i])
        else: out.append(b[p]); p += 1
        mask <<= 1
    return bytes(out), p

def pack(d):
    """Greedy with hash chains."""
    n, out, i, tab = len(d), bytearray(), 0, {}
    fl, fp, bit = 0, None, 8
    def put(is_match, data):
        nonlocal fl, fp, bit
        if bit == 8:
            if fp is not None: out[fp] = fl
            fp = len(out); out.append(0); fl = 0; bit = 0
        if is_match: fl |= 1 << bit
        out.extend(data); bit += 1
    def add(j):
        if j + 3 <= n: tab.setdefault(d[j:j + 3], []).append(j)
    while i < n:
        best, bd = 0, 0
        c = tab.get(d[i:i + 3])
        if c:
            for j in reversed(c[-48:]):
                if i - j > 4096: break
                l, m = 3, min(273, n - i)
                while l < m and d[j + l] == d[i + l]: l += 1
                if l > best:
                    best, bd = l, i - j
                    if l == m: break
        if best >= 3:
            l = best - 3
            w = (min(l, 15) << 12) | (bd - 1)
            put(True, bytes([w >> 8, w & 255]) + (bytes([l - 15]) if l >= 15 else b""))
            for j in range(i, i + best): add(j)
            i += best
        else:
            put(False, d[i:i + 1]); add(i); i += 1
    if fp is not None: out[fp] = fl
    return n.to_bytes(3, "big") + len(out).to_bytes(3, "big") + bytes(out)
