"""Drive a session started by tools/start_emu.ps1 from Python, and file pictures in a playtest gallery.

  from bot import Emu
  e = Emu("SESSION_DIR"); e("press A 4 | advance 30"); e.shot() -> path; e.sheet(["press A 4 | advance 60", ...], "OUT.png")
Command line:  py -3.11 tools/bot.py SESSION_DIR OUT.png "press A 4 | advance 60; advance 30; ..."   (one picture after each `;` step)
Command list: tools/emu.lua. "3x press A 4 | advance 60" repeats a step three times, with a picture each time.
"""
import os, re, struct, sys, time
from PIL import Image
class Emu:
    def __init__(self, s):
        self.s = s; self.dir = None
    def __call__(self, c, timeout=115):
        out = os.path.join(self.s, "out.txt")
        if os.path.exists(os.path.join(self.s, "ended.txt")): sys.exit("session ended")
        at = os.path.getsize(out)
        with open(os.path.join(self.s, "in.txt"), "a", encoding="utf-8", newline="\n") as f: f.write(c + "\n")
        end = time.monotonic() + timeout
        while time.monotonic() < end:
            with open(out, "rb") as f: f.seek(at); r = f.read().decode("utf-8", "replace").replace("\r\n", "\n")
            m = re.search(r"^image (.+)\n" if c == "shot" else r"^(?:ok ?|(?=error|Failed))(.*)\n", r, re.M)
            if m or re.search(r"^(error|Failed).*\n", r, re.M):
                if not m or r.lstrip().split("\n")[-2].startswith(("error", "Failed")): raise RuntimeError(r)
                return m[1].strip()
            time.sleep(0.004)
        raise TimeoutError(c)
    def shot(self): return self("shot")
    def read(self, at, size=4, n=1):
        v = [int(x, 16) for x in self(f"read {at} {size} {n}").split()]
        return v if n > 1 else v[0]
    def ram(self, path=None):
        """main memory as bytes, by a saved state in slot 9"""
        import ramdump
        self("save 9"); d = self.where(); p = [os.path.join(a, f) for a, _, fs in os.walk(d) for f in fs if f.endswith("_9.state")][0]
        b = ramdump.ram(p)
        if path: open(path, "wb").write(b)
        return b
    def where(self):
        if not self.dir: self.dir = re.search(r"^out (.+)$", open(os.path.join(self.s, "out.txt"), encoding="utf-8").read(), re.M)[1].strip()
        return self.dir
    def sheet(self, steps, out, cols=3):
        shots = []
        for c in steps:
            m = re.match(r"(\d+)x (.*)", c.strip())
            for _ in range(int(m[1]) if m else 1):
                r = self(m[2] if m else c)
                if r: print(r)
                shots.append(self.shot())
        sheet(shots, out, cols); return shots
def sheet(shots, out, cols=3, k=640):
    c = min(cols, len(shots)); k = 640 if c < 3 else 520
    o = Image.new("RGB", (c * k, (len(shots) + c - 1) // c * k * 3 // 4))
    for i, p in enumerate(shots): o.paste(Image.open(p).convert("RGB").resize((k, k * 3 // 4), Image.LANCZOS), (i % c * k, i // c * k * 3 // 4))
    o.save(out)
if __name__ == "__main__":
    r = Emu(sys.argv[1]).sheet([x for x in sys.argv[3].split(";") if x.strip()], sys.argv[2]); print(len(r), r[0], "..", os.path.basename(r[-1]))
