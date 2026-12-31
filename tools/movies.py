"""English staff roll (A2.SFD).   py -3.11 tools/movies.py     -> work/source/movies/en/A2.SFD, which build.py puts on the disc

Text: work/translation/en/movies.en.json. Every page fades in where it stands, waits, then widens about the centre while it fades. The
plain black part of the picture is redrawn; over the film strip the Japanese strokes are inpainted. Needs OpenCV and ffmpeg."""
import json, os, subprocess, sys
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sfd
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); FONT = r"C:\Windows\Fonts\NotoSansJP-VF.ttf"
W, H, S, EDGE = 320, 240, 4, 146          # EDGE: left of it the picture is plain black

def read(p, rng=None):
    c = ["ffmpeg", "-v", "error", "-i", p, "-map", "0:v:0", "-fps_mode", "passthrough", "-f", "rawvideo", "-pix_fmt", "yuv420p", "-"]
    return np.frombuffer(subprocess.run(c, capture_output=True, check=True).stdout, np.uint8).reshape(-1, 360, W).copy()

def encode(v, rate):
    c = f"ffmpeg -v error -f rawvideo -pix_fmt yuv420p -s {W}x{H} -r 30 -i - -c:v mpeg1video -b:v {rate}k -maxrate 4000k -bufsize 1600k -g 15 -bf 2 -qmin 1 -threads 8 -f mpeg1video -"
    return subprocess.run(c.split(), input=v.tobytes(), capture_output=True, check=True).stdout

def segments(v):
    g = v[:, :H, :140].astype(np.int16); d = np.array([(np.abs(a - b) > 14).sum() for a, b in zip(g, g[1:])]); ink = (g > 80).sum((1, 2)); out = []; s = None
    for i, x in enumerate(list((d < 12) & (ink[:-1] > 40)) + [False]):
        if x and s is None: s = i
        if not x and s is not None:
            if i - s > 25: out.append((s, i))
            s = None
    return out

def font(size, weight): f = ImageFont.truetype(FONT, size * S); f.set_variation_by_axes([weight]); return f

def page(lines):
    """Grey letters with a thin dark edge: (edge cover, letter cover), full frame"""
    step = min(15.5, 200 / len(lines)); y = 118 - step * len(lines) / 2; im = [Image.new("L", (W * S, H * S)) for _ in "ab"]; d = [ImageDraw.Draw(m) for m in im]
    for t in lines:
        who = t.startswith("> "); head = t.startswith("# "); t = t.lstrip(">#").strip(); name, _, firm = t.partition("|"); f = font(11, 560)
        x = 34 if who else 14; items = [(x, ("■ " if head else "") + name)]
        if firm:
            fx = 136
            if f.getlength("(" + firm + ")") / S > 172: f2 = font(9, 560)
            items.append((max(fx, x + f.getlength(name) / S + 8), f"({firm})"))
        for px, s in items:
            for k in (0, 1): d[k].text((px * S, y * S), s, 255, f, stroke_width=0 if k else S)
        y += step
    return [np.asarray(m.resize((W, H), Image.LANCZOS), np.float32) / 255 for m in im]

def widen(a, z):
    return a if z == 1 else cv2.warpAffine(a, np.float32([[z, 0, 160 * (1 - z)], [0, 1, 0]]), (W, H), flags=cv2.INTER_LINEAR)

def put(fr, cov, z=1, a=1.0):
    for c, col in ((cov[0], 0), (cov[1], 190)):
        m = widen(c, z) * a; y = fr[:H]; y[:] = np.rint(y * (1 - m) + col * m)
        h = (m[::2, ::2] + m[1::2, 1::2] + m[::2, 1::2] + m[1::2, ::2]) / 4
        for p in (fr[H:300].reshape(120, 160), fr[300:].reshape(120, 160)): p[:] = np.rint(p * (1 - h) + 128 * h)

