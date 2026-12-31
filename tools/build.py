"""Build the English disc image.   py -3.11 tools/build.py [OUTDIR] [--unlock] [--start=NNN] [--roll] [--win] [--say=TEXT] [--ask]     (default work/output/v<VERSION>)
For testing only (own OUTDIR needed): --unlock opens every entry of the Character Index; --start=NNN plays script NNN with its maps as the first mission;
--roll shows the staff roll in place of the opening movie; --win solves the first mission when its first event ends;
--say puts one text (control codes allowed) in every line of the first mission; --ask makes every option of the --start script's choice boxes a hero name.

Reads the retail tracks, work/translation/en/** and writes 1ST_READ.BIN, SCENARIO.FAR, GRAPH.FAR and the movies."""
import glob, hashlib, json, os, re, shutil, struct, sys, time
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import exe_text, far, gdrom, gfx, gfx_maps, image, layout, scn, script_text as st, vwf
import numpy as np
from PIL import Image
ROOT = gdrom.ROOT; VERSION = "0.8.0"; D = ROOT + "/work/source/disc/"; TR = ROOT + "/work/translation/en/"

# The game loads a script to 8CA18000 and the next buffer starts at 8CA38000 (128 KB). The buffer below is a pair of 64 KB
# blocks (8C9F0000, 8CA00000), so the script can start at 8CA10000. The one literal that says so is at 8C02AC6C.
SCRIPT_AT, SCRIPT_MAX = 0x8CA10000, 0x28000

def scenario(report):
    b = open(D + "SCENARIO.FAR", "rb").read(); items = far.read(b); ix, en = st.index(), st.translations(); new = {}
    for i, x in enumerate(items):
        if not x: continue
        texts, raws, win_at, last = {}, {}, {}, None
        say = next((a[6:] for a in sys.argv if a.startswith("--say=")), None)
        for o, op, r in scn.parse(x)[2]:
            if op == 3: last = o
            win_at[o] = last
        for r in st.load(i):
            t = en.get(r["id"], en.get(ix[r["jp"]]))
            if t is None: continue
            if i == 0 and say: t = say
            if "--ask" in sys.argv and f"--start={i}" in sys.argv and layout.options(r["jp"]):                                       # test build
                was = layout.ROW.split(r["jp"]); t = "/N".join("/NAMER00" if a[layout.HEAD.match(a).end():].startswith("\u3000") else b for a, b in zip(was, layout.ROW.split(t)))
            pg, w = layout.scenario(r, t); o = int(r["id"][5:], 16)
            for p in pg:
                if len(vwf.units(p)) > 1000: report.append((r["id"], "too long for the text buffer"))
                if any(c not in vwf.CODE for c in layout.CODES.sub("", p)): report.append((r["id"], "letter without a glyph", p))
            if len(pg) > 1 and len(pg) > 2: report.append((r["id"], f"{len(pg)} pages"))
            texts[o] = [vwf.script(p) for p in pg]
            if w: raws[win_at[o]] = struct.pack("<HHhhHH", 3, 6, *w)
        if texts:
            new[i] = scn.build(x, texts, raws)
            if len(new[i]) > SCRIPT_MAX: report.append((f"s{i:03d}", f"script is {len(new[i])} bytes, limit {SCRIPT_MAX}"))
    n = len(new)
    for a in sys.argv:
        if a.startswith("--start="): k = int(a[8:]); new[0] = new.get(k, items[k])                                    # test build
    if "--win" in sys.argv:
        z = bytearray(new[0])
        for o, op, r in scn.parse(new[0])[2]:
            if op == 0: z[o + 2] = 1                                                                 # end of event -> mission solved
        new[0] = bytes(z)
    return far.rebuild(b, new), n

