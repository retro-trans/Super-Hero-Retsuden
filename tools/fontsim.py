"""Simulate the game's text drawing from a finished disc, without trusting the converter.

  py -3.11 tools/fontsim.py check BUILD_DIR                 about a minute; writes work/ui/fusion/*.png
  py -3.11 tools/fontsim.py match BUILD_DIR SHOT.png [--small] [--lines 28] "text/Nsecond line"

check   glyphs  both fonts are read back from the disc (program and texture 57) and every pixel is compared with the outlines of the
                font file, drawn here by a fill of their own; the width tables with the font's own widths
        text    every line of all scripts and of the program, with the widths on the disc, against its window
        sheets  the glyphs and the widest text of each window at the console's 640x480 size
match   draws the text with the glyphs from the disc, finds it in a screenshot of the game and compares pixel by pixel. --lines: rows from
        one line to the next (28 speech, 32 orders, 24 briefing). work/ui/fusion/match.png shows simulation, game, differences (red)
"""
import collections, json, os, struct, sys
import cv2
import numpy as np
from PIL import Image, ImageDraw
from fontTools.pens.recordingPen import RecordingPen
from fontTools.ttLib import TTFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import exe_text, far, gdrom, layout, lz, pvr, scn, script_text as st, vwf
ROOT = gdrom.ROOT; OUT = ROOT + "/work/ui/fusion/"

