"""Scenario text: export every line with speaker and context, list what is left to translate.

  python tools/script_text.py export            work/source/text/sNNN.json (all occurrences) + index.json (unique lines)
  python tools/script_text.py sheet NNN ...     print translation sheets (unique lines + context)
  python tools/script_text.py coverage          translated / total per file

Record ID: sNNN:OOOO (file, offset of the text command in the retail file). Fingerprint: first 8 hex of SHA-1 of the
cp932 bytes. A line that occurs several times is translated once, at its first occurrence ("key").
"""
import glob, hashlib, json, os, re, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scn
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = ROOT + "/work/source/far/SCENARIO/"; OUT = ROOT + "/work/source/text/"; TR = ROOT + "/work/translation/en/script/"
VOICES = "KRAPMDF"      # Kiranger, Robocon, Amazon, Poitrine, Miyauchi trio, Default, Female
CODE = r"/W\d{4}|/C\d\d|/NAMER\d\d|/NAME\d{3}|/WAZAR\d\d,\d|/WAZA\d{3},\d|/N(?!AME)|/[XPE]"
TAIL = re.compile(r"(?:/W\d{4}|/C\d\d|/N(?!AME)|/[XPE])+$")

def names():
    b = open(ROOT + "/work/source/disc/1ST_READ.BIN", "rb").read(); out = []
    for i in range(190):
        p, = struct.unpack_from("<I", b, 0x8C06A720 - 0x8C010000 + 8 * i); o = p - 0x8C010000
        out.append(b[o:b.index(b"\0", o)].decode("cp932"))
    return out

def records(i):
    b = open(f"{SRC}{i:03d}.bin", "rb").read()
    if not b: return []
    nm = names(); h, offs, cs = scn.parse(b); cast = struct.unpack('<8H', h)       # cast list: character per actor slot
    actor, out, win, block, voice_at, group = {}, [], (), 0, {}, None
    def who(n):
        c = cast[n if n < 8 and n not in actor else actor.get(n, n) & 7]
        return nm[c] if c < len(nm) else f"actor{n}"
    for o, op, r in cs:
        if o in offs: block = offs.index(o)
        a = struct.unpack(f"<{len(r) // 2}H", r) if op != scn.TEXT else ()
        if op in (5, 6, 7) and len(a) == 14: actor[a[2]] = a[4]     # slot -> cast entry
        elif op == 3: win = a[2:]; voice_at = {}; group = None
        elif op == scn.SWITCH:
            t = [x for _, x in scn.targets(o, op, r)]; group = o
            voice_at = {x: VOICES[k] for k, x in enumerate(t)}; voice = None; hero = a[3] & 0x8000
        elif op == scn.JUMP: pass
        elif op not in (scn.TEXT, scn.PAD): voice_at = {}; group = None
        if o in voice_at: voice = voice_at[o]
        if op == scn.TEXT and scn.text(r):
            if len(win) == 3: sp = "HERO" if win[2] & 0x8000 or win[1] & 0x8000 else who(win[1])
            else: sp = "box"
            t = scn.text(r)
            out.append(dict(id=f"s{i:03d}:{o:04x}", jp=t.decode("cp932"), fp=hashlib.sha1(t).hexdigest()[:8], block=block, speaker=sp,
                            voice=voice if group is not None else None, group=group, win=list(win)))
    return out

def export():
    os.makedirs(OUT, exist_ok=True); index, n = {}, 0
    for p in sorted(glob.glob(SRC + "*.bin")):
        i = int(p[-7:-4]); rs = records(i); n += len(rs)
        json.dump(rs, open(f"{OUT}s{i:03d}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0)
        for r in rs: index.setdefault(r["jp"], r["id"])
    json.dump(index, open(OUT + "index.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print(n, "records,", len(index), "unique")

def load(i): return json.load(open(f"{OUT}s{i:03d}.json", encoding="utf-8"))
def index(): return json.load(open(OUT + "index.json", encoding="utf-8"))
def flow(t):
    """Show a line without its layout: tail codes off, line breaks closed up (kept after a colour change)."""
    t = TAIL.sub("", t)
    return re.sub(r"(?<!/C00)/N(?!AME)", "", t).replace("\u3000", " ")

def translations():
    """{record id: English} from work/translation/en/script/sNNN.txt ("OFFS| text" lines; '#' = comment)"""
    en = {}
    for p in sorted(glob.glob(TR + "s[0-9][0-9][0-9].txt")):
        f = os.path.basename(p)[:4]
        for l in open(p, encoding="utf-8"):
            if m := re.match(r"([0-9a-f]{4,5})\| ?(.*?)\s*$", l): en[f"{f}:{m[1]}"] = m[2]
    return en

def sheet(i, ix=None, tr=None):
    ix = ix or index(); out, block, group = [], None, None
    for r in load(i):
        if r["block"] != block: block = r["block"]; out.append(f"\n== scene {block}")
        k = r["id"][5:]; first = ix[r["jp"]] == r["id"]
        if not flow(r["jp"]).strip(): continue
        if r["group"] != group:
            group = r["group"]
            if group is not None: out.append(f"-- {r['speaker']} speaks, one line set per hero")
        tag = r["voice"] if r["voice"] else r["speaker"]
        if len(r["win"]) == 4: tag = "box" if r["win"][3] > 1 else "place"
        if not first and r["voice"] and r["voice"] in "MF": continue            # the same words as another hero's line
        out.append(f"{k if first else '~':5}{tag}| {flow(r['jp'])}")
    return "\n".join(out)

if __name__ == "__main__":
    c = sys.argv[1]
    if c == "export": export()
    elif c == "sheet":
        ix = index()
        for a in sys.argv[2:]: print(f"### s{int(a):03d}", sheet(int(a), ix))
    elif c == "coverage":
        ix = index(); done = translations()
        need = {}
        for jp, k in ix.items():
            if flow(jp).strip(): need.setdefault(k[:4], []).append(k)
        t = d = 0
        for f, ks in sorted(need.items()):
            n = sum(k in done for k in ks); t += len(ks); d += n
            if n != len(ks): print(f, n, "/", len(ks))
        print("translated", d, "of", t, "unique lines")
