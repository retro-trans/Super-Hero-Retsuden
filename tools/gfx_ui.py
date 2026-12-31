"""Repaint the Japanese interface graphics in English: work/translation/en/gfx/NNN.png + work/ui/gfx_index.json.

  py -3.11 tools/gfx_ui.py            everything
  py -3.11 tools/gfx_ui.py 81 301     only the groups that write these textures (index is then left alone)

Each entry gives a texture (or a strip of pieces that the game shows side by side), the rectangle of the Japanese label,
the English and a style. Labels are erased by restoring the plate behind them and the English never leaves the rectangle.
Names come from work/glossary/characters.json and moves.json at run time.
"""
import json, os, sys, unicodedata
from functools import lru_cache
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gfx, pvr
ROOT = gfx.ROOT; OUT = ROOT + "/work/translation/en/gfx/"; S = 4
SANS, SERIF = "C:/Windows/Fonts/NotoSansJP-VF.ttf", "C:/Windows/Fonts/NotoSerifJP-VF.ttf"
TEX, FMT, INDEX, WARN, TOUCHED = {}, {}, {}, [], set()

# ---------------------------------------------------------------- textures and strips
def tex(i):
    if i not in TEX:
        TEX[i] = np.array(gfx.load(i)); FMT[i] = pvr.header(gfx.raw(i))[1]
    return TEX[i]

class Strip:
    """Pieces (texture, x0, y0, x1, y1) of equal height joined left to right; use as a context manager."""
    def __init__(s, *pieces): s.p = pieces
    def __enter__(s):
        s.a = np.hstack([tex(t)[y0:y1, x0:x1] for t, x0, y0, x1, y1 in s.p]); s.f = FMT[s.p[0][0]]; return s
    def __exit__(s, *e):
        if e[0]: return
        x = 0
        for t, x0, y0, x1, y1 in s.p: tex(t)[y0:y1, x0:x1] = s.a[:, x:x + x1 - x0]; x += x1 - x0; TOUCHED.add(t)
    def note(s, r, jp, en):
        x = 0
        for t, x0, y0, x1, y1 in s.p:
            a, b = max(r[0], x), min(r[2], x + x1 - x0)
            if b > a: INDEX.setdefault(t, []).append(dict(rect=[a - x + x0, r[1] + y0, b - x + x0, r[3] + y0], jp=jp, en=en))
            x += x1 - x0

def whole(i): h, w = tex(i).shape[:2]; return Strip((i, 0, 0, w, h))
def pair(i): return Strip((i, 0, 0, 512, 512), (i + 1, 0, 0, 128, 512))

# ---------------------------------------------------------------- erasing
def clear(s, r): x0, y0, x1, y1 = r; s.a[y0:y1, x0:x1] = 0
def flat(s, r, c): x0, y0, x1, y1 = r; s.a[y0:y1, x0:x1, :3] = c

def rows(s, r, L=None, R=None, noise=None):
    """Fill r row by row from clean columns left (L) and/or right (R) of it, with their grain."""
    x0, y0, x1, y1 = r; a = s.a[y0:y1].astype(float); L, R = L or R, R or L
    l, q = a[:, L[0]:L[1], :3], a[:, R[0]:R[1], :3]; ml, mr = l.mean(1, keepdims=True), q.mean(1, keepdims=True)
    cl, cr = sum(L) / 2, sum(R) / 2; x = np.arange(x0, x1); t = np.clip((x - cl) / (cr - cl), 0, 1) if cr != cl else x * 0.
    base = ml + (mr - ml) * t[None, :, None]
    k = np.diff(a[:, noise[0]:noise[1], :3] if noise else np.concatenate([l - ml, q - mr], 1), axis=1).mean(2)
    n = cv2.blur(np.random.default_rng(y0).normal(0, 1, (y1 - y0, x1 - x0 + 8)).astype(np.float32), (4, 1))[:, 4:-4]
    n *= min(6, np.median(np.abs(k)) * 1.5) / max(n.std(), 1e-6)
    s.a[y0:y1, x0:x1, :3] = np.clip(base + n[..., None], 0, 255).round(); s.a[y0:y1, x0:x1, 3] = 255

def inpaint(s, r, mask, rad=4):
    x0, y0, x1, y1 = r; p = 12; Y0, X0 = max(0, y0 - p), max(0, x0 - p); c = s.a[Y0:y1 + p, X0:x1 + p, :3]
    m = np.zeros(c.shape[:2], np.uint8); m[y0 - Y0:y1 - Y0, x0 - X0:x1 - X0] = mask.astype(np.uint8) * 255
    s.a[Y0:y1 + p, X0:x1 + p, :3] = cv2.inpaint(c.copy(), m, rad, cv2.INPAINT_TELEA)

# ---------------------------------------------------------------- text
@lru_cache(None)
def font(path, size, w):
    f = ImageFont.truetype(path, size); f.set_variation_by_axes([w]); return f

def st(fill, out=(), sh=(), glow=(), w=700, slant=0., k=1., face=SANS):
    """fill: colour or gradient [(pos, colour)..] over the capital height; out: [(radius, colour)..]; sh: (dx, dy, colour, opacity);
    glow: (radius, colour, strength); w: weight; k: horizontal stretch."""
    return dict(fill=fill, out=sorted(out, key=lambda o: -o[0]), sh=sh, glow=glow, w=w, slant=slant, k=k, face=face)

def hexc(c): return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4)) if isinstance(c, str) else c
def paint(fill, y):
    if isinstance(fill, (str, tuple)): return np.broadcast_to(np.array(hexc(fill), float), (len(y), 3))
    p = [q for q, _ in fill]; c = np.array([hexc(q) for _, q in fill], float)
    return np.stack([np.interp(y, p, c[:, i]) for i in range(3)], 1)
def dil(m, r):
    n = int(round(r * S)); return cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * n + 1, 2 * n + 1))) if n else m
def over(dst, m, c):
    """Composite colour rows c (h,3) with mask m (0..1) onto premultiplied float RGBA dst."""
    m = m[..., None]; dst *= 1 - m; dst[..., :3] += m * c[:, None, :]; dst[..., 3:] += m

def layer(w, h, spans, y, cap, align="c", warn=""):
    """Premultiplied RGBA (h, w) of one line. spans: [(text, style)]; y: top of the capitals."""
    s0 = spans[0][1]; f = font(s0["face"], max(8, round(cap * S / .733)), s0["w"]); full = "".join(t for t, _ in spans)
    o = max([q[0] for _, z in spans for q in z["out"]] + [0]); sh = s0["sh"]
    gl = s0["glow"][0] * 1.5 if s0["glow"] else 0
    ml, mr = max(gl, o + max(0, -(sh[0] if sh else 0))), max(gl, o + max(0, sh[0] if sh else 0))
    bb = f.getbbox(full, anchor="ls"); sl = s0["slant"]; lean = sl * cap; low = bb[3] / S * sl
    natural = (bb[2] - bb[0]) / S; room = w - ml - mr - lean - low - .5; k = min(s0["k"], room / natural)
    if k < .62: WARN.append(f"{warn} {full!r}: condensed to {k:.2f}")
    wide = natural * k; free = room - wide; x = ml + low + {"l": 0, "c": free / 2, "r": free}[align]
    base = (y + cap) * S; W, H = w * S, h * S; canvas = np.zeros((H, W, 4), np.float32); masks = []; pos = 0; pre = ""
    for t, z in spans:
        im = Image.new("L", (int(f.getlength(full)) + 16 * S, int(cap * S * 2.4))); b0 = int(cap * S * 1.6)
        ImageDraw.Draw(im).text((4 * S - bb[0] + f.getlength(pre), b0), t, font=f, fill=255, anchor="ls"); pre += t
        # out (X, Y) -> in: x = (X - ox - slant * (base - Y)) / k + 4S, y = Y - base + b0
        m = im.transform((W, H), Image.AFFINE, (1 / k, sl / k, -(x * S + sl * base) / k + 4 * S, 0, 1, b0 - base), Image.BICUBIC)
        masks.append((np.asarray(m, np.float32) / 255, z))
    yy = (np.arange(H) - y * S) / (cap * S); al = np.maximum.reduce([m for m, _ in masks])
    if s0["glow"]:
        r, c, g = s0["glow"]; q = cv2.GaussianBlur(dil(al, r / 2), (0, 0), r * S / 2); over(canvas, np.clip(q * g, 0, 1), paint(c, yy))
    if sh:
        q = dil(al, o); q = cv2.warpAffine(q, np.float32([[1, 0, sh[0] * S], [0, 1, sh[1] * S]]), (W, H)); over(canvas, q * (sh[3] if len(sh) > 3 else 1), paint(sh[2], yy))
    for j in range(max(len(z["out"]) for _, z in masks)):
        for m, z in masks:
            if j < len(z["out"]): over(canvas, dil(m, z["out"][j][0]), paint(z["out"][j][1], yy))
    for m, z in masks: over(canvas, m, paint(z["fill"], yy))
    return cv2.resize(canvas, (w, h), interpolation=cv2.INTER_AREA)

def blend(s, x0, y0, lay):
    h, w = lay.shape[:2]; d = s.a[y0:y0 + h, x0:x0 + w].astype(float); al = np.clip(lay[..., 3:], 0, 1)
    rgb = lay[..., :3] / np.maximum(al, 1e-6); da = d[..., 3:] / 255
    if s.f == 0:                                                      # 1-bit alpha: mix on opaque ground, hard edge elsewhere
        on = da > .5; new = np.where(on, d[..., :3] * (1 - al) + rgb * al, rgb); ok = on | (al >= .5); al = np.where(ok, 1., 0.)
        d = np.concatenate([new * ok, al * 255], 2)
    elif s.f == 1: d[..., :3] = d[..., :3] * (1 - al) + rgb * al
    else:
        a = al + da * (1 - al); d = np.concatenate([(rgb * al + d[..., :3] * da * (1 - al)) / np.maximum(a, 1e-6), a * 255], 2)
    s.a[y0:y0 + h, x0:x0 + w] = np.clip(d, 0, 255).round()

