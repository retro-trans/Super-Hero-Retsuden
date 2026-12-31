"""Check a built disc without trusting the builder: read it back from the image and compare.
  py -3.11 tools/verify.py BUILD_DIR            (about half a minute)

 disc     every changed sector has a valid checksum; every file not meant to change is byte-identical; no overlap
 scripts  every text record of all 121 scripts: decodes to the translation of its id, same control codes, no Japanese,
          same commands in the same order, every branch lands on the matching command
 program  no Japanese string is left behind a pointer except those listed as kept"""
import collections, json, os, re, struct, sys
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import exe_text, far, gdrom, layout, mode1_sector, scn, script_text as st, vwf
ROOT = gdrom.ROOT; MEANT = {"1ST_READ.BIN", "SCENARIO.FAR", "GRAPH.FAR", "MTEX.FAR", "A2.SFD"}
JP = re.compile(r"[ぁ-んァ-ヶ一-龥Ａ-Ｚａ-ｚ０-９]"); BACK = {k: c for c, k in vwf.CODE.items()}
CODES = re.compile(r"/W\d{4}|/C\d\d|/NAMER\d\d|/NAME\d{3}|/WAZAR\d\d,\d|/WAZA\d{3},\d")

HEAD = re.compile(r"(?:/W\d{4})*(/C\d\d.*?/C00/N)")

