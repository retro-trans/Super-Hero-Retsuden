"""Reads the running game's state and plays it: walking by path, simple fighting, cheats in memory.  For playtests (docs/debug_tools.md).

  py -3.11 tools/game.py SESSION state | map
Character records: 8C118F40, 88 bytes each: +0 id (FFFF empty), +4 object, +40h max HP, +42h HP. +16h side: 4000 party, 8000 hostile.
Object: words 8, 9 = tile x, y. Map: pointer at 8C11A6AC: s16 width, s16 height, 4 bytes, then one u32 per tile (bit 31 wall, low byte who stands there).
"""
import os, struct, sys, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bot import Emu, sheet
REC, MAP = 0x8C118F40, 0x8C11A6AC
DIR = {(0, -1): "UP", (0, 1): "DOWN", (-1, 0): "LEFT", (1, 0): "RIGHT", (-1, -1): "UL", (1, -1): "UR", (-1, 1): "DL", (1, 1): "DR"}
class Game(Emu):
    def words(self, at, n): return self.read(at, 2, n)
    def chars(self):
        """{slot: dict(id, x, y, hp, max)} of everybody on the map"""
        out = {}
        for r in self("chars").split():
            k, *v = map(int, r.split(":")); out[k] = dict(zip(("id", "x", "y", "hp", "max", "flags", "obj", "side"), v))
        return out
    def grid(self):
        p = self.read(MAP)
        if not 0x8C000000 < p < 0x8D000000: return 0, 0, []
        s = self.read(p); w, h = s & 0xFFFF, s >> 16; g = self.read(p + 8, 4, w * h); return w, h, g
    def show(self):
        w, h, g = self.grid(); c = {(v["x"], v["y"]): k for k, v in self.chars().items()}; seen = {}
        for y in range(h):
            print("".join("%3s" % (("*%d" % c[x, y]) if (x, y) in c else "##" if g[y * w + x] >> 31 else "." if not g[y * w + x] & 0x7FFFFF00 else seen.setdefault(g[y * w + x] & 0x7FFFFF00, chr(97 + len(seen) % 26))) for x in range(w)), y)
        print(w, h, {v: hex(k) for k, v in seen.items()})
    def path(self, a, goals, avoid=()):
        w, h, g = self.grid(); q = collections.deque([a]); back = {a: None}
        while q:
            n = q.popleft()
            if n in goals:
                r = []
                while back[n]: r.append(n); n = back[n]
                return r[::-1]
            for d in DIR:
                if d[0] and d[1]: continue
                m = n[0] + d[0], n[1] + d[1]
                if 0 <= m[0] < w and 0 <= m[1] < h and m not in back and not g[m[1] * w + m[0]] >> 31 and m not in avoid and (m in goals or not g[m[1] * w + m[0]] & 0x7F): back[m] = n; q.append(m)
        return None
    # ---- playing
    def pic(self, tag=""):
        """a picture; returns (path, key of the text on black in it or None)"""
        import numpy as np
        from PIL import Image
        p = self.shot(); a = np.asarray(Image.open(p).convert("L")).astype(int)[96:]           # below the status bar
        run = (a < 8); rows = np.where(run.sum(1) > 150)[0]
        key = None
        if len(rows) > 40:
            box = a[rows[0]:rows[-1]]; white = box > 200
            if 60 < white.sum() < 12000 and run.mean() < 0.85: key = hash((np.add.reduceat(white.sum(0), range(0, white.shape[1], 8)) // 3).tobytes())
        self.log.append((p, tag, key)); return p, key
    log = []
    def keep(self, out, n0=0, cols=4):
        """sheet of the different text boxes and tagged pictures since entry n0"""
        last, use = None, []
        for p, tag, key in self.log[n0:]:
            if tag or key and key != last: use.append(p)
            if key: last = key
        print("frames", *[f"{i // 16}:{i % 16 + 1}={int(p[-8:-4])}" for i, p in enumerate(use)])
        for i in range(0, len(use), 16): sheet(use[i:i + 16], out.replace(".png", f"_{i // 16}.png"), cols)
        return use
    def lead(self, c):
        """the party member in control: the lowest slot in use (a scene may hand over to another hero)"""
        k = [k for k in c if k < 5]; return c[min(k)] if k else None
    def foes(self, c): return {k: v for k, v in c.items() if v["side"] & 0x8000 and 0 < v["hp"] < 0x8000}
    def step_to(self, c, goals, avoid=()):
        """one push toward the nearest goal tile"""
        me = self.lead(c); me = me["x"], me["y"]; r = self.path(me, set(goals), avoid)
        if not r: return False
        d = DIR[r[0][0] - me[0], r[0][1] - me[1]]; n = 1
        while n < len(r) and n < 4 and (r[n][0] - r[n - 1][0], r[n][1] - r[n - 1][1]) == (r[0][0] - me[0], r[0][1] - me[1]): n += 1
        self(f"press {d} {8 * n}"); return True
    def play(self, turns=60, idle=4):
        """fight whoever is there, press A through talk; stops when nothing happens for `idle` turns. Returns the reason."""
        still, was, stuck = 0, None, 0
        for t in range(turns):
            c = self.chars(); f = self.foes(c); me = self.lead(c)
            if me and f:
                x, y = me["x"], me["y"]; near = [v for v in f.values() if abs(v["x"] - x) + abs(v["y"] - y) == 1 or (v["x"], v["y"]) == (x, y)]
                if near:
                    v = near[t % len(near)]; d = DIR.get((v["x"] - x, v["y"] - y)); self((f"press {d} 3 | " if d else "") + "press A 4 | advance 14 | press A 4 | advance 14")
                else:
                    goals = {(v["x"] + a, v["y"] + b) for v in f.values() for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))}
                    if not self.step_to(c, goals): self("press A 4 | advance 20")
                now = (x, y, len(f)); stuck = stuck + 1 if now == was else 0; was = now
                if stuck > 3: self("press A 4 | advance 40"); self.pic()
                if stuck > 25: return "stuck in battle"
                still = 0
            else:
                p, k = self.pic(); self("press A 4 | advance 70")
                still = 0 if k else still + 1
                if still >= idle: return "idle"
        return "turns used"
    def goto(self, x, y, near=0, tries=60):
        """walk to a tile (or within `near` tiles of it); stops when a battle or talk takes the control away"""
        w, h, _ = self.grid(); last = None; held = 0
        goals = {(a, b) for a in range(max(0, x - near), min(w, x + near + 1)) for b in range(max(0, y - near), min(h, y + near + 1)) if abs(a - x) + abs(b - y) <= near}
        for _ in range(tries):
            c = self.chars()
            me = self.lead(c)
            if not me: return "no leader"
            me = me["x"], me["y"]
            if me in goals: return "there"
            if self.foes(c): return "battle"
            held = held + 1 if me == last else 0; last = me
            if held > 4: return "blocked"
            if not self.step_to(c, goals): return "no way"
        return "tries used"
if __name__ == "__main__":
    g = Game(sys.argv[1]); g.show()
    for k, v in g.chars().items(): print(k, v)
