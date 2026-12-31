"""Write the committable English copies: work/translation/en/**/*.en.json (record id -> English, no Japanese script text).
  py -3.11 tools/strip_jp.py         run before every commit; the working .txt files stay local (.gitignore)
Stops if any Japanese script text is left. The fingerprint is a hash of the source line, so a later extraction can tell
whether the line a translation belongs to has changed."""
import collections, glob, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import exe_text, script_text as st
OUT = st.ROOT + "/work/translation/en/"; JP = re.compile(r"[ぁ-んァ-ヶ一-龥]")
def save(name, d):
    bad = [k for k, v in d.items() if JP.search(v["en"])]; assert not bad, f"{name}: Japanese left in {bad[:5]}"
    p = OUT + name; os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, "w", encoding="utf-8", newline="\n").write("{\n" + ",\n".join(f' "{k}": {json.dumps(v, ensure_ascii=False)}' for k, v in d.items()) + "\n}\n"); return len(d)
if __name__ == "__main__":
    en = st.translations(); n = 0
    for i in range(121):
        d = {r["id"]: dict(en=en[r["id"]], fp=r["fp"]) for r in st.load(i) if r["id"] in en}
        if d: n += save(f"script/s{i:03d}.en.json", d)
    rec = exe_text.scan(open(exe_text.EXE, "rb").read())
    m = save("exe.en.json", {k: dict(en=t, fp=rec[k]["fp"]) for k, t in exe_text.translations().items()}); print(n, "script lines,", m, "program strings")