def put(s, r, en, style, cap, jp="", align="c", dy=0, note=True):
    """One line of English centred on r's middle row (capitals), inside r. en: text or [(text, style)..]."""
    x0, y0, x1, y1 = r; spans = [(en, style)] if isinstance(en, str) else en; full = "".join(t for t, _ in spans); z = spans[0][1]; cap0 = cap
    o = max([q[0] for _, q2 in spans for q in q2["out"]] + [0]); shy = max(0, z["sh"][1]) if z["sh"] else 0
    low = .30 if any(c in "gjpqy()" for c in full) else .16 if any(c in ",;" for c in full) else 0.; h = y1 - y0
    cap = min(cap, (h - 2 * o - shy) / (1 + low * .95) if low else h - 2 * o - shy)
    f = font(z["face"], 100, z["w"]); nat = f.getlength(full) / 73.3; sx = abs(z["sh"][0]) if z["sh"] else 0
    while cap > max(9, .75 * cap0) and (x1 - x0 - 2 * o - sx - z["slant"] * cap) / (nat * cap) < .72: cap -= .25      # rather a little smaller than squeezed
    y = (h - shy) / 2 - cap / 2 + dy; y = max(o, min(y, h - o - shy - cap * (1 + low * .95)))
    blend(s, x0, y0, layer(x1 - x0, h, spans, y, cap, align, f"{s.p[0][0]}")); TOUCHED.update(p[0] for p in s.p)
    if note: s.note(r, jp, full)

@lru_cache(None)
def parts(i):
    a = gfx.load(i); n, l, z, _ = cv2.connectedComponentsWithStats((a[..., 3] > 0).astype(np.uint8), connectivity=8); return a, l, z
def sweep(s, i, r):
    """Also clear strokes that stick out of r by a few pixels (components of the original mostly inside r)."""
    a, l, z = parts(i); x0, y0, x1, y1 = r; k, n = np.unique(l[y0:y1, x0:x1], return_counts=True)
    for c, m in zip(k, n):
        X, Y, W, H, A = z[c]
        near = X >= x0 - 9 and Y >= y0 - 5 and X + W <= x1 + 9 and Y + H <= y1 + 5
        if c and near and (m * 2 >= A or A < 40): s.a[(l == c) & (s.a == a).all(2)] = 0
    for c in range(1, len(z)):                                        # loose dots right beside r
        X, Y, W, H, A = z[c]
        if A < 14 and X >= x0 - 3 and Y >= y0 - 5 and X + W <= x1 + 3 and Y + H <= y1 + 5: s.a[(l == c) & (s.a == a).all(2)] = 0
def label(i, r, en, style, cap, jp="", align="l", **k):
    """A label on transparent ground."""
    with whole(i) as s:
        clear(s, r); sweep(s, i, r)
        if en: put(s, r, en, style, cap, jp, align, **k)
        else: s.note(r, jp, "")

GROUPS = []
def group(*ids):
    def d(f): GROUPS.append((set(ids), f)); return f
    return d

# ---------------------------------------------------------------- names
def norm(t): return unicodedata.normalize("NFKC", t).replace(" ", "").replace("α", "a").replace("β", "b")
def table(name):
    p = f"{ROOT}/work/glossary/{name}.json"; t = {}
    if not os.path.exists(p): return t
    def walk(o):
        if isinstance(o, dict):
            if isinstance(o.get("jp"), str) and isinstance(o.get("en"), str) and o["en"]: t.setdefault(norm(o["jp"]), o["en"])
            else:
                for k, v in o.items():
                    if isinstance(v, str) and any(ord(c) > 0x2fff for c in k): t.setdefault(norm(k), v)
                    else: walk(v)
        elif isinstance(o, list):
            for v in o: walk(v)
    walk(json.load(open(p, encoding="utf8"))); return t
CHARS, MOVES = table("characters"), table("moves")
MISSING = []
def name(jp): return CHARS[norm(jp)]
# used only while moves.json has no entry for the name
DRAFT = {"ライダーキック": "Rider Kick", "ライダーダブルキック": "Rider Double Kick", "デンジエンド": "Denji End", "ダブルキカイダーアタック": "Double Kikaider Attack",
    "ゴレンジャーストーム": "Gorenger Storm", "トリプルZ": "Triple Z", "V3ホッパー": "V3 Hopper", "ブラストレーザー": "Blast Laser", "ジャッカーコバック": "JAKQ Covack",
    "ビッグボンバー": "Big Bomber", "X二段キック": "X Double Kick", "スカイジェット変形": "Sky Jet Change", "レーダー": "Radar", "グランカー変形": "Gran Car Change",
    "超力招来": "Choriki Shorai", "ゼーバーイナズマンF": "Zeber Inazuman F", "大切断": "Great Slice", "秘剣影写し": "Secret Shadow Sword", "嵐兄弟合体技": "Arashi Brothers Combo",
    "大回転スカイキック": "Spinning Sky Kick", "頭部破壊砲": "Head Cannon", "ストロンガー電キック": "Stronger Electro Kick", "ウルトラサイクロン": "Ultra Cyclone",
    "エレキハンド": "Elec Hand", "レーダーハンド": "Radar Hand", "ロボ変身": "Robo Change", "バイオ変身": "Bio Change", "リボルクラッシュ": "Revol Crash",
    "スパークカッター": "Spark Cutter", "ゲル状化": "Gel Form", "ロボコンカー": "Robocon Car", "マシンサンダー": "Machine Thunder", "ポワトリンフラッシュ": "Poitrine Flash",
    "ZXキック": "ZX Kick", "三門砲": "Triple Cannon", "シャドーセイバー": "Shadow Saber", "トランプショット": "Trump Shot", "クロスハリケーン": "Cross Hurricane",
    "念動力": "Telekinesis", "強風": "Gale", "レーザー光線": "Laser Beam", "甲羅くずし": "Shell Crush", "毒液": "Venom", "超念力": "Psychic Power",
    "大火炎放射": "Great Flamethrower", "悪魔笛": "Devil's Flute", "黒十字スパーク": "Black Cross Spark", "ライダーパンチ": "Rider Punch"}
def move(jp):
    k = norm(jp)
    if k not in MOVES: MISSING.append(jp)
    return MOVES.get(k) or DRAFT[k]

# ---------------------------------------------------------------- styles
HINT = st("d5d5d5", [(1.5, "393939")], w=750)
HINT3 = st("dedede", [(1.7, "182018")], w=750)
MSGY = st("ffee73", [(1.2, "100800")], w=700); MSGP = st("ff73a4", [(1.2, "411829")], w=700); MSGO = st("ff9c73", [(1.2, "412018")], w=700)
MSGV = st("e69cf6", [(1.2, "391842")], w=700)
WHITE = st("e6e6e6", [(1, "000000")], w=600)
MOVE = st("e6e6e6", [(2.4, "181818")], w=800)
def hint(i, r, en, jp="", cap=12, style=HINT, align="l", **k): label(i, r, en, style, cap, jp, align, **k)

# ---------------------------------------------------------------- the seven title plates share one piece of artwork
PLATES = (81, 102, 110, 113, 117, 282, 301)
@lru_cache(None)
def clean_plate():
    q = np.stack([gfx.load(i)[:64, :226, :3] for i in PLATES]).astype(np.float32); v = q.mean(3)
    ok = (np.ptp(q, axis=3) <= 10) & (v > 140) & (v < 233); ref = None
    g = lambda z: cv2.GaussianBlur(z.astype(np.float32), (0, 0), 6)
    for _ in range(5):
        k = ok if ref is None else ok & (np.abs(v - ref) < 15); med = np.ma.median(np.ma.array(v, mask=~k), 0).filled(0); has = k.any(0)
        ref = g(med * has) / np.maximum(g(has), 1e-3)
    pick = np.where(k, np.abs(v - ref), 999).argmin(0); out = np.take_along_axis(q, pick[None, ..., None], 0)[0]
    grain = cv2.blur(np.random.default_rng(1).normal(0, 1, (64, 260)).astype(np.float32), (7, 1))[:, 8:234] * 11
    flatmed = np.median(q, 0); same = (np.abs(q - flatmed).max(3) < 14).sum(0) >= 4; same[7:55, 34:182] &= np.abs(flatmed.mean(2) - ref)[7:55, 34:182] < 14; out = np.where(same[..., None], flatmed, out); has = has | same
    out = np.where(has[..., None], out, (ref + grain)[..., None])
    out[:, 184:] = np.median(q, 0)[:, 184:]                           # the bracket: enough textures show it clean
    return np.clip(out, 0, 255).round().astype(np.uint8)
def plate(s):
    m = np.zeros((64, 226), np.uint8); cv2.rectangle(m, (31, 3), (183, 59), 1, -1); cv2.ellipse(m, (33, 31), (31, 28), 0, 0, 360, 1, -1); cv2.rectangle(m, (184, 24), (187, 57), 1, -1); cv2.rectangle(m, (184, 5), (190, 23), 1, -1)
    m = m > 0; s.a[:64, :226][m, :3] = clean_plate()[m]

def title(i, *parts):
    """parts: (rect, en, style, cap, jp, align)"""
    with whole(i) as s:
        plate(s)
        for r, en, z, cap, jp, al in parts: put(s, r, en, z, cap, jp, al)

BLACKW = st("181818", [(2.4, "eeeeee")], w=900, slant=.22)
def big(fill, edge="181818", r=2): return st(fill, [(r, edge)], w=900, slant=.22)

@group(81, 82)
def options():
    title(81, ((10, 6, 184, 58), "Options", big("ffcd41"), 31, "オプション", "c"))
    hint(81, (26, 69, 137, 91), "Change", "設定変更"); hint(81, (49, 96, 113, 119), "Exit", "終了")
    y = st("ffee62", [(2.6, "181818")], w=900, slant=.22); g = st("f2f2f4", [(2.6, "20e620")], w=850, slant=.22); d = st("a8a8a8", [(2.6, "5a5a5a")], w=850, slant=.22)
    label(81, (2, 122, 151, 151), "Sound", y, 17, "サウンド設定"); label(81, (2, 200, 180, 231), "Jump Pack", y, 17, "ぷるぷるぱっく")
    for y0, z in (152, g), (176, d): label(81, (1, y0, 85, y0 + 24), "Stereo", z, 14, "ステレオ"); label(81, (93, y0, 173, y0 + 24), "Mono", z, 14, "モノラル")
    label(81, (1, 231, 46, 256), "On", g, 14, "オン"); label(81, (50, 231, 95, 256), "Off", g, 14, "オフ")
    label(81, (98, 231, 145, 256), "On", d, 14, "オン"); label(81, (148, 231, 192, 256), "Off", d, 14, "オフ")
    label(82, (0, 0, 119, 32), "Volume", y, 18, "ボリューム", "r")

