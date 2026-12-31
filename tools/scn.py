"""Scenario script container (SCENARIO.FAR members).

File: 8 x u16 header, u32 count, count x u32 block offset, then blocks.
Command: {u16 op, u16 length in halfwords including this header, operands}. Op 0x11 is a jump: the length field is a
signed displacement in halfwords from the command itself.
"""
import struct
def u16(b, o): return struct.unpack_from("<H", b, o)[0]
def s16(b, o): return struct.unpack_from("<h", b, o)[0]
JUMP = 0x11

def header(b):
    n, = struct.unpack_from("<I", b, 16)
    return b[:16], list(struct.unpack_from(f"<{n}I", b, 20))

END = 0
PAD = -1   # two bytes of (sometimes garbage) alignment in front of a block

def _runs(b, o, end, k=12):
    """can k commands be read from o?"""
    while k and o < end:
        if o + 4 > end: return False
        op, ln = u16(b, o), u16(b, o + 2)
        n = 4 if op in (END, JUMP) else ln * 2
        if op == END and ln > 2 or op > 0x26 or n < 4 or o + n > end: return False
        if op == END: return True
        o += n; k -= 1
    return True

def commands(b, start, end, blocks=()):
    """[(offset, op, raw bytes)] tiling start..end exactly. Op 0 is {0, result code}, always 4 bytes."""
    o, blocks = start, set(blocks) | {end}
    while o < end:
        op, ln = u16(b, o), u16(b, o + 2) if o + 4 <= end else 0
        n = 4 if op in (END, JUMP) else ln * 2
        if op > 0x26 or n < 4 or o + n > end or op == END and ln > 2:
            raise ValueError(f"bad command at {o:#x}: op {op:#x} size {n:#x}")
        yield o, op, b[o:o + n]
        o += n
        if o % 4 == 2 and (o + 2 in blocks or op == END and not _runs(b, o, end)):
            yield o, PAD, b[o:o + 2]
            o += 2

def parse(b):
    """(header, block offsets, commands)"""
    h, offs = header(b)
    return h, offs, list(commands(b, 20 + 4 * len(offs), len(b), offs))

TEXT, COND, SWITCH = 4, 0x14, 0x15

def text(raw):
    return raw[4:].split(b"\0")[0]

def targets(o, op, r):
    """[(operand byte offset, absolute target)]"""
    if op == JUMP: k = [1]
    elif op == COND: k = [len(r) // 2 - 1]
    elif op == SWITCH: k = range(5, 12)
    else: return []
    return [(2 * i, o + 2 * s16(r, 2 * i)) for i in k]

def build(b, new, raws={}):
    """Rebuild a file with {text command offset: new text bytes, or a list of them (one command per page)};
    raws: {command offset: replacement command of any size}. Every block offset and branch is relocated."""
    h, offs, cs = parse(b)
    out, at, base = [], {}, 20 + 4 * len(offs)
    pos, blocks = base, set(offs)
    for o, op, r in cs:
        if op == PAD:
            at[o] = pos
            if pos % 4: out.append((o, op, r)); pos += 2
            continue
        if o in blocks and pos % 4:
            out.append((None, PAD, b"\0\0")); pos += 2
        if o in raws: r = raws[o]
        if op == TEXT and o in new:
            r = b""
            for t in new[o] if isinstance(new[o], list) else [new[o]]:
                t += b"\0"
                t += b"\0" * (len(t) % 2)
                if len(t) < 4 or t[-2:] != b"\0\0": t += b"\0\0"
                r += struct.pack("<HH", TEXT, (4 + len(t)) // 2) + t
        at[o] = pos
        out.append((o, op, r)); pos += len(r)
    at[len(b)] = pos
    res = bytearray(h + struct.pack("<I", len(offs)) + b"".join(struct.pack("<I", at[x]) for x in offs))
    for o, op, r in out:
        here = len(res)
        res += r
        if o is None: continue
        for k, t in targets(o, op, r):
            d = (at[t] - at[o]) // 2
            assert -32768 <= d < 32768, "branch out of range"
            struct.pack_into("<h", res, here + k, d)
    return bytes(res)