def strokes(low):
    """Letters over the film strip, from the darkest value every pixel had while the page stood still."""
    b = cv2.medianBlur(low, 21).astype(int); l = low.astype(int); k = (l > min(105, l[:, :140].max() * .5)) & (l - b > 16)
    weak = (l > 40) & (l - b > 10)                      # and the faint edges that touch them
    for _ in range(3): k |= weak & (cv2.dilate(k.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0)
    k[:, :172] |= l[:, :172] > 62                       # the brown border of the strip is never this bright
    rows = cv2.dilate((l[:, :140] > 90).any(1).astype(np.uint8)[:, None], np.ones((9, 1), np.uint8))[:, 0] > 0
    k[~rows] = 0; k[:, :EDGE - 4] = 0; return k.astype(np.uint8)

def erase(fr, mask):
    if not mask.any(): return
    m = cv2.dilate(mask, np.ones((3, 3), np.uint8)); x0 = EDGE - 10 & ~1; y = fr[:H]; half = cv2.dilate(m, np.ones((3, 3), np.uint8))[::2, ::2]
    y[:, x0:270] = cv2.inpaint(y[:, x0:270].copy(), m[:, x0:270], 3, cv2.INPAINT_TELEA)
    for p in (fr[H:300].reshape(120, 160), fr[300:].reshape(120, 160)): q = p[:, x0 // 2:135]; q[:] = cv2.inpaint(q.copy(), half[:, x0 // 2:135], 3, cv2.INPAINT_TELEA)

PASS, SPEED = (0, 105, 210, 3569.4, 3674.6), .9124         # when the title logo stands 58 pixels down, and its speed on the film strip

def planes(fr): return [fr[:H], fr[H:300].reshape(120, 160), fr[300:].reshape(120, 160)]

def title(v):
    """The small title logo on the black pictures at both ends of the film: its place is cleared and the English one put there, as bright
    as the old one was. While the film fades into the ADX card (from FADE) only the difference of the two logos is added."""
    import gfx_ui as u
    X0, X1, FADE = 172, 284, 3498; k = v[210, :H] > 50; r = np.flatnonzero(k[55:102, 175:280].any(1)) + 55; c = np.flatnonzero(k[60:98, 165:292].any(0)) + 165
    y0, y1, x0, x1 = r[0], r[-1] + 1, c[0], c[-1] + 1; sx, sy = (x1 - x0) / (u.SIL[2] - u.SIL[0]), (y1 - y0) / (u.SIL[3] - u.SIL[1]); q = 4; h = y1 - y0
    l = u.logo((240, 24, 20), (226, 176, 80)).astype(np.float32); l = cv2.GaussianBlur(np.dstack([l[..., :3] * l[..., 3:] / 255, l[..., 3:]]), (0, 0), 3)
    def new(y):                                                  # whole frame: (Y, U - 128, V - 128) of the English logo with its top at y
        M = np.float32([[sx * q / u.S, 0, (x0 - 160 - u.SIL[0] * sx) * q], [0, sy * q / u.S, (y - int(y) + 4 - u.SIL[1] * sy) * q]]); n = h + 10
        g = cv2.resize(cv2.warpAffine(l, M, (136 * q, n * q), flags=cv2.INTER_LINEAR), (136, n), interpolation=cv2.INTER_AREA)[..., :3] * 255 * .8
        L = g @ np.float32([.299, .587, .114]); out = []
        for p in (L * 219 / 255, (g[..., 2] - L) / 1.772 * 224 / 255, (g[..., 0] - L) / 1.402 * 224 / 255):
            f = np.zeros((H + 160, W), np.float32); t = int(y) - 4 + 80; f[t:t + n, 160:296] = p; out.append(f[80:80 + H])
        return [out[0]] + [cv2.resize(o, (160, 120), interpolation=cv2.INTER_AREA) for o in out[1:]]
    base = v[3480].copy(); by = y0 - SPEED * (3480 - PASS[3]); sky = float(v[FADE - 4, 4:14, 176:200].mean()); last = 0.
    def was(y):                                                  # the same of the Japanese logo, moved from frame 3480
        out = []
        for p, z, o in zip(planes(base), (1, 2, 2), (0, 128, 128)):
            m = np.zeros(p.shape, np.float32); e = slice(int(by - 4) // z, int(by + h + 6) // z); w = slice(X0 // z, X1 // z); m[e, w] = p[e, w].astype(np.float32) - o
            out.append(cv2.warpAffine(m, np.float32([[1, 0, 0], [0, 1, (y - by) / z]]), m.shape[::-1]))
        return out
    for f in range(len(v)):
        at = [y for y in (y0 - SPEED * (f - p) for p in PASS) if -h - 6 < y < H + 6]
        if not at or f > FADE + 45 or 400 < f < 3300: continue
        P = planes(v[f])
        if f < FADE:
            seen = [int(P[0][max(0, int(y)):max(0, int(y) + h), X0:X1].max()) for y in at if y > 12 - h and y < H - 12]; last = b = float(np.clip(max(seen) / 166, 0, 1)) if seen else last
        else: b = float(np.clip((v[f, 4:14, 176:200].mean()) / sky, 0, 1))
        for y in at:
            N = new(y); J = was(y) if f >= FADE else None
            for i, (p, z, o) in enumerate(zip(P, (1, 2, 2), (0, 128, 128))):
                e = slice(max(0, int(y) - 4) // z, max(0, min(H, int(y) + h + 6)) // z); w = slice(X0 // z, X1 // z)
                p[e, w] = np.rint(np.clip((p[e, w] - J[i][e, w] * b if J else o) + N[i][e, w] * b, 0, 255))

def credits(v, T):
    seg = segments(v); n = len(T["credits"]); assert len(seg) == n + 3, len(seg)
    P = [page(p) for p in T["credits"]]; ref = [v[s + 3:e - 3, :H].min(0) for s, e in seg[:n]]; M = [strokes(r) for r in ref]; title(v)
    def black(fr): fr[:H, :EDGE] = 0; fr[H:300].reshape(120, 160)[:, :EDGE // 2] = 128; fr[300:].reshape(120, 160)[:, :EDGE // 2] = 128
    for k in range(n):
        s, e = seg[k]; prev = seg[k - 1][1] if k else s - 30; nxt = seg[k + 1][0] if k < n - 1 else min(e + 40, seg[n][0])
        for f in range(s, e): erase(v[f], M[k]); black(v[f]); put(v[f], P[k])
        # the change: this page widens by 1.77 % a picture and is gone after 26, the next one comes up meanwhile
        for f in range(e, nxt):
            z = 1 + .0177 * (f - e); old = max(0., 1 - (f - e) / 26); u = np.clip((f - nxt + 28) / 30, 0, 1) if k < n - 1 else 0
            m = (widen(M[k].astype(np.float32), z) > .2).astype(np.uint8)
            if k < n - 1: m |= M[k + 1]
            erase(v[f], m); black(v[f]); put(v[f], P[k], z, old)
            if u: put(v[f], P[k + 1], 1, u)
        if k == 0:
            for f in range(s - 30, s): erase(v[f], M[0]); black(v[f]); put(v[f], P[0], 1, (f - s + 30) / 30)
    f = font(17, 500)
    for (s, e), lines, size in ((seg[n + 1], T["copyright"], 15), (seg[n + 2], [T["end"]], 26)):
        L = np.array([int(v[i, :H].max()) for i in range(s - 40, min(len(v), e + 60))]).astype(float); a = np.clip(L / L.max(), 0, 1); f = font(size, 500)
        m = Image.new("L", (W * S, H * S)); d = ImageDraw.Draw(m); w = max(f.getlength(t) for t in lines); y = 120 - len(lines) * size * .72
        for t in lines: d.text(((W * S - w) / 2, y * S), t, 255, f); y += size * 1.35
        m = np.asarray(m.resize((W, H), Image.LANCZOS), np.float32) / 255
        lo = seg[n][1] + 1 if len(lines) > 1 else seg[n + 1][1] + 25
        for j, i in enumerate(range(s - 40, min(len(v), e + 60))):
            if i < lo or len(lines) > 1 and i > seg[n + 2][0] - 25: continue
            v[i, H:] = 128; v[i, :H] = np.rint(m * a[j] * 216)

if __name__ == "__main__":
    src = ROOT + "/work/source/disc/A2.SFD"; T = json.load(open(ROOT + "/work/translation/en/movies.en.json", encoding="utf-8")); v = read(src); credits(v, T)
    d = open(src, "rb").read()
    for rate in (3600, 3300, 3000):
        try: out = sfd.replace(d, encode(v, rate)); break
        except AssertionError as x: print(rate, str(x)[:80])
    os.makedirs(ROOT + "/work/source/movies/en", exist_ok=True); p = ROOT + "/work/source/movies/en/A2.SFD"; open(p, "wb").write(out); assert len(out) == len(d)
    b = read(p); assert b.shape == v.shape; np.save(ROOT + "/work/source/movies/a2en.npy", b)
    q = [10 * np.log10(65025 / max(.01, ((b[i:i + 300, :H].astype(int) - v[i:i + 300, :H]) ** 2).mean())) for i in range(0, len(v), 300)]
    print(f"A2: {len(v)} pictures, rate {rate}, quality {min(q):.1f}-{max(q):.1f} dB, latest picture {sfd.late(d, out)} bytes behind the original")
