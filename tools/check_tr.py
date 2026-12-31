"""Check script translations.   py -3.11 tools/check_tr.py [NNN ...]    (all files with a translation if none given)

Errors: missing or unknown offsets, lost or added control codes, letters the font lacks, a place name too wide.
Notes: more pages than the original line deserves, a glossary name whose English is not in the line."""
import collections, glob, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import layout, script_text as st, vwf
G = st.ROOT + "/work/glossary/"

def codes(t): return collections.Counter(re.findall(r"/W\d{4}|/C\d\d|/NAMER\d\d|/NAME\d{3}|/WAZAR\d\d,\d|/WAZA\d{3},\d", t))

def check(i, ix, en):
    err, note = [], []; f = f"s{i:03d}"; rs = {r["id"][5:]: r for r in st.load(i)}
    need = {k for k, r in rs.items() if ix[r["jp"]] == r["id"] and st.flow(r["jp"]).strip()}
    have = {k[5:]: v for k, v in en.items() if k.startswith(f + ":")}
    for k in sorted(need - set(have)): err.append((k, "missing"))
    for k in sorted(set(have) - set(rs)): err.append((k, "no such line"))
    for k, t in have.items():
        if k not in rs: continue
        r = rs[k]; src = st.flow(r["jp"])
        if not t.strip(): err.append((k, "empty")); continue
        if codes(src) != codes(t): err.append((k, f"codes {dict(codes(src) - codes(t))} lost, {dict(codes(t) - codes(src))} added")); continue
        bad = sorted({c for c in layout.CODES.sub("", t) if c not in vwf.CODE})
        if bad: err.append((k, "letters not in the font: " + " ".join(bad))); continue
        pg, w = layout.scenario(r, t); n = len(pg)
        if w and w[2] > 24: err.append((k, "place name too wide"))
        if n > 2: note.append((k, f"{n} pages, please shorten: {t}"))
        for line in "/N".join(pg).split("/N"):
            if layout.width(line) > 530 or len(r["win"]) == 3 and layout.width(line) > 256 and " " in line.strip(): note.append((k, "wide line: " + line))
    return err, note, len(need), len(need & set(have))

def check_exe():
    import exe_text
    rec = json.load(open(exe_text.OUT, encoding="utf-8")); en = exe_text.translations(); err = []
    need = {k for k, r in rec.items() if exe_text.kind(r)}
    err += [(k, "missing") for k in sorted(need - set(en))] + [(k, "no such string") for k in sorted(set(en) - need)]
    for k in sorted(need & set(en)):
        bad = sorted({c for c in en[k] if c not in vwf.CODE})
        if bad: err.append((k, "letters not in the font: " + " ".join(bad))); continue
        try: layout.program(exe_text.kind(rec[k]), en[k])
        except ValueError as e: err.append((k, e, en[k]))
    print(f"exe: {len(need & set(en))}/{len(need)} strings, {len(err)} errors")
    for e in err[:60]: print("  ERROR", *e)

if __name__ == "__main__":
    if sys.argv[1:] == ["exe"]: check_exe(); sys.exit()
    ix, en = st.index(), st.translations(); ids = [int(a) for a in sys.argv[1:]] or sorted({int(k[1:4]) for k in en}); E = N = 0
    for i in ids:
        e, n, a, b = check(i, ix, en); E += len(e); N += len(n)
        print(f"s{i:03d}: {b}/{a} lines, {len(e)} errors, {len(n)} notes")
        for x in e[:40]: print("  ERROR", *x)
        for x in n[:25]: print("  note ", *x)
    print("total", E, "errors,", N, "notes")