@group(1, 75, 76)
def copyright_():
    z = st("bdbdbd", [(3, "181818")], w=700)
    label(1, (25, 192, 148, 213), "ISHIMORI PRO · TOEI", z, 12, "石森プロ・東映")
    label(76, (24, 192, 147, 213), "ISHIMORI PRO · TOEI", z, 12, "石森プロ・東映")

@group(2)
def battle2():
    z = lambda c, e: st(c, [(1.6, e)], w=900, slant=.25)
    label(2, (0, 144, 73, 168), "Mastery", z("de9c08", "181000"), 14, "熟練度"); label(2, (0, 168, 96, 192), "Combo", z("6a9cde", "081018"), 14, "連続攻撃")
    label(2, (0, 192, 96, 216), "No Damage", z("6a9cde", "181820"), 14, "ノーダメージ")
    with whole(2) as s:
        for y0, y1, c, en, jp in ((126, 141, "521800", "Mastery", "熟練度"), (150, 166, "000839", "Defeated", "倒した数"), (174, 190, "000839", "Combo", "連続攻撃"), (198, 214, "000839", "No Damage", "ノーダメージ")):
            rows(s, (165, y0, 220, y1), (162, 165), (220, 222)); put(s, (163, y0, 222, y1), en, st(c, w=750), 10, jp)

@group(3)
def battle3():
    hint(3, (1, 150, 92, 172), "Change Hero", "キャラ変更", 11); hint(3, (1, 176, 41, 197), "Use", "使用"); hint(3, (48, 176, 91, 197), "Use", "発動")
    hint(3, (1, 224, 19, 244), "", "で"); hint(3, (81, 224, 141, 249), "Logic", "ロジック")
    hint(3, (167, 131, 231, 153), "Confirm", "決定"); hint(3, (167, 155, 241, 179), "Cancel", "キャンセル"); hint(3, (144, 201, 251, 225), "Select Leader", "リーダー選択")
    for x0, y0, x1, y1 in ((1, 176, 41, 197), (48, 176, 91, 197), (167, 155, 241, 179)):    # Use, Use, Cancel: level with Item, Special, Logic
        a = tex(3)[y0:y1, x0:x1]; a[:-2] = a[2:].copy(); a[-2:] = 0

@group(90)
def banner():
    """Side banner of Player Select: AKARANGER -> AKARENGER, with the banner's own E. The letters are holes in the red;
    the strip runs down the left half and goes on in the right half."""
    a = tex(90); s = np.vstack([a[:, :128], a[:224, 128:]]); hole = s[..., 3] == 0; key = s[hole][0].copy()
    n = cv2.connectedComponents(hole.astype(np.uint8))[1]; A, E = n == n[250, 100], n == n[256 + 120, 20]
    for y in np.flatnonzero(A.any(1)):                                  # close the A with red from the same row
        ok = np.flatnonzero(s[y, :, 3])
        for x in np.flatnonzero(A[y]): c = ok[ok % 2 == x % 2]; s[y, x] = s[y, c[x * 7 % len(c)]]
    y = np.flatnonzero(E.any(1)); s[212:212 + len(y)][E[y[0]:y[-1] + 1]] = key
    a[:, :128] = s[:256]; a[:224, 128:] = s[256:]; TOUCHED.add(90)
    INDEX.setdefault(90, []).append(dict(rect=[0, 206, 128, 256], jp="A", en="E"))

ORG = [(0, "ff9a20"), (1, "ee4a20")]
@group(4)
def battle4():
    hint(4, (64, 162, 107, 183), "Item", "アイテム"); hint(4, (113, 162, 176, 184), "Special", "必殺技"); hint(4, (64, 186, 172, 209), "Set Leader", "リーダー決定")
    with Strip((4, 10, 211, 256, 252), (4, 0, 164, 56, 205)) as s:
        rows(s, (14, 5, 288, 37), (4, 14), (288, 298)); w = st("dedede", sh=(2, 2, "000018", .9), w=850, slant=.2)
        put(s, (14, 5, 288, 37), [("Leader ", dict(w, fill=ORG)), ("changed!", w)], w, 18, "リーダーを変更しました")

@group(46, 47, 48, 72)
def lists():
    z = st("e6e6e6", w=600); L = lambda i, r, en, jp: label(i, r, en, z, 14 if i == 46 else 12, jp)
    for r, jp in (((2, 1, 168, 24), "アカレンジャー"), ((9, 24, 144, 48), "ライダー１号"), ((2, 48, 120, 72), "キカイダー")): L(46, r, name(jp), jp)
    for r, jp in (((2, 72, 168, 96), "ライダーキック"), ((2, 96, 240, 120), "ゴレンジャーストーム"), ((0, 120, 142, 144), "デンジエンド")): L(46, r, move(jp), jp)
    for y, w, jp in ((0, 121, "回復薬"), (20, 121, "超回復薬"), (40, 121, "気力薬"), (60, 121, "超気力薬"), (80, 121, "カレーライス")): L(47, (1, y, w, y + 20), name(jp), jp)
    L(47, (0, 100, 121, 120), "Time Bomb", "時限爆弾")
    with whole(47) as s:
        for y, jp, en in (120, "積極的", "Aggressive"), (152, "冷静", "Calm"), (184, "回避", "Evasive"):
            r = (14, y + 5, 82, y + 28); rows(s, r, (6, 13), (84, 91)); put(s, (6, y + 4, 91, y + 28), en, st("e0e0e0", [(1.2, "303030")], w=750), 12, jp)
    for y, w, jp in ((0, 119, "ライダー１号"), (20, 117, "ライダーＶ３"), (40, 100, "スカイゼル"), (60, 99, "イナズマン"), (80, 100, "変身忍者嵐")): L(48, (2, y, w, y + 20 - (y == 80)), name(jp), jp)
    label(72, (35, 0, 218, 32), move("ライダーキック"), MOVE, 17, "ライダーキック", "c"); label(72, (10, 32, 248, 64), move("ゴレンジャーストーム"), MOVE, 17, "ゴレンジャーストーム", "c")

@group(77, 78)
def menu():
    items = ("Game Start", "ゲームスタート"), ("Character Index", "キャラ図鑑"), ("Options", "オプション")
    with whole(77) as s:
        for n, (en, jp) in enumerate(items):
            for src, dst, z in ((0, 32, st("d5d5d5", [(1, "203818")], sh=(2, 2, "102008", .8), w=900)), (128, 160, st("ffffe0", glow=(5, "ffff40", 1.1), w=900))):
                y = dst + n * 32; s.a[y:y + 32, 64:256] = s.a[src:src + 32, 64:256]; put(s, (74, y + 3, 246, y + 29), en, z, 14, jp)
    with whole(78) as s:
        for n, (en, jp) in enumerate(items):
            y = 32 + n * 32; s.a[y:y + 32, 0:192] = s.a[0:32, 0:192]; put(s, (10, y + 3, 182, y + 29), en, st("bcff88", w=900), 14, jp)

@group(85, 86)
def player():
    with Strip((85, 0, 0, 256, 64), (85, 0, 64, 48, 128)) as s:
        rows(s, (13, 10, 290, 54), (8, 13), (256 + 35, 256 + 38)); put(s, (12, 6, 292, 56), "Player Select", st("ff9c00", [(2.2, "181818")], w=900, slant=.22, k=1.1), 28, "プレイヤーセレクト")
    hint(85, (74, 113, 200, 135), "Select Hero", "キャラ選択"); hint(85, (24, 137, 91, 160), "Confirm", "決定"); hint(85, (118, 137, 244, 160), "Cancel", "キャンセル")
    for i, r, jp, c in ((85, (36, 166, 213, 196), "ライダー１号", "297b00"), (85, (36, 213, 213, 243), "キカイダー", "0031ac"), (86, (36, 9, 217, 35), "アカレンジャー", "b40000")):
        with whole(i) as s: rows(s, r, (28, 36), (r[2], 223)); put(s, r, name(jp), st(c, w=800), 18, jp)

# ---------------------------------------------------------------- save / load sheets
@group(94, 95, 96)
def save1():
    L = lambda r, en, jp, al="l": label(94, r, en, WHITE, 12, jp, al)
    L((144, 129, 210, 153), "Leader", "現リーダー"); L((213, 128, 237, 153), "", "件")
    L((1, 154, 66, 175), "Solved", "解決数"); L((66, 154, 256, 175), "has not been saved.", "が保存されていません")
    L((1, 177, 63, 199), "File", "ファイル", "r"); L((65, 177, 219, 199), "Save Slot", "セーブするエリア"); L((224, 177, 249, 201), "", "枚")
    L((1, 201, 62, 223), "Allies", "仲間数"); L((62, 201, 219, 223), "Load Slot", "ロードするエリア"); L((225, 202, 247, 224), "", "人")
    L((1, 225, 79, 245), "Saved On", "セーブ日時"); L((81, 224, 234, 245), "Please select one", "を選んでください")
    label(95, (1, 194, 127, 222), "Character Cards", st("acff10", [(2.4, "181818")], w=900), 14, "キャラカード")
    for y, c, sh, en, jp in ((192, "ff8308", "7b4a20", "FILE SAVE", "ファイルセーブ"), (224, "297bd5", "526aa4", "FILE LOAD", "ファイルロード")):
        with Strip((96, 0, y, 256, y + 32), (95, 128, y, 176, y + 32)) as s:
            rows(s, (17, 4, 288, 28), (8, 17), (288, 296)); put(s, (17, 3, 288, 29), en, st(c, [(1.8, "f6f6f6")], sh=(2, 2, sh, .8), w=900, slant=.22, k=1.15), 16, jp)

