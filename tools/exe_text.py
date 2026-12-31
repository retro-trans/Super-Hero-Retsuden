"""Text inside 1ST_READ.BIN: export, and insertion by repointing.

  python tools/exe_text.py export     work/source/text/exe.json: {id: {jp, cat, refs, fp}}   id = xAAAAAA (string address & FFFFFF)

Every string is reached through 32-bit pointers, so English goes to the pool behind the font (vwf.py) and all pointers
are changed. Name and move tables also hold the number of 2-byte units, which is updated.
"""
import hashlib, json, os, re, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = 0x8C010000; EXE = ROOT + "/work/source/disc/1ST_READ.BIN"; OUT = ROOT + "/work/source/text/exe.json"
NAME, MOVE, NNAME, NMOVE = 0x8C06A720, 0x8C069FF8, 190, 229
TABLES = [("name", NAME, NAME + NNAME * 8), ("move", MOVE, NAME), ("body", 0x8C06F080, 0x8C06F080 + 163 * 4), ("entry", 0x8C066C6C, 0x8C066C6C + 176 * 20),
          ("case", 0x8C066F00 + 0x800, 0x8C068C10), ("series", 0x8C069EBC, 0x8C069F1C), ("card", 0x8C066898, 0x8C0668C0)]
SKIP = {0x8C04BC04, 0x8C04BE00}      # character maps of the small font, not text
RAW = {0x8C04C48C: b"SUPER HERO RETSUDEN"}                 # VMU file description, drawn by the console's own menu

def scan(b):
    ref = {}
    for o in range(0, len(b) - 3, 4):
        v, = struct.unpack_from("<I", b, o)
        if 0x8C04B000 <= v < 0x8C070000: ref.setdefault(v, []).append(BASE + o)
    o, out = 0x3B000, {}
    while o < 0x60000:
        if not b[o]: o += 1; continue
        e = b.index(b"\0", o); s = b[o:e]; a = BASE + o; o = e
        if a in SKIP or a not in ref: continue
        try: t = s.decode("cp932")
        except UnicodeDecodeError: continue
        if not re.search(r"[ぁ-んァ-ヶ一-龥Ａ-Ｚ０-９]", t) or re.search(r"[｡-ﾟ\x00-\x1f]", t): continue
        cats = {n for r in ref[a] for n, x, y in TABLES if x <= r < y} or {"other"}
        out[f"x{a & 0xFFFFFF:06x}"] = dict(jp=t, cat="+".join(sorted(cats)), refs=ref[a], fp=hashlib.sha1(s).hexdigest()[:8])
    return out

def kind(r):
    """Which window a string is drawn in (layout.EXE); names and moves have their own glossary files."""
    c = r["cat"]
    if "name" in c or "move" in c: return None
    if c in ("body", "card"): return c
    if c in ("series", "other"): return "brief" if "/N" in r["jp"] else "label"
    if "/N" in r["jp"]: return "brief"
    return "title" if any((p - 0x8C066C6C) % 68 == 8 for p in r["refs"]) else "goal"

def translations():
    """{id: English without line breaks} from work/translation/en/exe.txt ("xAAAAAA| text" lines)"""
    p = ROOT + "/work/translation/en/exe.txt"
    if not os.path.exists(p): return {}
    return {m[1]: m[2] for l in open(p, encoding="utf-8") if (m := re.match(r"(x[0-9a-f]{6})\| ?(.*?)\s*$", l))}

def apply(exe, en, units, pool_at):
    """en: {id: laid-out English}. -> (exe with new pointers, pool bytes)"""
    exe = bytearray(exe); pool = bytearray(); seen = {}; recs = scan(bytes(exe))
    for k, r in recs.items():
        if k not in en: continue
        a = int(k[1:], 16) | 0x8C000000
        raw = RAW.get(a) or units(en[k])
        if raw not in seen: seen[raw] = pool_at + len(pool); pool += raw + b"\0" * (2 - len(raw) % 2)
        for p in r["refs"]:
            struct.pack_into("<I", exe, p - BASE, seen[raw])
            if MOVE <= p < NAME + NNAME * 8:
                n = (len(raw) + 1) // 2; assert n < 128
                struct.pack_into("<I", exe, p - BASE + 4, n | struct.unpack_from("<I", exe, p - BASE + 4)[0] & 0xFFFFFF00)
    return bytes(exe), bytes(pool)

if __name__ == "__main__":
    r = scan(open(EXE, "rb").read())
    json.dump(r, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    import collections
    print(len(r), collections.Counter(x["cat"] for x in r.values()), sum(len(x["jp"]) for x in r.values()))
