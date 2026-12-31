"""Variable-width English text for the game: font, hooks and the blob that carries them.

English letters are 2-byte units 85xx (xx = ASCII; the row is unassigned in Shift-JIS), so every loop, glyph cache and
typing effect of the game keeps working; only the glyph source and the advance change. In scripts a letter takes one
byte: Expand (rewritten here) turns it into 85xx. A backslash is drawn as "/" ("/" itself starts a control code).

RAM: the game copies the BIOS font to 8CA38000 and never uses its second half (level-2 kanji). The copy is cut short at
8CA7B000 and the blob lives from there to 8CAB8000. It is appended to 1ST_READ.BIN and moved by a stub that runs in the
place of the NOPs at the entry point, before the game clears its BSS.

  py -3.11 tools/vwf.py preview OUT.png      every glyph + sample bubbles, drawn from the converted data
"""
import os, struct, sys
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sh4asm
BASE, ORG, TOP = 0x8C010000, 0x8CA7B000, 0x8CAB8000
FONTBUF = 0x8CA38000
FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts", "fusion10", "fusion-pixel-10px-proportional-latin.otf")     # SIL Open Font License 1.1
PX, ZOOM = 10, 2                                # a bitmap font: only whole multiples of its own size are sharp
CELL = 24
BIG = dict(base=19, cell=24)                    # base: baseline row in the cell. Letters reach from 16 above it to 4 below
SMALL = dict(base=16, cell=20)                  # fills the 20-row cell exactly
SPACE = 4                                       # the font's own space is 5 wide; 4 keeps the line lengths of the first builds
CHARS = [chr(c) for c in range(0x20, 0x7F)] + list("é–—‘’“”…·♪×→★☆ōūαβ②③①♥ñ")   # 7F.. = extras, in this order
CODE = {c: 0x20 + i for i, c in enumerate(CHARS)}
DRAWN = {"\\": "/"}
ELLIPSIS = 3                                    # the font's own … floats at mid-height; three full stops this far apart fit both cells

def render(ch, base, cell):
    """-> (advance, cell x cell 'L' image). Every pixel of the font becomes ZOOM x ZOOM pixels, fully on or off."""
    f = ImageFont.truetype(FONT, PX); n = cell // ZOOM; dots = ch == "…"; c = "." if dots else DRAWN.get(ch, ch)
    adv = SPACE if ch == " " else ELLIPSIS * 2 * dots + round(f.getlength(c)); x0, y0, x1, y1 = f.getbbox(c, anchor="ls"); x1 += ELLIPSIS * 2 * dots
    assert ch == " " or x0 >= 0 and x1 <= adv <= n and base + y0 * ZOOM >= 0 and base + y1 * ZOOM <= cell, f"{ch!r} leaves its cell"
    im = Image.new("1", (n, 2 * PX)); d = ImageDraw.Draw(im); d.fontmode = "1"
    for x in (0, ELLIPSIS, ELLIPSIS * 2) if dots else (0,): d.text((x, PX + 5), c, font=f, fill=1, anchor="ls")
    out = Image.new("L", (cell, cell)); out.paste(im.convert("L").resize((n * ZOOM, 2 * PX * ZOOM), Image.NEAREST), (0, base - (PX + 5) * ZOOM))
    return adv * ZOOM, out

_cache = {}
def font(which):
    if which not in _cache:
        _cache[which] = [render(c, **(BIG if which == "big" else SMALL)) for c in CHARS]
    return _cache[which]

def widths(which="big"):
    return {c: font(which)[i][0] for i, c in enumerate(CHARS)}

