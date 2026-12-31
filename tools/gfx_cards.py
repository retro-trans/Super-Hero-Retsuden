"""Letter the 119 mission title cards (GRAPH 500-737) and the 175 encyclopedia plates (324-498) in English.

  py -3.11 tools/gfx_cards.py [plates|titles|sheet]      writes work/translation/en/gfx/NNN.png

Names come from work/glossary/characters.json, titles from work/translation/en/exe.txt (mission record n = card 500 + 2n)."""
import json, os, re, struct, sys
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import exe_text, gfx
ROOT = gfx.ROOT; OUT = ROOT + "/work/translation/en/gfx/"
SANS, SERIF = "C:/Windows/Fonts/NotoSansJP-VF.ttf", "C:/Windows/Fonts/NotoSerifJP-VF.ttf"
SERIFS = set(json.load(open(ROOT + "/work/ui/title_serif.json"))) if os.path.exists(ROOT + "/work/ui/title_serif.json") else set()

def face(path, size, weight):
    f = ImageFont.truetype(path, size); f.set_variation_by_axes([weight]); return f

def label(text, path, size, weight, maxw, S=4, slant=0):
    """Text as an 'L' mask at native size, squeezed sideways to maxw."""
    f = face(path, size * S, weight); x0, y0, x1, y1 = f.getbbox(text); h = int(size * 1.5 * S)
    m = Image.new("L", (x1 + 4 * S, h)); ImageDraw.Draw(m).text((2 * S - min(0, x0), 0), text, 255, f)
    if slant: m = m.transform((m.width + int(h * slant), h), Image.AFFINE, (1, slant, -h * slant, 0, 1, 0), Image.BICUBIC)
    w = min(maxw, round(m.width / S)); return m.resize((w, h // S), Image.LANCZOS)

def clean_plates():
    """Brushed metal without a name, for the silver and the gold frame: the card with the shortest name of each, its middle
    filled from the metal beside it (the grain runs sideways)."""
    a = {i: gfx.load(i)[161:188, :160, :3].astype(float) for i in range(324, 499)}
    gold = {i for i, p in a.items() if p[:, 2:6, 0].mean() - p[:, 2:6, 2].mean() > 40}; out = {}
    def extent(p):
        x = np.nonzero((p[4:24, 8:152].sum(2) < 170).any(0))[0] + 8; return x[0] - 4, x[-1] + 5
    for k, ids in ((True, gold), (False, set(a) - gold)):
        i = min(ids, key=lambda i: extent(a[i])[1] - extent(a[i])[0]); l, r = extent(a[i]); p = a[i].copy(); m = (l + r) // 2
        for x in range(l, r):                                  # mirror each half about its edge, cross-fade in the middle
            f = np.clip((x - m) / 8 + .5, 0, 1); L, R = max(8, 2 * l - x), min(151, 2 * r - x); p[:, x] = p[:, L] * (1 - f) + p[:, R] * f
        out[k] = p; print("gold" if k else "silver", i, l, r)
    return gold, out

def plates():
    names = {c["id"]: c["en"] for c in json.load(open(ROOT + "/work/glossary/characters.json", encoding="utf-8"))["characters"]}
    gold, clean = clean_plates()
    for i in range(324, 499):
        a = gfx.load(i).copy(); p = clean[i in gold].copy(); t = names[i - 324]
        m = label(t, SANS, 15, 850, 146); M = np.zeros(p.shape[:2]); g = np.asarray(m) / 255.
        ys = np.nonzero(np.asarray(label("Hg", SANS, 15, 850, 146)).max(1) > 90)[0]; y = 15 - (ys[0] + ys[-1]) // 2; x = 80 - g.shape[1] // 2
        for r in range(g.shape[0]):
            if 0 <= y + r < M.shape[0]: M[y + r, x:x + g.shape[1]] = g[r]
        hi = np.zeros_like(M); hi[1:, 1:] = M[:-1, :-1]
        p = p + (255 - p) * (hi * 0.55)[..., None]; p = p * (1 - M[..., None])
        a[161:188, 3:157, :3] = np.clip(p, 0, 255)[:, 3:157].astype(np.uint8)
        Image.fromarray(a).save(f"{OUT}{i:03d}.png")

def title_lines(t):
    """Two lines when the title has a natural break or is long."""
    f = face(SANS, 40, 850); full = f.getlength(t)
    if full <= 430: return [t]
    cut = [m.end() for m in re.finditer(r" ", t)]
    def cost(c):
        a, b = t[:c].strip(), t[c:].strip(); la, lb = f.getlength(a), f.getlength(b)
        return max(la, lb) - (140 if re.search(r"[!?:,.…–—]$", a) else 0) + (60 if re.search(r"\b(the|a|of|to|in|and|for)$", a) else 0)
    c = min(cut, key=cost); return [t[:c].strip(), t[c:].strip()]

def titles(part=0, parts=1):
    en = exe_text.translations(); b = open(exe_text.EXE, "rb").read(); n = 0
    pal = gfx.palette(500)[:16, :3].astype(float); for_card = np.random.default_rng
    for k in range(part, 119, parts):
        rng = for_card(k)
        p, = struct.unpack_from("<I", b, 0x8C066C6C + 68 * k + 8 - exe_text.BASE); t = en.get(f"x{p & 0xFFFFFF:06x}")
        if not t and k in (37, 63):                         # unused slots: the disc repeats the card of mission 5 there
            p, = struct.unpack_from("<I", b, 0x8C066C6C + 68 * 5 + 8 - exe_text.BASE); t = en.get(f"x{p & 0xFFFFFF:06x}")
        if not t: continue
        serif = k in SERIFS; L = title_lines(t); path = SERIF if serif else SANS
        size = min(64 if len(L) == 1 else 60, int(40 * 500 / max(face(path, 40, 800).getlength(x) for x in L) * 1.12))
        size = max(size, 34); M = Image.new("L", (640, 480)); H = int(size * 1.3)
        for j, x in enumerate(L):
            m = label(x, path, size, 850, 520); y = 226 - H * len(L) // 2 + j * H - int(size * .1)
            q = Image.new("L", M.size); q.paste(m, (62 if len(L) > 1 else 320 - m.width // 2, y)); M = ImageChops.lighter(M, q)      # descenders reach into the next line
        # rough edge like the photographed captions: shift rows and columns a little, then soften
        a = np.asarray(M.resize((1280, 960), Image.BICUBIC)).astype(float); jit = np.round(np.convolve(rng.normal(0, 1.5, 960), [.25, .5, .25], "same")).astype(int)
        a = np.stack([np.roll(r, s) for r, s in zip(a, jit)]); m = Image.fromarray(a.astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.1)).resize((640, 480), Image.LANCZOS)
        g = np.clip((np.asarray(m) / 255. - .12) / .7, 0, 1)[..., None]; rgb = pal[0] * (1 - g) + np.array([189, 189, 189.]) * g
        l, r = gfx.load(500 + 2 * k).copy(), gfx.load(501 + 2 * k).copy()
        full = np.hstack([l, r]); full[:480, :640, :3] = rgb.round().astype(np.uint8)
        Image.fromarray(full[:, :512].copy()).save(f"{OUT}{500 + 2 * k}.png"); Image.fromarray(full[:, 512:].copy()).save(f"{OUT}{501 + 2 * k}.png"); n += 1
    return n

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True); w = sys.argv[1:] or ["plates", "titles"]
    if "plates" in w: plates()
    if "titles" in w:
        from concurrent.futures import ProcessPoolExecutor
        with ProcessPoolExecutor(6) as ex: print(sum(ex.map(titles, range(6), [6] * 6)), "title cards")
    if "sheet" in w:
        o = Image.new("RGB", (10 * 160, 12 * 122))
        for k in range(119): o.paste(Image.fromarray(np.hstack([gfx.load(500 + 2 * k), gfx.load(501 + 2 * k)])).convert("RGB").crop((0, 0, 640, 480)).resize((158, 118)), (k % 10 * 160, k // 10 * 122))
        o.save(ROOT + "/work/source/titles_sheet.png")