@group(97)
def save2():
    Y, C = MSGY, 13; W = st("e6e6e6", [(1.2, "000000")], w=600); L = lambda r, en, jp, z=Y, al="l": label(97, r, en, z, C, jp, al)
    lb, rd, bl = st("83c5ff", [(1.6, "181818")], w=900), st("ff6262", [(1.6, "181818")], w=900), st("94e6ff", [(1.6, "181818")], w=900)
    L((1, 0, 193, 24), "Continue the game", "このままゲームを"); L((201, 0, 247, 24), "Yes", "はい", W); L((1, 24, 140, 48), "as it is?", "続けますか？"); L((153, 25, 224, 48), "No", "いいえ", W)
    L((1, 49, 212, 71), [("The file will be ", Y), ("overwritten.", dict(Y, fill="83fff6"))], "ファイルを上書きします。")
    L((1, 73, 156, 95), "Is this OK?", "よろしいですか？"); L((165, 72, 237, 95), "Load", "ロード", lb, "r")
    L((1, 96, 95, 119), "File", "ただいま", Y, "r"); L((96, 96, 184, 119), "in progress...", "中・・・"); L((196, 96, 253, 119), "now?", "しても")
    L((1, 120, 178, 145), "complete.", "が終了しました。"); L((179, 120, 254, 145), "Save", "セーブ", rd, "r")
    L((5, 145, 207, 168), "The memory card", "メモリーカードが"); L((4, 168, 123, 193), "is not inserted.", "ありません"); L((130, 170, 169, 192), "Yes", "はい", W); L((130, 194, 188, 214), "No", "いいえ", W)
    L((1, 193, 122, 214), [("Cancel ", dict(rd, fill="ffee73")), ("saving", rd)], "セーブを中止", rd); L((6, 215, 99, 236), "now?", "しますか？")
    L((106, 214, 227, 236), [("Cancel ", dict(bl, fill="ffee73")), ("loading", bl)], "ロードを中止", bl)

RED = st("e61439", [(2.4, "bdbdbd")], w=900)
@group(98, 99)
def save3():
    y = st("ffe683", sh=(2, 2, "202020", .8), w=700); w = st("ffffff", sh=(1, 1, "202020", .6), w=600); p = dict(y, fill="ff7bb4")
    with whole(98) as s:
        rows(s, (30, 17, 183, 40), (21, 30), (183, 187)); rows(s, (40, 41, 172, 64), (14, 38), (174, 194)); rows(s, (76, 66, 138, 112), (20, 70), (142, 188))
        put(s, (30, 17, 183, 40), [("Save", p), (" your progress", y)], y, 12, "ここまでのファイルを"); put(s, (40, 41, 172, 64), "up to here?", y, 12, "セーブしますか？")
        put(s, (77, 66, 138, 90), "Yes", w, 12, "はい", "l"); put(s, (77, 89, 138, 112), "No", w, 12, "いいえ", "l")
        clear(s, (1, 233, 255, 256)); put(s, (1, 233, 255, 256), "Do not remove the memory card.", RED, 13, "メモリーカードを抜かないでください")
    y = st("ffee73", [(1, "302820")], w=650)
    def window(word, col):
        with whole(99) as t:
            rows(t, (42, 24, 187, 62), (18, 42), (187, 190)); t.a[11:24, 42:184] = t.a[26:39, 42:184]; t.a[62:65, 42:187] = t.a[56:59, 42:187]; t.a[65:68, 42:182] = t.a[53:56, 42:182]
            z = word == "loading"; w = dict(y, fill=col)
            put(t, (42, 9, 187, 24), "Press B to stop", y, 11, "Ｂボタンを押すと、", "l", note=z)
            put(t, (42, 28, 96, 48), word, w, 11, "ロード", "l", note=z); put(t, (97, 28, 187, 48), "and return", y, 11, "を中止して", "l", note=z)
            put(t, (42, 50, 187, 68), "to the game.", y, 11, "ゲームに戻ります。", "l", note=z)
        return t.a
    a0 = tex(99).copy(); px, py = patch_at(a0); alt = window("saving", "ff7bb4")[py:py + 24, px:px + 56].copy(); tex(99)[:] = a0; window("loading", "6aa4ff")
    with whole(99) as s: s.a[80:104, 0:56, :3] = alt[..., :3]; s.note((0, 80, 56, 104), "セーブ", "saving")
    b = st("ffee73", [(1.4, "393918")], w=800); r = st("ff2929", [(1.4, "410808")], w=800)
    label(99, (1, 105, 207, 134), "Checking the", b, 19, "メモリーカードの", "c"); label(99, (4, 135, 204, 167), [("memory", r), (" card...", b)], r, 19, "チェック中です", "c")
    for y0, en, jp in (168, "not inserted.", "セットされていません。"), (208, "not formatted.", "フォーマットされていません"):
        x = (26, 158) if y0 == 168 else (46, 178)
        label(99, (x[0], y0, x[1], y0 + 20), "Memory card is", MSGY, 12, "メモリーカードが", "c"); label(99, (1, y0 + 20, 201 if y0 == 168 else 224, y0 + 40), en, MSGP, 12, jp, "c")

def patch_at(a):
    """Where the spare 56x24 piece of texture 99 ("save") lies over the window: best match on the pixels both share."""
    p = a[80:104, :56, :3].astype(int); best = min((np.sort(np.abs(a[y:y + 24, x:x + 56, :3].astype(int) - p).sum(2).ravel())[:700].mean(), x, y) for x in range(20, 70) for y in range(10, 44))
    print("patch", best); return best[1:]

@group(100, 101)
def save4():
    def L(i, r, en, z, jp): label(i, r, en, z, 12, jp, "c")
    L(100, (25, 0, 156, 19), "The memory card", MSGY, "メモリーカードの"); L(100, (0, 20, 186, 40), [("has too few", MSGY), (" free blocks.", MSGP)], MSGY, "空き容量が足りません")
    L(100, (9, 41, 233, 61), "Super Hero Retsuden", MSGO, "「スーパーヒーロー烈伝」の"); L(100, (1, 62, 239, 81), [("needs ", MSGY), ("16 free blocks", MSGP)], MSGY, "ファイルセーブには、16ブロックの")
    L(100, (28, 83, 203, 103), "to save its file.", MSGY, "空き容量が必要です。"); L(100, (12, 105, 247, 123), "Press START to begin the game,", MSGY, "スタートボタンを押すとゲームは")
    L(100, (20, 123, 239, 141), "but if you play on like this", MSGY, "開始されますが、このままでは"); L(100, (0, 141, 255, 160), [("you ", MSGY), ("will not be able to save.", MSGP)], MSGY, "途中、ファイルセーブができません。")
    V = dict(MSGV, w=600)
    L(100, (13, 161, 197, 177), "* To save, insert a memory card", V, "※ファイルをセーブするには"); L(100, (12, 177, 197, 193), "with 16 or more free blocks", V, "空き容量が16ブロック以上の")
    L(100, (46, 193, 162, 209), "that is formatted", V, "フォーマット済みの"); L(100, (0, 209, 207, 225), "in the controller.", V, "メモリーカードをセットしてください")
    L(100, (5, 225, 254, 247), "Without loading a data file,", MSGY, "データファイルをロードせずに、")
    sh, B = "Super Hero Retsuden", 101
    L(B, (1, 2, 192, 20), sh, MSGO, "「スーパーヒーロー烈伝」の"); L(B, (6, 20, 188, 39), "file found.", MSGY, "ファイルを確認しました。")
    L(B, (21, 40, 212, 59), sh, MSGO, "「スーパーヒーロー烈伝」の"); L(B, (0, 59, 232, 77), "file was not found.", MSGY, "ファイルは見つかりませんでした。"); L(B, (3, 77, 232, 95), "A new game will begin.", MSGY, "新規にゲームを開始します。")
    L(B, (5, 97, 249, 119), [("The memory card is ", MSGY), ("damaged.", MSGP)], MSGY, "メモリーカードが壊れています。")
    L(B, (24, 123, 236, 144), sh, MSGO, "「スーパーヒーロー烈伝」の"); L(B, (6, 144, 250, 164), [("file data is ", MSGY), ("damaged.", MSGP)], MSGY, "ファイルデータが壊れています。")
    L(B, (4, 172, 247, 193), "Therefore the file could", MSGY, "そのためファイルを読み込む"); L(B, (22, 193, 234, 213), "not be loaded.", MSGY, "ことができませんでした。"); L(B, (3, 217, 252, 240), "A new game will begin.", MSGY, "新規にゲームを開始します。")

# ---------------------------------------------------------------- case screens
@group(102)
def cases():
    title(102, ((10, 6, 116, 58), "Case", big("009c00", "083008"), 31, "事件", "l"), ((112, 22, 184, 57), "List", dict(BLACKW, w=900), 19, "一覧", "c"))
    for r, en, c, jp in (((6, 102, 124, 137), "SOLVED", "0045b4", "解決済"), ((132, 102, 252, 137), "UNSOLVED", "bd0000", "未解決")): label(102, r, en, st(c, w=750, k=1.2), 20, jp, "c")
    hint(102, (24, 145, 89, 168), "Select", "選択"); hint(102, (120, 145, 176, 168), "Back", "戻る"); hint(102, (24, 169, 89, 192), "View", "詳細"); hint(102, (43, 192, 89, 216), "Info", "表示")
    hint(102, (120, 169, 176, 192), "Sort", "ファイル"); hint(102, (146, 192, 176, 209), "Files", "ソート", 10)
    with whole(102) as s:
        z = st("081031", w=750)
        rows(s, (184, 149, 233, 170), (180, 184), (234, 240)); rows(s, (184, 170, 233, 191), (180, 184)); put(s, (181, 152, 234, 171), "Unsolved", z, 10, "未解決"); put(s, (181, 171, 232, 191), "First", z, 10, "優先順")
        rows(s, (191, 203, 234, 226), (181, 190), (234, 240)); rows(s, (187, 226, 233, 246), (181, 187)); put(s, (181, 207, 234, 226), "By Case", z, 10, "事件"); put(s, (181, 227, 232, 246), "ID", z, 10, "ID順")

