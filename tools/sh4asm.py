"""Tiny SH-4 assembler: only the instructions the text hook uses. The reverse of sh4dis.py.

Syntax: one instruction per line, `label:`, `.long value|label`, `.align 4`, `;` comments.
"""
import re, struct

R = r'r(\d+)'
RULES = [  # (regex, encoder of int groups)
    (rf'mov {R},{R}', lambda m, n: 0x6003 | n << 8 | m << 4),
    (rf'mov #(-?\w+),{R}', lambda i, n: 0xE000 | n << 8 | i & 255),
    (rf'add #(-?\w+),{R}', lambda i, n: 0x7000 | n << 8 | i & 255),
    (rf'add {R},{R}', lambda m, n: 0x300C | n << 8 | m << 4),
    (rf'sub {R},{R}', lambda m, n: 0x3008 | n << 8 | m << 4),
    (rf'mul\.l {R},{R}', lambda m, n: 0x0007 | n << 8 | m << 4),
    (rf'sts macl,{R}', lambda n: 0x001A | n << 8),
    (rf'and #(\d+),r0', lambda i: 0xC900 | i & 255),
    (rf'and {R},{R}', lambda m, n: 0x2009 | n << 8 | m << 4),
    (rf'or {R},{R}', lambda m, n: 0x200B | n << 8 | m << 4),
    (rf'tst {R},{R}', lambda m, n: 0x2008 | n << 8 | m << 4),
    (rf'cmp/eq #(-?\w+),r0', lambda i: 0x8800 | i & 255),
    (rf'cmp/eq {R},{R}', lambda m, n: 0x3000 | n << 8 | m << 4),
    (rf'cmp/hs {R},{R}', lambda m, n: 0x3002 | n << 8 | m << 4),
    (rf'cmp/ge {R},{R}', lambda m, n: 0x3003 | n << 8 | m << 4),
    (rf'cmp/hi {R},{R}', lambda m, n: 0x3006 | n << 8 | m << 4),
    (rf'cmp/gt {R},{R}', lambda m, n: 0x3007 | n << 8 | m << 4),
    (rf'cmp/pl {R}', lambda n: 0x4015 | n << 8),
    (rf'dt {R}', lambda n: 0x4010 | n << 8),
    (rf'extu\.b {R},{R}', lambda m, n: 0x600C | n << 8 | m << 4),
    (rf'extu\.w {R},{R}', lambda m, n: 0x600D | n << 8 | m << 4),
    *[(rf'{k} {R}', lambda n, c=c: c | n << 8) for k, c in
      dict(shll=0x4000, shlr=0x4001, shll2=0x4008, shlr2=0x4009, shll8=0x4018, shlr8=0x4019, shll16=0x4028).items()],
    (rf'jsr @{R}', lambda n: 0x400B | n << 8), (rf'jmp @{R}', lambda n: 0x402B | n << 8),
    (r'or #(\d+),r0', lambda i: 0xCB00 | i & 255),
    (rf'cmp/pz {R}', lambda n: 0x4011 | n << 8),
    (rf'ocbwb @{R}', lambda n: 0x00B3 | n << 8),
    (r'rts', lambda: 0x000B), (r'nop', lambda: 0x0009),
    (rf'sts\.l pr,@-{R}', lambda n: 0x4022 | n << 8), (rf'lds\.l @{R}\+,pr', lambda n: 0x4026 | n << 8),
    (rf'mov\.l {R},@-{R}', lambda m, n: 0x2006 | n << 8 | m << 4),
    (rf'mov\.l @{R}\+,{R}', lambda m, n: 0x6006 | n << 8 | m << 4),
    (rf'mov\.w @{R}\+,{R}', lambda m, n: 0x6005 | n << 8 | m << 4),
    (rf'mov\.b @{R}\+,{R}', lambda m, n: 0x6004 | n << 8 | m << 4),
    *[(rf'mov\.{s} {R},@{R}', lambda m, n, c=c: 0x2000 | c | n << 8 | m << 4) for c, s in enumerate('bwl')],
    *[(rf'mov\.{s} @{R},{R}', lambda m, n, c=c: 0x6000 | c | n << 8 | m << 4) for c, s in enumerate('bwl')],
    *[(rf'mov\.{s} @\(r0,{R}\),{R}', lambda m, n, c=c: 0x000C | c | n << 8 | m << 4) for c, s in enumerate('bwl')],
    *[(rf'mov\.{s} {R},@\(r0,{R}\)', lambda m, n, c=c: 0x0004 | c | n << 8 | m << 4) for c, s in enumerate('bwl')],
    (rf'mov\.l @\((\d+),{R}\),{R}', lambda d, m, n: 0x5000 | n << 8 | m << 4 | _disp(d)),
    (rf'mov\.l {R},@\((\d+),{R}\)', lambda m, d, n: 0x1000 | n << 8 | m << 4 | _disp(d)),
]
RULES = [(re.compile(p + '$'), f) for p, f in RULES]
BR = {'bt': 0x8900, 'bf': 0x8B00, 'bt/s': 0x8D00, 'bf/s': 0x8F00}


def _disp(d):
    assert d % 4 == 0 and d < 64, f'displacement {d}'
    return d // 4


def assemble(src, org, symbols=()):
    lines = [l.split(';')[0].strip() for l in re.sub(r'(?m)^(\w+):[ \t]+(?=\S)', r'\1:\n', src).splitlines()]
    sym, pc, todo = dict(symbols), org, []
    for l in filter(None, lines):
        if l.endswith(':'): sym[l[:-1]] = pc; continue
        if l == '.align 4':
            if pc % 4: todo.append((pc, 'nop')); pc += 2
            continue
        todo.append((pc, l)); pc += 4 if l.startswith('.long') else 2
    val = lambda s: sym[s] if s in sym else int(s, 0)
    out = bytearray()
    for pc, l in todo:
        op, _, arg = l.partition(' ')
        if op == '.long': assert pc % 4 == 0, l; out += struct.pack('<I', val(arg)); continue
        if op in BR:
            d = (val(arg) - pc - 4) // 2; assert -128 <= d < 128, f'{l} out of range'
            w = BR[op] | d & 255
        elif op in ('bra', 'bsr'):
            d = (val(arg) - pc - 4) // 2; assert -2048 <= d < 2048, l
            w = (0xA000 if op == 'bra' else 0xB000) | d & 4095
        elif op == 'ldr':  # ldr label,rN : pc-relative long
            a, r = arg.split(','); d = val(a) - (pc & ~3) - 4
            assert d % 4 == 0 and 0 <= d < 1024, f'{l} pool out of range'
            w = 0xD000 | int(r[1:]) << 8 | d // 4
        else:
            for p, f in RULES:
                m = p.match(l)
                if m: w = f(*[int(x, 0) for x in m.groups()]); break
            else: raise SyntaxError(l)
        out += struct.pack('<H', w)
    return bytes(out), sym
