"""Side-by-side review sheets and the edits that come back from a review.
  py -3.11 tools/review.py sheet [NNN ...]        -> work/source/review/sNNN.txt (Japanese and English of every line, in scene order)
  py -3.11 tools/review.py apply STAGE [--write]  work/translation/en/review/STAGE/*.txt ("# reason" / "OFFS| new text") -> script files; shows a sample without --write"""
import collections, glob, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import script_text as st
R = st.ROOT + "/work/source/review/"; TR = st.ROOT + "/work/translation/en/"

def sheet(i, ix, en, uses):
    out, block, group, shown, first = [], None, None, set(), {}
    for r in st.load(i):
        if not st.flow(r["jp"]).strip(): continue
        if r["block"] != block: block = r["block"]; out.append(f"\n== scene {block}")
        if r["group"] != group:
            group = r["group"]; shown = set()
            if group is not None: out.append(f"-- {r['speaker']} speaks, one line set per hero")
        k = r["id"][5:]; own = ix[r["jp"]]; tag = r["voice"] or r["speaker"]
        if len(r["win"]) == 4: tag = "box" if r["win"][3] > 1 else "place"
        t = en.get(r["id"], en.get(own, "(untranslated)"))
        if r["voice"] and r["jp"] in shown and (r["voice"] == first[r["jp"]] or first[r["jp"]] not in "KRAP"): out.append(f"{k} {tag}| (same as above)"); continue
        if r["jp"] in shown: out.append(f"{k} {tag} !{first[r['jp']]}'s words| (same Japanese)\n  = {t}"); continue      # another hero's flavour?
        first[r["jp"]] = r["voice"] or "-"; shown.add(r["jp"]); n = uses[r["jp"]]; mark = "" if n == 1 else f" x{n}" if own == r["id"] or r["id"] in en else f" ~{own}"
        out.append(f"{k} {tag}{mark}| {st.flow(r['jp'])}\n  = {t}")
    return "\n".join(out)

def read(p):
    out, why = [], ""
    for l in open(p, encoding="utf-8").read().splitlines():
        if l.startswith("#"): why = l[1:].strip()
        elif re.match(r"[0-9a-f]+\|", l): k, t = l.split("|", 1); out.append((k, t.strip(), why)); why = ""
        elif l.strip(): raise ValueError(f"{p}: {l[:60]}")
    return out

def apply(stage, write):
    n = 0; ix = st.index()
    for p in sorted(glob.glob(f"{TR}review/{stage}/s[0-9][0-9][0-9].txt")):
        f = os.path.basename(p)[:4]; q = f"{TR}script/{f}.txt"; L = open(q, encoding="utf-8").read().splitlines() if os.path.exists(q) else []
        at = {l.split("|", 1)[0].strip(): j for j, l in enumerate(L) if re.match(r"[0-9a-f]+\|", l)}; ids = {r["id"][5:] for r in st.load(int(f[1:]))}
        for k, t, why in read(p):
            if k not in ids: print(f, k, "NO SUCH LINE", t); continue
            old = L[at[k]].split("|", 1)[1].strip() if k in at else "(shared)"
            if old == t: continue
            n += 1
            if not write and n % max(1, int(os.environ.get("EVERY", "1"))) == 0: print(f"{f}:{k} {why}\n   - {old}\n   + {t}")
            if k in at: L[at[k]] = f"{k}| {t}"
            else: at[k] = len(L); L.append(f"{k}| {t}")
        if write: open(q, "w", encoding="utf-8", newline="\n").write("\n".join(L) + "\n")
    p = f"{TR}review/{stage}/exe.txt"
    if os.path.exists(p):
        q = TR + "exe.txt"; T = open(q, encoding="utf-8").read(); why = ""
        for l in open(p, encoding="utf-8").read().splitlines():
            if l.startswith("#") or "|" not in l: why = l[1:].strip(); continue
            k, t = l.split("|", 1); m = re.search(rf"^{k}\|.*$", T, re.M)
            if not m: print("exe", k, "NO SUCH LINE"); continue
            if m[0] == f"{k}| {t.strip()}": continue
            n += 1; T = T.replace(m[0], f"{k}| {t.strip()}"); write or print(f"exe:{k} {why}\n   - {m[0]}\n   + {t.strip()}")
        if write: open(q, "w", encoding="utf-8", newline="\n").write(T)
    print(n, "lines", "changed" if write else "would change")

if __name__ == "__main__":
    if sys.argv[1] == "apply": apply(sys.argv[2], "--write" in sys.argv); sys.exit()
    ix, en = st.index(), st.translations(); os.makedirs(R, exist_ok=True); uses = collections.Counter(r["jp"] for i in range(121) for r in st.load(i)); size = []
    for i in [int(a) for a in sys.argv[2:]] or range(121):
        t = f"### s{i:03d}\n" + sheet(i, ix, en, uses) + "\n"; open(f"{R}s{i:03d}.txt", "w", encoding="utf-8").write(t); size.append((i, len(t.encode())))
    tot = sum(s for _, s in size); print("total", tot)
    acc, a, out = 0, 0, []
    for i, s in size:
        if acc and acc + s / 2 > tot / 16: out.append((a, i - 1, acc)); a, acc = i, 0
        acc += s
    print(out + [(a, size[-1][0], acc)])