def to4(im):
    p = [(v * 15 + 127) // 255 for v in im.tobytes()]
    return bytes(p[i] << 4 | p[i + 1] for i in range(0, len(p), 2))

def units(s):
    """English text with /N-style codes -> bytes for strings that do not pass through Expand (exe strings)."""
    import re
    out = bytearray()
    for part in re.split(r"(/W\d{4}|/C\d\d|/[NXPE])", s):
        if re.fullmatch(r"/W\d{4}|/C\d\d|/[NXPE]", part): out += part.encode()
        else:
            for c in part: out += bytes([0x85, CODE[c]]) if c in CODE else c.encode("cp932")
    return bytes(out)

def script(s):
    """English text -> script bytes (one byte per letter; extras as 85xx)."""
    return b"".join(bytes([CODE[c]]) if " " <= c <= "~" else bytes([0x85, CODE[c]]) if c in CODE else c.encode("cp932") for c in s)

SRC = """
expand:
    mov.l r8,@-r15
    mov.l r9,@-r15
    sts.l pr,@-r15
    tst r4,r4
    bf ex0
    bra exr
    mov #0,r0
ex0:
    mov r4,r8
    ldr lbuf,r9
exl:
    mov.b @r8,r0
    tst r0,r0
    bt exend
    extu.b r0,r1
    mov #127,r2
    cmp/hi r2,r1
    bt ex2
    cmp/eq #47,r0
    bt exc
    mov #-123,r1                ; letter -> 85 xx
    mov.b r1,@r9
    add #1,r9
    mov.b r0,@r9
    add #1,r9
    bra exl
    add #1,r8
exc:
    mov #1,r0
    mov.b @(r0,r8),r0
    cmp/eq #87,r0
    bt exw
    cmp/eq #67,r0
    bt ex4
    cmp/eq #78,r0
    bt exn
ex2:
    bra excp
    mov #2,r1
ex4:
    bra excp
    mov #4,r1
exw:
    mov #2,r0
    mov.b @(r0,r8),r0
    cmp/eq #65,r0
    bt exwz
    mov #6,r1
excp:
    mov.b @r8+,r0
    mov.b r0,@r9
    dt r1
    bf/s excp
    add #1,r9
    bra exl
    nop
exwz:
    ldr lwaza,r1
    bra excall
    mov #10,r6
exn:
    mov #2,r0
    mov.b @(r0,r8),r0
    cmp/eq #65,r0
    bf ex2
    mov #3,r0
    mov.b @(r0,r8),r0
    cmp/eq #77,r0
    bf ex2
    mov #4,r0
    mov.b @(r0,r8),r0
    cmp/eq #69,r0
    bf ex2
    ldr lname,r1
    mov #8,r6
excall:
    mov r8,r4
    mov r9,r5
    jsr @r1
    add r6,r8
    bra exl
    add r0,r9
exend:
    mov.b r0,@r9
    add #1,r9
    mov.b r0,@r9
    add #1,r9
    ldr lbuf,r1
    mov r9,r0
    sub r1,r0
exr:
    lds.l @r15+,pr
    mov.l @r15+,r9
    rts
    mov.l @r15+,r8

fontsize:                       ; stands in for the BIOS font offset function during the boot copy
    mov r4,r0
    cmp/eq #5,r0
    bf fsorig
    ldr lfsz,r0
    rts
    nop
fsorig:
    ldr lofs,r1
    jmp @r1
    nop

glyph:                          ; r4 = 3, r5 = code -> offset from 8CA38000
    extu.w r5,r1
    mov r1,r0
    shlr8 r0
    mov #-123,r2
    extu.b r2,r2
    cmp/eq r2,r0
    bf fsorig
    extu.b r1,r1
    add #-32,r1
    mov r1,r0
    shll2 r0
    shll r0
    add r1,r0                   ; x9
    shll2 r0
    shll2 r0
    shll r0                     ; x288
    ldr lfoff,r1
    rts
    add r1,r0
    .align 4
lbuf:   .long 0x8C11CBE6
lwaza:  .long 0x8C02921A
lname:  .long 0x8C029168
lfsz:   .long 0x43000
lofs:   .long 0x8C079E90
lfoff:  .long FONT_OFF

raster:                         ; r4 = source, r5 = slot
    extu.w r5,r5
    mov #0,r1
    mov #21,r2
rq:
    cmp/ge r2,r5
    bf rqd
    sub r2,r5
    bra rq
    add #1,r1
rqd:
    mov r1,r0
    shll r0
    add r1,r0
    shll2 r0
    shll r0
    shll8 r0
    mov r5,r2
    shll r2
    add r5,r2
    shll2 r2
    add r2,r0
    ldr lpix,r3
    mov.l @r3,r3
    add r0,r3
    mov #24,r6
    ldr lfont,r2
    ldr l244,r5
    cmp/hs r2,r4
    bf rmono
ra1:
    mov #12,r7
ra2:
    mov.b @r4+,r0
    mov.b r0,@r3
    dt r7
    bf/s ra2
    add #1,r3
    add r5,r3
    dt r6
    bf ra1
    rts
    nop
rmono:
    mov #3,r7
rm2:
    mov.b @r4+,r2
    shll16 r2
    shll8 r2
    mov #4,r1
rm3:
    mov #0,r0
    shll r2
    bf rn1
    or #240,r0
rn1:
    shll r2
    bf rn2
    or #15,r0
rn2:
    mov.b r0,@r3
    dt r1
    bf/s rm3
    add #1,r3
    dt r7
    bf rm2
    add r5,r3
    dt r6
    bf rmono
    rts
    nop

width:                          ; r4 = code -> r0 = advance in pixels; uses r1
    mov r4,r0
    shlr8 r0
    extu.b r0,r0
    mov #-123,r1
    extu.b r1,r1
    cmp/eq r1,r0
    bf w24
    extu.b r4,r0
    ldr lwid,r1
    rts
    mov.b @(r0,r1),r0
w24:
    rts
    mov #24,r0

cachestr:                       ; r4 = string -> width in 24-pixel columns, -1 when the cache is full
    mov.l r8,@-r15
    mov.l r9,@-r15
    mov.l r10,@-r15
    sts.l pr,@-r15
    mov r4,r8
    tst r4,r4
    bt csfail
    mov #0,r9
csl:
    mov.b @r8,r0
    tst r0,r0
    bt csend
    extu.b r0,r4
    mov #127,r2
    cmp/hi r2,r4
    bt csd
    mov #1,r0
    mov.b @(r0,r8),r0
    cmp/eq #87,r0
    bf cs1
    bra csl
    add #6,r8
cs1:
    cmp/eq #67,r0
    bf cs2
    bra csl
    add #4,r8
cs2:
    bra csl
    add #2,r8
csd:
    shll8 r4
    mov #1,r0
    mov.b @(r0,r8),r0
    extu.b r0,r0
    or r0,r4
    mov r4,r10
    ldr lspc,r1
    cmp/eq r1,r4
    bt css
    ldr lgc,r1
    jsr @r1
    nop
    cmp/pz r0
    bf csfail
css:
    bsr width
    mov r10,r4
    add r0,r9
    bra csl
    add #2,r8
csend:
    mov #0,r0
csn:
    cmp/pl r9
    bf csr
    add #-24,r9
    bra csn
    add #1,r0
csfail:
    mov #-1,r0
csr:
    lds.l @r15+,pr
    mov.l @r15+,r10
    mov.l @r15+,r9
    rts
    mov.l @r15+,r8

advtext:                        ; TextDraw frame: +4 code, +20 x
    mov.l @(4,r15),r4
    sts.l pr,@-r15
    bsr width
    nop
    lds.l @r15+,pr
    mov.l @(20,r15),r1
    add r0,r1
    rts
    mov.l r1,@(20,r15)

advdraw:                        ; DrawText frame: +0 code; r8 = x, r10 = characters left
    mov.l @r15,r4
    sts.l pr,@-r15
    bsr width
    nop
    lds.l @r15+,pr
    add r0,r8
    shlr8 r4
    mov #-123,r1
    extu.b r1,r1
    extu.b r4,r4
    cmp/eq r1,r4
    bt adr
    add #-1,r10
adr:
    rts
    nop

speed:                          ; doubles the letters shown by TextDraw, then the call it replaced
    mov.l @(8,r15),r0
    shll r0
    mov.l r0,@(8,r15)
    ldr lsaved,r0
    jmp @r0
    nop
    .align 4
lpix:   .long 0x8C11D730
lfont:  .long FONT_AT
l244:   .long 244
lwid:   .long WIDTH_AT
lspc:   .long 0x8140
lgc:    .long 0x8C028B7E
lsaved: .long 0x8C07CB88

advsmall:                       ; small battle font: r13 = string, r11 = x, r9 = characters left
    mov.b @r13,r0
    mov #-123,r1
    cmp/eq r1,r0
    bf as20
    mov #1,r0
    mov.b @(r0,r13),r0
    extu.b r0,r0
    ldr lswid,r1
    mov.b @(r0,r1),r0
    bra ase
    add r0,r11
as20:
    add #20,r11
    add #-1,r9
ase:
    ldr lasb,r0
    jmp @r0
    nop

mapsmall:                       ; r4 = little-endian code -> cell
    extu.b r4,r0
    mov #-123,r1
    extu.b r1,r1
    cmp/eq r1,r0
    bf msorig
    extu.w r4,r0
    shlr8 r0
    rts
    add #-32,r0
msorig:
    extu.w r4,r5
    mov r5,r3
    shlr8 r3
    extu.b r5,r1
    ldr lmsb,r0
    jmp @r0
    extu.b r3,r3
    .align 4
lswid:  .long SWIDTH_AT
lasb:   .long 0x8C029A62
lmsb:   .long 0x8C0297B8
"""

STUB = """
    ldr src,r4
    ldr dst,r5
    ldr cnt,r6
l1:
    mov #8,r2
l2:
    mov.l @r4+,r3
    mov.l r3,@r5
    dt r2
    bf/s l2
    add #4,r5
    mov r5,r0
    add #-32,r0
    ocbwb @r0
    dt r6
    bf l1
    ldr back,r0
    jmp @r0
    nop
    .align 4
src:    .long SRC
dst:    .long DST
cnt:    .long CNT
back:   .long 0x8C01000C
"""

def jump(at, to):
    """mov.l lit,r0; jmp @r0; nop + literal, for code at `at`; 4-aligned literal right behind."""
    lit = at + 6 if (at + 6) % 4 == 0 else at + 8
    d = (lit - ((at + 4) & ~3)) // 4
    return struct.pack("<HHH", 0xD000 | d, 0x402B, 9) + b"\x09\0" * ((lit - at - 6) // 2) + struct.pack("<I", to)

def layout():
    dummy = dict(FONT_OFF=0, FONT_AT=ORG, WIDTH_AT=0, SWIDTH_AT=0)
    n = len(sh4asm.assemble(SRC, ORG, dummy)[0])
    w = ORG + (n + 31 & ~31); sw = w + 256; f = sw + 256
    code, sym = sh4asm.assemble(SRC, ORG, dict(FONT_OFF=f - FONTBUF, FONT_AT=f, WIDTH_AT=w, SWIDTH_AT=sw))
    blob = bytearray(code.ljust(w - ORG, b"\0"))
    for which in ("big", "small"):
        t = bytearray(256)
        for i, (adv, _) in enumerate(font(which)): t[0x20 + i] = adv
        blob += t
    for _, im in font("big"): blob += to4(im)
    return blob, sym

def patch_exe(exe, strings=()):
    """exe: 1ST_READ.BIN with pointers to pool addresses already in place (see exe_text.py).
    strings: bytes appended after the font (address = pool_start())."""
    exe = bytearray(exe); assert len(exe) == 885828
    blob, sym = layout()
    blob += b"\0" * (-len(blob) % 32); blob += bytes(strings); blob += b"\0" * (-len(blob) % 32)
    assert ORG + len(blob) <= TOP, f"blob too large by {ORG + len(blob) - TOP}"
    def put(a, new, old=None):
        o = a - BASE
        if old is not None: assert exe[o:o + len(old)] == old, hex(a)
        exe[o:o + len(new)] = new
    p32 = lambda v: struct.pack("<I", v)
    h = lambda *v: struct.pack(f"<{len(v)}H", *v)
    bsr = lambda at, to: 0xB000 | ((to - at - 4) // 2) & 0xFFF
    bra = lambda at, to: 0xA000 | ((to - at - 4) // 2) & 0xFFF
    end = BASE + len(exe); start = end + 31 & ~31
    stub, _ = sh4asm.assemble(STUB, start, dict(SRC=0, DST=ORG, CNT=0))
    src = start + (len(stub) + 31 & ~31)
    stub, _ = sh4asm.assemble(STUB, start, dict(SRC=src, DST=ORG, CNT=len(blob) // 32))
    put(BASE, struct.pack("<HHHHI", 0xD001, 0x402B, 9, 9, start), h(9, 9, 9, 9, 9, 9))
    put(0x8C02C9D8, p32(sym["expand"]), p32(0x8C02902C))
    put(0x8C0289BC, p32(sym["fontsize"]), p32(0x8C079E90))
    put(0x8C028CD8, p32(sym["glyph"]), p32(0x8C079E90))
    put(0x8C029454, p32(sym["speed"]), p32(0x8C07CB88))
    put(0x8C05FC84, h(*[i << 12 | 0xFFF if i else 0 for i in range(16)]), h(0, *[0xFFFF] * 15))
    put(0x8C05FE52 + 4, h(*[(16 - i) << 12 | 0xFFF for i in range(2, 16)]), bytes(28))    # small font: 0 = letter, 1 = clear
    put(0x8C028C22, jump(0x8C028C22, sym["raster"]), h(0x2FD6, 0x2FC6))
    put(0x8C028AA6, jump(0x8C028AA6, sym["cachestr"]), h(0x2FE6, 0x6E43))
    cave = 0x8C028B04                                   # old body of CacheString
    c1, c2, c3 = cave, cave + 12, cave + 24
    for a, s in ((c1, "advtext"), (c2, "advdraw"), (c3, "advsmall")): put(a, jump(a, sym[s]))
    put(0x8C029506, h(bsr(0x8C029506, c1), 9, 0xA0A7, 9), h(0x51F5, 0x7118, 0xA0A7, 0x1F15))
    put(0x8C028FAA, h(bsr(0x8C028FAA, c2), 0x7C02), h(0x7C02, 0x7818))
    put(0x8C028F9E, h(9), h(0x7AFF)); put(0x8C028F20, h(9), h(0x7AFF))
    put(0x8C029A4C, h(bra(0x8C029A4C, c3), 9), h(0x79FF, 0xA008))
    for a in (0x8C029A34, 0x8C029A3A): put(a, h(0x7014), h(0x7013))         # small font: show the whole 20-pixel cell, not 19 stretched
    put(0x8C0297AC, jump(0x8C0297AC, sym["mapsmall"]), h(0x654D, 0xE2F8))
    put(0x8C03E150, h(0x3FFF), h(0x80))                 # encyclopedia text appears at once: allow more than 128 letters
    return bytes(exe).ljust(start - BASE, b"\0") + stub.ljust(src - start, b"\0") + bytes(blob)

def pool_start():
    n = len(layout()[0]); return ORG + (n + 31 & ~31)

# ---- preview (same data as the game gets) ----
def draw(im, x, y, text, which="big", fill=(255, 255, 255)):
    w = 24 if which == "big" else 20
    for c in text:
        adv, g = font(which)[CHARS.index(c)]
        g4 = g.point(lambda v: (v * 15 + 127) // 255 * 17)
        im.paste(Image.new("RGB", (w, w), fill), (x, y), g4); x += adv
    return x

def bubble(lines, w=288, rows=3):
    im = Image.new("RGB", (w + 16, rows * 28 + 48), (40, 60, 60)); d = ImageDraw.Draw(im)
    d.rectangle((8, 8, w + 7, rows * 28 + 39), (0, 0, 0), (110, 120, 200), 3)
    for i, l in enumerate(lines): draw(im, 24, 24 + i * 28, l)
    return im

if __name__ == "__main__":
    S = [["This must be the enemy's", "secret base, where they're", "holding the Professor!"], ["Henshin! V3!", "Is that you, Amazon?", "\"No way!\" 100% (50\\50)"],
         ["...Hmph. Fine by me.", "Quit jigging & grab Kazuya", "WXYZ 0123456789 é…—★"]]
    im = Image.new("RGB", (960, 400), (30, 30, 60)); x = y = 4
    for c in CHARS:
        if x > 920: x = 4; y += 28
        x = draw(im, x, y, c) + 3
    y += 36; x = 4
    for c in CHARS:
        if x > 920: x = 4; y += 24
        x = draw(im, x, y, c, "small") + 3
    y += 30; x = 4
    for s in S: im.paste(bubble(s), (x, y)); x += 312
    draw(im, 4, y + 140, "Kamen Rider Black RX   Rider Kick   Akarenger   Kikaider 01   Shocker Combatman", "small")
    im.resize((1920, 800), Image.NEAREST).save(sys.argv[2])
    w = widths(); print("mean advance", sum(w[c] for c in "the quick brown fox jumps over the lazy dog etaoin") / 50)
    print("line widths", [[sum(w[c] for c in l) for l in s] for s in S])
