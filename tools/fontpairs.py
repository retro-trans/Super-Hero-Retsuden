"""Compare many game screenshots with the simulation:  py -3.11 tools/fontpairs.py BUILD_DIR LIST.json OUT_PREFIX
LIST.json: [[screenshot, font "big" or "small", rows from line to line, text], ...]. Writes OUT_PREFIX.json with the counts and
OUT_PREFIX.png with simulation (left), game (middle) and differences in red (right) at 2x."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image
import fontsim, vwf
sim = fontsim.Sim(fontsim.Disc(sys.argv[1])); L = json.load(open(sys.argv[2], encoding="utf-8")); R, P, seen = [], [], set()
for shot, which, pitch, text in L:
    ls = sim.lines(vwf.units(text)); q = fontsim.match(sim, shot, ls, which, pitch, sys.argv[3] + "_tmp.png"); R.append(dict(shot=shot, font=which, text=text, differ=q[0], ink=q[1], x=q[2], y=q[3]))
    print(f"{q[0]:5} of {q[1]:5} differ at {q[2]},{q[3]}  {os.path.basename(shot)} {which}: {text[:60]}".encode("ascii", "replace").decode()); seen |= {(which, t) for l in ls for t in l}
    im = Image.open(sys.argv[3] + "_tmp.png"); h = (im.height // 2 - 8) // 3 * 2; o = Image.new("RGB", (im.width * 3 + 24, h + 6), (60, 60, 70))
    for i in range(3): o.paste(im.crop((0, i * (h + 8), im.width, i * (h + 8) + h)), (i * (im.width + 12), 0))
    P.append(o)
W = Image.new("RGB", (max(p.width for p in P), sum(p.height for p in P)), (60, 60, 70)); y = 0
for p in P: W.paste(p, (0, y)); y += p.height
W.save(sys.argv[3] + ".png"); os.remove(sys.argv[3] + "_tmp.png"); json.dump(R, open(sys.argv[3] + ".json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
no = lambda w: "".join(c for c in vwf.CHARS if (w, vwf.CODE[c]) not in seen and c != " ").encode("ascii", "backslashreplace").decode()
print(f"{len(R)} texts, {sum(r['ink'] for r in R)} letter pixels, {sum(r['differ'] for r in R)} differ. Big font characters not shown: {no('big')}")