def sectors(a):
    """(changed sectors, numbers of those with a bad checksum) of a slice of track 3"""
    old, new, i, n = a; S = 2352
    with open(old, "rb") as f, open(new, "rb") as g: f.seek(i * S); g.seek(i * S); x, y = f.read(n * S), g.read(n * S)
    if x == y: return 0, []
    k = [k for k in range(0, len(y), S) if x[k:k + S] != y[k:k + S]]; raw = b"".join(y[q:q + S] for q in k); good = mode1_sector.regenerate(raw)
    return len(k), [i + q // S for j, q in enumerate(k) if raw[j * S:j * S + S] != good[j * S:j * S + S]]

def decode(t):
    """script bytes -> English"""
    out = []; p = 0
    while p < len(t):
        c = t[p]
        if c == 0x85 and t[p + 1] in BACK: out.append(BACK[t[p + 1]]); p += 2
        elif c < 0x7F: out.append(chr(c)); p += 1
        else: out.append(t[p:p + 2].decode("cp932", "replace")); p += 2
    return "".join(out)
norm = lambda s: re.sub(r"\s+", " ", re.sub(r"(/W\d{4}) +", r"\1", re.sub(r"/N(?!AME)|/[XPE]", " ", s))).strip()

kept = collections.Counter()

def script(i, x, y, ix, en, err):
    """Walk the original and the rebuilt commands side by side. -> number of text records"""
    (h, bo, co), (g, bn, cn) = scn.parse(x), scn.parse(y)
    past = lambda cs: (lambda pads: lambda t: t + 2 if t in pads else t)({c[0] for c in cs if c[1] == scn.PAD}); po, pn = past(co), past(cn)      # a target may be the padding in front of a command
    co = [c for c in co if c[1] != scn.PAD]; cn = [c for c in cn if c[1] != scn.PAD]
    rec = {int(r["id"][5:], 16): r for r in st.load(i)}; at = {len(x): len(y)}; pairs = []; k = n = 0
    if h != g: err.append((i, "header differs"))
    for o, op, r in co:
        if k >= len(cn): err.append((i, hex(o), "commands missing")); return n
        q, op2, r2 = cn[k]; at[o] = q; k += 1
        if op2 != op: err.append((i, hex(o), "command order differs")); return n
        pairs.append((o, op, r, q, r2))
        if op == scn.TEXT and o in rec:
            j = rec[o]; want = en.get(j["id"], en.get(ix[j["jp"]])); got = decode(scn.text(r2)); n += 1
            if want is not None:                             # the layout adds the source's closing codes
                t = "".join(re.findall(r"/W\d{4}|/C\d\d", (st.TAIL.search(j["jp"]) or [""])[0]))
                if t and not norm(want).replace(" ", "").endswith(t): want += t
            if want is None:                                  # nothing to translate (punctuation only): must be untouched
                if r2 != r: err.append((j["id"], "changed without a translation"))
                kept[j["jp"]] += 1; continue
            while k < len(cn) and cn[k][1] == scn.TEXT and len(norm(got)) < len(norm(want)): 
                m = HEAD.match(got); q = decode(scn.text(cn[k][2])); k += 1                        # a further page: repeats the speaker's heading
                if m and not q.startswith(m[1]): err.append((j["id"], "page without the heading"))
                got += " " + (q[len(m[1]):] if m else q)
            if norm(got) != norm(want): err.append((j["id"], "text differs", norm(got)[:90], norm(want)[:90]))
            if JP.search(got): err.append((j["id"], "Japanese left", got[:60]))
            if collections.Counter(CODES.findall(got)) - collections.Counter(CODES.findall(want)) or collections.Counter(CODES.findall(want)) != collections.Counter(CODES.findall(j["jp"])): err.append((j["id"], "control codes differ"))
        elif op == scn.TEXT and r != r2: err.append((i, hex(o), "untracked text changed"))
        elif op not in (scn.TEXT, scn.JUMP, scn.COND, scn.SWITCH, 3) and r != r2: err.append((i, hex(o), f"command {op:#x} changed"))
    if k != len(cn): err.append((i, "extra commands"))
    for o, op, r, q, r2 in pairs:
        if [at.get(po(t)) for _, t in scn.targets(o, op, r)] != [pn(t) for _, t in scn.targets(q, op, r2)]: err.append((i, hex(o), "branch target wrong"))
    if [at.get(po(b)) for b in bo] != [pn(b) for b in bn]: err.append((i, "block table wrong"))
    return n

def main(out):
    N = gdrom.NAME; old, new = f"{ROOT}/{N} (Track 3).bin", f"{out}/{N} (Track 3).bin"; err = []; n = os.path.getsize(old) // 2352; step = 4096
    assert os.path.getsize(new) == n * 2352, "track size changed"
    with ProcessPoolExecutor(6) as ex: r = list(ex.map(sectors, [(old, new, i, min(step, n - i)) for i in range(0, n, step)]))
    bad = sum((q[1] for q in r), []); print(f"disc: {sum(q[0] for q in r)} of {n} sectors changed, {len(bad)} with a bad checksum"); err += [("bad sector", b) for b in bad]
    A, B = gdrom.Disc(old), gdrom.Disc(new); fa, fb = [{f: (l, s) for f, l, s in d.files()} for d in (A, B)]
    if list(fa) != list(fb): err.append("file list differs")
    span = sorted((l, l + (s + 2047) // 2048, f) for f, (l, s) in fb.items()); err += [("overlap", p, q) for p, q in zip(span, span[1:]) if p[1] > q[0]]
    ch = [f for f in fa if fa[f] != fb[f] or A.read(*fa[f]) != B.read(*fb[f])]; print("files changed:", *ch); err += [("unexpected change", f) for f in set(ch) - MEANT]
    ix, en = st.index(), st.translations(); src, new_ = (far.read(d.read(*f["SCENARIO.FAR"])) for d, f in ((A, fa), (B, fb))); tot = ns = 0
    for i, (x, y) in enumerate(zip(src, new_)):
        if x: tot += script(i, x, y, ix, en, err); ns += 1
    print(f"scripts: {tot} text records in {ns} scripts read back; kept as they are: {dict(kept)}")
    a, b = A.read(*fa["1ST_READ.BIN"]), B.read(*fb["1ST_READ.BIN"]); left = []
    rec = exe_text.scan(a)
    for k, r in rec.items():
        if any(struct.unpack_from("<I", b, p - exe_text.BASE)[0] == int(k[1:], 16) | 0x8C000000 for p in r["refs"]): left.append((k, r["cat"], r["jp"]))
    print(f"program: {len(rec) - len(left)} of {len(rec)} strings replaced; still Japanese: {[q[:2] for q in left]}")
    open(ROOT + "/work/source/kept_program_text.json", "w", encoding="utf-8").write(json.dumps(left, ensure_ascii=False, indent=0))
    print(f"{len(err)} ERRORS" if err else "no errors"); [print("  ", *e) if isinstance(e, tuple) else print("  ", e) for e in err[:25]]; return bool(err)
if __name__ == "__main__": sys.exit(main(sys.argv[1]))