@group(103, 104, 108, 109, 110)
def cases2():
    label(103, (145, 56, 209, 77), "Case ID", st("101018", w=600), 12, "事件ID")
    with whole(104) as s:
        for y, c in (0, "000000"), (32, "141414"):
            rows(s, (30, y + 5, 121, y + 28), (121, 125)); rows(s, (155, y + 5, 253, y + 28), None, (121, 125)); q = s.a[y + 5:y + 28].astype(int)
            s.a[y + 5:y + 28, 155:253, :3] = np.clip(q[:, 155:253, :3] + (np.median(q[:, 252:254, :3], (0, 1)) - np.median(q[:, 121:125, :3], (0, 1))).astype(int), 0, 255)
            put(s, (31, y + 5, 124, y + 28), "Sortie", st(c, w=700), 13, "で出動決定", "l"); put(s, (154, y + 5, 252, y + 28), "Back to List", st(c, w=700), 13, "で一覧へ戻る", "l")
    z = st("acacac", [(1, "000000")], w=650)
    label(104, (0, 89, 76, 113), "Case ID", z, 12, "事件ID"); label(104, (76, 89, 121, 113), "Brief", z, 12, "説明"); label(104, (121, 89, 167, 113), "Goal", z, 12, "目的")
    label(108, (135, 9, 234, 55), "INCOMING", st("ff5252", [(2, "181818")], w=850), 24, "入電", "c"); label(109, (13, 9, 111, 55), "INCOMING", st("ffb4b4", [(2, "838383")], w=850), 24, "入電", "c")
    o = st("ffbd31", [(2.2, "181818")], w=800); label(108, (39, 65, 208, 90), "A new order file", o, 13, "新たな司令ファイル", "c"); label(108, (44, 90, 203, 113), "has been added!", o, 13, "が追加されました！", "c")
    label(109, (127, 40, 215, 59), "Case Title", st("bdbdbd", [(2, "181818")], w=750), 11, "事件タイトル")
    title(110, ((8, 6, 116, 58), "Case", big([(0, "d8d0ff"), (1, "b48af0")], "20206a"), 31, "解決済", "l"), ((108, 26, 186, 58), "Files", big([(0, "f8dcdc"), (1, "ee8c8c")], "6a2039"), 20, "事件簿", "c"))

# ---------------------------------------------------------------- party and items
@group(113, 114)
def party():
    title(113, ((8, 5, 184, 58), "Party", big("ee3920"), 33, "パーティ編成", "c"))
    w = st("f2f2f2", [(2.8, "181818")], w=850, slant=.15); r = st("ff1831", [(2.8, "eeeeee")], w=900, slant=.15)
    label(113, (2, 130, 207, 161), [("Choose the ", w), ("heroes", r)], w, 16, "出動するヒーローを", "c"); label(113, (2, 161, 206, 192), "for this mission", w, 16, "選抜してください", "c")
    with Strip((114, 0, 0, 256, 48), (114, 0, 48, 72, 96)) as s:
        rows(s, (241, 8, 294, 27), (236, 240)); rows(s, (241, 26, 314, 44), (236, 240))
        put(s, (241, 7, 294, 27), "L·R", st("f67b10", [(1, "732008")], w=900), 11, "L・Rで", "l"); put(s, (240, 27, 314, 44), "Change Page", st("202020", [(.8, "eaeaea")], w=700), 10, "ページ変更", "l")
    hint(114, (33, 162, 95, 185), "Add", "登録"); hint(114, (24, 187, 96, 210), "Cancel", "キャンセル"); hint(114, (39, 211, 95, 235), "Confirm", "パーティ"); hint(114, (48, 236, 95, 256), "Party", "決定")
    with whole(114) as s:
        rows(s, (196, 101, 255, 117), (193, 196), (254, 256)); put(s, (194, 100, 256, 118), "Leader", st("d53131", w=850, slant=.15), 11, "リーダー")
        for y, en, jp in (175, "Yes", "はい"), (202, "No", "いいえ"): flat(s, (150, y, 222, y + 27), (0, 0, 0)); put(s, (152, y, 218, y + 26), en, st("dedede", [(1.5, "181818")], w=750), 15, jp, "l")

@group(115, 116)
def party2():   # the Party piece is laid over the banner from x = 87, so "Is this" must end before it
    w = st("dedede", w=700); o = st("ff6a18", [(2.6, "f0d018")], w=900)
    with whole(115) as s:
        rows(s, (28, 6, 95, 43), (8, 27), (87, 95)); rows(s, (95, 6, 214, 43), (8, 27)); put(s, (14, 7, 85, 42), "Is this", w, 17, "この", "r"); put(s, (95, 7, 214, 42), "Hero", o, 19, "ヒーロー")
        rows(s, (0, 53, 198, 91), (198, 209)); put(s, (3, 54, 200, 90), "OK?", st("dedede", w=750), 20, "でOKですか？", "l")
        rows(s, (2, 101, 125, 139), (125, 128)); put(s, (2, 102, 126, 138), "Party", o, 19, "メンバー")
        rows(s, (22, 149, 235, 179), (8, 21), (236, 246)); put(s, (22, 149, 235, 179), [("Loading ", st("ee4a4a", [(2, "dedede")], w=850)), ("hero data...", st("ee7b41", [(2, "dedede")], w=850))], None, 14, "キャラデータ読み込み中")
        s.a[185:206, 0:48] = s.a[185:206, 48:96]; put(s, (1, 186, 48, 203), "Story", st("d5cd31", [(1.8, "294a08")], w=850), 10, "シナリオ")
    d = st("202020", [(2.4, "e8ece8")], w=800); L = lambda r, en, jp: label(115, r, en, d, 13, jp)
    L((96, 183, 121, 208), "", "人"); L((121, 183, 168, 208), "min.", "以上"); L((168, 183, 215, 207), "max.", "以下"); L((96, 208, 144, 232), "fixed", "固定"); L((145, 208, 192, 232), "max.", "まで")
    with whole(116) as s: rows(s, (9, 11, 156, 31), (160, 225)); put(s, (9, 10, 156, 32), "Party Size", st("ee7310", [(1, "f6d0a0")], sh=(1, 1, "301800", .7), w=800), 13, "パーティ指定人数", "l")

@group(117, 118, 119)
def items():
    title(117, ((14, 6, 112, 58), "Item", big("317bde", "202028"), 31, "アイテム", "l"), ((100, 24, 185, 58), "Equip", BLACKW, 19, "装備", "c"))
    hint(117, (34, 66, 138, 89), "Select Item", "アイテム選択"); hint(117, (167, 66, 231, 89), "Confirm", "決定"); hint(117, (46, 95, 138, 118), "Change Hero", "キャラ変更"); hint(117, (167, 95, 241, 118), "Cancel", "キャンセル")
    with whole(117) as s: rows(s, (10, 123, 137, 145), (6, 10), (137, 140)); put(s, (9, 123, 138, 145), "Stock Items", st("e65a41", [(1.8, "f4f0f0")], w=850), 13, "ストックアイテム")
    label(117, (155, 122, 255, 145), "Items Held", st("dedede", [(1.8, "182018")], w=750), 12, "アイテム所持数", "c")
    with whole(118) as s:
        flat(s, (8, 8, 30, 27), tuple(int(v) for v in np.median(s.a[9:26, 4:7, :3].reshape(-1, 3), 0))); s.note((8, 8, 30, 27), "個", "")
        z = st("ee7b52", w=650)
        for y, x1, en, jp in ((135, 182, "Restores 50 HP.", "体力が50回復します。"), (163, 234, "Fully restores HP.", "体力が最高値まで回復します。"), (191, 182, "Restores 3 Energy.", "気力が3回復します。"), (219, 234, "Fully restores Energy.", "気力が最高値まで回復します。")):
            rows(s, (1, y + 2, 233, y + 22), (233, 237)); put(s, (2, y + 1, 234, y + 23), en, z, 12, jp, "l")
    with whole(119) as s:
        rows(s, (1, 2, 233, 26), (233, 237)); z = st("ee8352", w=600)
        put(s, (2, 2, 236, 14), "Fully restores HP.", z, 9, "体力が最高値まで回復します。", "l"); put(s, (2, 14, 236, 26), f"({name('キレンジャー')}: also fully restores Energy.)", z, 9, "（キレンジャーのみ、体力・気力とも最高値まで回復）", "l")
    with whole(118) as s:
        for r in ((191, 2, 214, 23), (212, 2, 256, 27)): clear(s, r); sweep(s, 118, r)
        put(s, (197, 3, 255, 25), "Sortie", HINT, 12, "出動", "l")

@group(120, 121)
def heroes():
    a = "ライダー１号 ライダー２号 キカイダー アカレンジャー アオレンジャー キレンジャー モモレンジャー ミドレンジャー ライダーＶ３ ライダーマン キカイダー０１ スペードエース ダイヤジャック ハートクイン クローバーキング ビッグワン 仮面ライダーＸ スカイゼル グランゼル サナギマン イナズマン イナズマンＦ アマゾン 変身忍者嵐 月の輪 スカイライダー ロボット刑事Ｋ パワーアップＫ ストロンガー タックル スーパー１ ライダーＢＬＡＣＫ ＢＬＡＣＫＲＸ バイオライダー ロボライダー ロボコン".split()
    b = "マシンマン ポワトリン ライダーＺＸ デスパー兵士 クライマー ドグマファイター 黒ジューシャ バラバンバラ ガラガランダ モグラ獣人 クジラ怪人 タイガーロイド 百目タイタン ギルハカイダー ナナツマン タンクーダ にせライダー シャドームーン カメバズーカ Ｇシャドウ ハカイダー アポロガイスト ビジンダー ワルダー 火炎ファイター 黄金ジャガー 日輪仮面".split()
    z = st("eeeeee", [(1.3, "181818")], w=700, slant=.18)
    for i, t in (120, a), (121, b):
        for n, jp in enumerate(t): x, y = n % 3 * 80, n // 3 * 20; label(i, (x, y, x + 80, y + 20), name(jp), z, 11, jp)

STRIPS = {125: ("ライダーキック 164", "ライダーダブルキック 243", "ライダーキック 164", "デンジエンド 141", "ダブルキカイダーアタック 249", "ゴレンジャーストーム 227", "トリプルＺ 111", "Ｖ３ホッパー 141"),
    126: ("ブラストレーザー 186", "ジャッカーコバック 204", "ビッグボンバー 171", "Ｘ二段キック 148", "スカイジェット変形 208", "レーダー 98", "グランカー変形 176", "超力招来 112"),
    127: ("ゼーバーイナズマンＦ 244", "大切断 86", "秘剣影写し 133", "嵐兄弟合体技 165", "大回転スカイキック 221", "頭部破壊砲 139", "ストロンガー電キック 230", "ウルトラサイクロン 203"),
    128: ("エレキハンド 140", "レーダーハンド 164", "ライダーキック 164", "ロボ変身 105", "バイオ変身 133", "リボルクラッシュ 183", "スパークカッター 189", "ゲル状化 113"),
    129: ("ロボコンカー 138", "マシンサンダー 172", "ポワトリンフラッシュ 215", "ＺＸキック 109", "三門砲 84", "ライダーキック 164", "シャドーセイバー 184", "トランプショット 168"),
    130: ("クロスハリケーン 185", "念動力 83", "強風 58", "レーザー光線 152", "甲羅くずし 120", "毒液 58", "超念力 84", "大火炎放射 139"), 131: ("悪魔笛 85", "黒十字スパーク 180")}