def exe(report):
    b = open(D + "1ST_READ.BIN", "rb").read(); en = {}
    g = ROOT + "/work/glossary/"; rec = exe_text.scan(b)
    names = {(c["id"], "name"): c["en"] for c in json.load(open(g + "characters.json", encoding="utf-8"))["characters"]}
    if os.path.exists(g + "moves.json"): names.update({(m["id"], "move"): m["en"] for m in json.load(open(g + "moves.json", encoding="utf-8"))})
    for k, t in exe_text.translations().items():
        try: en[k] = layout.program(exe_text.kind(rec[k]), t)
        except ValueError as e: report.append((k, e)); en[k] = "/N".join(layout.wrap(t, 526))
    base = {"name": exe_text.NAME, "move": exe_text.MOVE}
    for k, r in rec.items():
        for c in ("name", "move"):
            for p in r["refs"]:
                t = names.get(((p - base[c]) // 8, c)) if c in r["cat"] and p >= base[c] else None
                if t: en[k] = t
    x, pool = exe_text.apply(b, en, vwf.units, vwf.pool_start())
    x = bytearray(vwf.patch_exe(x, pool)); at = 0x8C02AC6C - exe_text.BASE; assert struct.unpack_from("<I", x, at)[0] == 0x8CA18000; struct.pack_into("<I", x, at, SCRIPT_AT)
    return bytes(x), len(en), len(rec), len(pool)

def _tex(a):
    i, p = a
    return i, gfx.save(i, np.asarray(Image.open(p).convert("RGBA")))

def graphics():
    """work/translation/en/gfx/NNN.png replaces texture NNN. Compressed results are cached by content."""
    b = open(D + "GRAPH.FAR", "rb").read(); cache = ROOT + "/work/source/gfx_cache/"; os.makedirs(cache, exist_ok=True); new, todo = {57: gfx.small_font()}, []
    for p in sorted(glob.glob(TR + "gfx/[0-9][0-9][0-9].png")):
        i = int(os.path.basename(p)[:3]); h = hashlib.sha1(open(p, "rb").read()).hexdigest()[:16]; c = f"{cache}{i:03d}_{h}.bin"
        if os.path.exists(c): new[i] = open(c, "rb").read()
        else: todo.append((i, p, c))
    with ProcessPoolExecutor(8) as ex:
        for (i, d), (_, _, c) in zip(ex.map(_tex, [t[:2] for t in todo]), todo): new[i] = d; open(c, "wb").write(d)
    return far.rebuild(b, new), len(new)

if __name__ == "__main__":
    t = time.time(); A = [x for x in sys.argv[1:] if x[0] != "-"]; out = A[0] if A else f"{ROOT}/work/output/v{VERSION}"; os.makedirs(out, exist_ok=True); rep = []
    assert A or not any(x.startswith(("--start", "--say")) or x in ("--roll", "--win") for x in sys.argv), "a test build needs its own folder"
    s, ns = scenario(rep); e, ne, nr, np_ = exe(rep); g, ng = graphics()
    for r in rep: print(*r)
    if "--unlock" in sys.argv:                                              # every test of a game flag answers yes: opens the index, breaks the story
        assert A, "a test build needs its own folder"; e = bytearray(e); assert e[0x8C02E1A6 - exe_text.BASE + 1] == 0x89; struct.pack_into("<H", e, 0x8C02E1A6 - exe_text.BASE, 9)
        for q in (0x8C037028, 0x8C037922, 0x8C037A36, 0x8C03839A): assert e[q - exe_text.BASE + 1] >> 4 == 2; struct.pack_into("<H", e, q - exe_text.BASE, 8)      # the index opened from the title reads the save file
        e = bytes(e)
    N = gdrom.NAME
    for x in (" (Track 1).bin", " (Track 2).bin", ".cue"):
        if not os.path.exists(f"{out}/{N}{x}"): shutil.copyfile(f"{ROOT}/{N}{x}", f"{out}/{N}{x}")
    files = {"1ST_READ.BIN": e, "SCENARIO.FAR": s, "GRAPH.FAR": g, "MTEX.FAR": gfx_maps.patched(open(D + "MTEX.FAR", "rb").read())}
    for p in glob.glob(ROOT + "/work/source/movies/en/*.SFD"): files[os.path.basename(p)] = open(p, "rb").read()      # tools/movies.py
    for x in sys.argv:
        if x.startswith("--start="): b = open(D + "MAP.FAR", "rb").read(); files["MAP.FAR"] = far.rebuild(b, {321: far.read(b)[321 + int(x[8:])]})     # member 321 + n: scenes of mission n
    log = image.write(f"{ROOT}/{N} (Track 3).bin", f"{out}/{N} (Track 3).bin", files, {"CHOUJIN.SFD": "A2.SFD"} if "--roll" in sys.argv else {})
    print(f"v{VERSION}: {ns} scripts, {ne}/{nr} program strings ({np_} bytes), {ng} textures, {len(rep)} notes, {time.time() - t:.0f} s"); print(*log, sep="\n")