class Disc:
    def __init__(s, build):
        d = gdrom.Disc(f"{build}/{gdrom.NAME} (Track 3).bin"); f = {n: (l, z) for n, l, z in d.files()}
        s.exe = d.read(*f["1ST_READ.BIN"]); s.scripts = far.read(d.read(*f["SCENARIO.FAR"])); g = far.read(d.read(*f["GRAPH.FAR"]))[57]
        start, = struct.unpack_from("<I", s.exe, 8); o = start - vwf.BASE            # the boot stub ends with: source, target, length / 32, way back
        k = next(q for q in range(o, o + 128, 4) if struct.unpack_from("<I", s.exe, q)[0] == vwf.ORG); src, _, n = struct.unpack_from("<3I", s.exe, k - 4)
        s.blob = s.exe[src - vwf.BASE:][:n * 32]; sym = vwf.layout()[1]
        u = lambda a: struct.unpack_from("<I", s.blob, a - vwf.ORG)[0]; wide, fnt, sw = u(sym["lwid"]), u(sym["lfont"]), u(sym["lswid"])
        s.w = {"big": s.blob[wide - vwf.ORG:][:256], "small": s.blob[sw - vwf.ORG:][:256]}
        b = np.frombuffer(s.blob, np.uint8, len(vwf.CHARS) * 288, fnt - vwf.ORG); big = np.stack([b >> 4, b & 15], 1).reshape(-1, 24, 24)
        a = pvr.decode(lz.unpack(g)[0])[..., 0] // 17; ink = np.array([15, 0] + list(range(14, 0, -1)))[a]
        small = np.stack([ink[i // 12 * 20:, i % 12 * 20:][:20, :20] for i in range(len(vwf.CHARS))])
        s.g = {"big": big, "small": small}
    def mem(s, a):
        """zero-terminated bytes at a RAM address"""
        b, o = (s.blob, a - vwf.ORG) if a >= vwf.ORG else (s.exe, a - vwf.BASE); return b[o:b.index(b"\0", o)]

def tokens(b):
    """script or program bytes -> ('N') new line, or glyph numbers; other control codes are dropped, names give their number"""
    p = 0
    while p < len(b):
        c = b[p]
        if c == 0x2F:
            k = chr(b[p + 1]); t = b[p:]
            if t[:6] == b"/NAMER": yield ("name", None); p += 8
            elif t[:5] == b"/NAME": yield ("name", int(t[5:8])); p += 8
            elif t[:6] == b"/WAZAR": yield ("move", None); p += 10
            elif t[:5] == b"/WAZA": yield ("move", int(t[5:8])); p += 10
            elif k == "N": yield "N"; p += 2
            else: p += {"W": 6, "C": 4}.get(k, 2)
        elif c == 0x85: yield b[p + 1]; p += 2
        elif c < 0x7F: yield c; p += 1
        else: yield None; p += 2                                                              # a full-width character: 24 pixels, no English glyph

class Sim:
    def __init__(s, disc):
        s.d = disc; r = lambda t, i: disc.mem(struct.unpack_from("<I", disc.exe, t - vwf.BASE + 8 * i)[0])
        s.names, s.moves = [r(exe_text.NAME, i) for i in range(exe_text.NNAME)], [r(exe_text.MOVE, i) for i in range(exe_text.NMOVE)]
        s.w = {k: v for k, v in disc.w.items()}
        wide = lambda b, which="big": sum(24 if t is None else s.w[which][t] for t in tokens(b) if not isinstance(t, tuple) and t != "N")
        s.wide = wide; heroes = [n for n in range(36)]; s.any = {"name": max(heroes, key=lambda i: wide(s.names[i])), "move": max(range(exe_text.NMOVE), key=lambda i: wide(s.moves[i]))}
    def lines(s, b):
        out = [[]]
        for t in tokens(b):
            if t == "N": out.append([])
            elif isinstance(t, tuple): out[-1] += [q for q in tokens((s.names if t[0] == "name" else s.moves)[s.any[t[0]] if t[1] is None else t[1]])]
            else: out[-1].append(t)
        return out
    def ends(s, line, which="big"):
        """-> last inked pixel + 1 of a line (blanks at the end do not count)"""
        x = e = 0
        for t in line:
            if t is None: x += 24; continue
            c = np.flatnonzero(s.d.g[which][t - 0x20].any(0)); e = x + int(c[-1]) + 1 if len(c) else e; x += s.w[which][t]
        return e
    def draw(s, a, x, y, lines, which="big", pitch=28):
        """add the ink (0-15) of the lines to array a"""
        n = 24 if which == "big" else 20
        for i, l in enumerate(lines):
            q = x
            for t in l:
                if t is None: q += 24; continue
                v = a[y + i * pitch:y + i * pitch + n, q:q + n]; v[:] = np.maximum(v, s.d.g[which][t - 0x20][:v.shape[0], :v.shape[1]]); q += s.w[which][t]

def outline(font, name):
    """list of closed polygons in font pixels"""
    p = RecordingPen(); font.getGlyphSet()[name].draw(p); u = font["head"].unitsPerEm / vwf.PX; polys = []
    for op, a in p.value:
        if op == "moveTo": polys.append([a[0]])
        elif op == "lineTo": polys[-1].append(a[0])
        elif op in ("curveTo", "qCurveTo"): raise SystemExit(f"{name}: a curve in a pixel font")
    return [[(x / u, y / u) for x, y in q] for q in polys]

def inside(polys, x, y):
    """non-zero winding at a point"""
    n = 0
    for q in polys:
        for (x0, y0), (x1, y1) in zip(q, q[1:] + q[:1]):
            if (y0 > y) != (y1 > y) and x < x0 + (y - y0) * (x1 - x0) / (y1 - y0): n += 1 if y1 > y0 else -1
    return n != 0

def glyphs(d):
    f = TTFont(vwf.FONT); cm = f.getBestCmap(); u = f["head"].unitsPerEm / vwf.PX; Z = vwf.ZOOM; bad = []
    for i, ch in enumerate(vwf.CHARS):
        n = cm[ord("." if ch == "…" else vwf.DRAWN.get(ch, ch))]; ps = outline(f, n); adv = f["hmtx"][n][0] / u
        if ch == " ": adv = vwf.SPACE
        if ch == "…": adv += 2 * vwf.ELLIPSIS; ps = [[(x + k * vwf.ELLIPSIS, y) for x, y in q] for k in range(3) for q in ps]
        ink = np.array([[inside(ps, x + .5, y - .5) for x in range(12)] for y in range(12, -8, -1)])          # row r covers y = 12-r-1 .. 12-r
        for w, base in (("big", vwf.BIG["base"]), ("small", vwf.SMALL["base"])):
            g = d.g[w][i]; n = g.shape[0]; want = np.zeros((n, n), int); got = set(np.unique(g)) - {0, 15}
            for r, c in zip(*np.nonzero(ink)):
                y, x = base - (12 - r) * Z, c * Z
                if y < 0 or y + Z > n or x + Z > n: bad.append((ch, w, "leaves the cell")); continue
                want[y:y + Z, x:x + Z] = 15
            if got: bad.append((ch, w, "blurred", got))
            if (want != g).any(): bad.append((ch, w, f"{(want != g).sum()} pixels differ"))
            if d.w[w][0x20 + i] != adv * Z: bad.append((ch, w, "width", d.w[w][0x20 + i], adv * Z))
            c = np.flatnonzero(g.any(0))
            if len(c) and c[-1] >= d.w[w][0x20 + i]: bad.append((ch, w, "touches the next letter"))
    print(f"glyphs: {len(vwf.CHARS)} characters in 2 fonts read from the disc, {len(bad)} differ from {os.path.basename(vwf.FONT)}"); return bad

def text(sim):
    """-> (problems, {window kind: [(pixels used, limit, id, lines)]})"""
    bad, use = [], collections.defaultdict(list); n = 0
    for i, b in enumerate(sim.d.scripts):
        if not b: continue
        win = None
        for o, op, r in scn.parse(b)[2]:
            if op == 3: win = struct.unpack(f"<{len(r) // 2 - 2}H", r[4:])
            if op != scn.TEXT or not scn.text(r): continue
            ls = sim.lines(scn.text(r)); n += 1; k = f"s{i:03d}@{o:04x}"
            if any(t is None for l in ls for t in l) and scn.text(r).strip(b"\x81\x40"): bad.append((k, "a character without an English glyph"))
            w, rows, kind = (256, 3, "bubble") if len(win) == 3 else (win[2] * 24, win[3], f"box {win[2]}x{win[3]}")
            e = max(sim.ends(l) for l in ls); m = len(ls) - (not ls[-1])
            use[kind].append((e, w, k, ls))
            if e > w or m > rows: bad.append((k, f"{kind}: {e}/{w} px, {m}/{rows} rows"))
    P = lambda a: struct.unpack_from("<I", sim.d.exe, a - vwf.BASE)[0]; rec = exe_text.scan(open(exe_text.EXE, "rb").read()); np_ = 0
    for k, r in rec.items():
        a = P(r["refs"][0])
        if a < vwf.ORG: continue
        kind = exe_text.kind(r); ls = sim.lines(sim.d.mem(a)); np_ += 1
        if kind: w, rows = layout.EXE[kind]; which = "big"
        else: kind, w, rows, which = "small window", 20 * len(ls[0]), 1, "small"                  # the game makes it 20 pixels per letter
        e = max(sim.ends(l, which) for l in ls); use[kind].append((e, w, k, ls))
        if e > w or len(ls) > rows: bad.append((k, f"{kind}: {e}/{w} px, {len(ls)}/{rows} rows"))
    print(f"text: {n} script pages and {np_} program strings laid out with the widths on the disc, {len(bad)} do not fit")
    for k, v in sorted(use.items(), key=lambda q: -len(q[1])):
        if len(v) > 40: e, w, i, _ = max(v, key=lambda q: q[0] / q[1]); print(f"   {k}: {len(v)}, fullest {e}/{w} px ({i})")
    return bad, use

def frame(sim, lines, w, rows, which="big"):
    n = 28 if which == "big" else 24; a = np.zeros((rows * n + 32, w + 40), np.uint8); sim.draw(a, 20, 16, lines, which, n); im = Image.fromarray(a * 17).convert("RGB")
    d = ImageDraw.Draw(im); d.rectangle((2, 2, im.width - 3, im.height - 3), outline=(110, 120, 200), width=3); d.line((20 + w, 6, 20 + w, im.height - 7), fill=(90, 0, 0)); return im

def sheets(sim, use):
    os.makedirs(OUT, exist_ok=True); im = Image.new("RGB", (640, 330)); a = np.zeros((330, 640), np.uint8); y = 6
    for which in ("big", "small"):
        x = 6
        for i in range(len(vwf.CHARS)):
            if x > 610: x = 6; y += 28
            sim.draw(a, x, y, [[0x20 + i]], which); x += sim.w[which][0x20 + i] + 6
        y += 44
    Image.fromarray(a * 17).save(OUT + "sim_glyphs.png"); P = []
    for k, v in sorted(use.items(), key=lambda q: -len(q[1])):
        for e, w, i, ls in sorted(v, key=lambda q: -q[0] / q[1])[:3 if len(v) > 40 else 1]: P.append((f"{i}  {k}  {e}/{w} px", frame(sim, ls, w, len(ls), "small" if k == "small window" else "big")))
    W, x, y, h = 1280, 0, 0, 0; im = Image.new("RGB", (W, 6000), (45, 45, 55)); d = ImageDraw.Draw(im)
    for t, p in P:
        if x + p.width > W: x = 0; y += h; h = 0
        d.text((x + 4, y + 2), t, fill="yellow"); im.paste(p, (x, y + 16)); x += p.width + 12; h = max(h, p.height + 24)
    im.crop((0, 0, W, y + h)).save(OUT + "sim_tightest.png")

def match(sim, shot, lines, which="big", pitch=28, out=None, area=None):
    """-> (differences, letter pixels, x, y). Finds the text in the picture by its shape, then compares every pixel: ink is what has the text's colour."""
    im = np.asarray(Image.open(shot).convert("RGB")).astype(int); w = max(sim.ends(l, which) for l in lines); h = (len(lines) - 1) * pitch + (24 if which == "big" else 20)
    a = np.zeros((h, w + 24), np.uint8); sim.draw(a, 0, 0, lines, which, pitch); a = a[:, :w] > 7; ax, ay, bx, by = area or (0, 0, 640, 480)
    r = cv2.matchTemplate(im[ay:by, ax:bx].max(2).astype(np.float32), a.astype(np.float32), cv2.TM_CCOEFF_NORMED); y, x = np.unravel_index(r.argmax(), r.shape); x += ax; y += ay
    c = im[y:y + h, x:x + w]; t = np.median(c[a], 0); m = np.abs(c - t).max(2) < min(70, t.max() * .6); best = (int((m != a).sum()), int(a.sum()), int(x), int(y), c, m)
    if out:
        c, m = best[4].astype(np.uint8), best[5]; s = np.dstack([a * 255] * 3).astype(np.uint8); e = np.zeros_like(s); e[a & m] = 90; e[a != m] = (255, 0, 0)
        g = np.full((4, w, 3), 90, np.uint8); q = Image.fromarray(np.vstack([s, g, c, g, e])); q.resize((q.width * 2, q.height * 2), 0).save(out)
    return best[:4]

if __name__ == "__main__":
    sim = Sim(Disc(sys.argv[2]))
    if sys.argv[1] == "check":
        bad = glyphs(sim.d); b, use = text(sim); bad += b; sheets(sim, use)
        for q in bad[:40]: print("  ", *q)
        print(f"{len(bad)} ERRORS" if bad else "no errors"); sys.exit(bool(bad))
    A = sys.argv[3:]; small = "--small" in A; pitch = int(A[A.index("--lines") + 1]) if "--lines" in A else 28
    if "--lines" in A: k = A.index("--lines"); del A[k:k + 2]
    A = [q for q in A if q != "--small"]; r = match(sim, A[0], sim.lines(vwf.units(A[1])), "small" if small else "big", pitch, OUT + "match.png")
    print(f"{r[0]} of {r[1]} letter pixels differ, text at {r[2]},{r[3]}")