@group(*STRIPS)
def moves():
    for i, t in STRIPS.items():
        for n, e in enumerate(t):
            jp, w = e.split(" "); label(i, (0, n * 32, int(w) + 1, n * 32 + 32), move(jp), MOVE, 16, jp)

# ---------------------------------------------------------------- character index
IDX = [(0, "ffc520"), (1, "ff9a39")]
@group(282, 283, 284)
def index_():
    title(282, ((8, 4, 186, 36), "Character", big("ffcd10", "080808"), 19, "キャラクター", "l"), ((84, 28, 186, 59), "Index", BLACKW, 19, "図鑑", "r"))
    with Strip((282, 0, 112, 256, 144), (282, 0, 192, 76, 224)) as s:
        clear(s, (26, 1, 331, 31)); w = st("dedede", [(2.8, "181818")], w=850); put(s, (26, 1, 331, 31), [("Select a ", w), ("character", dict(w, fill="f6d529"))], w, 17, "キャラクターを選択してください")
    hint(283, (27, 69, 122, 92), "Select", "キャラ選択"); hint(283, (151, 69, 215, 92), "Confirm", "決定"); hint(283, (27, 97, 178, 121), "Exit Index", "図鑑モード終了")
    label(284, (0, 1, 168, 36), "Character", st(IDX, [(2.4, "181818")], w=900, k=1.15), 21, "キャラクター"); label(284, (10, 36, 168, 70), "Profile", st("181818", [(2.6, "e4e4e4")], w=900, k=1.1), 19, "解説", "r")
    y = st("ffac20", [(1.8, "181818")], w=850, slant=.18); label(284, (169, 3, 240, 29), "Special", y, 13, "必殺技"); label(284, (169, 29, 240, 46), "(in game)", y, 11, "（ゲーム中）")
    hint(284, (27, 72, 149, 96), "Select Special", "必殺技選択"); hint(284, (27, 96, 149, 120), "View Special", "必殺技再生"); hint(284, (27, 120, 149, 144), "Back to", "全キャラ選択"); hint(284, (6, 145, 66, 168), "Index", "へ戻る")
    hint(284, (52, 169, 73, 192), "", "で"); hint(284, (4, 192, 150, 216), "Change Character", "キャラクター変更")

# ---------------------------------------------------------------- headquarters menu: sprites cut from the screen 299/300 with a ghost behind each label
def stack(s, r, en, z, cap, dx=0, dy=0):
    x0, y0, x1, y1 = r; return layer(x1 - x0, y1 - y0, [(en, z)], (y1 - y0) / 2 - cap / 2, cap, "c", "hq")
@group(299, 300, 301, 302, 303, 304, 305, 306)
def headquarters():
    # texture, highlighted sprite, normal sprite, place on screen, offset of the ghost, capitals, gradient, edge, text box, English
    Q = [(301, (0, 64, 176, 144), (0, 144, 176, 224), (144, 128), (6, 6), 41, [(0, "ff9078"), (1, "f42828")], "200000", (6, 6, 170, 75), "SORTIE!", "出撃！"),
         (302, (0, 0, 256, 64), (0, 64, 256, 128), (48, 248), (4, 5), 31, [(0, "cc90fa"), (1, "9430b4")], "290039", (8, 10, 251, 54), "CASE FILES", "解決済事件簿"),
         (302, (0, 128, 208, 184), (0, 184, 208, 240), (368, 192), (3, 6), 29, [(0, "b4f4a8"), (1, "34bc1c")], "083900", (3, 3, 201, 44), "FILE LOAD", "ファイルロード"),
         (303, (0, 0, 208, 64), (0, 64, 208, 128), (368, 64), (5, 5), 31, [(0, "fffbd0"), (1, "ffc414")], "292000", (6, 12, 203, 57), "SIGHTING LIST", "目撃リスト")]
    with pair(299) as s:
        old = s.a[..., :3].copy(); G = old[..., 1].astype(np.float32); mask = np.zeros(G.shape, np.uint8); ghosts, lays = [], []
        for t, h, l, (px, py), (dx, dy), *_ in Q:
            a = tex(t)[..., :3].astype(int); H, L = a[h[1]:h[3], h[0]:h[2]], a[l[1]:l[3], l[0]:l[2]]; b = old[py:py + L.shape[0], px:px + L.shape[1]].astype(int)
            m = ((np.abs(H - L).max(2) <= 16) & (np.abs(L - b).max(2) > 40)).astype(np.uint8)       # the label itself: same in both sprites
            m = cv2.morphologyEx(cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8)), cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
            y, x = np.nonzero(m); one = np.zeros_like(mask); one[y + py + dy, np.clip(x + px + dx, 0, 639)] = 1; mask |= one; ghosts.append(one)
        k = cv2.dilate(mask, np.ones((5, 5), np.uint8)); bg = cv2.inpaint(old.copy(), k * 255, 5, cv2.INPAINT_TELEA).astype(np.float32)
        hp = G - cv2.GaussianBlur(G, (0, 0), 9); free = 1 - k                                       # put the grid lines back
        col = (hp * free)[62:412].sum(0) / np.maximum(free[62:412].sum(0), 1); row = (hp * free)[:, 60:340].sum(1) / np.maximum(free[:, 60:340].sum(1), 1)
        g = np.zeros_like(G)
        for x in range(50, 590):
            if col[x] > 12 and col[x] == col[x - 3:x + 4].max(): g[62:412, x - 2:x + 3] = np.maximum(g[62:412, x - 2:x + 3], col[x - 2:x + 3])
        for y in range(66, 412):
            if row[y] > 12 and row[y] == row[y - 3:y + 4].max(): g[y - 2:y + 3, 50:590] = np.maximum(g[y - 2:y + 3, 50:590], row[y - 2:y + 3, None])
        fade = cv2.GaussianBlur(k.astype(np.float32), (0, 0), 1) * k; g = np.maximum(g, 0) * fade; bg += g[..., None] * np.float32([.35, 1, .3]); bg = np.clip(bg, 0, 255)
        new = bg.copy()
        for (t, h, l, (px, py), (dx, dy), cap, fill, edge, box, en, jp), one in zip(Q, ghosts):
            z = st(fill, [(2.6, edge)], w=900, slant=.2, k=1.1); size = l[2] - l[0], l[3] - l[1]; lay = np.zeros((size[1], size[0], 4), np.float32)
            x0, y0, x1, y1 = box; lay[y0:y1, x0:x1] = stack(s, box, en, z, cap)
            core = cv2.erode(one, np.ones((3, 3), np.uint8)) > 0; gain = np.clip((old.astype(np.float32) - bg)[core].mean(0), 0, 255)
            gm = np.zeros(G.shape, np.float32); body = np.zeros_like(lay[..., 3]); body[y0:y1, x0:x1] = stack(s, box, en, dict(z, out=[(1, edge)]), cap)[..., 3]
            Y, X = py + dy, px + dx; w = min(size[0], 640 - X); gm[Y:Y + size[1], X:X + w] = body[:, :w]; new += cv2.GaussianBlur(gm, (0, 0), .8)[..., None] * gain
            s.note((x0 + X, y0 + Y, x1 + X, y1 + Y), jp, en); lays.append(lay)
        new = np.clip(new, 0, 255); s.a[..., :3] = new.round()
        desc = bg[280:392, 360:568].round().astype(np.uint8)
    for (t, h, l, (px, py), _, cap, fill, edge, box, en, jp), lay in zip(Q, lays):
        with whole(t) as s:
            H, W = lay.shape[:2]; base = new[py:py + H, px:px + W]; al = lay[..., 3]
            far = cv2.GaussianBlur(dil(al, 1.5), (0, 0), 8)[..., None]; near = cv2.GaussianBlur(dil(al, 1), (0, 0), 2.6)[..., None]
            hi = base * 1.06; hi = hi + (np.float32([190, 255, 40]) - hi) * np.clip(far * 1.5, 0, .85); hi = hi + (np.float32([255, 255, 225]) - hi) * np.clip(near * 1.7, 0, 1)
            for r, b in (h, hi), (l, base):
                s.a[r[1]:r[3], r[0]:r[2], :3] = np.clip(b, 0, 255).round(); s.a[r[1]:r[3], r[0]:r[2], 3] = 255; blend(s, r[0], r[1], lay)
                s.note((r[0] + box[0], r[1] + box[1], r[0] + box[2], r[1] + box[3]), jp, en)
    title(301, ((8, 5, 186, 58), "Headquarters", big([(0, "ffbc50"), (1, "ff5a30")]), 24, "作戦本部", "c"))
    hint(303, (25, 185, 87, 208), "Select", "選択"); hint(303, (25, 208, 87, 232), "Confirm", "決定")
    label(303, (0, 232, 88, 256), "Evil's Control", st("e6ffd1", [(1.6, "316208")], w=750), 11, "悪の支配率")
    z = st("ace6a4", sh=(1.5, 1.5, "001800", .9), w=650, slant=.18)
    for t, y0, jp, lines in ((304, 0, "出撃", ("Strange cases just keep", "coming! Move out now,", "heroes, and win back", "peace for the city!!")), (304, 112, "図鑑", ("An index of the villains", "and heroes you have met", "and recruited in your", "cases so far!")),
                             (305, 0, "事件簿", ("A list of the cases", "your heroes have", "solved so far.")), (305, 112, "ロード", ("Load a saved", "data file.")), (306, 0, "終了", ("Quit the game.", "A short rest for", "the heroes..."))):
        with whole(t) as s:
            s.a[y0:y0 + 112, 0:208, :3] = desc
            for n, en in enumerate(lines): put(s, (5, y0 + 7 + n * 25, 205, y0 + 31 + n * 25), en, z, 13, jp, "l")

@group(307, 308, 309)
def quit_():
    with whole(307) as s:
        w = [(2, "e8e8e8")]; rows(s, (13, 8, 182, 58), (6, 13), (182, 187)); rows(s, (70, 60, 145, 117), (20, 66), (148, 182))
        put(s, (13, 9, 182, 34), "Quit the game?", st("000000", w, w=800), 14, "ゲームを終了します"); put(s, (13, 34, 182, 58), "Are you sure?", st("396ac5", w, w=800), 13, "よろしいですか？")
        z = st("f69c52", sh=(2, 2, "303030", .9), w=800)
        put(s, (73, 63, 145, 88), "Yes", z, 14, "はい", "l"); put(s, (73, 90, 145, 115), "No", z, 14, "いいえ", "l")
    with Strip((307, 0, 128, 256, 168), (307, 0, 168, 144, 208)) as s:
        rows(s, (25, 5, 382, 34), (8, 24), (382, 390)); put(s, (22, 4, 382, 35), "No cases have been solved yet.", st("ee2929", [(2.2, "dedede")], w=850), 17, "まだ解決している事件がありません")
    with Strip((308, 0, 176, 256, 256), (309, 0, 176, 140, 256)) as s:
        clear(s, (0, 0, 396, 80)); put(s, (4, 1, 394, 79), "Evil's Control", st([(0, "8c78ee"), (1, "3377cc")], [(4, "113380")], w=900, k=1.05), 48, "悪の支配率")

