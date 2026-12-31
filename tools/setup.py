"""Prepare a fresh copy of this repository for building, from your own disc.

  py -3.11 tools/setup.py              check the disc, extract it, export the Japanese text, restore the editable English text
  py -3.11 tools/setup.py graphics     draw the English textures, map signs and staff roll (about a minute, once)

Put the three tracks and the .cue in the main folder first. Everything taken from the disc goes to work/source, which git ignores.
An existing work/translation/en/**/*.txt is never overwritten: it may hold edits that strip_jp.py has not saved yet."""
import glob, hashlib, json, os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import exe_text, far, gdrom, script_text as st
ROOT = gdrom.ROOT; SRC = ROOT + "/work/source/"; TR = ROOT + "/work/translation/en/"
SHA1 = {1: "e6a9667853defde8f71824258790fbc840fd6fbb", 2: "1312a9ce85a306e731945dc0e97a047b2a7c6187", 3: "569e3d4253830dad13255b5d99ee96b6a5fc5002"}

def sha1(p):
    h = hashlib.sha1()
    with open(p, "rb") as f:
        while b := f.read(1 << 22): h.update(b)
    return h.hexdigest()

def disc():
    for n, want in SHA1.items():
        p = f"{ROOT}/{gdrom.NAME} (Track {n}).bin"
        if not os.path.exists(p): sys.exit("missing: " + p)
        if (got := sha1(p)) != want: sys.exit(f"track {n} is not the supported dump (T20601M V1.005)\n  expected {want}\n  found    {got}")
    d = gdrom.Disc(); n = 0
    for name, lba, size in d.files():
        p = SRC + "disc/" + name; os.makedirs(os.path.dirname(p), exist_ok=True); n += 1
        with open(p, "wb") as f: f.write(d.read(lba, size))
    for a in ("SCENARIO", "GRAPH"):
        os.makedirs(SRC + "far/" + a, exist_ok=True)
        with open(f"{SRC}disc/{a}.FAR", "rb") as f: items = far.read(f.read())
        for i, x in enumerate(items):
            with open(f"{SRC}far/{a}/{i:03d}.bin", "wb") as f: f.write(x)
    print("disc verified,", n, "files extracted")

def text():
    st.export()
    with open(exe_text.EXE, "rb") as f: rec = exe_text.scan(f.read())
    with open(exe_text.OUT, "w", encoding="utf-8") as f: json.dump(rec, f, ensure_ascii=False, indent=0)
    fp = {r["id"]: r["fp"] for i in range(121) if os.path.exists(f"{st.OUT}s{i:03d}.json") for r in st.load(i)} | {k: r["fp"] for k, r in rec.items()}
    new = kept = 0
    for p in sorted(glob.glob(TR + "script/*.en.json")) + [TR + "exe.en.json"]:
        out = p[:-8] + ".txt"
        if os.path.exists(out): kept += 1; continue
        with open(p, encoding="utf-8") as f: d = json.load(f)
        if bad := [k for k, v in d.items() if fp.get(k) != v["fp"]]: sys.exit(f"{p}: the disc has another line at {bad[:5]}")
        with open(out, "w", encoding="utf-8", newline="\n") as f: f.write("".join(f"{k.split(':')[-1]}| {v['en']}\n" for k, v in d.items()))
        new += 1
    print(new, "English text files restored,", kept, "kept as they were")

def graphics():
    os.makedirs(SRC + "movies/en", exist_ok=True)
    jobs = [(t, subprocess.Popen([sys.executable, f"{ROOT}/tools/{t}.py"], cwd=ROOT)) for t in ("gfx_ui", "gfx_cards", "gfx_maps", "movies")]
    bad = [t for t, p in jobs if p.wait()]
    if bad: sys.exit("failed: " + ", ".join(bad))
    print(len(glob.glob(TR + "gfx/*.png")), "textures,", len(os.listdir(SRC + "maps")), "map signs,", len(os.listdir(SRC + "movies/en")), "movie")

if __name__ == "__main__":
    if sys.argv[1:] == ["graphics"]: graphics()
    elif sys.argv[1:]: sys.exit(__doc__)
    else: disc(); text()