# ---------------------------------------------------------------- full-screen messages on black
def lines_of(a, r, gap=2, lim=70):
    """Rows of text in r: [(x0, y0, x1, y1)]."""
    x0, y0, x1, y1 = r; m = a[y0:y1, x0:x1, :3].max(2) > lim; on = m.any(1); out = []; y = 0
    while y < len(on):
        if not on[y]: y += 1; continue
        e = y
        while e < len(on) and on[e:e + gap + 1].any(): e += 1
        xs = np.nonzero(m[y:e].any(0))[0]
        if e - y > 5: out.append((x0 + int(xs[0]), y0 + y, x0 + int(xs[-1]) + 1, y0 + e))
        y = e
    return out
YE, PI, VI, GR, OR, CY = (st(c, w=750) for c in ("ffee73", "ff73a4", "cd95de", "94de9c", "ff9d73", "73deff"))
@group(291, 292, 293, 294, 295, 296, 297, 298, 314, 315, 316, 317, 318, 319, 320, 321, 322)
def messages():
    chk = [[("Checking", dict(YE, fill="ff2929")), (" the", YE)], "memory card...", ("Do not remove the memory card.", dict(RED, out=[(1.8, "bdbdbd")]))]
    sh = ("Super Hero Retsuden", OR); play = ["Press START to begin the", "game, but if you play on", "like this, you will not", "be able to save."]; new = "Press START to", "begin a new game."; back = "Press START to", "return to the title screen."
    dmg = lambda t: [(t, YE), ("damaged.", PI)]; G = lambda *t: [(x, GR) for x in t]; V = lambda *t: [(x, VI) for x in t]
    room = G("* To save, please insert", "a memory card with at least", "16 free blocks."); again = V("To save your progress,", "please reinsert the", "memory card that holds", "your Super Hero", "Retsuden file.")
    T = {291: chk, 314: chk, 292: [sh, "file has been loaded."], 293: [sh, "file was not found."] + [(x, CY) for x in new],
         294: ["The memory card", ("is not inserted.", PI), *play, *room], 295: ["The memory card", ("is not formatted.", PI), *play, *G("* To save, please insert", "a memory card that", "has been formatted.")],
         296: ["The memory card", ("has too few free blocks.", PI), "To save Super Hero Retsuden,", [("16 free blocks", dict(YE, fill="73ffcd")), (" are needed.", YE)], *play, *room],
         297: [dmg("The memory card is "), *V("Therefore the file", "could not be loaded."), *play, *room], 298: [sh, dmg("file data is "), *V("Therefore the file", "could not be loaded."), *new],
         315: ["Now", "saving..."], 316: ["Save", "complete."], 317: [sh, "file was not found.", *again, *back], 318: ["The memory card", ("is not inserted.", PI), *again, *back],
         319: [sh, dmg("file data is "), *V("Therefore the file", "could not be saved."), *back], 320: [dmg("The memory card is "), *V("Therefore the file", "could not be saved."), *back],
         321: [("The save has failed.", PI), *back], 322: ["The memory card", ("is not formatted.", PI), *again, *back]}
    for i, t in T.items():
        with whole(i) as s:
            for gap, lim in ((2, 70), (1, 70), (0, 70), (0, 120), (0, 170), (0, 210), (0, 235)):
                box = lines_of(s.a, (0, 0, 512, 512), gap, lim)
                if len(box) == len(t): break
            if len(box) != len(t): WARN.append(f"{i}: {len(box)} rows, {len(t)} lines"); continue
            c = (min(b[0] for b in box) + max(b[2] for b in box)) // 2; s.a[..., :3] = 0; half = min(c, 512 - c) - 24
            for b, l in zip(box, t):
                l = [l] if isinstance(l, tuple) else [(l, YE)] if isinstance(l, str) else l; m = (b[1] + b[3]) // 2; h = (b[3] - b[1]) // 2 + 3
                put(s, (c - half, m - h, c + half, m + h), l, None, (b[3] - b[1]) * .66)

@group(289)
def failed():
    with pair(289) as s:
        flat(s, (190, 40, 450, 120), (0, 0, 0)); flat(s, (80, 385, 560, 430), (0, 0, 0))
        put(s, (170, 44, 470, 120), "MISSION FAILED", st("e8e0e0", glow=(9, "b01018", 1.2), w=850), 32, "任務失敗")
        put(s, (60, 388, 580, 426), "Regroup! Return to headquarters for now!", st("dedede", w=750), 15, "戦力立て直しのため、一時本部に帰還せよ！")

# ---------------------------------------------------------------- the logo
# Every copy of the logo has the same outline, so only the inside of its black silhouette is redrawn (letters and plaque);
# the blue side, the glow and the artwork around it stay untouched. Coordinates are those of the screen 37/38.
LX, LY, LW, LH = 24, 60, 592, 180
SIL = (15, 9, 576, 152)                                               # the silhouette's box inside that crop
@lru_cache(None)
def silhouette():
    a = np.hstack([gfx.load(37), gfx.load(38)])[LY:LY + LH, LX:LX + LW, :3].astype(int); f = np.pad((a.sum(2) >= 75).astype(np.uint8), 1, constant_values=1)
    cv2.floodFill(f, np.zeros((LH + 4, LW + 4), np.uint8), (0, 0), 2, flags=4); m = (f[1:-1, 1:-1] != 2).astype(np.uint8)
    _, l, z, _ = cv2.connectedComponentsWithStats(m); m = (l == 1 + z[1:, 4].argmax()).astype(np.uint8)
    return cv2.erode(cv2.resize(m * 1., (LW * S, LH * S), interpolation=cv2.INTER_LINEAR).astype(np.float32), np.ones((2 * S * 2 + 1,) * 2, np.uint8))

def row(text, quad, gap=.10, w=900):
    """Letters stretched into the quadrilateral ((x top left, x top right, y top), (x bottom left, x bottom right, y bottom))."""
    f = font(SANS, 400, w); H = 293; ims = []
    for c in text:
        if c == " ": ims.append(np.zeros((H, 70), np.uint8)); continue
        b = f.getbbox(c, anchor="ls"); im = Image.new("L", (b[2] - b[0], b[3] - b[1])); ImageDraw.Draw(im).text((-b[0], -b[1]), c, font=f, fill=255, anchor="ls")
        ims.append(cv2.resize(np.asarray(im), (im.width, H), interpolation=cv2.INTER_AREA)); ims.append(np.zeros((H, int(H * gap)), np.uint8))
    if len(text) and text[-1] != " ": ims.pop()
    m = np.hstack(ims); (a, b, y0), (c, d, y1) = quad; k = lambda x, y: ((x - LX) * S, (y - LY) * S)
    M = cv2.getPerspectiveTransform(np.float32([(0, 0), (m.shape[1], 0), (m.shape[1], H), (0, H)]), np.float32([k(a, y0), k(b, y0), k(d, y1), k(c, y1)]))
    return cv2.warpPerspective(m, M, (LW * S, LH * S), flags=cv2.INTER_AREA).astype(np.float32) / 255

@lru_cache(None)
def logo_masks():
    big_ = np.maximum.reduce([row("S", ((146, 198, 86), (127, 193, 157))), row("UPER HER", ((205, 453, 116), (201, 463, 157))), row("O", ((460, 523, 86), (468, 548, 157))), row("RETSUDEN", ((76, 566, 164), (56, 580, 205)))])
    P = [(214, 73), (443, 73), (454, 84), (454, 97), (443, 108), (214, 108), (203, 97), (203, 84)]
    poly = lambda d: cv2.fillPoly(np.zeros((LH * S, LW * S), np.float32), [np.int32([((x - LX + (d if x < 328 else -d)) * S, (y - LY + (d if y < 90 else -d)) * S) for x, y in P])], 1.)
    return dil(big_, 1.1), poly(0), poly(3), row("TOKUSATSU ADVENTURE", ((215, 442, 82), (215, 442, 99)), .13)

def logo(red, gold, dim=1.):
    """(premultiplied RGBA at 4x) in the colours of the copy it replaces."""
    m, p0, p1, tx = logo_masks(); c = np.zeros((LH * S, LW * S, 4), np.float32); y = np.arange(LH * S); red, gold = np.float32(red), np.float32(gold)
    solid = lambda v: np.broadcast_to(np.float32(v), (len(y), 3)); over(c, np.ones_like(m), solid((0, 0, 0)))
    over(c, dil(m, 2.2), solid(gold)); over(c, m, solid(red * .5)); over(c, np.minimum(m, cv2.warpAffine(m, np.float32([[1, 0, 2.5 * S], [0, 1, 2.5 * S]]), (LW * S, LH * S))), solid(red))
    over(c, p0, solid(gold * .72)); over(c, p1, solid(gold)); over(c, dil(tx, 1.6), solid((0, 0, 0)))
    over(c, tx, paint([(0, tuple(dim * v for v in (0, 176, 236))), (1, tuple(dim * v for v in (20, 100, 150)))], (y / S + LY - 82) / 17))
    k = silhouette()[..., None]; return c * k

def place(s, box, dim=1.):
    """Redraw the logo whose silhouette fills box."""
    x0, y0, x1, y1 = box; sx, sy = (x1 - x0) / (SIL[2] - SIL[0]), (y1 - y0) / (SIL[3] - SIL[1])
    c = s.a[y0:y1, x0:x1].astype(int); hot = c[(c[..., 0] - c[..., 1:3].max(2) > 90 * dim) & (c[..., 1] < 70) & (c[..., 3] > 200)][:, :3]; red = np.percentile(hot, 60, 0)
    big_ = logo(red, tuple(dim * v for v in (240, 196, 76)), dim); X, Y = max(0, int(x0 - SIL[0] * sx)), max(0, int(y0 - SIL[1] * sy)); W, H = min(s.a.shape[1] - X, int(LW * sx) + 2), min(s.a.shape[0] - Y, int(LH * sy) + 2)
    k = 4; M = np.float32([[sx * k / S, 0, (x0 - SIL[0] * sx - X) * k], [0, sy * k / S, (y0 - SIL[1] * sy - Y) * k]])
    soft = cv2.GaussianBlur(big_, (0, 0), max(.01, .4 * S / (min(sx, sy) * k)))
    lay = cv2.resize(cv2.warpAffine(soft, M, (W * k, H * k), flags=cv2.INTER_LINEAR), (W, H), interpolation=cv2.INTER_AREA); blend(s, X, Y, lay)
    s.note(tuple(box), "特撮冒険活劇 スーパーヒーロー烈伝", "Tokusatsu Adventure SUPER HERO RETSUDEN")

LOGOS = {9: [39, 38, 309, 107], 232: [24, 62, 280, 122], 234: [30, 368, 318, 434], 236: [271, 247, 602, 323], 238: [290, 44, 605, 117], 240: [40, 40, 280, 97], 242: [85, 334, 553, 432], 244: [374, 384, 620, 440], 246: [344, 385, 610, 437], 248: [255, 322, 593, 393], 250: [61, 366, 365, 429], 252: [17, 38, 329, 103], 254: [346, 39, 586, 90], 256: [19, 42, 347, 111], 258: [15, 70, 265, 122], 260: [160, 366, 480, 433], 262: [176, 372, 464, 433], 264: [16, 253, 346, 323], 266: [403, 47, 617, 92], 268: [341, 116, 615, 174], 270: [86, 39, 554, 138], 272: [117, 351, 521, 437], 274: [130, 352, 508, 431], 276: [25, 373, 263, 423], 278: [17, 210, 299, 269]}
@group(37, 38, 75, 76, 77, 87)
def logos():
    with pair(37) as s: place(s, (39, 69, 600, 212))
    with Strip((75, 0, 0, 256, 186), (76, 0, 0, 256, 186), (77, 0, 0, 60, 186)) as s: place(s, (27, 29, 548, 150))
    with whole(87) as s: place(s, (3, 194, 220, 249), .38)
@group(*[j for i in LOGOS for j in (i, i + 1)])
def splashes():
    for i, b in LOGOS.items():
        with pair(i) as s: place(s, b)

# ---------------------------------------------------------------- game show leftovers
@group(9, 13, 15, 39)
def show_cards():
    w = st("bdbebd", w=650)
    with pair(15) as s:
        flat(s, (165, 100, 460, 310), tuple(int(v) for v in s.a[100, 100, :3])); put(s, (170, 112, 450, 188), "INCOMING!!", st("de3131", w=600), 36, "入電！！")
        z = st("e6e6e6", glow=(5, "5a6478", 1.), w=700); put(s, (150, 212, 470, 252), "Even if you're worn out,", z, 17, "疲れちゃっても"); put(s, (150, 252, 470, 292), "it's battle time!", z, 17, "戦闘モードにょ")
    with pair(39) as s:
        flat(s, (85, 105, 560, 155), (8, 8, 8)); flat(s, (50, 180, 600, 312), (8, 8, 8))
        put(s, (85, 108, 560, 152), "To Everyone Playing This Game", st("bd2c29", sh=(2, 2, "cd8918"), w=900), 20, "ゲームをプレイするみなさんへ")
        for n, en in enumerate(("Super Hero Retsuden, which you are about to play,", "is a special version made for this Tokyo Game Show.", "Parts of it differ from the version that will go on sale.", "Thank you for your understanding.")):
            put(s, (55, 186 + n * 30, 600, 214 + n * 30), en, w, 14, "", "l")
    with pair(9) as s:
        flat(s, (40, 124, 600, 238), (8, 8, 8)); flat(s, (40, 238, 318, 440), (8, 8, 8))
        for n, en in enumerate(("As this is a game show version,", "play ends here for this time.")): put(s, (60, 146 + n * 46, 600, 186 + n * 46), en, w, 22, "", "l")
        for n, en in enumerate(("What new scheme is evil", "hatching?! And what villains", "lie in wait for the heroes", "next...?!")): put(s, (50, 266 + n * 30, 316, 292 + n * 30), en, w, 13, "", "l")
        put(s, (50, 384, 316, 410), "Super Hero Retsuden", st("ff595a", w=800), 14, "「スーパーヒーロー烈伝」", "l"); put(s, (50, 411, 316, 437), "Look forward to the full game!!", w, 13, "", "l")
    with pair(13) as s:
        rows(s, (355, 262, 612, 428), (345, 355), (612, 630)); z = st("302c38", w=600, slant=.15)
        for n, en in enumerate(("Look forward", "to the next", "time, too!")): put(s, (365 + n * 14, 288 + n * 42, 605, 328 + n * 42), en, z, 21, "次回もおたのしみに" if not n else "", "l")

@group(*range(17, 37))
def demo():
    w = st("c5bec5", w=700)
    T = {17: ("Today, once again, the city seemed", "to be bathed in the light of peace."), 19: ("But then...",), 21: ("Suddenly, a band of fiends appeared,", "bent on shattering that peace!"), 23: ("Their name is...", "Shocker!!"),
         25: ("Commanding vicious cyborgs, they are", "a dreaded secret society that", "plots to conquer the world!"), 27: ("Shocker's cyborgs hatch one wicked", "scheme after another, stretching out", "their evil hands toward the people."),
         29: ("But to crush their ambitions,", "the warriors of justice", "have now risen up!!"), 31: ("His body remodeled by Shocker,", "the warrior of destiny, Kamen Rider!!", "And then..."),
         33: ("Sharing the same spirit of justice,", "the super heroes stand as one", "and challenge the forces of evil!!")}
    for i, t in T.items():
        with pair(i) as s:
            flat(s, (40, 358, 600, 480), (0, 0, 0))
            for n, en in enumerate(t): put(s, (50, 384 + n * 27, 590, 411 + n * 27), en, w, 14)
    with pair(35) as s:
        r = (46, 284, 326, 426); x0, y0, x1, y1 = r; a = s.a[y0:y1, x0:x1, :3].astype(int); m = (a.min(2) > 58) & (np.ptp(a, axis=2) < 60)
        inpaint(s, r, cv2.dilate(m.astype(np.uint8), np.ones((5, 5), np.uint8)))
        for n, en in enumerate(("Curse them... So they mean to", "block our plans yet again...", "Next time, I will show them", "no mercy!", "Just you wait!!")): put(s, (50, 290 + n * 24, 268, 314 + n * 24), en, w, 12, "", "l")

@group(285)
def sample():
    """285/286: a mock-up of the character page with fixed text; rebuilt over the empty room 280/281."""
    with pair(280) as q: room = q.a[..., :3].astype(float)
    TOUCHED.difference_update({280, 281})
    with pair(285) as s:
        s.a[44:134, 28:206, :3] = room[44:134, 28:206]
        src = tex(284); on = src[:71, :169, 3] > 0; s.a[48:119, 34:203][on, :3] = src[:71, :169][on, :3]; s.note((34, 48, 203, 119), "キャラクター解説", "Character Profile")
        t = (212, 64, 606, 290); x0, y0, x1, y1 = t; old = s.a[y0:y1, x0:x1, :3].astype(float); b = room[y0:y1, x0:x1]; ok = old.max(2) < 110
        f = np.median((old / np.maximum(b, 1))[ok & (b.min(2) > 24)], 0) if (ok & (b.min(2) > 24)).any() else np.array([.4] * 3)
        s.a[y0:y1, x0:x1, :3] = np.clip(b * f, 0, 255)
        for n, en in enumerate(("A Rider in black who battles Gorgom, the", "secret society that schemes to rule the", "Earth. He fights with the immense power", "of the Kingstone, the Stone of the Sun,", "set in his belt. His special moves are", "Rider Punch and Rider Kick. Gorgom", 'knows him as "Black Sun".')): put(s, (224, 66 + n * 32, 604, 98 + n * 32), en, st("e6e6e6", w=500), 14, "", "l")
        rows(s, (38, 292, 190, 318), (35, 38), (190, 192)); put(s, (36, 292, 192, 318), name("ライダーＢＬＡＣＫ"), st("181818", w=850), 15, "ライダーBLACK")
        s.a[330:446, 46:204, :3] = np.where((np.arange(46, 204)[None, :, None] < 97) & (np.arange(330, 446)[:, None, None] < 356), s.a[330:446, 46:204, :3], room[330:446, 46:204])
        put(s, (52, 356, 204, 380), "Change Character", HINT, 11, "キャラクター変更", "l"); ic = src[120:144, 4:28]; s.a[382:406, 50:74][ic[..., 3] > 0] = ic[ic[..., 3] > 0]; put(s, (76, 382, 204, 406), "Back to Index", HINT, 11, "全キャラ選択へ戻る", "l")
        t = (306, 362, 604, 440); rows(s, (306, 364, 604, 438), (210, 214), (604, 607)); y = st("e6e6e6", w=550)
        for n, en in enumerate((move("ライダーパンチ"), move("ライダーキック"))): put(s, (312, 364 + n * 33, 600, 396 + n * 33), en, y, 15, "", "l")
        rows(s, (216, 364, 306, 396), (210, 214)); put(s, (214, 364, 308, 396), "Special:", st("ffac20", [(1.8, "181818")], w=850, slant=.18), 14, "必殺技：", "l")

# ---------------------------------------------------------------- run
def main():
    want = {int(x) for x in sys.argv[1:]}; os.makedirs(OUT, exist_ok=True)
    for ids, f in GROUPS:
        if not want or want & ids: f()
    for i in sorted(TOUCHED):
        Image.fromarray(TEX[i], "RGBA").save(f"{OUT}{i:03d}.png")
    if not want:
        with open(ROOT + "/work/ui/gfx_index.json", "w", encoding="utf8", newline="\n") as f:
            f.write("{\n" + ",\n".join(f' "{i}": [\n' + ",\n".join("  " + json.dumps(e, ensure_ascii=False) for e in INDEX.get(i, [])) + "\n ]" for i in sorted(TOUCHED)) + "\n}\n")
    print(len(TOUCHED), "textures", sorted(TOUCHED)); print("\n".join(WARN))
    if MISSING: print("not in moves.json (draft name used):", " ".join(sorted(set(MISSING))))
if __name__ == "__main__": main()
